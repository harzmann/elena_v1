# ELENA – native Hardwarequellen

© 2026 Jörg Harzmann. Siehe die nichtkommerziellen Nutzungsbedingungen im Repository-Stamm. Dritt-Footprints behalten ihre ursprüngliche Lizenz.

- `KiCad/Z`, `KiCad/S`, `KiCad/I`, `KiCad/M`: native KiCad-9-Dateien und projektlokale Symbolbibliotheken.
- `KiCad/NotrufV02.pretty`: mitgelieferte Landpatterns. Die Bibliothekstabellen verwenden relative Projektpfade.
- `engineering`: Schaltungsmodell, tatsächliche Platzierungen, Netzlisten, Padtabellen und Eingaben der Generatoren.
- [Prüf- und Routingstand](STATUS.md): maßgeblicher Entwicklungsstatus pro Baugruppe.

Die Generatoren unter `tools` sind Teil der Quellen. Ältere Laborexporte nutzen teilweise Windows-/Containerpfade ihrer ursprünglichen Entwicklungsumgebung. Die nativen KiCad-Dateien lassen sich unabhängig davon direkt öffnen. Für neue Bearbeitung mit KiCad 9 und der lokalen Bibliothek beginnen; ERC/DRC anschließend selbst neu ausführen.
