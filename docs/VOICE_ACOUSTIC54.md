# Akustischer Halb-/Vollduplex- und Wortbeginnvergleich

18.12.2026. Copyright (c) 2026 Joerg Harzmann.

Die positionierten Schallwege wurden tatsaechlich mit erzeugten Sequenzen
bespielt und aufgenommen. Halbduplex ist damit keine Abhilfe fuer die
Sprachluecken: Beim sofortigen Beginn nach dem Richtungswechsel gehen
Anfangsanteile verloren. Vollduplex vermeidet diese zusaetzliche
Richtungsumschaltsperre; verbleibende kurze Lueckenkandidaten sind damit
aber nicht behoben.

## Aufbau und Ablauf

Verwendet wurde das als Windows-Standard eingerichtete Sennheiser-DECT-
Headset: dessen Mikrofon vor dem Fahrkorb-Lautsprecher, dessen Hoerer vor
dem Fahrkorb-Mikrofon, entsprechend der gemeldeten Positionierung. Die
separate Rueckfrage zur Geraetebezeichnung war zum Abschluss noch nicht
beantwortet. Die Testsignale waren ueber beide ausgewaehlten Schallwege
korrelierbar. Falls ein anderes Headset positioniert wurde, muss diese
Zuordnung vor weitergehenden Aussagen bestaetigt werden.

Gemessen wurde die lokale SIP/RTP-Verbindung PC-Ethernet -> Zentrale ->
Fahrkorb, nicht die Verbindung ueber Hetzner. Zentrale 0.11.27 und Fahrkorb
0.11.16 blieben unveraendert. Service-AP und Anzeige blieben aktiviert.
Keine externen Notrufe, keine Firmware-/DSP-Aenderung, keine Aenderung der
Systemlautstaerke. Testspitzenpegel: 0,08 Richtung Fahrkorb und 0,25 Richtung
PC; der zunaechst zu schwache Rueckweg wurde nur am erzeugten Testsignal
kalibriert. Empfangsuebersteuerung wurde in den ausgewerteten Aufnahmen
nicht beobachtet.

WASAPI/MME/DirectSound konnten den Standard-Mikrofoneingang nicht korrekt
oeffnen. Der native WDM-KS-Eingang mit 16 kHz, Mono und Callback war nutzbar;
Ausgabe ebenfalls mit nativen 16 kHz ueber WASAPI. Aktuelle Indizes im
Messstand: Eingang 54, Ausgang 26. Geraeteindizes sind vor Wiederholungen
neu anhand der Namen und Treiberzugriffe zu pruefen.

Reihe 52 umfasste 18 Versuche in vier Anrufen (full-half-half-full), davon
zwei Versuche mit gleichzeitiger akustischer Uebertragung beider Richtungen.
Einige Halbduplex-Aufnahmen der reinen Sprachreferenz waren nicht stabil
genug ausgerichtet und wurden nicht als bestanden interpretiert.

Reihe 53 wiederholte 16 Umschaltversuche in vier Anrufen mit besser
korrelierbaren, kontinuierlichen Messmarkern plus komprimierter Sprache bei
unveraendertem Spitzenpegel. Alle 16 Onset-Zuordnungen waren auswertbar.
Die Synthesestimme enthielt einen Vorlauf von rund 110 ms. Deshalb entfernte
Reihe 54 diesen Vorlauf und pruefte den tatsaechlichen Beginn von
'Achtung. Aufzug eins. Test zwei drei vier.' nochmals in acht Versuchen
(full und half; beide Richtungen; Sofortstart und Start nach Freigabe).
Alle acht Zuordnungen waren auswertbar.

## Wortbeginn ohne Synthese-Vorlauf, Reihe 54

Die Tabelle nennt den zusammenhaengenden Anfang unter der festgelegten
Energieschwelle im 20-ms-Raster. Sie ist eine akustische Signalmessung,
keine automatische Phonem- oder Verstaendlichkeitsbewertung.

| Modus | Richtung | Start | Fehlender/stark gedaempfter Anfang | Betroffene Frames der ersten 160 ms |
|---|---|---|---:|---:|
| full | downlink | immediate | 0 ms | 0 ms |
| full | downlink | ready | 0 ms | 0 ms |
| full | uplink | immediate | 40 ms | 40 ms |
| full | uplink | ready | 20 ms | 20 ms |
| half | downlink | immediate | 120 ms | 120 ms |
| half | downlink | ready | 0 ms | 0 ms |
| half | uplink | immediate | 60 ms | 60 ms |
| half | uplink | ready | 0 ms | 0 ms |

Die Richtung downlink bedeutet PC -> Fahrkorb-Lautsprecher -> Headset-
Mikrofon; uplink bedeutet Headset-Hoerer -> Fahrkorb-Mikrofon -> PC-RTP.

Beim Halbduplex-Sofortstart wurden 120 ms in der Fahrkorb-Wiedergabe und
60 ms im Rueckweg gemessen. In diesem Anruf waren im PC-Empfang keine
RTP-Unterlaeufe oder verspaeteten Frames gezaehlt. Der Medienepochenwechsel
mit Sperre bis zur Bestaetigung erklaert den zusaetzlichen Umschalteffekt.
Nach bestaetigter Freigabe waren in beiden Richtungen keine Anfangsframes
unter der Schwelle. Die Marker-Wiederholung 53 hatte zuvor 100 ms im
Downlink und je nach Versuch 0-80 ms im Uplink gezeigt.

Im Vollduplex aendert der Sprechtastenwechsel keine Medienepoche. Richtung
Fahrkorb blieben die Anfaenge erhalten. Im Rueckweg zeigten sich im letzten
Wortbeginn-Test dennoch 40 ms beim Sofortstart und 20 ms nach Freigabe
unter der Schwelle. Gleichzeitig stieg der PC-Zaehler in diesen beiden
Versuchen um zwei beziehungsweise fuenf verspaetete/bei Wiedergabe
fehlende RTP-Frames. Dies ist ein eigener, verbleibender Befund und kein
Nachweis einer Halbduplex-Umschaltursache. Die vorliegenden Summenzaehler
erlauben keine sichere Zuordnung jedes einzelnen 20-ms-Abschnitts zu
Netzverzoegerung, Empfangspuffer oder akustischer Verarbeitung.

## Gleichzeitige akustische Uebertragung und restliche Luecken

Die zwei simultanen Vollduplex-Versuche aus Reihe 52 waren in beiden
Richtungen korrelierbar, insgesamt vier auswertbare Aufnahmen. Mittlere
Blockkorrelationen lagen etwa zwischen 0,64 und 0,81. Es gab keine
Empfangsuebersteuerung und keine innerhalb der Aufnahmefenster gemeldeten
Soundkartenueber-/unterlaeufe. In einer Rueckwegaufnahme wurden bis zu
80 ms Energielueckenkandidaten gefunden. Das ist keine abgeschlossene
Ursachenzuordnung; synthetische Breitbandsignale koennen auch durch
Sprach-/Rauschverarbeitung veraendert werden.

Die Markerreihe 53 zeigte zusaetzlich lokale Laufzeitspruenge bis etwa
20-40 ms. Die bereits bekannten Wiedergabe-/Pufferprobleme bleiben daher
offen. Ein lueckenfreier Sprachbetrieb oder eine allgemeine Notruffreigabe
wird aus diesen kurzen akustischen Fenstern nicht abgeleitet.

## Auswertung und Messgrenzen

Verglichen wurden bekannte Referenz-WAVs mit den echten Mikrofon- bzw.
RTP-Aufnahmen. Die spaeteren Analysen richten die Aufnahmen an einem
Referenzabschnitt ab 600 ms aus und pruefen weitere lokale Laufzeiten.
Fuer 20-ms-Frames wird der Gleichanteil entfernt; als stark gedaempft gilt
ein aktiver Referenzframe unter 25 Prozent der aus passenden spaeteren
Frames ermittelten Verstaerkung. Dadurch verdeckt der G.711-Ruhewert die
Anfangsluecke nicht. Die 20-ms-Aufloesung und die schwache physische
Rueckwegkopplung begrenzen die Aussage. Die Recorder-Offsets enthalten
Vorlauf und sind keine absoluten Ende-zu-Ende-Latenzmessungen.

Regressionen prueften invertierte Phase plus G.711-Gleichanteil sowie einen
kuenstlich entfernten 300-ms-Anfang. Beide Analyseverfahren erkannten den
Kontrollfehler. In den Reihen 52-54 gab es keine PC-Taktueberschreitungen
waehrend der Gespraeche und keine innerhalb der Versuchsfester gemeldeten
Audio-Callback-Fehler. Grosse Messdateien wurden nur bei ruhender
SIP-Gegenstelle geschrieben.

## Wiederverwendbares Testwerkzeug

In tools/acoustic_bench26.py wurden die praktisch nachgewiesenen Probleme
behoben: native Geraeteabtastrate statt fester 48 kHz, vollstaendige rx/tx-
Schnittstelle fuer die Medienverhandlung und Freigabe der Referenz erst
nach tatsaechlicher Medienbereitschaft. So wird der Sequenzanfang nicht
bereits waehrend P100/Medienaufbau verbraucht. Fuenf Regressionstests in
tests/test_acoustic_sequence26.py bestehen. Die Herkunftsmerkmale blieben
erhalten; Originale und Pruefstand wurden privat archiviert.

Die ausfuehrlichen Vergleichslaeufe sind unter
 tmp/service_web23/acoustic52.py, acoustic53.py und acoustic54.py mit den
zugehoerigen Offline-Auswertungen dokumentiert. Einzelpfad-Kalibrierung kann
mit tools/acoustic_bench26.py und einem neuen Ausgabeverzeichnis wiederholt
werden. Die aktuelle Headset-Eingabe 54 benoetigt den Callback-Zugriff.

## Abschluss

Nach jeder abgeschlossenen Reihe wurde die vollstaendige oeffentliche
Zentralenkonfiguration gegen den Ausgangsstand geprueft und wiederhergestellt.
Eine unabhaengige USB-Abfrage nach Reihe 54 bestaetigte Leerlauf, urspruengliches
Cloud-Profil und Cloud-Bereitschaft, Fahrkorb-/Audio-/AEC-Bereitschaft sowie
aktiven Service-AP. Firmwareversionen unveraendert: Zentrale 0.11.27,
Fahrkorb 0.11.16. Alle testweise geoeffneten Audiostreams sind geschlossen.

Die gegenwaertigen lokalen Akustikaufnahmen sind abgeschlossen. Ein
akustischer Ende-zu-Ende-Test ueber den Hetzner-Piloten und die eindeutige
Ursachenzuordnung der verbleibenden kurzen Luecken stehen weiter aus.
