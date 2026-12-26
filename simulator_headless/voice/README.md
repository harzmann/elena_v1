# Linux-Sprachvergleich

Copyright (c) 2026 Jörg Harzmann.

Diese Referenz vergleicht den TLS/WebSocket-Sprachtransport über LAN mit der
ESP32-Zentrale. Sie verwendet unveränderte Kopien von `lab_core.h` und
`sip_lite.h`, PCMA mit 160 Samples alle 20 ms und denselben Jitterpuffer mit
fünf Startframes. Der Image-Build gleicht die Kopien mit der Firmware ab.
Der Pi verarbeitet keine I²S-, AEC- oder Fahrkorb-UDP-Verbindung. Eine vollständige
Linux-Notrufzentrale und eine akustische Abnahme sind damit noch nicht umgesetzt.

`elena-voice-lab.service` ist im Image **deaktiviert**. Es sind keine Pilot-Tokens
oder WLAN-Kennwörter enthalten. Der Simulator verwendet weiterhin `admin` /
`elena123`. SSH verwendet ausschließlich den beim Build erzeugten PC-Schlüssel;
der Linux-Benutzer heißt `elena`.

Die private Konfiguration liegt unter `/etc/elena-voice-lab.json`, gehört
`elena-voice-lab:elena-voice-lab` und benötigt Modus `0600`. Felder:

```json
{
  "test_scope": "private-bench26",
  "url": "wss://PILOT-HOST/GERAETE-TRANSPORTPFAD",
  "device_id": "DEDIZIERTES-TESTGERAET",
  "token": "PRIVATER-TESTTOKEN",
  "p100_id": "ACHTSTELLIGE-TESTKENNUNG",
  "ip_tos": 0
}
```

Den tatsächlichen Gerätepfad und Testzugang aus der Pilot-Konfiguration nehmen.
Den produktiven Zugang nicht gleichzeitig auf ESP32 und Pi verbinden. Nur den
privaten `bench26`-Gegenplatz verwenden; keinen Operator oder externen Anschluss.
TLS-Zertifikat und Hostname werden geprüft. Der Dienst erzeugt ohne CLI-Option
keinen abgehenden Ruf, beantwortet aber konfigurierte eingehende Rückrufe.
Ein expliziter Kontrollruf ist ausschließlich Typ 3 (`--check-call`).
Die Kennung muss genau acht Ziffern haben und zum Server-Hello gehören. Der
ELENA-Anwendungsheartbeat hält die Verbindung auch im Leerlauf alle zehn
Sekunden aktiv; WebSocket-Pings allein ersetzen diesen Heartbeat nicht.

Prüfung ohne Netzwerkzugriff:

```sh
python3 /opt/elena-simulator/voice/probe.py --verify-only
```

Nach privater Einrichtung für einen begrenzten Vergleich:

```sh
sudo -u elena-voice-lab python3 /opt/elena-simulator/voice/probe.py --seconds 1800
```

Status: `/var/lib/elena-voice-lab/status.json`. Erfasst werden Empfangslücken,
Jitterverluste, verspätete Frames, Überläufe, Resynchronisationen, blockierte
Schreibvorgänge und verpasste lokale Sendezeitpunkte. Eine glatte serverseitige
RTP-Taktung allein beweist keine störungsfreie Wiedergabe.

Der Simulator läuft mit normaler Prozesspriorität, der optionale Sprachdienst
mit `Nice=-5`. Das ist keine harte Echtzeitgarantie. Der nächste Nachweis besteht
aus Hardwarestart auf dem Pi B, LAN-Dauertest zur Pilotzentrale und anschließend
dem Vergleich mit der realen Fahrkorbsprechstelle.
