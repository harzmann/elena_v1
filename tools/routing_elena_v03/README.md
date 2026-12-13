# ELENA Routinghilfen V03

© 2026 Jörg Harzmann · nichtkommerzielle Projektlizenz.

Arbeitswerkzeuge für KiCad 9 pcbnew mit Shapely 2.1, NumPy und Pillow im Container. Die finalen nativen KiCad-Dateien sind der maßgebliche, direkt editierbare Quellstand; diese Hilfen ersetzen keinen KiCad-Router und keine Herstellerprüfung.

Erwartete Arbeitsstruktur: `/work/Z3/Z_Layout_V02.kicad_pcb`, gleichnamige PRO/DRU/SCH, `/work/Z3/DRC_work.json` aus `kicad-cli pcb drc --format json --schematic-parity`, sowie `/work/design_rules_v02.json` aus `hardware/elena_v02/engineering`. Die Skripte wurden als Entwicklungsschritte auf wechselnden Zwischenständen benutzt. UUID-gebundene Reparaturen nicht auf den fertigen Stand erneut anwenden. Vor jedem Eingriff eine Kopie anlegen und danach native DRC einschließlich Parität durchführen.

`route_residual_v03.py Z` sucht konservativ geometrisch freie Verbindungen. `rip_z_residual.py NETZNAME` erlaubt begrenztes Verlegen vorhandener Signalstrecken; neue Lücken müssen anschließend geschlossen werden. `clean_drc_copper_v03.py Z` entfernt nur im aktuellen Report bezeichnete unbenutzte oder konfliktbehaftete Kupferelemente; danach können weitere Prüf-/Routingdurchläufe nötig sein. Keine Regelabschaltung erfolgt. Die zwei Brückenskripte und `repair_z_slivers.py` halten gezielte manuelle Geometrieänderungen fest.
