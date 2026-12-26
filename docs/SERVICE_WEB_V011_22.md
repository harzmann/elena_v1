# ELENA-Zentrale V0.11.22 – Prüfstand

Copyright © 2026 Jörg Harzmann.

Webkonfiguration, Diagnose und Aufzugsansicht verwenden weiterhin die in der
[Bedienungsanleitung](SERVICE_WEB_V011_17.md) beschriebenen Zugänge und Abläufe.
Standard: Service-WLAN `ELENA-Service / elena123`, Weblogin `admin / elena123`,
Serviceadresse `http://192.168.88.1:8080`. Ruf und Sprache haben Vorrang.

## Transportwege im Cloudprofil

Beide Verbindungen gehen zum konfigurierten ELENA-Server auf Port 443.
Sie verwenden getrennte TLS-Verbindungen und getrennte Tasks:

| Daten | Transport | Pfad |
|---|---|---|
| Signalisierung und RTP-Sprache | dauerhaftes WSS über TCP | `/api/v1/ingest/voice` |
| Telemetrie | HTTPS POST | `/api/v1/ingest/telemetry` |
| ausgehandelte Telemetriestapel | HTTPS POST | `/api/v1/ingest/telemetry/batch` |

Während Rufen wird die Telemetrieübertragung zurückgestellt. Die lokale Erfassung
läuft weiter, soweit im persistenten Puffer Platz ist. WLAN, CPU und Speicher
werden trotz getrennter Verbindungen gemeinsam genutzt. `rtp_lost` zählt fehlende
20-ms-Frames zum Wiedergabezeitpunkt; ein verspäteter Frame ist damit noch kein
endgültig verlorenes Netzwerkpaket und kein verlorener Simulator-Datensatz.
Bei TCP kann eine erneute Übertragung nachfolgende Sprachframes verzögern.

## Änderungen und bisheriger Nachweis

- Ein Empfangstask besitzt im lokalen SIP-Profil allein den RTP-Socket. Eine
  begrenzte Queue trennt den Empfang von der Verarbeitung; Cloud-WSS bleibt separat.
- Die Windows-Gegenstelle verwendet die hochauflösende Medienuhr und qWAVE für
  den Sprachfluss. Eine bestätigte Socket-Konfiguration ersetzt keinen Funkmitschnitt.
- Die Telemetrie überträgt nach Aushandlung bis zu 16 Datensätze mit einzeln
  überprüften Quittierungskennungen. Das Journal trennt Metadaten und 4-KiB-Seiten,
  damit eine Quittierung keine große vorallokierte Datei umschreibt.
- Die Übernahme des alten Journals prüft alle kopierten Bytes und ausstehenden
  CRCs vor der Aktivierung. Die alte Datei bleibt erhalten; unbekannte oder
  beschädigte Bestände werden nicht stillschweigend geleert.
- Große Webantworten koordinieren ihren Speicherbedarf mit dem Telemetrietask.
  Dessen TLS-Objekte werden im eigenen Task freigegeben. Der große SIP-Puffer liegt
  im PSRAM; RTP-Medienpuffer und Protokollgrenzen bleiben erhalten.

Der tatsächliche Zentralenbuild wurde vollständig zurückgelesen und verglichen.
Der anschließende Webtest prüfte alle drei ausgelieferten Dateien bytegenau und
500 Statusabfragen ohne Neustart. Fahrkorb und Cloud-Sprachweg blieben bereit.

**Die abgeschlossenen Dauertests erlauben noch keine Sprachfreigabe.** Die
Hetzner-Vergleiche reproduzierten Wiedergabelücken mit und ohne Service-AP,
über den Pi-AP und über einen unabhängigen Internetzugang. Die Messwerte,
Fahrkorb-Vergleiche und Wiederanlauftests stehen im
[Sprachtestbericht](VOICE_ENDURANCE_POST26.md). Frühere Kurztests mit Nullwerten
ersetzen diesen Nachweis nicht.

Der akustische Vergleich ist mit Testsequenz, Aufnahme und Auswertung vorbereitet.
Er wurde auf Wunsch des Anwenders noch nicht physisch durchgeführt. Dafür muss
das Headset zuerst mit seinem Mikrofon vor den Fahrkorb-Lautsprecher und danach
mit seinem Hörer vor das Fahrkorb-Mikrofon gelegt werden. Pegel, Position und
Rückkopplungsfreiheit sind vor Ort zu prüfen.
