# Pi 3 B: WLAN-Zentrale mit Fahrkorb und Hetzner-Pilotzentrale

Copyright (c) 2026 Jörg Harzmann.

Das private Testimage ergänzt den bisherigen Linux-Sprachport um die echte Fahrkorb-Anbindung, Rufsteuerung und eine Zentralenoberfläche im Stil des ELENA Simulation Lab. Ein Display ist nicht erforderlich. Der bestehende Pi-B-Simulator und die Firmware der ESP32-Geräte werden durch die Image-Erstellung nicht verändert.

Die RTC und SD der bisherigen ESP32-Zentrale bleiben dort unverändert erhalten. Der Pi-Test verwendet seine eigene microSD und die Linux-Uhr mit NTP; der Pi 3 B besitzt keine eingebaute batteriegepufferte RTC. Die Hardware-RTC und die I/O-Anschlüsse der 4,3B-Platine werden durch dieses Image nicht auf den Pi übertragen. Eine zusätzliche RTC am Pi wäre eine eigene Hardwareergänzung.

## Ausstattung und voreingestellte Verbindungen

| Funktion | Einstellung |
|---|---|
| Zielhardware | Raspberry Pi **3 Model B**, Raspberry Pi OS Lite Bookworm 32-bit, ARMv7-Anwendung |
| Büro-WLAN | Eingebautes WLAN, vorhandene Betriebszugangsdaten, Energiesparmodus aus |
| Zentralenadresse | **192.168.1.49/24**, bisherige Adresse der ESP32-Zentrale; Gateway/DNS aus dem vorhandenen Büronetz |
| Service-AP | **RT3070** an USB, eigene Schnittstelle `wlan-service`, bisherige Pi-B-SSID und bisheriges WLAN-Kennwort |
| Service-Adresse | **192.168.77.1/24**, DHCP für Servicegeräte |
| Weboberfläche | `http://elena-central.local:8080/central/`, alternativ `http://192.168.1.49:8080/central/` |
| Service-Weboberfläche | `http://192.168.77.1:8080/central/` |
| Web- und SSH-Anmeldung | Bisherige Pi-B-Zugangsdaten; SSH-Benutzer `elena`; bisheriger Entwicklungsschlüssel zusätzlich zugelassen |
| Fahrkorb | Vorhandener Verbindungsschlüssel, UDP-Port 42000, beim Erstellen gemessene Fahrkorb-IP **192.168.1.53** |
| Pilotzentrale | Vorhandene Gerätekennung, P100-ID und vorhandener Gerätezugang; WSS mit Zertifikats-/Hostnamenprüfung |
| Simulatoren | Die 16 Simulatoren sind **nicht gestartet** |
| Display | Nicht benötigt; kein Desktop gestartet |

Der Pi 3 B verwendet 2,4-GHz-WLAN. Der Service-AP auf dem separaten RT3070 vermeidet den gleichzeitigen STA/AP-Betrieb auf demselben Funkgerät. Gegenseitige Funkstörungen oder Probleme des Büro-AP/Internetzugangs sind dadurch nicht ausgeschlossen und müssen am Prüfstand gemessen werden.

Die Image-Datei enthält private Betriebs- und Pilotzugänge. Sie bleibt im privaten Image-Verzeichnis dieses Entwicklungs-PCs; das separat erstellte Quellpaket enthält diese Zugangsdaten nicht. Private Herkunftsregister und Belegarchive werden nicht in das Image kopiert.

## Vor dem ersten Start

1. Eine **separate microSD-Karte mit mindestens 8 GB** verwenden. Die Karte des laufenden Pi-B-Simulators bleibt erhalten. Das Schreiben überschreibt die ausgewählte Zielkarte vollständig.
2. Die Image-Prüfsumme mit der zugehörigen SHA256-Datei vergleichen. Im Raspberry Pi Imager das eigene `.img.xz` auswählen. Keine zusätzlichen Betriebssystem-Anpassungen im Imager anwenden; sie könnten die vorbereiteten Zugänge überschreiben.
3. Für den Wechsel zur Pi-Testzentrale die **ESP32-Zentrale ausschalten**. Pi und ESP32 dürfen weder dieselbe IP noch dieselbe Pilot-Gerätekennung gleichzeitig verwenden. Ein laufendes Testgespräch vorher regulär beenden.
4. Die Adresse `192.168.1.49` im Router für den Pi reservieren beziehungsweise aus der automatischen Vergabe ausschließen. Die alte DHCP-Zuordnung gehört zur ESP32-MAC. Das Image verwendet zusätzlich IPv4-Adresskonflikterkennung; bei einer belegten Adresse soll es diese nicht einfach übernehmen.
5. RT3070 einstecken, Karte einsetzen und Pi mit einem geeigneten stabilen Netzteil betreiben. Für einen reinen WLAN-Vergleich **kein LAN-Kabel anschließen**. LAN ist als DHCP-Zugang zur Wiederherstellung vorbereitet und könnte sonst einen anderen Internetpfad bereitstellen.
6. Erste Einrichtung, SSH-Hostschlüsselerzeugung, Vergrößerung des Dateisystems und Zeitsynchronisation abwarten. Danach die Zentralenoberfläche öffnen.

Die Fahrkorbsprechstelle bleibt im Büro-WLAN und behält ihr Ziel `192.168.1.49`. Ihre Firmware wird für diesen Test nicht geändert. Falls ihr Router inzwischen eine andere IP zuweist, diese unter **Fahrkorb und Sprache** eintragen oder die bestehende Adresse reservieren.

## Bedienung

- **Zentrale:** Verbindungen, Rufzustand, Operator- und Medienfreigabe sowie expliziter Kontrollruf Typ 3. Ein echter Notruf wird an der Fahrkorbsprechstelle ausgelöst.
- **Fahrkorb und Sprache:** Fahrkorb-IP, Halb-/Vollduplex-Wunsch und maximale Gesprächsdauer. Änderungen werden bei laufendem oder wartendem Ruf gesperrt.
- **WLAN und Service-AP:** Büro-WLAN beziehungsweise separaten AP aktivieren/deaktivieren, SSID, Kennwort und AP-Kanal konfigurieren. Ein leeres Kennwortfeld behält das bisherige Kennwort. Die Büro-IP bleibt dabei erhalten; ein Wechsel in ein anderes IP-Netz benötigt eine passende Adresskonfiguration.
- **Diagnose:** RTP-Zähler, lokaler Mikrofonpuffer, Sendefehler, Zeitüberschreitungen, verpasste Medienzeitpunkte und Rufhistorie; JSON-Download möglich. Zähler beziehen sich auf den jeweiligen Dienstlauf, RTP-Pufferzähler auf den jeweiligen Medienkontext. Die Rufhistorie ist begrenzt und kein dauerhaftes Notrufjournal.

Netzwerkänderungen laufen in einem separaten Hilfsdienst und werden während Notruf oder Sprache abgewiesen. Eine bewusst beauftragte Änderung des Büro-WLANs kann im Leerlauf die Verbindung unterbrechen. Bei identischen Service-SSIDs mehrerer Laborgeräte sicherstellen, dass das Bediengerät am Pi-3-AP angemeldet ist; der Hostname der neuen Zentrale lautet `elena-central`.

## Vorrang und Wiederanlauf

`elena-central.service` verarbeitet Notruf, Fahrkorb-UDP, SIP/P100, Medienaushandlung und den getakteten Sprachweg. Er läuft mit `Nice=-10`, eigener Prozessaufsicht und begrenzten Queues. Die Weboberfläche läuft separat mit `Nice=10`, CPU-/Speicherbegrenzung und höchstens vier HTTP-Arbeitern. Das ist keine harte Echtzeitgarantie.

Ein echter Notruf verdrängt einen Kontrollruf. Ein Kontrollruf setzt keine Fahrkorb-Sperre für den Alarmknopf. HELLO/WELCOME, Sitzungs- und Mediengenerationen sowie die Bestätigung aus der Fahrkorbsprechstelle werden ausgewertet; alter Kontext wird nach einem Neustart nicht einfach weiterverwendet. Wiederholungen und Wartezeiten sind begrenzt. Vollduplex/AEC und Halbduplex verwenden den bestehenden portablen Medienkern.

Der Cloudtransport wird bei Fehlern neu aufgebaut. P100-Quittierung und Operator-Annahme bleiben getrennte Freigaben. Sprachbereitschaft wird nicht allein aus einer bestehenden WLAN-Verbindung abgeleitet. Lokale UDP-Abgabe ist keine Bestätigung der tatsächlichen Funkzustellung; die Diagnose trennt diese Zähler von empfangenen Sequenzlücken und RTP-/Pufferfehlern.

Auch Rückrufe öffnen Audio erst nach der zum SIP-Dialog passenden Operatorfreigabe. Ein noch wartender Rückruf sperrt den Fahrkorb-Alarmknopf nicht. Der Cloudsocket verwendet ausdrücklich die lokale Zentralenadresse `192.168.1.49`; fehlt diese Adresse, soll ein nur über Service-AP oder Wiederherstellungs-LAN erreichbarer Pi nicht den vorhandenen Pilot-Gerätezugang übernehmen.

## Bisheriger Prüfumfang und offene Hardwaretests

Die Source-/Image-Prüfung umfasst die fertige Weboberfläche, vollständige Dateiprüfsummen, Binärkennungen und das Laden der fertig eingebauten ARMv7-Bibliothek unter Emulation. Die fertige komprimierte Image-Datei wird unabhängig erneut entpackt und schreibgeschützt eingehängt; Anwendung, Dienste, WLAN-Profile und private Zugangsdaten werden gegen die Eingaben abgeglichen. Der rekonstruierte Anwendungsquellstand durchläuft erneut das Herkunfts-/Artefaktgate.

Softwareprüfungen decken unter anderem den SIP-/P100-Sprachweg mit einer lokalen Gegenstelle, Operatorfreigabe, beide Audiorichtungen, Medienbestätigungen, begrenzte verzögerte Bursts, Fahrkorb-Neustart und Cloud-Neuverbindung ab. Desktop-/Mobilbrowser prüfen Bedienung, Konfigurationsübergabe und gesperrte Einstellungen bei aktivem Ruf. Diese Prüfungen sind **kein realer WLAN-, Hetzner- oder Akustiktest** des Pi.

Die zusätzliche Gesamtsuite hat im jüngsten vollständigen Lauf **72 von 73** Tests bestanden. Der unveränderte Test `test_sixteen_device_burst_prioritizes_durable_writer` erwartet 16 unterschiedliche Simulatorgeräte unter den ersten 16 angekommenen HTTPS-Anfragen. Bei parallelen Sendern wurden in einzelnen Läufen dort nur 15 beobachtet; der isolierte Wiederholungslauf bestand. Die Ankunftsreihenfolge ist damit ein offener Simulator-Testbefund. Die Zentralen-/Sprachprüfungen bestehen; die betroffenen Simulator-/Telemetriedienste werden im Zentralenimage nicht gestartet. Daraus wird keine Freigabe für einen gleichzeitigen Betrieb aller 16 Simulatoren mit der Sprache abgeleitet.

Nach dem tatsächlichen Hardwarestart sind noch erforderlich:

1. Eigenes WLAN und RT3070-AP getrennt und gleichzeitig prüfen, Adressen/Routen sowie Uhrzeit kontrollieren.
2. Kontrollruf über die echte Pilotzentrale, anschließend echten Fahrkorb-Testruf und beide Sprachrichtungen prüfen.
3. Mit derselben Gegenstelle und demselben Büro-AP wie beim ESP32-Vergleich Dauerläufe, gezielte Verzögerungen, Dienst-/Pi-Neustart und Fahrkorb-Neustart durchführen.
4. Abschließend mit dem positionierten Headset die akustische Wiedergabe einschließlich Satzanfängen und gleichzeitigem Sprechen aufnehmen und vergleichen.

Für die Rückkehr zum ESP32-Prüfstand zuerst die Pi-Zentrale ausschalten und danach die bisherige ESP32-Zentrale starten. Fahrkorbziel und vorhandene Pilotzugänge bleiben dieselben.

## Entwicklung und Belegstand

Image-Einstieg: `tools/build_pi3_central_image.py`. Quellen: `simulator_headless/voice/central*`, die zugehörigen systemd-Dateien und `frontend/src/Central.jsx`. Der ältere `voice/probe.py` bleibt eine getrennte reine Cloudreferenz; seine Einschränkungen beschreiben nicht den neuen Zentralendienst.

Der Build verwendet den aktuellen portablen Firmware-Sprachkern. Bisherige Herkunftshinweise bleiben erhalten; frühere Sprachkernkopien und private Build-/Testbelege werden außerhalb des Repositorys aufbewahrt. Neue Builds erfordern die Herkunftsgates sowie die Prüfung des tatsächlich fertigen Images. Ein späterer manueller Deploy muss zusätzlich den exakten Quellstand und das tatsächlich übertragene Artefakt prüfen.
