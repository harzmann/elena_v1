# Pi107f: W5500-Zeitlimitkorrektur, 4-MHz-Dauerlauf und Wiederanlauf

Copyright (c) 2026 Joerg Harzmann.

Status: Abgeschlossen; Dauer- und Wiederanlauftests bestanden. [Ergebnis und Grenzen](PI107F_W5500_FIX_QUALIFICATION.md).

Separates Ziel fahrkorb_s3_w5500_fix109, Version0.13.5-w5500-fix109. Gleicher Ersatz-Mini/W5500, Pi3-LAN und Hetzner-Pilotweg wie Pi107d2b; PCMA64/Protokoll4, Puffer21/17/22, Quellprioritaet5. Kein physisches Audio/AEC am Mini. RTC/SD-Pins werden nicht verwendet.

Korrektur: SEND_OK nach SEND vor rein zeitbedingter Fehlerrueckgabe auswerten. Echte PHY-/SPI-/ACK-Loeschfehler bleiben Fehler. Ein vorher unbestaetigter SEND muss vor einem neuen Frame abgeschlossen werden; alte SEND_OK-Bits duerfen das naechste Frame nicht bestaetigen. Keine blinde Paketwiederholung, keine Aenderung an Authentifizierung oder Sequenzpruefung.

Nachweis vor dem Dauerlauf: neun Selbsttests der gemeinsam mit dem Treiber verwendeten Abschlusslogik und realer30-s-Ruf mit einmaliger Aufgabenpause von2RTOS-Ticks. Erwartung: SEND_OK trotz Budgetueberschreitung korrekt akzeptiert, genau ein Paket zugestellt, kein Sendefehler und kein Audiofehlframe. Dieser absichtliche Eingriff wird getrennt von den natuerlichen Dauerlaufwerten erfasst.

Geplant:60s Linkstabilitaet, Regression30s, Smoke30s, P100,24x300s=7200s Referenzsequenz, P100,540s Einzelruf, echter Pi-OS-Neustart und Mini-Neustart im Leerlauf, P100,300s Nachlauf und abschliessenderP100. Die24Rufe sind getrennte300-s-Fenster und kein einzelner Zweistundenruf; identische Methodik zum Vergleichslauf Pi107d2b.

Erfassung: Sender-/Empfangs-/Wiedergabe-/RTP-Zaehler, lokale Header-Mitschnitte und Pilot-Header, Quell-/Pufferdiagnose, kontrollierte Clock-Offsets und Linux-Ressourcen. PHY-/SPI-/Netif-/TX-Ereignisse mit64-Bit-Mikrosekunden, dadurch kein71-Minuten-Wrap der Diagnose. Zusaetzlich unabhhaengiger Speicher fuer die ersten24Fehlerereignisse nach Betriebsbereitschaft, der durch Ueberlauf des128-Ereignisrings nicht ueberschrieben wird. Bereitschaftswechsel enthalten auch Initialisierungs- und Konfigurationsgueltigkeit. Bei einer erneuten Neuanmeldung werden erste PHY-Werte und Wiederholungslesungen sowie Netzwerkereignisse mit neuem HELLO abgeglichen. Ohne erneutes Auftreten bleibt der erste physische Ausloeser offen.

Bei realem Ruf/Anforderung hat diese Vorrang; nur eigene Pilot-Testgespraeche werden beendet. Vor Eingriffen und Deploy Herkunfts-/Artefaktpruefung, frische vollstaendige Mini-Sicherung. Nach Abschluss Original4MiB und alle3BINs ruecklesen/pruefen,112Pi-Dateien und Konfiguration pruefen, eigene Gegenstelle/Mitschnitte beenden. Fruehere Pi107d/Pi107d2b/Pi107e-Belege bleiben unveraendert.


Abgeschlossen: Dauerlauf und Wiederanlauf bestanden. [Ergebnis und Grenzen](PI107F_W5500_FIX_QUALIFICATION.md).
