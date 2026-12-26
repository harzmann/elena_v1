# Pi-B-LAN-Testimage

Copyright © 2026 Jörg Harzmann.

Das Image baut auf Raspberry Pi OS Lite Bookworm 32-bit für ARMv6 auf. Es enthält
das ELENA Simulation Lab mit 16 Aufzügen, Webkonfiguration, Diagnose,
Service-AP-Verwaltung und einen getrennten Linux-Sprachtransport zum Vergleich
mit der ESP32-Zentrale. Die Fahrkorb-Anbindung, AEC und Alarmsteuerung sind in
diesem ersten Linux-Vergleich weiterhin Aufgaben der ESP32-Firmware.
Der zusätzliche Pi-Sprachdienst ist eine Referenz ohne Hardware-Audiowiedergabe.

Die Image-Erstellung schreibt ausschließlich eine neue Datei. Der vorhandene
Pi und seine bisherige SD-Karte werden dabei nicht verändert. Für die spätere
Erprobung eine **separate SD-Karte mit mindestens 8 GB** verwenden. Das Schreiben
des Images löscht den Inhalt der ausgewählten Karte; deshalb den Datenträger
anhand seiner tatsächlichen Größe und Bezeichnung prüfen.

## Start auf dem Pi B

1. Das fertig geprüfte `.img.xz` und die zugehörige SHA256-Datei verwenden.
2. Im Raspberry Pi Imager „Eigenes Image“ wählen und auf die separate Karte
   schreiben. Keine zusätzliche Betriebssystemanpassung im Imager anwenden.
3. Karte einsetzen, LAN und Strom anschließen. LAN verwendet DHCP.
4. Im Router nach `elena-pi-b-lab` suchen. Web: `http://<LAN-IP>:8080`,
   Benutzer `admin`, Kennwort `elena123`.

Der ursprüngliche Pi B besitzt kein eingebautes WLAN. Für einen Service-AP ist
weiterhin ein geeigneter USB-WLAN-Adapter erforderlich. Er kann über die
vorhandene Simulatoroberfläche eingerichtet werden. Für den ersten Sprach-
Vergleich bleibt der Pi über LAN angeschlossen.

SSH ist für den Benutzer `elena` ausschließlich per Schlüssel vorgesehen. Der
öffentliche Schlüssel ist im Image hinterlegt; der private Schlüssel bleibt auf
diesem Entwicklungs-PC unter
`%USERPROFILE%\.codex\private\elena-pi-lan41\id_ed25519`.

```powershell
ssh -i "$env:USERPROFILE\.codex\private\elena-pi-lan41\id_ed25519" elena@<LAN-IP>
```

## Sprachvergleich

Der Simulator startet direkt. `elena-voice-lab.service` bleibt deaktiviert, bis
die privaten Pilot-Zugänge eingerichtet sind. Es sind keine Pilot-Tokens oder
WLAN-Betriebskennwörter enthalten. Auch die 16 virtuellen Aufzüge erhalten ihre
eigenen Telemetrie-Zugänge erst bei der Einrichtung. Der Dienst verwendet den
gemeinsamen SIP/P100/PCMA-Kern und einen auf 20 ms getakteten Jitterpuffer.
Abgehend unterstützt das Prüfprogramm ausschließlich explizite Kontrollrufe
vom Typ 3; Rückrufe erfolgen über den privaten Testgegenplatz `bench26`.

Nach dem tatsächlichen Hardwarestart werden zunächst LAN, Uhrzeit,
Simulator/Weboberfläche, Speicherbedarf und Prozessprioritäten geprüft.
Danach folgen begrenzte Cloud-Rückrufe mit RTP-/Pufferdiagnose und
Wiederanlauftests. Die Zugangsdaten desselben Sprachgeräts dürfen nicht zugleich
auf ESP32 und Pi aktiv sein. Die private Testeinrichtung muss deshalb die
zugehörige Zuordnung und Rücknahme protokollieren.

Der Build prüft das vollständige fertige Image über erneutes schreibgeschütztes
Einbinden, rekonstruiert das tatsächlich enthaltene Anwendungspaket und prüft
dessen Herkunfts- und Dateibelege. Beide fertigen ARM-Bibliotheken erhalten
Binärkennungen und eine ARMv6-Prüfung. Ein Emulationsstart ergänzt diese Prüfung;
der Start auf dem realen Pi B und die akustische Prüfung bleiben separate
Nachweise. Eine Notruf- oder Sprachfreigabe wird dadurch nicht erteilt.

Offizielle Basis: [Raspberry Pi OS](https://www.raspberrypi.com/software/operating-systems/).
Details des Prüfprogramms: [Linux-Sprachvergleich](../simulator_headless/voice/README.md).
