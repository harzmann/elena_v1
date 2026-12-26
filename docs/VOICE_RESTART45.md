# Wiederanlauf nach Fahrkorb-Neustart: Gegenstellenkorrektur

Stand: 18.12.2026. Unveraenderte Geraetefirmware: Zentrale 0.11.27,
Fahrkorb 0.11.16. Der groessere Fahrkorb-Wiedergabepuffer 0.11.17 bleibt
unuebertragen.

## Ursache und Eingrenzung

Die fehlgeschlagene lokale Wiederwahl in recovery42 war kein Nachweis eines
Bootfehlers: Die SIP-Verbindung kam zustande und die PC-Gegenstelle nahm
ein gueltiges Typ-1-P100-Telegramm an. Nach der ersten A-Quittung wechselte
sie bereits in SPRACHE. Weitere Telegrammzeichen wurden dort ignoriert,
obwohl die Firmware das Telegramm erneut sendete. Die erste Quittung hatte
den Sender offenbar nicht verwertbar erreicht; deren genauer Verlustgrund
ist mit diesem Mitschnitt nicht bestimmt. Das Ignorieren der Wiederholung
verhinderte jedoch die vorgesehene Erholung.

Ein direkter Vergleich des archivierten Originals mit der Korrektur beweist:
Bei identischer Eingabefolge und verlorener erster Quittung plant nur die
korrigierte PC-Gegenstelle eine weitere A-Quittung ein.

## Korrektur

In pc/notruf_simulator/server.py wird das bereits akzeptierte, gueltige
Typ-1-Telegramm fuer hoechstens 20 Sekunden im aktuellen SIP-Dialog gemerkt.
Eine identische, erneut vollstaendig und gueltig empfangene Wiederholung
wird auch im Zustand SPRACHE quittiert. Sie erzeugt keinen neuen Notruf,
keinen zweiten Telegrammeintrag und keinen Medienneustart. Andere Kennungen,
Telegrammtypen, ungueltige Pruefsummen, neue oder beendete Dialoge und das
absichtliche Testverfahren drop_ack erhalten dadurch keine Quittierung.
Die bestehende Medienverarbeitung bleibt unveraendert.

## Nachweise

Sieben Softwaretests bestanden: fuenf Quittierungsregressionen sowie zwei
bestehende RTP-Pufferpruefungen.

Die reale Hardware-Reihe recovery45 bestand die Wiederwahl nach einer
1-Sekunden- und einer 8-Sekunden-RTP-Unterbrechung sowie nach drei
Zentralenneustarts. Nach einem Fahrkorb-Neustart wurde die erste A-Quittung
gezielt in der PC-Testgegenstelle unterdrueckt. Nach 5,894 Sekunden wurde
das erneut empfangene Telegramm quittiert. Die Geraete erreichten erneut
aktive Vollduplex-Sprache; das anschliessende 10-Sekunden-Fenster zeigte
keine zentralen RTP-Verluste oder verspaeteten Frames.

Die Tests verwenden ausschliesslich den an diesen PC gebundenen lokalen
SIP/RTP-Peer, ohne externe Anrufe und ohne akustische Wiedergabe. Die
Originalkonfiguration und das Cloud-Profil wurden nach recovery45
wiederhergestellt. Der Service-AP wird beim Versuch voruebergehend abgeschaltet
und durch den abschliessenden Neustart wieder aus der Originalkonfiguration
aktiviert; ein neuer Funk-/AP-Clienttest ist nicht Bestandteil dieser Reihe.

Die anschliessende Reihe recovery46 wiederholte den Fahrkorb-Neustart mit
absichtlich unterdrueckter erster Quittung dreimal. Alle drei Durchlaeufe
bestanden, mit genau einer beobachteten Wiederholungsquittung je Durchlauf.
Damit sind insgesamt vier von vier gezielten Fahrkorb-Wiederanlaeufen
bestanden. Die jeweils anschliessenden 10-Sekunden-Fenster zeigten keine
zentral gezaehlten RTP-Verluste oder verspaeteten Frames.

Die abschliessende unabhaengige USB-Abfrage bestaetigte beide unveraenderten
Firmwareversionen, Leerlauf, WLAN, Cloud-Bereitschaft, Fahrkorb-/Audio-
Bereitschaft und aktiven Service-AP. Die vollstaendige oeffentliche
Konfiguration wurde von beiden Reihen gegen den jeweiligen Ausgangsstand
verglichen und stimmt ueberein. Im regulaeren 20-Sekunden-Ausgangsfenster
von recovery45 wurden weiterhin zwei Fahrkorb-play_drops gezaehlt; in
recovery46 waren es null. Auch diese kurzen Reihen sind somit kein
Nachweis einer generell lueckenfreien Wiedergabe.

## Verbleibende Grenzen

Dies behebt den nachgewiesenen Wiederanlauffehler der lokalen PC-Gegenstelle.
Die zuvor gemessenen Sprachluecken und Fahrkorb-FIFO-Verwerfungen sind damit
nicht als behoben nachgewiesen. Die erfolgreiche Kurzpruefung ersetzt weder
den Sprach-Dauertest noch den noch ausstehenden akustischen End-to-End-Test.
Eine allgemeine Notruf-/Sprachfreigabe wird daraus nicht abgeleitet.
