# Pi107d2: erneuter Dauerlauf mit4MHz

Copyright (c) 2026 Joerg Harzmann.

24.12.2026. **Gestartet, Ergebnis noch ausstehend.** Dieser Lauf folgt auf den abgebrochenen Pi107d-Versuch und den abgeschlossenen kontrollierten SPI-GegenversuchPi107dx.

Mini/W5500 perLAN zum unveraenderten Pi107, Pi perLAN/Internet zur Hetzner-Pilotzentrale. WLAN/AP aus. PCMA64/Protokoll4/Vollduplex, Reserven21/17/22Frames und Quelltask-Prioritaet5 unveraendert. W5500SPI jetzt4MHz; Link100Mbit/s Vollduplex, tatsaechlicher Konfigurationsstatus nach Leerlauf-Neustart geprueft. Firmware0.13.3-synthetic107d-diag; Buildb7482e6ca7906a65c7e4bc402d8f0f7db93904072a76c7b37b69aefbabc5cb8f, alle drei BINs gegen Quellstand und nach Flashen durch Ruecklesen geprueft.

Ablauf:60s Stabilitaet,30s Vorlauf, P100,24x300s=7200s Referenzsprache, P100,540s Einzelruf, echter Pi-OS- und Mini-Neustart, P100,300s Nachlauf, P100. Lokale Header, RTP vorAsterisk, Quelltakt-Ereignisring und SIP-Transaktionsmetadaten des eigenen Slots werden getrennt erfasst. Keine SIP-Inhalte/Authentifizierungsheader im Mitschnitt. Nur eigene Testgespraeche werden beendet; Wechsel/Neustarts nur im geprueften Leerlauf. Bei neuer Stoerung wird der Lauf als fehlgeschlagen erhalten und nicht als bestanden freigegeben.

Nach Abschluss: Original-Mini4MiB ruecksichern/ruecklesen, Original-Pi-Konfiguration und112Anwendungsdateien pruefen, eigene Beobachter/Gegenstelle beenden, Vergleich Pi107b/Pi107c schreiben. Mini hat keine echte Audiohardware/AEC und keine physische Alarmtaste; keine akustische Freigabe. Waveshare ist nicht angeschlossen. Der Gespraechsabbruch des ersten Versuchs bleibt bis zur Klaerung offen.

[Diagnose und erster Versuch](PI107D_ETHERNET_COMPARISON.md), [aktueller Geraetezustand](../tmp/service_web23/pi107d2/hardware-result.json), [abgeschlossene Messfenster](../tmp/service_web23/pi107d2/campaign.json). Der Abschlussbericht wird nach erfolgreicher Pruefung unter PI107D2_ETHERNET_COMPARISON.md erzeugt. Laufende Fenster sind im lokalen Beobachter noch nicht als abgeschlossen veroeffentlicht.
