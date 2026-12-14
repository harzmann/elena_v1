# ELENA-Internettelefonie und Servicerufnummern

## Technikerablauf

1. Im Portal Kunde/Anlage und ELENA-Gerät anlegen; achtstellige P100-ID und **ELENA über Internet** wählen.
2. Gerätezugangsdatei einmalig speichern und im Windows-Programm importieren.
3. WLAN/Internet und RTC einrichten, speichern und lokal neu starten.
4. USB-Status `voice.ready` prüfen. Im Portal eigenes Browsertelefon verbinden.
5. Kontrollruf, Notruf, Sprache in beide Richtungen und Rückruf praktisch prüfen.

Für Bestandsgeräte kann auf der Gerätekarte **Internettelefonie einrichten** gewählt werden. Der vorhandene Gerätetoken bleibt gültig. Im Technikerprogramm das Profil entsprechend umstellen; P100-Kennung muss mit dem Portal übereinstimmen. HTTP-Telemetrie allein bestätigt keine funktionierende Sprachverbindung.

## Serverbetrieb

Der API-Dienst besitzt im privaten Docker-Netz die feste Adresse `172.30.88.20`; Asterisk `172.30.88.10`. `ELENA_VOICE_RELAY_ENABLED=true` aktiviert den WSS-Endpunkt. Ein API-Worker ist vorgesehen. Der öffentliche Reverse Proxy muss WebSocket-Upgrades auf `/api/v1/ingest/voice` weiterreichen. SIP und RTP des Gerätewegs bleiben im privaten Netz. Die vorhandenen Browser-/TURN-Ports bleiben erforderlich.

`python deploy/cloud_voice.py --directory PFAD` erzeugt die 25 privaten Asterisk-Geräteplätze. Bei Neuinstallationen geschieht dies im Setup. Bestehende Geräteendpunkte werden nicht überschrieben; die Datei `devices/internet.conf` reserviert ausschließlich die Internet-Sprachplätze. Nach Übernahme in der Asterisk-Konsole `module reload res_pjsip.so` und `module reload res_pjsip_endpoint_identifier_ip.so` ausführen. Die optionale WireGuard-Konfiguration wird für diesen Standortweg nicht verwendet.

## Betriebsarten der Webzentrale

- **Cloud-Hosting mit Cloud-TK:** Webportal und Asterisk laufen auf dem Cloud-Server und melden sich an der Cloud-TK des Betreibers an.
- **Lokales Hosting mit TK im selben Netzwerk:** Webportal und Asterisk laufen lokal im Netzwerk der TK, beispielsweise einer be.IP plus. Die Serverinstallation verwendet passende LAN-Adressen für SIP und Audio.

Maßgeblich ist der Standort des Asterisk-Servers. Ein Browser im Kundennetz allein ist keine lokale Serverinstallation. Für beide Varianten werden die Zugangsdaten unter **Administration → SIP-Anschlüsse** gepflegt. Anleitung: [SIP-Anschlüsse im Webportal](SIP_ANSCHLUESSE.md).

## Eigene Servicerufnummer

Seit Portal V0.12 werden SIP-Anschlüsse einschließlich Zugangsdaten, Aktivierung und Registrierungsstatus direkt unter **Administration → SIP-Anschlüsse** verwaltet. Siehe [SIP-Anschlüsse im Webportal](SIP_ANSCHLUESSE.md). Die nachfolgende Dateierzeugung bleibt als manueller Betriebsweg verfügbar.

Eine öffentliche Rufnummer wird über die Cloud-TK oder den Telefonanschluss der lokalen TK bereitgestellt. Im Portal lässt sich keine Rufnummer buchen. Der Anbieter liefert Registrar, Domain, Benutzer/Auth-Name, Passwort, Transport, zulässige Codecs und seine eingehenden IP-Netze.

1. Die Vorlage `deploy/service_trunk.example.json` in eine private Datei außerhalb veröffentlichter Pakete kopieren und mit Anbieterwerten ausfüllen. Beispieladressen und Platzhalter sind nicht betriebsfähig.
2. `python deploy/service_trunk.py --config PRIVATER_PFAD --directory ELENA_PFAD` erzeugt private Asterisk-Konfiguration. Auf dem Linux-Server mit Administrationsrechten ausführen: Der Generator übernimmt die vorhandene Konfigurationsgruppe für die geschützte Anbieterdatei, damit der unprivilegierte Asterisk-Prozess sie lesen kann. Der generische Generator muss mit den Anschlussvorgaben des konkreten Anbieters abgeglichen werden. Zugangsdaten werden nicht im Portal angezeigt.
3. Optional `compose.service.yaml` ergänzen: UDP/TCP 5062 oder TLS/TCP 5063. Host-/Hetzner-Firewall auf die tatsächlich benötigten Anbieter-IP-Netze begrenzen. RTP- und öffentliche Serveradressen mit den Anbietervorgaben abgleichen. Neue Asterisk-Transporte benötigen einen kontrollierten Neustart. Dies betrifft den Server, nicht den Router der ELENA-Zentrale.
4. Im Portal **Administration → Servicerufnummern** Bezeichnung, eingehende Nummer im übermittelten Format, serverseitige Anschlusskennung (z. B. `service01`) und persönliche Operatorplätze auswählen. Die Auswahlreihenfolge ist die Rufreihenfolge.
5. Der Operator meldet sich im Portal an und klickt **Telefon verbinden**. Freie verbundene Arbeitsplätze werden nacheinander gerufen. Das Browsertelefon zeigt einen Annahmedialog und einen Klingelhinweis; in der Anrufhistorie erscheinen Rufart, Anrufernummer und angerufene Servicenummer. Der externe Anruf wird erst bei Annahme durch den Operator beantwortet. Bei fehlender Annahme wird er als unterbrochen protokolliert.

Serviceanrufe erhalten `kind=service`. Sie erzeugen keine erfolgreiche P100-Identifikation und keinen automatischen Notruf-/Kontrollrufnachweis. Die Caller-ID wird nur angezeigt, niemals zur Berechtigung oder Anlagenzuordnung verwendet. Unbekannte Servicenummern werden abgewiesen. Ein SIP-TK-Konto der Zentrale kann ein normales Sprachziel anrufen; für automatisierte P100-Aufnahme über einen öffentlichen Trunk wäre eine zusätzliche vertrauenswürdige Gerätezuordnung erforderlich.

Ohne echte Rufnummer und Anbieter-Zugangsdaten bleibt der öffentliche Anschluss unverbunden. Die Einrichtung der Zuordnung allein macht das Portal nicht aus dem Telefonnetz erreichbar.
