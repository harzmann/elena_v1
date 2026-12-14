# ELENA V0.11.8: Uhrzeit, Telemetrie und Diagnose

Dieses Paket enthält Zentralen-Firmware **V0.11.8**, Sprechstellen-Firmware **V0.11.7** für Fahrkorb und Maschinenraum und das weiterhin kompatible Windows-Konfigurationstool **V0.11.5**. Die Versionsnummer im Windows-Fenster bleibt deshalb V0.11.5. Beim Flashen verwendet dieses Paket die neuen Firmwaredateien.

## Uhrzeit und Simulatorstart

Der Simulator startet nur mit gültigem Datum und gültiger Uhrzeit. Als gültig gilt eine aus der RTC übernommene oder per NTP empfangene UTC-Zeit im unterstützten Bereich 2020–2099. Das prüft die zeitliche Plausibilität; eine manuell falsch eingestellte, aber plausible RTC-Zeit kann das Gerät nicht selbst erkennen.

Beim Start ohne Zeit erscheint **„WARTE AUF UHRZEIT“** beziehungsweise **„SIM: ZEIT FEHLT“**. Die Simulatorbefehle bleiben gesperrt. Ist Autostart konfiguriert, startet das Modell erst nach Zeitfreigabe. Ein ausdrücklicher Stopp hebt den wartenden Autostart auf. Bei einem Zeitverlust während des Betriebs pausiert das Modell; nach Wiederherstellung muss es mit **Weiter/Fortsetzen** bewusst fortgesetzt werden. Ein Notrufhalt hat weiterhin Vorrang. Die Zeitfreigabe für den Simulator sperrt keinen Notruftaster.

![Simulator wartet auf Uhrzeit](../output/software_v11_rtc_station/Vorschau/zentrale_central_simulator_no_time.png)

Die Abbildung ist eine gerenderte Beispielansicht des tatsächlichen Zeichencodes, kein Foto des Geräts.

## Internetabgleich der RTC

Nach WLAN-Anmeldung und IP-Zuweisung beginnt der automatische NTP-Abgleich. Verwendet werden `time.cloudflare.com`, `pool.ntp.org` und `time.google.com`; der Wiederholungsabstand beträgt eine Stunde. Das Standortnetz muss DNS und ausgehendes NTP über UDP-Port 123 zulassen. Ein WLAN-Symbol allein bestätigt noch keinen Internet- oder NTP-Zugang.

Nach erfolgreicher NTP-Antwort setzt die Firmware die Systemzeit und schreibt die PCF85063-RTC über den vorhandenen I²C-Arbeitstask. Ein anschließendes Lesen kontrolliert den Schreibvorgang. Fehlgeschlagene RTC-Schreibversuche werden wiederholt und protokolliert. NTP arbeitet asynchron; Anzeige, Audio und USB laufen weiter.

RTC und Übertragungsdaten verwenden UTC. Das Display zeigt die Ortszeit für Deutschland mit Sommer-/Winterzeit an. Eine gültige RTC erlaubt auch ohne Internet den Simulator- und Telemetriebetrieb; ohne Netzwerk bleibt die Telemetrie im lokalen Sendepuffer. Zum Erhalt der RTC-Zeit bei vollständiger Versorgungstrennung muss deren Batterie-/Pufferversorgung vorhanden sein.

Ohne Internet kann die Zeit weiterhin im Windows-Tool eingestellt werden: **USB-Konfiguration → Verbinden / Lesen → RTC setzen**. Dabei die korrekte Uhrzeit des Entwicklungsrechners sicherstellen.

Über **Status lesen** ist der Zustand unter `clock_sync` sichtbar: `time_valid`, `ntp_received`, `rtc_synced`, `rtc_writes`, `rtc_write_errors`, `last_sync_utc` und `phase`. `ntp_received=true` bestätigt die Internetantwort; `rtc_synced=true` zusätzlich den überprüften Schreibvorgang in die Hardware-RTC.

Ein erfolgreiches **RTC setzen** über USB aktualisiert auch die laufende Systemzeit. Bei bestehendem WLAN wird anschließend erneut ein Internetabgleich angefordert. Das Ereignis `rtc_usb_set` dokumentiert den manuellen Eingriff.

## ELENA ohne Uhrzeit

Ohne gültige Uhrzeit werden **keine neuen Telemetriedatensätze angelegt und keine Telemetriedatensätze übertragen**. Auf der ELENA-Seite steht zusätzlich:

**„Keine gueltige Uhrzeit: keine Erfassung / kein Versand“**

![ELENA wartet auf Uhrzeit](../output/software_v11_rtc_station/Vorschau/zentrale_central_elena_no_time.png)

In der vorherigen Firmware wartete der Versand bereits auf eine gültige RTC-Zeit. Die Erfassung konnte trotzdem Datensätze mit `measured_at: null` puffern. V0.11.8 verhindert dies zusätzlich bei der Erfassung und prüft vor jeder Übertragung den gespeicherten UTC-Zeitstempel.

Ein schon vorhandener Datensatz ohne Zeitstempel wird weder nachträglich datiert noch automatisch gelöscht. Sobald er am Anfang des Sendepuffers steht, erscheint **„PUFFER ZEITFEHLER“** mit **„Alt-Datensatz ohne Zeit: Versand gesperrt“**. Dadurch können dahinterliegende gültige Datensätze ebenfalls noch nicht versendet werden. Vorhandene Daten bleiben für die Diagnose erhalten.

Die vorhandene Funktion **ELENA-Puffer zurücksetzen** löscht den gesamten Telemetriepuffer nach ausdrücklicher Bestätigung. Sie ist nur nach Prüfung und bewusster Entscheidung zu verwenden. Das SD-Diagnoseprotokoll ist ein separates Protokoll und wird dadurch nicht gelöscht. Es ist kein Export sämtlicher Nutzdaten des Telemetriepuffers.

## Diagnoseprotokoll und Konfigurationstool

Die Zentrale schreibt bei verfügbarer SD-Karte ein dauerhaftes CSV-Ereignisprotokoll. Hinzugekommen sind:

- `firmware`: gestartete Firmwareversion.
- `clock_phase`: Änderung des Zeitabgleichzustands.
- `ntp_received`: empfangene UTC-Zeit.
- `rtc_ntp_synced` / `rtc_ntp_write_failed`: Ergebnis des RTC-Abgleichs.
- `rtc_usb_set`: Zeitvorgabe über USB.
- `simulator_state` / `simulator_command`: Modellzustandswechsel und angenommene USB-Befehle.
- `elena_phase`: Änderungen des Übertragungszustands einschließlich HTTP-Status und Pufferbelegung.

Bereits vorhandene Einträge umfassen WLAN-Verbindung/Verlust, Hardwarezustand, Eingangs-/Ausgangsänderungen, erkannte Sprechstellen, Rufablauf und P100-Zustände. Protokolliert werden Ereignisse und Zustandswechsel, nicht jeder Display-Refresh oder jede Audio-/Netzwerkprobe. Kennwörter, Verbundschlüssel und ELENA-Token werden in diesen Diagnoseeinträgen nicht ausgegeben.

Ein Eintrag enthält `epoch_utc;boot_id;uptime_ms;event;detail`. Solange noch keine gültige RTC-Zeit vorliegt, steht bei `epoch_utc` **0**. Bootkennung und Laufzeit erlauben auch dann die Zuordnung innerhalb eines Starts. Solche Diagnoseeinträge bleiben ausdrücklich erlaubt, damit gerade Zeitfehler nachvollziehbar sind. Sie sind keine Telemetriedatensätze.

Zum Auslesen:

1. Zentrale per USB anschließen und **Verbinden / Lesen** wählen.
2. Über **Status lesen** prüfen: `hardware.sd=true`; `hardware.log_dropped` sollte 0 sein.
3. **SD-Log exportieren** wählen und die CSV-Datei auf dem PC speichern.
4. CSV als UTF-8 mit Semikolon-Trennung öffnen und nach Ereignis oder Bootkennung filtern.

Die Datei liegt auf SD als `events.csv`. Ab etwa 8 MiB wird die vorige Datei als `events.1.csv` aufbewahrt; der USB-Export liest die aktuelle `events.csv`. Für das ältere Archiv die SD-Karte separat lesen. Ohne funktionierende SD-Karte gibt es kein dauerhaftes Zentralenprotokoll; der aktuelle USB-Status steht weiterhin zur Verfügung. Beim vollen Ereignispuffer zählt `log_dropped` verlorene Einträge.

Die Sprechstellen besitzen in diesem Stand kein eigenes dauerhaftes SD-Protokoll. Ihr aktueller WLAN-, Audio- und Displaystatus ist per USB lesbar. Die Zentrale protokolliert die von ihr erkannten Verbindungs- und Rufereignisse der gekoppelten Sprechstellen.

Die Zentrale behält eine bereits begonnene USB-Antwort bei kurzzeitig negativem HWCDC-Verbindungsstatus im begrenzten Antwortpuffer. Dadurch wird der restliche JSON-Text nach Wiederaufnahme übertragen. Zuvor konnten Statusantworten und SD-Exporte mitten im Text abbrechen. Bei einem tatsächlich getrennten und neu geöffneten Port verwirft das Konfigurationstool Antworten mit einer alten Anfragekennung.

## Sprechstellen V0.11.7

Fahrkorb und Maschinenraum zeichnen jetzt vollständig in einen PSRAM-Bildpuffer. Erst das fertige Bild wird übertragen; das Löschen des sichtbaren Bildschirms zwischen den Zeichenschritten entfällt. Oben zeigt ein WLAN-Piktogramm den Anmeldestatus und bei Verbindung den Empfang in dBm.

SSID und WLAN-Kennwort genügen zum WLAN-Start. Ein fehlender gemeinsamer Verbundschlüssel verhindert weiterhin die authentifizierte Kopplung zur Zentrale, aber nicht mehr die WLAN-Anmeldung. WLAN-Verbindung und Sprechstellenkopplung sind deshalb getrennt zu prüfen.

Zum Aktualisieren das vollständige neue ZIP-Paket entpacken, das darin enthaltene Windows-Tool öffnen und unter **Firmware auf ausgewählten COM-Port flashen** die richtige Rolle wählen. Die drei Binärdateien pro Rolle gehören zusammen; vorhandene Geräteeinstellungen und der ELENA-Puffer bleiben beim normalen Flashen erhalten. Die bisherige DIO-Bootkorrektur und die Zentralen-Korrekturen für gleichzeitigen Simulator-/Telemetriebetrieb sind enthalten.

Der Fahrkorb wurde per USB geprüft und aktualisiert; das ruhige Bild wurde am Gerät bestätigt. Die Maschinenraum-Firmware ist gebaut, das Modul stand für einen physischen Test nicht zur Verfügung. Dessen Sichtprüfung nach dem Flashen bleibt offen.

Prüfberichte und Beispielansichten liegen im Lieferpaket unter `Pruefungen/` und `Vorschau/`. Ergebnisse vom realen Zentralentest stehen in `Zentrale_Hardware.json`, ein über USB zurückgelesener Diagnoseauszug in `Zentrale_SD_Diagnose.csv`.

## Prüfung am vorhandenen Aufbau am 14.12.2026

Die Zentrale wurde mit unveränderter gespeicherter Konfiguration aktualisiert. NTP-Empfang, RTC-Schreiben und Rücklesen sowie Übereinstimmung mit der PC-Zeit wurden geprüft. Beim ersten Anlauf ohne gültige RTC-Zeit blieb das Modell im Zustand „WARTE AUF UHRZEIT“; nach NTP-Freigabe startete es entsprechend der Autostart-Konfiguration.

Nach Freigabe durch den Anwender wurde der alte Testpuffer mit den noch unversandten Meldungen zurückgesetzt. Anschließend wurden nur neu erfasste, datierte Meldungen weiter übertragen. Der zusätzliche Langlauf dauerte gut acht Minuten; die Zentrale erreichte dabei über zwölf Minuten durchgängige Laufzeit ohne beobachteten Neustart. Simulator und Telemetrie blieben aktiv. HTTP 200 bestätigte weitere Datensätze, USB-Lesewiederholungen und gemeldete SD-Ereignisverluste blieben in diesem Lauf bei 0. Die ruhige Anzeige wurde auch nach mehr als fünf Minuten wiederaufgenommenem Versand am physischen Display bestätigt. Das ist eine begrenzte Beobachtung am Testaufbau, keine Aussage über beliebig lange Laufzeiten.

Zusätzlich bestanden 42 native Prüfungen der Zeitsperren und Zeitstempel sowie 20 Prüfungen des NTP-/RTC-Zustandsautomaten. Die bestehende Hosttestsuite lief mit 102 Tests ohne Fehler durch; ein Test wurde übersprungen. Die Maschinenraum-Hardware war nicht verfügbar. Ein echter Notruf wurde für diese Prüfungen nicht ausgelöst.
