# Erster Pico über WLAN

Der Pico 2 W sendet mit Simulator-Firmware V1.5 direkt per HTTPS an `https://elena.fleeton.info/api/v1/ingest/telemetry`. Der Windows-PC dient nur zum Flashen, Konfigurieren und Stellen der RTC; im autonomen Betrieb genügt eine Stromversorgung. Kein Linux-Gateway und kein Standort-VPN erforderlich.

Das vollständige Paket liegt im Arbeitsprojekt unter `output/Aufzugssimulator_Pico2W_ELENA_V1_5_komplett.zip`. `START_ELENA.html` darin führt durch Flashen, Windows-Konfiguration, Gerätezugangsimport, WLAN, RTCSync, sicheres Auswerfen und autonomen Neustart. Die physische Verdrahtung bleibt gegenüber dem Pico-2-W-LCD-Profil V1.4 gleich. Die private Zugangsdatei wird separat aufbewahrt.

Erstes Gerät: **ELENA Testlabor / Pico-Fahrstuhlsimulator 01 / Pico 2 W LCD 01**. Es ist serverseitig registriert; Daten werden erst nach dem Flashen und WLAN-Einrichten am realen Gerät erwartet. Pico-/Logger-Geräte erhalten bei Neuanlage standardmäßig keine Kontrollrufpflicht. Ein Administrator kann sie explizit aktivieren. ELENA-Notrufgeräte behalten die Pflicht; Telemetrie ersetzt keinen Kontrollruf.

Die neue Gerätezugangs-JSON aus der einmaligen Zugangsanzeige enthält `schema_version`, `device_id`, `device_token`. Das Tool prüft die Identität über `GET /api/v1/ingest/identity`. WLAN- und Zugangsdaten gehören ausschließlich auf den eigenen PC bzw. die SD; keine Passwörter im Chat eintragen.

Nach Inbetriebnahme im Anlagenpark Erreichbarkeit, aktuelle Haltestelle, Bewegungszustand, Last, Fahrtzähler und Datenqualität prüfen. Zustandswechsel kommen unmittelbar, Vollstatus spätestens alle 60 Sekunden. Bei fehlendem Internet hält die SD bis zu 10.000 Meldungen vor; wiederholte Übertragungen behalten dieselbe Ereigniskennung. Werte bleiben als Simulation erkennbar.

Für die Hardwareabnahme: zunächst Normalbetrieb mit bekannter Fahrtfolge beobachten, anschließend Routerverbindung unterbrechen und wiederherstellen und den Abbau des Puffers verfolgen. Vor SD-Entnahme immer USB-Auswerfen oder die Gerätefunktion SD FREI nutzen. Die Tests im Lieferpaket belegen Implementierung und Modellverhalten auf dem Host; reale Funk-/TLS-/SD-/LCD-Abnahme steht aus.
