# Prüfbericht: Pi-3-B-Zentralenimage 82

Copyright (c) 2026 Jörg Harzmann.

**Ergebnis:** Das private Testimage wurde erstellt und gegen den aktuellen Quellstand geprüft. Es wurde noch nicht auf einem realen Pi 3 gestartet. Bestehender Pi-B-Simulator, ESP32-Firmware und Gerätekonfigurationen wurden nicht verändert.

| Artefakt | Wert |
|---|---|
| Image | `ELENA_Pi3B_Zentrale_82_20261219T071949Z-2f88f3.img.xz` |
| Komprimierte Größe | rund 643,5 MiB |
| Entpackte Größe | 4 GiB; separate microSD ab 8 GB vorgesehen |
| SHA256 | `010bd380226fd8f3f304ab5f0fa1273fc4a6a819a3365405bfcf75defbb8b89d` |
| Zentralendienst | Pi3-Central-0.1.0 |
| Anwendungspaket | 1.7.0, Ziel `pi3b-central82` |

## Prüfung der fertigen Datei

Die komprimierte finale Datei wurde in zwei unabhängigen Durchläufen erneut entpackt und schreibgeschützt eingehängt. Dabei wurden **89 tatsächlich eingebaute Anwendungsdateien** vollständig abgeglichen. Der rekonstruierte Quellstand bestand erneut die Herkunfts- und Artefaktprüfung; die finale HTML-/JavaScript-Identität stimmt mit dem Quellstand überein.

Die fertigen drei ARM-Bibliotheken tragen passende Binärkennungen und ARMv7-Attribute. Die tatsächlich im Image enthaltene Zentralenbibliothek wurde zusätzlich unter ARM-Emulation geladen. Aktivierte Zentralen-/Web-/Netzwerkdienste, deaktivierte Simulatoren, RT3070-Treiber/Firmware sowie WLAN-Profile wurden geprüft. Web-/SSH-Anmeldung, WLAN-Kennwörter und private Fahrkorb-/Pilotkonfiguration wurden gegen die bisherigen privaten Eingaben abgeglichen, ohne diese im Bericht offenzulegen.

## Funktionale Softwaretests

| Prüfung | Ergebnis |
|---|---|
| Fahrkorb-Paketformat, HELLO/WELCOME, Sitzungswechsel und alter Request-Basisstand | Bestanden |
| Notruf verdrängt Kontrollruf und noch wartenden Rückruf | Bestanden |
| Kontrollruf und wartender Rückruf sperren den Fahrkorb-Alarmknopf nicht | Bestanden |
| Operatorfreigabe für abgehenden Ruf und Rückruf | Bestanden |
| SIP/P100, Vollduplex-Medienbestätigung und beide PCM-Richtungen | Bestanden |
| Fahrkorb-Neustart und Cloud-Neuverbindung mit anschließendem neuen Ruf | Im Softwarevergleich wiederhergestellt |
| Desktop-/Mobiloberfläche, Konfigurationsübergabe und gesperrte Einstellungen bei aktivem Ruf | Bestanden, keine JavaScript-Fehler |

Ein **300-sekündiger digitaler Vollduplex-Lauf** mit einer gezielten **120-ms-Verzögerung** verwendete den endgültigen Zentralencode und simulierte Gegenstellen ohne Netzwerkzugriff nach außen. Der Lauf erzeugte 15.001 Wiedergabeframes; anfängliche Stille beim Pufferaufbau ist enthalten. Die Pufferpolitik entspricht dem aktuellen Firmwarestand: 16 lokale Mikrofonplätze, neun Vorlaufframes sowie neun RTP-Vorlaufframes.

| Zähler im durchgehenden Sprachkontext | Ergebnis |
|---|---:|
| RTP-Verluste im Empfangspuffer | 0 |
| Zu späte RTP-Frames | 0 |
| RTP-Pufferüberläufe | 0 |
| Leere Mikrofonentnahmen | 0 |
| Verpasste Medienzeitpunkte | 0 |

Dies sind Softwaremessungen mit synthetischen Audiodaten. Sie belegen weder die Funkqualität noch die akustische Wiedergabe einer realen Fahrkorbsprechstelle.

## Offener Befund der zusätzlichen Simulator-Suite

Im jüngsten vollständigen Gesamtlauf bestanden **72 von 73** Tests. Der unveränderte Test `test_sixteen_device_burst_prioritizes_durable_writer` beobachtete zeitabhängig nur 15 unterschiedliche Geräte unter den ersten 16 angekommenen HTTPS-Anfragen. Im isolierten Wiederholungslauf bestand er. Die parallele Ankunftsreihenfolge bleibt ein gesonderter Simulator-Testbefund; die betreffende Simulator-/Telemetrieausführung ist im Zentralenimage deaktiviert. Die Zentralen-/Sprachtests bestehen. Es wird keine Freigabe für den gleichzeitigen Betrieb aller 16 Simulatoren mit der Sprache abgeleitet.

## Noch am realen Aufbau zu prüfen

- Start des Pi 3 B, Uhrzeit, Prozessprioritäten und tatsächlich wirksame Ressourcenbegrenzungen.
- Büro-WLAN und RT3070-Service-AP, zunächst getrennt und danach gleichzeitig.
- Rufaufbau und beide Sprachrichtungen über die echte Hetzner-Pilotzentrale.
- Längere Dauerläufe, gezielte Verzögerungen und reale Pi-/Fahrkorb-Neustarts.
- Akustische Aufnahme mit Headset, Satzanfänge und gleichzeitiges Sprechen.

Die [Inbetriebnahmeanleitung](PI3_CENTRAL_IMAGE.md) beschreibt den sicheren Wechsel von der ESP32-Zentrale auf die gleiche IP/Pilotkennung sowie den Rückweg. Der Pi verwendet NTP und seine eigene microSD; eine zusätzliche Hardware-RTC ist nicht Bestandteil dieses Images.
