# Pi107: Audiozeitachse und Sprach-PLC als Pi101-Nachfolger

Copyright (c) 2026 Joerg Harzmann.

Status: Vollständiger Lauf Pi107b einschließlich Dauer- und Wiederanlauftests abgeschlossen. Keine akustische oder produktive Freigabe.

## Änderung

Der lokale Sprachweg bleibt Waveshare-Fahrkorb über Büro-WLAN zur Pi-Zentrale und von dort über Ethernet/Internet zur Hetzner-Pilotzentrale. PCMA64, Vollduplex, AEC und die bisherigen Reserven 21/17/22 bleiben erhalten. Pi-WLAN und Service-AP sind abgeschaltet; die Web-UI bleibt aktiv. Der Mini ist nicht Bestandteil dieses Versuchs.

Das getrennte Firmwareziel `fahrkorb_132_timeline107` verwendet Protokollversion4. Ein AUDIO-Payload enthält Medienepoche, eine eigene32-Bit-Audioframe-Nummer, den zugehörigen32-Bit-Sample-Zeitstempel und160Byte PCMA. Ein Frame entspricht160Samples bei8kHz beziehungsweise20ms. Das lokale UDP-Anwendungsdatagramm wächst von202 auf210Byte; die Paketfrequenz bleibt50/s je Richtung und die Sprachdatenrate64kbit/s. Die PCM-/AEC-Verarbeitung bleibt bei16kHz.

Die Frame-Nummer entsteht am Fahrkorb vor dessen Mikrofon-Sendewarteschlange. Dadurch werden auch dort verworfene erzeugte Frames beim Empfänger sichtbar. Der Pi erzeugt die abwärts gerichtete Zeitachse am Medientakt und berücksichtigt übersprungene Medientakte. Die Audiopuffer ordnen empfangene Inhalte diesen Zeitplätzen zu; ein fehlender Abschnitt wird nicht durch vorgezogenes Abspielen des nächsten Frames verborgen. Die bisherigen Sitzungs-, Authentifizierungs-, Epochen- und Paketnummernprüfungen bleiben bestehen. Das ist eine Erweiterung des lokalen ELENA-Protokolls, keine Behauptung eines vollständigen RTP-/RTCP-Umbaus. Das bisherige Firmwareziel Pi101 bleibt Protokollversion3; beide Versionen müssen paarweise eingesetzt werden.

Für die Sprachverlustverschleierung wird der etablierte SpanDSP-PLC-Algorithmus verwendet, mit Tonhöhenabschätzung, geglätteten Übergängen und Absenkung auf Stille nach ungefähr50ms zusammenhängendem Ausfall. Es ist ein G.711-Appendix-I-ähnliches Verfahren, keine Behauptung einer bitidentischen ITU-Referenzimplementierung. Es gibt keinen zusätzlichen algorithmischen Vorausblick. Originalquellen, Lizenz und die Anpassung der Abhängigkeiten liegen bei den Modulen unter `vendor/plc106`. Der Algorithmus ist auf den unveränderlichen Upstream-Commit `51c5f417b1a9b9375a1b9c53ad7b78180de37611` festgelegt.

PLC wird für lokalen Mikrofonempfang am Pi, externe empfangene Sprache am Pi und lokale Sprachwiedergabe am Fahrkorb angewendet. P100-Auswertung und P100-Tonerzeugung bleiben außerhalb der Sprach-PLC. Die echte AEC verarbeitet weiterhin den tatsächlichen Mikrofon- und Lautsprecherpfad. Medienwechsel setzen den PLC-Signalverlauf zurück, damit keine Sprache aus dem vorherigen Gespräch ausgegeben wird. Nach längeren Zeitachsenunterbrechungen ist eine begrenzte Neusynchronisierung vorgesehen.

## Messgrößen und Abgrenzung

- Ursprünglich fehlende AUDIO-Frames, verspätete Frames, Duplikate, Überläufe und ungültige Zeitstempel getrennt erfassen.
- PLC-Frames und bereits ausgeblendete Ersatzframes zusätzlich ausweisen. PLC ist kein Nachweis verlustfreier Übertragung oder vollständiger Sprachrekonstruktion.
- Die alten Pi101-Zähler für eine leere FIFO-Warteschlange sind nicht gleichbedeutend mit den neuen zeitlich zugeordneten Fehlframes. Ein Frame konnte bei Pi101 fehlen, obwohl die FIFO noch Inhalte enthielt.
- Fremdes WLAN und Internet separat ausweisen. Ohne Messbeleg keine Ursache pauschal dem Provider oder AP zuweisen: „externes Messsegment, genaue Ursache offen“ ist von „fremde Netzinfrastruktur nachgewiesen“ zu unterscheiden. Unsere Treiber, Verarbeitung, Transportendpunkte und Wiederverbindung bleiben Bewertungsgegenstand.
- Nominale Pufferwartezeiten bleiben zunächst720ms abwärts und420ms aufwärts, zuzüglich Transport, Codec und Hardware. Aufenthaltszeit und PLC-Rechenzeit separat messen. Eine akustische End-to-End-Messung steht weiterhin aus.

## Softwareprüfung und Abnahmeumfang

Die gezielten nativen Prüfungen für zeitgenaue Verlustplatzierung, kurze und lange Verluste, Wiedereinstieg, Duplikate, Puffergrenzen, Zählerüberlauf und Medienwechsel sind bestanden; ebenso die übrigen Python-/Plattformprüfungen. Auf dem Pi wurden die drei fertig gebauten ARMv7-Bibliotheken einschließlich ihrer eingebetteten Identitäten geladen und geprüft. Ein zusätzlicher Vergleich des ungestörten Codec-Pfads umfasst alle 256 A-law-Werte und 192000 dekodierte Samples über zwei Medienkontexte ohne Abweichung zum bisherigen Codec-Pfad.

Der oben ausgewiesene Hardwareablauf entspricht dem Pi101-Vergleichsumfang. Die gezielten 800-ms-/2-s-Rückstandsprüfungen sind deterministische Softwaretests; ein zusätzlicher live injizierter Netzausfall wird für diesen Lauf nicht behauptet.

## Korrektur vor der vollständigen Qualifikation

Im Pi106-Vorlauf wurden30s Vortest und fünf vollständige300s-Fenster ausgeführt. Es gab keine lokalen Paketnummernlücken, keine externen RTP-Verluste und keine erfassten Audiohardwarefehler und keine Pufferüberläufe. Sieben Frames kamen nach ihrem Wiedergabezeitpunkt an; PLC ersetzte diese sieben Zeitplätze, bei vier davon war das Ersatzsignal vollständig ausgeblendet. Alle sieben Frames trafen später ein. Im Pi-Kernel-Mitschnitt ist eine Ankunftspause von rund497,7ms sichtbar. Die erfassten AEC-/Sendetakte liefen im betroffenen Intervall im Sollbereich weiter. Die genaue Trennung zwischen Treiber, Funk und Büro-AP bleibt offen.

Ein zusätzlicher deterministischer Prüffall zeigte anschließend, dass die erste Neusynchronisierung auch einen zwei Sekunden alten Rückstand akzeptieren konnte. Der Vorlauf wurde deshalb gezielt über die ausschließlich eigene Prüfrufkennung beendet; beide Geräte wurden auf den bisherigen Stand zurückgesichert. Dieser gezielte Abbruch ist kein Nachweis eines fremden Internetfehlers und zählt nicht als bestandener Dauerlauf.

Pi107 verwirft zu alte Rückstände. Die kumulierte Rückwärtsverschiebung der Zeitachse ist auf16Frames beziehungsweise320ms je Medienkontext begrenzt und wird als eigener Messwert ausgewiesen. Mehrere kleine Neusynchronisierungen dürfen dieses Budget nicht überschreiten. Bei einer Vorwärts-Neusynchronisierung wird bereits aufgeholte Verschiebung berücksichtigt; ein neuer Medienkontext beginnt ohne alte Signalhistorie. Die zusätzliche Verschiebung ist keine feste weitere Pufferreserve. Grundwartezeiten und tatsächlich aufgetretene Verschiebungen sind getrennt zu berichten.

Die nativen Regressionen prüfen jetzt800ms und2s alte Rückstände, die anschließende Annahme eines aktuellen Frames sowie die kumulierte Begrenzung bei wiederholten Unterbrechungen. Sie sind bestanden, ebenso die übrigen nativen und Python-Prüfungen. Der neue Zweistundenlauf verwendet ausschließlich den korrigierten Stand; keine Vermischung mit den1500s des Vorlaufs.

Aktueller Prüfstand: Fahrkorb `0.11.30-timeline107`, Pi `Pi3-Central-0.2.1-timeline107`, Pi-Quellpaket1.7.3. Beide Programmstände wurden anhand ihrer fertigen Artefakte geprüft und der Fahrkorb nach Übertragung zurückgelesen. Der vollständige Pi107b-Hardwareablauf und dessen Endzustand sind oben ausgewiesen.

## Unterbrochener Pi107-Lauf und getrennter Wiederholungslauf

Der erste Pi107-Hardwareablauf absolvierte den 30-s-Vortest, einen P100-Kontrollruf beim ersten Versuch und zwölf vollständige 300-s-Fenster (3600 s beziehungsweise 180000 Referenzframes). Beim nächsten Fenster blieb eine USB-`hello`-Diagnoseantwort aus. Die Prüfsteuerung beendete ihren eigenen Ruf und stellte beide Geräte vollständig auf Pi101 zurück; der vollständige 8-MB-Fahrkorbstand wurde zurückgelesen und geprüft. Dies ist ein Fehler der Diagnosebeobachtung mit noch nicht abschließend bewiesener Einzelursache, kein nachgewiesener Sprachverbindungsabbruch und kein bestandener Zweistundenlauf.

Teilbefund der zwölf abgeschlossenen Fenster: ein fehlendes AUDIO-Datagramm Fahrkorb → Pi, sieben nach ihrem Wiedergabezeitpunkt eingetroffene Audioframes, acht PLC-Ersatzframes, davon zwei mit vollständig nullwertigem PCM. Keine erfassten Fahrkorb-Wiedergabelücken, keine Pufferüberläufe und keine externen RTP-Sequenzlücken. Beide Paketkopf-Beobachter meldeten null eigene Mitschnittverluste. Größte AUDIO-Ankunftspause vor dem Pi-Socket: 508,3 ms. Der fehlende Datensatz war laut Senderaudit vom SDK angenommen; die Grenze ESP-Treiber/Funk/AP/LAN bleibt offen.

Am separaten Hetzner-Messpunkt vor Asterisk gab es keine RTP-Sequenzlücken in beiden Richtungen, jedoch bis zu 487,5 ms Ankunftsabstand Pi → Hetzner und 45,2 ms Hetzner → Pi. Das sind externe Transportmesswerte einschließlich unserer Endpunkte; daraus folgt keine exklusive Provider- oder AP-Ursache.

Der Wiederholungslauf Pi107b verwendet dieselben eingefrorenen Firmware- und Pi-Artefakte, erneut nach Übertragung geprüft. Die Teststeuerung wiederholt ausschließlich Leseabfragen begrenzt und protokolliert jeden Fehlversuch; Neustart- und Konfigurationsbefehle werden nicht automatisch wiederholt. Ein transienter USB-Verbindungszustand kann im vorhandenen Fahrkorb-Diagnosepfad eine angefangene Antwort verwerfen; dies ist eine zum Fehlerbild passende Möglichkeit, kein abschließender Nachweis. Die Referenzzeit begann im neuen Lauf wieder bei null. Die Teilbefunde werden nicht mit dessen Zweistundenmessung vermischt.
