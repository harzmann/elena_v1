# Pi101: PCMA64 im Vergleich zu Beta1

Copyright (c) 2026 Joerg Harzmann.

2026-12-22T00:10:27.749869+00:00

| Messung | Beta1 | PCMA64 |
|---|---:|---:|
| Lokale Sprache je Richtung | PCM16, 256 kbit/s | PCMA, 64 kbit/s |
| Zweistuendiger Sprachlauf | 7200 s / 24 x 300 s | 7200 s / 24 x 300 s |
| Lokale vermisste AUDIO-Frames | 11 | 5 |
| Pi-Mikrofonpuffer leer (20-ms-Takte) | 3 | 2 |
| Fahrkorb-Wiedergabepuffer leer | 0 | 0 |
| RTP verloren / zu spaet / Ueberlauf | 0 / 0 / 0 | 0 / 0 / 0 |
| Lokale verworfene / ungueltige Pakete | 0 / 0 | 0 / 0 |
| Pi-Mikrofon-Ueberlauf | 0 | 0 |
| Fahrkorb finale AUDIO-Sendefehler | 0 | 0 |

Gleicher Aufbau: Fahrkorb ueber Buero-WLAN, Pi ueber LAN zur Hetzner-Pilotzentrale; Pi-WLAN/Service-AP aus, Web-UI aktiv. Extern weiterhin PCMA64, Vollduplex, gleiche 20-ms-Takte und Pufferreserven 21/17/22. Lokales UDP-Anwendungsdatagramm 682 -> 202 Byte (70,4 % kleiner), Sprachpayload 75 % kleiner; Paketanzahl bleibt 50/s je Richtung. Der interne DSP arbeitet weiterhin mit PCM.

Zusaetzlich: 540 s Einzelruf und nach tatsaechlichem Pi-OS- und Fahrkorb-Neustart 300 s Sprache; vier erfolgreiche P100-Kontrollrufe. Detailwerte und Klassifikation stehen in comparison-beta1.json. Verluste ausserhalb der Messfenster werden separat in sequence-classification.json gefuehrt.

Die nominelle erste Pufferwartezeit bleibt abwaerts 720 ms (Pi + Fahrkorb), aufwaerts 420 ms (Pi-Mikrofonpuffer); Transport, Codec, Hardware und akustische Gesamtlatenz kommen hinzu. Gemessene mittlere Aufenthaltszeiten (Pi-RTP / Fahrkorb) in ms: Beta1 {'rtp': 407.6674500834142, 'cabin': 330.0449901563232}, PCMA64 {'rtp': 408.86714607437847, 'cabin': 328.65689020860236}. Dies sind keine akustischen End-to-End-Messungen.

Der erste PCMA-Vortest deckte eine verbliebene PCM-Umwandlung beim Pi-Pufferabruf auf. Sie wurde behoben und durch einen Empfangs-/Abruf-Regressionstest abgesichert; der abgebrochene Vortest ist separat erhalten und zaehlt nicht als bestandener Dauerlauf.

Ein vorheriger Lauf wurde nach sechs vollstaendigen Fuenf-Minuten-Fenstern im siebten Ruf abgebrochen. Der Server erzeugte weiter RTP, waehrend der Internet-TCP-Datenstrom am Pi bis rund 15 s pausierte und SSH zeitweise nicht erreichbar war. Lokal lief der Fahrkorbverkehr weiter. Die genaue Netzstelle ist offen. Dieser Lauf bleibt als fehlgeschlagener Versuch erhalten und wurde nicht in den neu gestarteten Zweistundenlauf eingerechnet. Details: interrupted-trial.json und interruption-*-transport.json.

Ein zweiter Versuch brach schon im ersten Fenster nach mindestens 157 gezaehlten RTP-Verlusten und anschliessender Pilot-Trennung ab. Lokal wurden dabei keine leeren Audiopuffer gezaehlt. Der Pi-TCP-Mitschnitt zeigt eine weitere Pause um 15,8 s; diesmal endete auch der UDP-Strom der Serversitzung. Die genaue Ursache im externen Verbindungsweg beziehungsweise in der Serversitzung ist damit nicht abschliessend getrennt. Auch dieser Fehlversuch bleibt separat erhalten. Erst nach einem erfolgreichen 540-s-Pruefruf wurde der oben ausgewertete komplette Dauerlauf neu begonnen.

Die lokalen AUDIO-Luecken in der Tabelle betreffen Fahrkorb -> Pi. Pufferunterlaeufe und fehlende AUDIO-Pakete sind getrennte Messgroessen; ihre Zeiten duerfen nicht einfach addiert werden. Ein kontinuierlicher RTP-Zaehler beweist keine vollstaendige lokale Mikrofonaufnahme.

Keine akustische Freigabe ohne Headset. Ein einzelner WLAN-Vergleich belegt keine allgemeine Serienzuverlaessigkeit und trennt Treiber/Funk/AP ohne AP-Mitschnitt nicht vollstaendig. Die beiden vorherigen Rufabbrueche bleiben fuer die Zuverlaessigkeitsbewertung relevant, auch wenn ein spaeterer Lauf abgeschlossen wurde. Beta1 wurde nicht veraendert.
