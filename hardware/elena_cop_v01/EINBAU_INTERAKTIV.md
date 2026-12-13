# ELENA COP: interaktive Einbauzeichnung

© 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger ausdrücklicher schriftlicher Zustimmung. LicenseRef-ELENA-NC-1.0; Drittbibliotheken behalten ihre jeweiligen Lizenzen.

Die beiden vorhandenen Offline-Viewer enthalten zusätzlich zur Explosion die Schaltfläche **Einbau**:

- [COP-E öffnen](../../output/elena_cop_v01/ELENA_COP_E_Interaktiv.html)
- [COP-XE öffnen](../../output/elena_cop_v01/ELENA_COP_XE_Interaktiv.html)

HTML-Datei lokal öffnen; sämtliche Darstellungsressourcen sind eingebettet. Eine Internetverbindung ist nicht erforderlich. Mit `?mode=installation` wird unmittelbar die Einbauansicht geöffnet; bei GitHub zuerst „Download raw file“ verwenden. Die bislang geöffneten Dateien müssen nach dem Update neu geladen werden.

## Bedienung

1. Zwischen **Explosion** und **Einbau** wechseln.
2. Einen der fünf Montageschritte wählen: Tableau/Stehbolzen, Lichtleiter/Dichtflächen, Platinenbaugruppe, Anschlussbeispiele, Berührungsschutz. Zurück/Weiter durchläuft die Schritte.
3. Tableau transparent darstellen oder die rechte Hälfte ausblenden, um die Anordnung hinter dem Tableau zu sehen.
4. Tableaustärke einstellen. Der berechnete Luftspalt zwischen Lichtleiter und LED-Körper wird angezeigt; ungeeignete Abstände und Tableaustärken erhalten einen Hinweis.
5. Maße ein-/ausblenden, Front-/Seitenansicht wählen oder frei drehen und zoomen. Bauteile lassen sich per Klick identifizieren.

Die LEDs sind im neuen Einbauziel bestückt. Der Schalter „LED-Anzeigen über Lichtleiter verwenden“ schaltet ausschließlich die Lichtleiter und ihre Tableauöffnungen um. Die bestückten LEDs bleiben an der Baugruppe. Ohne Lichtleiter ist keine Anzeige an der Tableaufront vorgesehen.

## Maßgrundlage und Entwurfsstand

Die **Explosion zeigt weiterhin den vorhandenen Hardwarestand V01** mit separatem Frontträger. Die neue **Einbauansicht zeigt das Einbauziel V02** gemäß der jüngsten Vorgabe: COP-E mit unmittelbar an der Platinenbaugruppe befestigtem Lautsprecher, direkt auf der PCB vorgesehenem Mikrofon und bestückten LEDs. Ein separater Frontträger entfällt. Die Darstellung der elektronischen Bauteile übernimmt die V01-Platzierung als Kontext. Die für diese Änderungen erforderlichen neuen Footprints, Bohrungen, Leiterbahnen sowie die Kollisionsprüfung der PCB-Revision sind noch umzusetzen. Die Ansicht ist keine Behauptung einer fertig gerouteten V02-Platine.

Maßdatum: Blick aus der Kabine, x nach rechts, y nach unten; Ursprung links oben am 65 × 130-mm-Modul, z = 0 an der Tableau-Innenfläche. Das Tableau erstreckt sich nach negativem z. Vier kundenseitige M4-Stehbolzen liegen bei (4/4), (61/4), (4/126), (61/126) mm, entsprechend 57 × 122 mm Raster. Das Bauraumziel endet 24 mm hinter der Innenfläche; Anschlusskabel benötigen zusätzlichen Freiraum. Die gezeigte Länge der Stehbolzen ist ein Entwurfswert und am Original abzugleichen.

Für **COP-E** wird das vom Kunden bereitgestellte „Kurz-Handbuch (DE) - 2N® Lift1 COP“, Blatt „Montagezeichnung des Grundmodells Lift1“ (gedruckte Seite 3), verwendet:

| Funktion | Mittelpunkt x/y | Ausführung im Einbauentwurf |
|---|---|---|
| Lautsprecher | 32,5 / 28 mm | Perforation innerhalb Ø40 mm; beispielhaftes Lochmuster; umlaufende Dichtung |
| Mikrofon | 32,5 / 123 mm | Ø2-mm-Schallöffnung als ELENA-Entwurfswert; dichter Schallkanal |
| Gelbe LED / Lichtleiter | 22,5 / 113 mm | Frontanzeige optional nutzbar, LED bestückt |
| Grüne LED / Lichtleiter | 42,5 / 113 mm | Frontanzeige optional nutzbar, LED bestückt |

Die 24 mm im Referenzmaßbild beziehen sich auf die obere Schraubenlinie y = 4 mm; deshalb liegt das Lautsprecherzentrum bei y = 28 mm. Die 3 mm am Mikrofon bezeichnen die Lage oberhalb der unteren Schraubenlinie und sind kein Durchmessermaß. Öffnungen und Stehbolzen erstellt der Aufzughersteller. Bei **COP-XE** sind die Positionen der abgesetzten Akustik und Anzeigen ausdrücklich Beispiele und keine nachgewiesenen OEM-Koordinaten.

Die PCB-Vorderseite liegt im Zielmodell bei z = 13,6 mm, die Platinendicke beträgt 1,2 mm. Der Lautsprecher wird durch einen mit der Platinenbaugruppe verbundenen Halter fixiert; eine eigene, direkt lötbare Lautsprecher-Pinbelegung wird damit noch nicht zugesichert. Der Mikrofon-Schallkanal und die Lautsprecherdichtung müssen akustisch qualifiziert werden.

## Lichtleiter

Als konkret bemaßter Entwurf wird [Bivar PLP5-2-250, Herstellerzeichnung PLP5-2-XXX, Revision P](https://www.bivar.com/parts_content/Datasheets/PLP5-2-XXX.pdf) verwendet. Die Körperlänge beträgt nominell 6,4 mm. Die Herstellerzeichnung gibt eine Pressbohrung von 0.152″ +0/−0.004″ an, umgerechnet 3,8608 +0/−0,1016 mm; der 5-mm-Linsendurchmesser ist nicht der Bohrungsdurchmesser. Zulässige Tableaustärke laut Zeichnung: 0.047–0.093″, entsprechend 1,1938–2,3622 mm. Das Modell bildet die Nenngeometrie vereinfacht ab, einschließlich einer ungefähren Kopf-/Flanschkontur; Rippen und Fertigungstoleranzen sind nicht als Detail-CAD modelliert.

Bei 2,0-mm-Tableau, LED-Körperhöhe 8,6 mm und PCB-Vorderseite z = 13,6 mm ergeben sich:

`LED-Spitze = 13,6 − 8,6 = 5,0 mm`

`Lichtleiterende = 6,4 − Tableaustärke = 4,4 mm`

`Luftspalt = 5,0 − 4,4 = 0,6 mm`

Der in der Ansicht verwendete Zielbereich von 0,2–1,0 mm ist ein ELENA-Planungswert, keine zugesicherte optische Herstellerspezifikation. Fertigungs- und Bauteiltoleranzen, Helligkeit, seitlicher Versatz und Streulicht müssen am Muster geprüft werden. Der Slider ermöglicht auch ungeeignete Konfigurationen, um die Abstands- bzw. Dickenwarnung nachvollziehen zu können. Eine IP-Schutzart wird aus der Darstellung nicht abgeleitet.

## Anschlüsse und offene Umsetzung

Die Anschlussdarstellung zeigt das SPE-Aderpaar an J1, einen potentialfreien vorhandenen Notruftaster an J750 sowie eine passende 12-V-Notleuchte an J850 als Einbauhilfe. Sie ersetzt nicht den Stromlaufplan. An J1 liegt die zentral gespeiste SPE-Schnittstelle; kein Anschluss an eine analoge Telefonleitung. Für den vorgesehenen Vollausbau muss die dokumentierte Class-14-ECO der ELENA-Zentrale noch umgesetzt werden. Die veröffentlichte Class-13-Zentrale ist hierfür nicht bereits kompatibel.

Die interaktive Ergänzung ändert weder native Schaltpläne/Platinen noch bestehende A3-PDFs, Gerber oder STL-Dateien. Diese dokumentieren weiterhin V01. Originalmuster, neue Platinenrevision, akustischer Aufbau, elektrische Systemintegration und Gesamtsystemprüfung bleiben erforderlich.

Die reproduzierbare Browserprüfung `tools/check_cop_installation_v02.cjs` prüft beide Offline-Dateien auf Moduswechsel, fünf Schritte, optionale Lichtleiter bei bestückten LEDs, dynamischen Abstandshinweis, Bauteilauswahl, Tastaturbedienung, Direktlink, mobile Darstellung und Erhalt der Explosionsbedienung. Ergebnisse stehen unter `output/elena_cop_v01/Einbau_Viewer_Pruefung.json`, Ansichten unter `Bilder/E/Einbau` und `Bilder/XE/Einbau`.
