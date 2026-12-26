# Pi106: Audiozeitachse und Sprach-PLC als Pi101-Nachfolger

Copyright (c) 2026 Joerg Harzmann.

Status: Softwareprüfung und Vorbereitung; Dauer- und Wiederanlauftests noch nicht abgeschlossen. Keine akustische oder produktive Freigabe.

## Änderung

Der lokale Sprachweg bleibt Waveshare-Fahrkorb über Büro-WLAN zur Pi-Zentrale und von dort über Ethernet/Internet zur Hetzner-Pilotzentrale. PCMA64, Vollduplex, AEC und die bisherigen Reserven 21/17/22 bleiben erhalten. Pi-WLAN und Service-AP sind abgeschaltet; die Web-UI bleibt aktiv. Der Mini ist nicht Bestandteil dieses Versuchs.

Das getrennte Firmwareziel `fahrkorb_132_timeline106` verwendet Protokollversion4. Ein AUDIO-Payload enthält Medienepoche, eine eigene32-Bit-Audioframe-Nummer, den zugehörigen32-Bit-Sample-Zeitstempel und160Byte PCMA. Ein Frame entspricht160Samples bei8kHz beziehungsweise20ms. Das lokale UDP-Anwendungsdatagramm wächst von202 auf210Byte; die Paketfrequenz bleibt50/s je Richtung und die Sprachdatenrate64kbit/s. Die PCM-/AEC-Verarbeitung bleibt bei16kHz.

Die Frame-Nummer entsteht am Fahrkorb vor dessen Mikrofon-Sendewarteschlange. Dadurch werden auch dort verworfene erzeugte Frames beim Empfänger sichtbar. Der Pi erzeugt die abwärts gerichtete Zeitachse am Medientakt und berücksichtigt übersprungene Medientakte. Die Audiopuffer ordnen empfangene Inhalte diesen Zeitplätzen zu; ein fehlender Abschnitt wird nicht durch vorgezogenes Abspielen des nächsten Frames verborgen. Die bisherigen Sitzungs-, Authentifizierungs-, Epochen- und Paketnummernprüfungen bleiben bestehen. Das ist eine Erweiterung des lokalen ELENA-Protokolls, keine Behauptung eines vollständigen RTP-/RTCP-Umbaus. Das bisherige Firmwareziel Pi101 bleibt Protokollversion3; beide Versionen müssen paarweise eingesetzt werden.

Für die Sprachverlustverschleierung wird der etablierte SpanDSP-PLC-Algorithmus verwendet, mit Tonhöhenabschätzung, geglätteten Übergängen und Absenkung auf Stille nach ungefähr50ms zusammenhängendem Ausfall. Es ist ein G.711-Appendix-I-ähnliches Verfahren, keine Behauptung einer bitidentischen ITU-Referenzimplementierung. Es gibt keinen zusätzlichen algorithmischen Vorausblick. Originalquellen, Lizenz und die Anpassung der Abhängigkeiten liegen bei den Modulen unter `vendor/plc106`. Der Algorithmus ist auf den unveränderlichen Upstream-Commit `51c5f417b1a9b9375a1b9c53ad7b78180de37611` festgelegt.

PLC wird für lokalen Mikrofonempfang am Pi, externe empfangene Sprache am Pi und lokale Sprachwiedergabe am Fahrkorb angewendet. P100-Auswertung und P100-Tonerzeugung bleiben außerhalb der Sprach-PLC. Die echte AEC verarbeitet weiterhin den tatsächlichen Mikrofon- und Lautsprecherpfad. Medienwechsel setzen den PLC-Signalverlauf zurück, damit keine Sprache aus dem vorherigen Gespräch ausgegeben wird. Nach längeren Zeitachsenunterbrechungen ist eine begrenzte Neusynchronisierung vorgesehen.

## Messgrößen und Abgrenzung

- Ursprünglich fehlende AUDIO-Frames, verspätete Frames, Duplikate, Überläufe und ungültige Zeitstempel getrennt erfassen.
- PLC-Frames und bereits ausgeblendete Ersatzframes zusätzlich ausweisen. PLC ist kein Nachweis verlustfreier Übertragung oder vollständiger Sprachrekonstruktion.
- Die alten Pi101-Zähler für eine leere FIFO-Warteschlange sind nicht gleichbedeutend mit den neuen zeitlich zugeordneten Fehlframes. Ein Frame konnte bei Pi101 fehlen, obwohl die FIFO noch Inhalte enthielt.
- Fremdes WLAN und Internet separat ausweisen. Ohne Messbeleg keine Ursache pauschal dem Provider oder AP zuweisen: „externes Messsegment, genaue Ursache offen“ ist von „fremde Netzinfrastruktur nachgewiesen“ zu unterscheiden. Unsere Treiber, Verarbeitung, Transportendpunkte und Wiederverbindung bleiben Bewertungsgegenstand.
- Nominale Pufferwartezeiten bleiben zunächst720ms abwärts und420ms aufwärts, zuzüglich Transport, Codec und Hardware. Aufenthaltszeit und PLC-Rechenzeit separat messen. Eine akustische End-to-End-Messung steht weiterhin aus.

## Geplante Abnahme

Gezielte Softwaretests für zeitgenaue Verlustplatzierung, kurze und lange Verluste, Wiedereinstieg, Duplikate, Puffergrenzen, Zählerüberlauf und Gesprächswechsel. Vor Gerätetests vollständige Firmware-/Pi-Artefaktprüfung und Rücksicherung des bisherigen Standes.

Danach funktionaler Vollduplex-Vortest und P100-Kontrollruf,24×300s=7200s Testquelle wie Pi101, zusätzlicher540s-Einzelruf, tatsächlicher Pi-OS- und Fahrkorb-Neustart im Leerlauf sowie300s Sprache danach und vier P100-Kontrollrufe. Ursprüngliche Verluste bleiben im Bericht auch dann sichtbar, wenn PLC deren hörbare Wirkung vermindert. Gezielte Störungen werden außerhalb des ungestörten Vergleichslaufs ausgewertet. Das tatsächliche Testergebnis wird nach Abschluss ergänzt.
