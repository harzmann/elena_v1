# ELENA Labor V0.11 â€“ Internet-Telefonie und SIP-Konten

Die Zentrale unterstÃ¼tzt zusÃ¤tzlich `sip_profile=elena_cloud` und `sip_profile=sip_account`. Vorhandene V0.10-/V0.9-/V0.8-Konfigurationen werden Ã¼bernommen; bestehende Profile werden nicht automatisch umgeschaltet. Neue Einstellungen liegen unter `notruf-v11`. Ein Firmware-Downgrade Ã¼bernimmt diese neuen Einstellungen nicht.

## ELENA Ã¼ber Internet

Im Portal ELENA-GerÃ¤t mit achtstelliger P100-Kennung und Sprachverbindung **ELENA Ã¼ber Internet** registrieren. Die einmalige JSON-Zugangsdatei im Windows-Konfigurationsprogramm importieren, WLAN/Netzwerk einrichten, RTC setzen, speichern und neu starten. Der Import Ã¼bernimmt Hostname, GerÃ¤te-ID, individuellen Token, P100-ID und Sprachprofil. Der individuelle Token authentifiziert sowohl Telemetrie als auch den Sprachkanal; Tokenrotation oder Deaktivierung trennt auch die Sprachverbindung.

Der ESP32 baut selbst `wss://HOST/api/v1/ingest/voice` Ã¼ber TCP 443 auf. TLS prÃ¼ft Hostname und die vorhandene ISRG-Vertrauenskette; es gibt keinen unsicheren Fallback. Ein gÃ¼ltiger RTC-Zeitstand ist erforderlich. Der Router braucht keine VPN-Konfiguration und keine eingehenden Portfreigaben; DNS und ausgehendes HTTPS/WebSocket mÃ¼ssen funktionieren. Der Transport kapselt SIP-Steuerung und PCMA/RTP einschlieÃŸlich Inband-P100 in derselben TLS-Verbindung. Asterisk vermittelt zum persÃ¶nlichen Browsertelefon Ã¼ber WebRTC.

Serverintern existieren 25 feste SprachplÃ¤tze `internet01` bis `internet25`. Jeder authentifizierte GerÃ¤tezugang darf nur seinen zugewiesenen SIP-/RTP-Port verwenden. Es werden ausschlieÃŸlich die privaten Asterisk-Adressen und freigegebenen Medienports angesprochen. Der Server prÃ¼ft auch Contact-/SDP-RÃ¼ckwege. Pro Sprachplatz ist nur eine Verbindung mÃ¶glich. Begrenzte Audioqueues verwerfen verspÃ¤tete Audioframes; SIP-Ãœberlauf beendet die Verbindung. Reconnect verwendet begrenzten exponentiellen Abstand. Ein Verbindungsabbruch beendet die zu diesem Endpunkt gehÃ¶renden Asterisk-KanÃ¤le.

Die ausgehende Verbindung lÃ¤uft in einem separaten FreeRTOS-Task. Stationskommunikation, AEC und lokale ServicegesprÃ¤che bleiben im vorhandenen Pfad. Im USB-Status stehen `voice.profile`, `voice.ready`, `voice.registered`, Transportphase und verworfene Frames. Beim ELENA-Profil wird `voice.ready` erst nach einer aktuellen erfolgreichen SIP-OPTIONS-Antwort gesetzt; eine offene TLS-Verbindung allein genügt nicht. Ein wartender Ruf ohne verfÃ¼gbaren Sprachweg wird nach 60 Sekunden als fehlgeschlagen behandelt. P100-Quittierung und GesprÃ¤chserfolg werden dadurch nicht simuliert.

## SIP-Konto an einer Telefonanlage

Profil **VoIP-Telefonanlage** auswÃ¤hlen. Felder: Registrar, SIP-Domain, Benutzer, optional abweichender Authentifizierungsname, Passwort, Rufziel, Server-/Proxyport, optional Outbound-Proxy und STUN-Server. Das Rufziel kann eine Nebenstelle oder eine vollstÃ¤ndige SIP-Adresse sein. Passwort und CA-Zertifikat werden beim Lesen nicht zurÃ¼ckgegeben; leere Passwortfelder im Technikerprogramm erhalten das gespeicherte Passwort.

Implementiertes Profil: IPv4, G.711 A-law/PCMA, SIP Ã¼ber UDP/TCP/TLS, REGISTER mit MD5-/SHA-256-Digest und qop=auth, Proxy-Authentifizierung, Registrierungserneuerung, 423/Min-Expires, rport, SIP-Contact und Route-Sets, Rufabbau sowie RÃ¼ckrufe bei freiem AEC-bereitem System. TLS benÃ¶tigt eine importierte vertrauenswÃ¼rdige CA und prÃ¼ft den verbundenen Servernamen. DNS/TLS und optionale STUN-Abfragen laufen auÃŸerhalb des Audioloops.

Audio verwendet in diesem TK-Profil RTP; SRTP, ICE/TURN im ESP32, IPv6, DNS-SRV, alternative Codecs und Halten/komplexe Re-INVITE-Leistungsmerkmale sind nicht implementiert. Eine pauschale KompatibilitÃ¤t mit jeder TK-/Providerkonfiguration wird deshalb nicht zugesichert. Bei einer Web-TK mÃ¼ssen PCMA und RTP zugelassen sein und deren SBC/Medienrelay NAT korrekt behandeln. STUN ersetzt kein Medienrelay bei symmetrischem NAT. Der direkte ELENA-Weg hat diese SIP-/RTP-NAT-Anforderung am Standort nicht.

P100 ist fÃ¼r kompatible Leitstellen aktivierbar. Ein normales Telefon ohne P100 kann mit `sip_p100=false` als reines Sprachziel angerufen werden. Dadurch wird kein Kontrollruf quittiert und keine AnlagenidentitÃ¤t an der Webzentrale bestÃ¤tigt. RÃ¼ckrufe werden nur bei freiem System und betriebsbereiter Fahrkorbsprechstelle mit AEC angenommen.

## Ã–ffentliche Servicerufnummer

Siehe [Webzentralen-Telefonie](../webzentrale/docs/INTERNET_TELEFONIE_V11.md). Der direkte ELENA-Zugang benÃ¶tigt keine Ã¶ffentliche Rufnummer. Ein zusÃ¤tzlicher Anbieteranschluss kann normale Telefonanrufe in eine getrennte Service-Rufart zustellen.

## PrÃ¼fungen und Inbetriebnahme

Builds aller drei Boardrollen, native SIP-/KonfigurationsprÃ¼fungen, Backendtests und ein isolierter Asterisk/TLS-Integrationstest werden mit dem Release bereitgestellt. Die Softwaretests ersetzen keine Abnahme von Mikrofon/Lautsprecher, AEC, WLAN, realem Headset und lÃ¤ngeren Ausfallszenarien auf der Hardware. Der ESP32-WSS/TLS-Treiber ist gebaut; die Netzwerkfixtures verwenden den tatsÃ¤chlichen C++-SIP/P100-Kern mit einem externen TLS-Testtransport.
