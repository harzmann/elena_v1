# Drittanbieter und Quellen

Die eigenen ELENA-Materialien unterliegen [LICENSE](LICENSE). Bereits vorhandene Lizenzen fremder Bestandteile bleiben vollständig erhalten.

- **Three.js r128 / OrbitControls:** MIT; Copyright der Three.js-Autoren. Mitgelieferter Lizenztext in `LICENSES/ThreeJS_MIT.txt`; unveränderte Bibliotheken unter den jeweiligen `assets`-Verzeichnissen. Eingebettete Kopien in den Offline-HTML-Dateien behalten denselben Lizenzstatus.
- **KiCad-Footprints:** Copyright KiCad Community; CC BY-SA 4.0 mit KiCad-Ausnahme für elektronische Designs und erzeugte Dateien. Bibliotheksableitungen unter `hardware/elena_v02/KiCad/NotrufV02.pretty` behalten diese Lizenz. Lizenztext und Ausnahme in `LICENSES/KiCad_Libraries.txt`. Elektronische Entwürfe und Dokumente werden dadurch nicht pauschal als KiCad-Bibliothek umgedeutet.
- **Pico-/RP2040-Simulator:** Die Hinweise unter `simulator_rp2040/licenses` gelten insbesondere für Raspberry Pi Pico SDK, TinyUSB, FatFs und weitere dort benannte Komponenten. Das Vendor-Verzeichnis behält seine eigenen Copyright- und Lizenztexte.
- **Weitere Softwareabhängigkeiten:** Bestehende SPDX-, Copyright- und Lizenzvermerke in den Firmware-/PC-Quellen sind maßgeblich; Paketabhängigkeiten werden über die jeweiligen Build-Dateien bezogen.
- **Gehäuse- und Bauteilreferenzen:** [BOPLA CombiNorm Control](https://www.bopla.de/gehaeusetechnik/combinorm-control), [WIZ850io-Herstellerdokumentation](https://docs.wiznet.io/Product/ioModule/WIZ850io). Herstellerzeichnungen werden nur als Referenz verlinkt. Die aktuellen USB-C-/RJ45-Visualisierungen sind eigene parametrische Rekonstruktionen; fremde CAD-Meshes ohne geklärte Weitergaberechte wurden nicht in den öffentlichen Quellenstand übernommen.
- **ELENA-Logo:** Vom Auftraggeber benanntes Logo; Herkunft und Freistellungs-/Druckvarianten sind unter `output/elena_v02/Logo` dokumentiert. Das fremde Gestaltungselement wird nicht als eigener Bibliothekscode ausgegeben.

Die kommerziellen Beschränkungen der ELENA-Lizenz gelten ausschließlich im Umfang der Rechte an den eigenen ELENA-Materialien. Sie verändern keine MIT-, BSD-, Apache- oder sonstigen Drittlizenzen.

## BoTouch-Sprechstelle S-V01

Die zusätzlichen KiCad-Landpatterns sind in hardware/elena_sprechstelle_v01/engineering/Footprint_Lizenzen.json einzeln zugeordnet. KiCad-Ableitungen behalten CC-BY-SA-4.0 mit KiCad-Bibliotheksausnahme. Die Mikrofon-Ringgeometrie, Halter, Bearbeitungszeichnungen und Gehäuserekonstruktion sind eigene ELENA-Entwürfe. Originale BOPLA-/Bauteil-Datenblätter werden verlinkt; ihre Rechte bleiben beim jeweiligen Hersteller. Der eigenständige Sprechstellen-Viewer enthält Three.js/OrbitControls unter MIT; der vollständige Lizenztext ist im HTML und unter LICENSES/ThreeJS_MIT.txt enthalten.

## COP-Sprechstellen COP-V01

Die Landmusterherkunft wird in hardware/elena_cop_v01/engineering/Footprint_Lizenzen.json und Padzuordnung.csv zugeordnet. Ableitungen aus KiCad behalten CC-BY-SA-4.0 mit KiCad-Bibliotheksausnahme. Die rekonstruierten VOS618A-/MSD1048H-Landmuster, Testflächen, mechanischen Halter, Geometrien und Modelle sind eigene Entwürfe. Hersteller-PDFs/CAD werden nicht mitveröffentlicht. 2N und Modellbezeichnungen dienen nur zur Beschreibung des angestrebten Einbaus; proprietäre Firmware, Ansagen und Servicetools wurden nicht übernommen. Die Viewer enthalten Three.js/OrbitControls unter MIT mit vollständigem Text im HTML und LICENSES/ThreeJS_MIT.txt. Das Verbot kommerzieller Nutzung eigener ELENA-Bestandteile beschränkt keine gesonderten Rechte an diesen Drittbestandteilen.

## Webzentrale und Pico V1.5

Die Softwarekomponenten der Webzentrale sind unter [webzentrale/THIRD_PARTY.md](webzentrale/THIRD_PARTY.md) aufgeführt; die aufgelösten Versionen stehen in den Lock-Dateien. Für die WLAN-Anbindung gelten zusätzlich die mitgelieferten CYW43-, lwIP- und mbedTLS-Hinweise unter [simulator_rp2040/licenses](simulator_rp2040/licenses/). Die nichtkommerziellen Bedingungen eigener ELENA-Materialien ändern diese Fremdlizenzen nicht.

## Schrift der PDF-Kundenberichte

Die PDF-Kundenberichte betten die mit ReportLab gelieferte Schrift Bitstream Vera ein. Der folgende vollständige Lizenzhinweis liegt auch unter `LICENSES/Bitstream_Vera.txt` und ist in den Metadaten der erzeugten Berichte enthalten. Die Projektlizenz schränkt diese Schriftlizenz nicht ein.

Bitstream Vera Fonts Copyright

The fonts have a generous copyright, allowing derivative works (as
long as "Bitstream" or "Vera" are not in the names), and full
redistribution (so long as they are not *sold* by themselves). They
can be be bundled, redistributed and sold with any software.

The fonts are distributed under the following copyright:

Copyright
=========

Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Bitstream
Vera is a trademark of Bitstream, Inc.

Permission is hereby granted, free of charge, to any person obtaining
a copy of the fonts accompanying this license ("Fonts") and associated
documentation files (the "Font Software"), to reproduce and distribute
the Font Software, including without limitation the rights to use,
copy, merge, publish, distribute, and/or sell copies of the Font
Software, and to permit persons to whom the Font Software is furnished
to do so, subject to the following conditions:

The above copyright and trademark notices and this permission notice
shall be included in all copies of one or more of the Font Software
typefaces.

The Font Software may be modified, altered, or added to, and in
particular the designs of glyphs or characters in the Fonts may be
modified and additional glyphs or characters may be added to the
Fonts, only if the fonts are renamed to names not containing either
the words "Bitstream" or the word "Vera".

This License becomes null and void to the extent applicable to Fonts
or Font Software that has been modified and is distributed under the
"Bitstream Vera" names.

The Font Software may be sold as part of a larger software package but
no copy of one or more of the Font Software typefaces may be sold by
itself.

THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL
BITSTREAM OR THE GNOME FOUNDATION BE LIABLE FOR ANY CLAIM, DAMAGES OR
OTHER LIABILITY, INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL,
OR CONSEQUENTIAL DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF THE USE OR INABILITY TO USE THE FONT
SOFTWARE OR FROM OTHER DEALINGS IN THE FONT SOFTWARE.

Except as contained in this notice, the names of Gnome, the Gnome
Foundation, and Bitstream Inc., shall not be used in advertising or
otherwise to promote the sale, use or other dealings in this Font
Software without prior written authorization from the Gnome Foundation
or Bitstream Inc., respectively. For further information, contact:
fonts at gnome dot org.
