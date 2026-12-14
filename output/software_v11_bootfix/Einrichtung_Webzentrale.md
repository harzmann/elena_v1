# ELENA-Internettelefonie und Servicerufnummern

## Technikerablauf

1. Im Portal Kunde/Anlage und ELENA-GerÃ¤t anlegen; achtstellige P100-ID und **ELENA Ã¼ber Internet** wÃ¤hlen.
2. GerÃ¤tezugangsdatei einmalig speichern und im Windows-Programm importieren.
3. WLAN/Internet und RTC einrichten, speichern und lokal neu starten.
4. USB-Status `voice.ready` prÃ¼fen. Im Portal eigenes Browsertelefon verbinden.
5. Kontrollruf, Notruf, Sprache in beide Richtungen und RÃ¼ckruf praktisch prÃ¼fen.

FÃ¼r BestandsgerÃ¤te kann auf der GerÃ¤tekarte **Internettelefonie einrichten** gewÃ¤hlt werden. Der vorhandene GerÃ¤tetoken bleibt gÃ¼ltig. Im Technikerprogramm das Profil entsprechend umstellen; P100-Kennung muss mit dem Portal Ã¼bereinstimmen. HTTP-Telemetrie allein bestÃ¤tigt keine funktionierende Sprachverbindung.

## Serverbetrieb

Der API-Dienst besitzt im privaten Docker-Netz die feste Adresse `172.30.88.20`; Asterisk `172.30.88.10`. `ELENA_VOICE_RELAY_ENABLED=true` aktiviert den WSS-Endpunkt. Ein API-Worker ist vorgesehen. Der Ã¶ffentliche Reverse Proxy muss WebSocket-Upgrades auf `/api/v1/ingest/voice` weiterreichen. SIP und RTP des GerÃ¤tewegs bleiben im privaten Netz. Die vorhandenen Browser-/TURN-Ports bleiben erforderlich.

`python deploy/cloud_voice.py --directory PFAD` erzeugt die 25 privaten Asterisk-GerÃ¤teplÃ¤tze. Bei Neuinstallationen geschieht dies im Setup. Bestehende GerÃ¤teendpunkte werden nicht Ã¼berschrieben; die Datei `devices/internet.conf` reserviert ausschlieÃŸlich die Internet-SprachplÃ¤tze. Nach Ãœbernahme `pjsip reload` ausfÃ¼hren. Die optionale WireGuard-Konfiguration wird fÃ¼r diesen Standortweg nicht verwendet.

## Eigene Servicerufnummer

Eine Ã¶ffentliche Rufnummer benÃ¶tigt einen Telefonanbieter/SIP-Trunk. Im Portal lÃ¤sst sich keine Rufnummer buchen. Der Anbieter liefert Registrar, Domain, Benutzer/Auth-Name, Passwort, Transport, zulÃ¤ssige Codecs und seine eingehenden IP-Netze.

1. Die Vorlage `deploy/service_trunk.example.json` in eine private Datei auÃŸerhalb verÃ¶ffentlichter Pakete kopieren und mit Anbieterwerten ausfÃ¼llen. Beispieladressen und Platzhalter sind nicht betriebsfÃ¤hig.
2. `python deploy/service_trunk.py --config PRIVATER_PFAD --directory ELENA_PFAD` erzeugt private Asterisk-Konfiguration. Auf dem Linux-Server mit Administrationsrechten ausführen: Der Generator übernimmt die vorhandene Konfigurationsgruppe für die geschützte Anbieterdatei, damit der unprivilegierte Asterisk-Prozess sie lesen kann. Der generische Generator muss mit den Anschlussvorgaben des konkreten Anbieters abgeglichen werden. Zugangsdaten werden nicht im Portal angezeigt.
3. Optional `compose.service.yaml` ergÃ¤nzen: UDP/TCP 5062 oder TLS/TCP 5063. Host-/Hetzner-Firewall auf die tatsÃ¤chlich benÃ¶tigten Anbieter-IP-Netze begrenzen. RTP- und Ã¶ffentliche Serveradressen mit den Anbietervorgaben abgleichen. Neue Asterisk-Transporte benÃ¶tigen einen kontrollierten Neustart. Dies betrifft den Server, nicht den Router der ELENA-Zentrale.
4. Im Portal **Administration â†’ Servicerufnummern** Bezeichnung, eingehende Nummer im Ã¼bermittelten Format, serverseitige Anschlusskennung (z. B. `service01`) und persÃ¶nliche OperatorplÃ¤tze auswÃ¤hlen. Die Auswahlreihenfolge ist die Rufreihenfolge.
5. Der Operator meldet sich im Portal an und klickt **Telefon verbinden**. Freie verbundene ArbeitsplÃ¤tze werden nacheinander gerufen. Das Browsertelefon zeigt einen Annahmedialog und einen Klingelhinweis; in der Anrufhistorie erscheinen Rufart, Anrufernummer und angerufene Servicenummer. Der externe Anruf wird erst bei Annahme durch den Operator beantwortet. Bei fehlender Annahme wird er als unterbrochen protokolliert.

Serviceanrufe erhalten `kind=service`. Sie erzeugen keine erfolgreiche P100-Identifikation und keinen automatischen Notruf-/Kontrollrufnachweis. Die Caller-ID wird nur angezeigt, niemals zur Berechtigung oder Anlagenzuordnung verwendet. Unbekannte Servicenummern werden abgewiesen. Ein SIP-TK-Konto der Zentrale kann ein normales Sprachziel anrufen; fÃ¼r automatisierte P100-Aufnahme Ã¼ber einen Ã¶ffentlichen Trunk wÃ¤re eine zusÃ¤tzliche vertrauenswÃ¼rdige GerÃ¤tezuordnung erforderlich.

Ohne echte Rufnummer und Anbieter-Zugangsdaten bleibt der Ã¶ffentliche Anschluss unverbunden. Die Einrichtung der Zuordnung allein macht das Portal nicht aus dem Telefonnetz erreichbar.
