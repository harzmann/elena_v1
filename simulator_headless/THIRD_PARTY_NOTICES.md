# Softwarehinweise

Copyright © 2026 Jörg Harzmann. Die eigenen ELENA-Quellen unterliegen der beiliegenden LICENSE.

Die React-Oberfläche verwendet React und React DOM unter MIT. Die vollständigen
beizubehaltenden Lizenztexte liegen in frontend/THIRD_PARTY_LICENSES.txt. Die Bedingungen für
eigene ELENA-Bestandteile ändern diese Drittlizenzen nicht.

Die Protokolladapter und Referenzemulatoren sind eigenständige Implementierungen.
Es werden keine fremde Steuerungsfirmware, Herstellerhandbücher, EDS-/DCF-Dateien,
Normdokumente, Herstellerabbildungen oder daraus übernommene Quelltextmodule ausgeliefert.

Der optionale serielle Empfang benötigt das systemseitig installierte pySerial
(BSD-3-Clause, https://github.com/pyserial/pyserial). Es wird über das Betriebssystem
bezogen und nicht als kopierte Bibliothek in diesem Quellpaket ausgeliefert.
Der Sniffer ist eine eigenständige Python-/React-Implementierung, deren
Funktionsauswahl sich an diSerial (https://github.com/dsdtech-official/diSerial,
Apache-2.0) orientiert. Es wurde kein diSerial-Quellcode übernommen.

Das separate private Pi-Image enthält den GPL-2-Treiber rtl8188eus aus
https://github.com/gglluukk/rtl8188eus (fixierter Quellstand siehe
`/usr/share/elena-image/wifi-drivers.json`). Vollständige Quellen einschließlich
einer gekennzeichneten Kernel-Kompatibilitätsanpassung und GPL-2-Lizenz befinden
sich unter `/usr/src/elena-lm816`; das ursprüngliche Archiv liegt ebenfalls im
Image. Der Treiber gehört nicht zum allgemeinen Headless-Quell-ZIP. Die übrigen
Kernelmodule und Firmware behalten die Lizenzhinweise der Betriebssystempakete.
