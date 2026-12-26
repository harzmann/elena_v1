ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

ELENA Labor V0.11.0

Windows: Ordner ELENA-Konfiguration ÃƒÂ¶ffnen, ELENA-Konfiguration.exe starten.
Firmware fÃƒÂ¼r Zentrale, Fahrkorb und Maschinenraum liegt unter firmware/.
Das Programm enthÃƒÂ¤lt dieselben Firmwaredateien fÃƒÂ¼r den USB-Flashdialog.

ELENA ÃƒÂ¼ber Internet:
1. Im Portal ein ELENA-GerÃƒÂ¤t mit achtstelliger P100-ID anlegen.
2. Sprachverbindung ELENA ÃƒÂ¼ber Internet auswÃƒÂ¤hlen und GerÃƒÂ¤tezugang speichern.
3. GerÃƒÂ¤tezugang im Windows-Programm importieren, WLAN/Netzwerk und RTC setzen.
4. Speichern und neu starten. Status voice.ready prÃƒÂ¼fen.
5. PersÃƒÂ¶nliches Browsertelefon verbinden und Notruf/Kontrollruf/RÃƒÂ¼ckruf testen.
Am Router sind fÃƒÂ¼r diesen Weg keine VPN-Einstellungen oder Portfreigaben nÃƒÂ¶tig.

Alternative VoIP-Telefonanlage:
Profil VoIP-Telefonanlage, Registrar/Domain, Benutzer/Auth-Name, Passwort und
Rufziel konfigurieren. UDP/TCP/TLS, PCMA und RTP. FÃƒÂ¼r TLS CA importieren.
SRTP im ESP32-TK-Profil, IPv6 und beliebige Anbieter-Sonderfunktionen sind
nicht implementiert. Web-TK benÃƒÂ¶tigt einen passenden SBC/Medienrelay fÃƒÂ¼r NAT.
FÃƒÂ¼r reine Sprachziele ohne P100 kann P100 deaktiviert werden.

Servicerufnummer: Anbieteranschluss am Server erforderlich; anschlieÃƒÅ¸end
Administration > Servicerufnummern und Operatoren zuordnen. Eine echte Nummer
und Anbieter-Zugangsdaten sind in diesem Paket nicht enthalten.
Generatoren und eine Vorlage fÃ¼r den Server liegen im Ordner Server/.

Anleitungen und PrÃƒÂ¼fergebnisse liegen neben diesem Dokument.
Hardwareaudio/AEC, reale Headsets und lÃƒÂ¤ngerer Standortbetrieb sind noch
praktisch abzunehmen. Keine automatische Produktivfreigabe durch Softwaretests.
