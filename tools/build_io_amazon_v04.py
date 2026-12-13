"""Regenerate the shared, checked V03 netlist for the selected Amazon packages."""
from pathlib import Path
ROOT=Path(__file__).absolute().parents[1]
s=(ROOT/'tools/build_io_perfboard.py').read_text(encoding='utf-8-sig')
replacements={
 'Kabellänge für den Tischversuch <=20 cm.':'Kabellänge für den Tischversuch 30 cm; I2C zunächst 100 kHz.',
 "ROOT/'output'/'io_lochraster_v03'":"ROOT/'output'/'amazon_ethernet_v04'/'io_detail'",
 'V0.3':'V0.4',"version='0.3'":"version='0.4'",'2026-12-11':'2026-12-12','11.12.2026':'12.12.2026',
 'FR4 160 x 100 mm, z.B. Reichelt UP 832EP':'FR4 220 x 100 mm, Amazon B07H3PQGRZ; Arbeitsfeld C01..C61 / R01..R37',
 'FR4, 160 x 100 mm, RM2,54, mindestens 61 x 37 einzelne Lötaugen, z.B. Reichelt UP832EP.':'FR4, 220 x 100 mm, RM2,54, 80 x 38 einzelne Lötaugen, Amazon B07H3PQGRZ. Davon wird das obere linke Arbeitsfeld 61 x 37 genutzt; rechts bleiben 19 Spalten und unten eine Reihe frei.',
 'mm=[160,100]':'mm=[220,100],full_grid=[80,38]',
 "'BZX79C6V8 / BZX55C6V8'":"'1N4736A 6V8 / 1 W DO-41'",
 "'NT 08, 8x SPST'":"'8x SPST DIP16, VooGenzek'",'NT08-DIP-Bank':'8-fach-DIP-Bank','NT08-Schalter':'DIP-Schalter',
 "'4,7 kOhm / >=0,5 W',(c,27),(c,32)":"'4,7 kOhm / 1 W',(c,27),(c,33)",
 'Axial, Anschlussabstand 12,70 mm.':'Axial, 11-mm-Koerper; Anschlussabstand 15,24 mm.',
 "(47,24),(48,24),'3V3','GND',info='Keramik RM2,54":"(47,24),(49,24),'3V3','GND',info='Keramik RM5,08",
 'Reset-Pull-up; 10,16-mm-Anschlussabstand.':'Reset-Pull-up; 1-W-Koerper stehend montieren, Rueckleiter isolieren; 10,16-mm-Padabstand.',
 'I2C-Pull-up. Einzeltest: bestücken.':'I2C-Pull-up, 1-W-Koerper stehend, Rueckleiter isolieren. Einzeltest: bestuecken.',
 '0,5-A-Sicherung im äußeren24-V-Abgang':'0,25-A-Sicherung im äußeren24-V-Abgang',
 'R9 4,7k / >=0,5 W':'R9 4,7k / 1 W',
 'Ausgänge des Versuchs insgesamt auf 50 mA je Kanal inklusive LED begrenzen.':'In diesem Plan ausschließlich die acht roten LED-Testlasten anschließen.',
 'Freenove_Systemanschluss_V03.pdf':'../Aufbauanleitung_ESP32S3_Ethernet_V04.pdf',
 'Im Zentralenbetrieb liefert der Traco-Regler3V3_PER an J7; im unabhängigen I/O-Einzeltest darf stattdessen der FNK+3V3-Ausgang verwendet werden. Diese Quellen niemals miteinander verbinden.':'Im Zentralenbetrieb und S3-Einzeltest liefert ausschließlich der FNK0091-Hilfsregler +3V3 (P15/P16) die 3V3_PER an J7. Nicht mit dem separaten 3,3-V-Ausgang des S3 an L01 verbinden. Versorgung erfolgt im V0.4-Aufbau über USB-5V / L20, nicht über die FNK-DC-Buchse oder die S-Klemme 5V0.',
 "'USB versorgt nur ESP32 und die 3,3-V-Logik. 24 V kommen separat an J9.'":"'24 V separat an J9. S3-Regler L01 nicht mit FNK +3V3 verbinden.'",
 "'S-Klemmen per Durchgangsmessung dem GPIO des gesteckten S3 zuordnen.'":"'FNK-Hilfsregler an USB-5V/L20 speisen; siehe Hauptanleitung V0.4.'",
 }
for a,b in replacements.items():
    assert a in s,a
    s=s.replace(a,b)
# The extracted Report class has its own literal footer date in the old source.
s=s.replace(".replace('ESP32-S3-Versuchsaufbau V0.1','I/O-Lochraster V0.4'))", ".replace('ESP32-S3-Versuchsaufbau V0.1','I/O-Lochraster V0.4').replace('11.12.2026','12.12.2026'))")
exec(compile(s,'build_io_amazon_v04_generated','exec'),{'__file__':str(ROOT/'tools/build_io_perfboard.py'),'__name__':'__main__'})
