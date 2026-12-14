# ELENA V0.11.6 – Statussymbole der Zentrale

## Kopfzeile

Auf allen Zentralenseiten stehen rechts oben drei Symbole mit Kurztext. Die Zustände werden aus dem laufenden Betrieb übernommen; die Symbole blinken nicht absichtlich.

| Symbol | Anzeige | Bedeutung |
|---|---|---|
| WLAN | Grün, Empfang in dBm | Am Accesspoint angemeldet und eigene IP vorhanden. |
| WLAN | Gelb: WARTET / Grau: AUS | Verbindung fehlt beziehungsweise WLAN ist nicht eingerichtet. |
| Wolke mit Upload-Pfeil | Grau: AUS | Telemetrie ist in der Konfiguration ausgeschaltet. |
| Telemetrie | Gelb: WARTET | Aktiviert, aber noch keine bestätigte Übertragung beziehungsweise Voraussetzungen fehlen. |
| Telemetrie | Blau: PRUEFT / SENDET | Geräteidentität wird geprüft beziehungsweise Übertragung läuft. Das ist noch keine Quittierung. |
| Telemetrie | Grün: OK | Das Portal hat kürzlich einen Telemetriedatensatz bestätigt. Ein erfolgreicher Identitätscheck allein reicht nicht aus. |
| Telemetrie | Gelb: VERALTET | Die letzte Bestätigung liegt länger als 30 Sekunden beziehungsweise drei konfigurierte Erfassungsintervalle zurück; maßgeblich ist der längere Zeitraum. |
| Telemetrie | Gelb: RUFPAUSE | Die Übertragung wartet zugunsten eines Rufs oder Servicegesprächs. |
| Telemetrie | Rot: FEHLER | Speicher-, Zugangs- oder Übertragungsfehler. Details auf der ELENA-Seite beziehungsweise über USB lesen. |
| Alarmglocke | Grau: RUHE | Kein aktiver Notruf. Dies ist keine Zusicherung der Notrufbereitschaft. |
| Notruf | Gelb: VERBIND. | Ein Fahrkorb-Notruf wartet oder wird aufgebaut. |
| Notruf | Rot: AKTIV | Der Fahrkorb-Notruf hat den Sprachzustand erreicht. |
| Rufkanal | Blau: SERVICE / PRUEFUNG | Service- beziehungsweise eingehender Rückruf oder Prüf-/Störungsmeldung. Diese werden nicht als roter aktiver Notruf dargestellt. |

Ein grünes WLAN-Symbol sagt nichts über eine ELENA- oder Notrufverbindung aus. Umgekehrt bedeutet eine grüne Telemetriequittierung nicht, dass die Sprachverbindung oder P100 geprüft wurde.

## Simulator neben Datum und Uhrzeit

Auf der **Statusseite** steht rechtsbündig neben Datum und Uhrzeit ein eigener Text mit dem Präfix **SIM:**. Datum und Uhrzeit bleiben links an ihrer bisherigen Position.

| Text | Bedeutung |
|---|---|
| SIM: LAEUFT, grün | Das Modell läuft, auch während regulärer Halte- und Türphasen. |
| SIM: AUS / GESTOPPT, grau | Nicht aktiviert beziehungsweise angehalten. |
| SIM: PAUSE, gelb | Manuelle Pause. |
| SIM: RUFHALT, rot | Der bestehende Rufvorrang hat das Modell angehalten. |
| SIM: HALT / FORTSETZEN, gelb | Rufvorrang beendet; das Modell wartet auf ausdrückliches Fortsetzen. |
| SIM: FEHLER, rot | Das laufende Modell meldet einen simulierten Fehler. |

Die Simulatoranzeige beschreibt ausschließlich das virtuelle Modell. Die vorhandenen Befehle, die Einfrierfunktion bei Rufvorrang und der Ablauf von Notrufen bleiben erhalten.

## Installation

| Bestandteil im Paket | Version |
|---|---|
| Zentrale | V0.11.6 |
| Windows-Konfiguration | V0.11.5, unverändert |
| Fahrkorb und Maschinenraum | V0.11.4, unverändert |

Das Paket vollständig entpacken; der Ordner `_internal` gehört zur Windows-Anwendung. Zum späteren Aktualisieren per USB die Rolle **zentrale** wählen und die enthaltene Firmware flashen. Das normale Flashverfahren erhält die Konfiguration und den Telemetriepuffer. Die bereits im Rahmen dieses Updates angeschlossene Zentrale wurde aktualisiert.

Die gemeinsame Schaltfläche **Speichern + Neustart**, die WLAN-Diagnose und die bisherige Flackerkorrektur bleiben enthalten. Der SDK-Unterbau mit PSRAM-XIP, internen DMA-Puffern und der auf beide Prozessorkerne verteilten Verarbeitung wird beibehalten.

## Prüfung und Nachweise

`Pruefungen/Statusentscheidungen.json` dokumentiert 30 Prüfungen des tatsächlichen C++-Codes, darunter fehlende Quittierungen, veraltete Bestätigungen, WLAN-Ausfall, Service-/Prüfrufe und Simulatorhalt. `Vorschau/` enthält aus den realen Zeichenfunktionen erzeugte Beispielansichten; dies sind keine Fotos des Displays. Ein echter Notruf wurde für diese Anzeigeprüfung nicht ausgelöst.

Der abschließende Gerätebericht steht unter `Pruefungen/Hardware_Display.json`. Über **Status lesen** können die neuen Kurztexte unter `status_icons` und das Alter der letzten Telemetriequittierung abgefragt werden.

Während der Lastbeobachtung trat bei einer USB-Statusabfrage ein Timeout auf; nach Wiederverbinden wurde weitergelesen. Im abschließenden Durchlauf wurde eine solche Leseabfrage einmal wiederholt. Geräte-Laufzeit und Bildzähler liefen dabei weiter, die Telemetrie wurde bestätigt. Die Diagnose wiederholt ausschließlich Leseabfragen; Konfigurationsschreibvorgänge oder Rufbefehle werden nicht automatisch wiederholt.
