"""Reproducible planning documents; no firmware or physical test is implied."""
from pathlib import Path
import ast, json, math
from html import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor as HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.enums import TA_LEFT

ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output'/'esp32s3_versuchsaufbau_v01'
OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,1131
NAVY='#203E52'; BLUE='#19789B'; GREEN='#228565'; ORANGE='#C78029'
INK='#253C49'; MUTED='#586E7A'; BORDER='#B8CBD5'; PALE='#EDF4F7'; LIGHT='#F6F9FB'
for n,f in [('Customer','arial.ttf'),('CustomerBold','arialbd.ttf')]:
    pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f))
# Reuse the drawing primitive without executing the older document generator.
tree=ast.parse((ROOT/'tools/draw_customer_concept.py').read_text(encoding='utf-8-sig'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Scene'],type_ignores=[]),'Scene','exec'))

def item(ref,qty,name,shop,url,price,currency,stock,note=''):
    return dict(ref=ref,qty=qty,name=name,shop=shop,url=url,price=price,currency=currency,stock=stock,note=note)
BOM=[
 item('U1-U3',3,'Waveshare ESP32-S3-Nano-M, SKU 26752','Berrybase','https://www.berrybase.de/waveshare-esp32-s3-nano-entwicklungsboard-wifi-bluetooth-8mb-psram-16mb-flash-mit-header',11.90,'EUR','100+; sofort verfügbar','16 MB Flash / 8 MB PSRAM; mit Stiftleisten'),
 item('NET1',1,'W5500 SPI Ethernet, MO-W5500','Berrybase','https://www.berrybase.de/w5500-spi-ethernet-modul',9.90,'EUR','100+; sofort verfügbar','3,3 V; nur Zentrale'),
 item('SW1',1,'Waveshare Gigabit-Switch-5P, SKU 22496','Raspberrypi.dk','https://raspberrypi.dk/en/product/waveshare-industrial-5p-gigabit-ethernet-switch/',33.31,'EUR','10 Stück','Shopbrutto DK (25%); Versorgung hier 24 V'),
 item('PSE1/2',2,'ADI DEMO-ADIN1100D2Z','DigiKey','https://www.digikey.de/en/products/detail/analog-devices-inc/DEMO-ADIN1100D2Z/24614748',342.83,'EUR','Angebot: 50 Stück','Netto 288,09 EUR; inkl. 19% gerechnet; autonome SPoE-Speisung'),
 item('PD1/2',2,'ADI EVAL-CN0575-RPIZ','DigiKey','https://www.digikey.de/en/products/detail/analog-devices-inc/EVAL-CN0575-RPIZ/19203380',124.69,'EUR','Angebot: 2 Stück','Netto 104,78 EUR; inkl. 19% gerechnet; knapper Bestand'),
 item('MIC1/2',2,'INMP441 I2S-Mikrofon, GY-INMP441','Berrybase','https://www.berrybase.de/inmp441-mems-omnidirektionales-mikrofonmodul-i2s-interface',3.10,'EUR','100+; sofort verfügbar','3,3 V, linker I2S-Kanal'),
 item('AMP1/2',2,'MAX98357A I2S-Verstärkermodul, Comfort','ChipGlobe','https://chipglobe.shop/produkte/max98357a-i2s-verstaerker-modul-3w-class-d/',3.90,'EUR','Bestellbar, Menge bis 50 wählbar','Kein numerischer Lagerbestand ausgewiesen'),
 item('LS1/2',2,'Visaton FRS 5-8, 8 Ohm / 5 W, MPN 2231','Reichelt','https://www.reichelt.de/de/de/shop/produkt/breitbandlautsprecher_fr_s5_5_w_8_ohm-38467',10.70,'EUR','Ab Lager, 1-2 Werktage','Lautstärke im Versuch auf ca. 1 W begrenzen'),
 item('CODEC1',1,'Teensy 4 Audio Shield Rev D, DEV-15845','SparkFun','https://www.sparkfun.com/teensy-4-audio-shield-rev-d.html',9.80,'USD','In stock','Nur SGTL5000-Platine, kein Teensy; US-Preis ohne EU-Abgaben'),
 item('MODEM1',1,'Waveshare SIM7600E-H 4G HAT, SKU 14952','Welectron','https://www.welectron.com/Waveshare-14952-SIM7600E-H-4G-HAT',99.00,'EUR','Ab Lager, knapper Bestand','EU-Ausführung; Antennen/Lieferumfang beim Artikel prüfen'),
 item('TF1/2',2,'Bourns LM-NP-1001-B1L, 600:600 Ohm','RS','https://de.rs-online.com/web/p/audio-transformatoren/1740620',2.63,'EUR','119 versandfertig von anderem Standort','Audioübertrager; 300 Hz bis 3,4 kHz Sprachpfad'),
 item('PS1',1,'Mean Well GST120A24-P1M, 24 V / 5 A','TME','https://www.tme.eu/de/details/gst120a24-p1m/desktop-netzteile/mean-well/',44.33,'EUR','Angebot: 1132 Stück','Externes Tischnetzteil, 5,5/2,5-mm-Stecker; Netzkabel extra'),
 item('DC1',1,'Mean Well DDR-30G-5, 5 V / 6 A','TME','https://www.tme.eu/de/details/ddr-30g-5/dc-dc-wandler/mean-well/',28.84,'EUR','Angebot: 196 Stück','24 V auf 5 V, isolierter DIN-Wandler'),
 item('DC2',1,'Traco TSR 1-2433, 3,3 V / 1 A','Reichelt','https://www.reichelt.de/de/de/shop/produkt/dc_dc-wandler_tsr-1_1_w_3_3_v_1000_ma_sil_to-220-116849',6.85,'EUR','Ab Lager','Versorgt zentrale Peripherie aus geschalteten 5 V'),
 item('IC1/2',2,'Microchip MCP23017-E/SP, DIP-28','Reichelt','https://www.reichelt.de/de/de/shop/produkt/i_o-erweiterung_16bit_1_8_-_5v_seriell_i2c_dip-28-140074',2.15,'EUR','Ab Lager, 1-2 Werktage','IC1 Zentrale 0x20; IC2 I/O-Karte 0x21'),
 item('OP1/2',2,'Lite-On LTV-847, Vierfach-Optokoppler DIP-16','Reichelt','https://www.reichelt.de/de/de/shop/produkt/4-fach_optokoppler_5kv_35v_50ma_50-600_dip-16-76176',0.46,'EUR','Ab Lager, 1-2 Werktage','Acht 24-V-Eingänge; benannter Hersteller statt unbestimmtem Ersatz'),
 item('IC3',1,'ST ULN2803A, DIP-18','Reichelt','https://www.reichelt.de/de/de/shop/produkt/eight-darlington-trans-arrays_npn_50_v_0_5_a_dip-18-217365',1.72,'EUR','Ab Lager, 1-2 Werktage','Acht Low-Side-Ausgänge; Versuchsgrenze 50 mA/Kanal inklusive Test-LED'),
]
REUSE=[
 ('1','Waveshare Pico-OLED-1.3 / SH1107','SPI-Werkseinstellung beibehalten; direkt an der OLED-Pico-Leiste abgreifen.'),
 ('1','Vorhandenes 5-V-SPI-microSD-Modul + SDHC','Eigener SPI-Bus; 3,3-V-Signale. Bestätigte 5-V-Modulvariante aus Tiny verwenden.'),
 ('1','DS3231-RTC mit Pufferbatterie','3,3-V-Versorgung und Pull-ups; vorhandene Ladebeschaltung bei CR2032 deaktivieren.'),
 ('nach Bestand','Jumper, USB-Netzteil, Testmittel','Nur passende Kabel weiterverwenden; Nano benötigt USB-C-Datenkabel.'),
 ('nicht bestücken','Pico H, Pico-To-HAT, MAX3232','Für andere Tests aufbewahren. Nicht parallel an OLED/SD anschließen; keine RS-232 am Modem-UART.')]
CENTRAL=[
 ('SPI2 SCK','48 / D13','W5500 SCK + OLED CLK (Pico-Steckkontakt 14)'),
 ('SPI2 MOSI','38 / D11','W5500 MOSI + OLED DIN (Kontakt 15)'),
 ('SPI2 MISO','47 / D12','W5500 MISO; OLED hat keinen Rückkanal'),
 ('W5500 CS / IRQ','21 / D10; 18 / D9','CS / INT; RST über IC1 GPA3'),
 ('SD SPI3','11 / A4; 12 / A5','SCK / MOSI des vorhandenen SD-Moduls'),
 ('SD SPI3','13 / A6; 14 / A7','MISO / CS; VCC = 5V_LOGIC, GND gemeinsam'),
 ('I2C','7 / D4; 8 / D5','SDA / SCL: RTC 0x68, Codec 0x0A, IC1 0x20, IC2 0x21'),
 ('I2S0 Takte','5 / D2; 6 / D3','BCLK -> Codec Pad 21; LRCLK -> Pad 20'),
 ('I2S0 Daten','9 / D6; 10 / D7','TX -> Codec DIN Pad 7; RX <- Codec DOUT Pad 8'),
 ('I2S0 MCLK','4 / A3','-> Codec MCLK Pad 23; 12,288 MHz bei 48 kHz'),
 ('Modem UART','43 / D1; 44 / D0','TX -> HAT Pin8 (Modem RXD); RX <- HAT Pin10 (Modem TXD); 3,3-V-TTL'),
 ('Reserviert','1 / A0; 2 / A1; 17 / D8','Keine Verdrahtung; später Diagnose / Watchdog'),
 ('Nicht verwenden','3 / A2; AREF','GPIO3 / GPIO46 sind Boot-Konfigurationspins')]
STATION=[
 ('48 / D13','CN0575 Pin 23','SCLK'),('38 / D11','CN0575 Pin 19','MOSI'),
 ('47 / D12','CN0575 Pin 21','MISO'),('21 / D10','CN0575 Pin 24','CS0'),
 ('18 / D9','CN0575 Pin 22','IRQ / BCM25'),('17 / D8','CN0575 Pin 13','RESET / BCM27; JP9 verbinden'),
 ('3V3 OUT','CN0575 Pin 1 + Mikrofon VDD','3,3 V kommt vom Nano, nicht vom CN0575'),
 ('VUSB über J_RUN','CN0575 Pin 2','Isolierter 5-V-Ausgang des PD; auch Verstärker versorgen'),
 ('GND','CN0575 Pin 6; MIC/AMP GND','Nur lokale Stationsmasse'),
 ('5 / D2','INMP441 SCK + MAX98357A BCLK','Gemeinsamer I2S-Bittakt'),
 ('6 / D3','INMP441 WS + MAX98357A LRC','Gemeinsamer I2S-Frame-Takt'),
 ('10 / D7','INMP441 SD','Mikrofondaten zum ESP; L/R des Mikrofons -> GND'),
 ('9 / D6','MAX98357A DIN','Wiedergabe vom ESP; L/R-Slots identisch'),
 ('11 / A4','MAX98357A SD über 1 kOhm','100 kOhm SD -> GND: beim Start stumm; GAIN offen'),
 ('4 / A3','Taster -> GND','10 kOhm nach 3V3 + 100 nF nach GND'),
 ('1 / A0; 2 / A1','Gelbe LED / grüne LED','Je GPIO -> 1 kOhm -> LED-Anode; Kathode -> GND'),
 ('AMP OUT+ / OUT-','Lautsprecher + / -','Brückenausgang: keine der Lautsprecheradern an GND')]
MCP=[
 ('Versorgung','Pin 9 = 3V3_PER; Pin 10 = GND; 100 nF direkt am IC'),
 ('Bus','Pin 13 SDA -> GPIO7; Pin 12 SCL -> GPIO8'),
 ('Adresse IC1','A0 Pin15, A1 Pin16, A2 Pin17 -> GND: 0x20'),
 ('Adresse IC2','A0 Pin15 -> 3V3_PER; A1 Pin16, A2 Pin17 -> GND: 0x21'),
 ('Reset beide','Pin18 /RESET mit 10 kOhm nach 3V3_PER; Pins11/14 NC, INT19/20 frei'),
 ('IC1 GPA0 / Pin21','OLED CS -> Pico-OLED-Kontakt12'),
 ('IC1 GPA1 / Pin22','OLED D/C -> Kontakt11'),
 ('IC1 GPA2 / Pin23','OLED RESET -> Kontakt16'),
 ('IC1 GPA3 / Pin24','W5500 RST'),
 ('IC1 GPB0 / Pin1','OLED KEY0 -> Kontakt20; Eingang mit Pull-up'),
 ('IC1 GPB1 / Pin2','OLED KEY1 -> Kontakt22; Eingang mit Pull-up'),
 ('OLED Versorgung','OLED Kontakt36 -> 3V3_PER; Kontakt38 -> GND'),
 ('Pull-ups','10 kOhm: OLED CS, W5500 CS/RST, SD CS nach passender 3V3-Schiene')]
EXTRA=[
 ('2','Taster Schließer, 2 gelbe und 2 grüne LEDs','Sprechstellen; je LED 1 kOhm Vorwiderstand'),
 ('4','Lochrasterplatinen, IC-Sockel, Abstandshalter','Zentrale, 2 Sprechstellen, aufsteckbare I/O-Karte'),
 ('1 Satz','2x5-polige Stapelleiste + passende Buchse','2,54 mm, mechanisch codieren; I/O-Stecker J_IO'),
 ('8 / 8','1,2 kOhm 1 W / 1N4148','Eingangsstrombegrenzung / antiparalleler Verpolschutz'),
 ('8 / 8','BZX55C6V8 / gelbe LED, ca. 2 V','Eingangsschwelle / Anzeige direkt im Eingangsstrompfad'),
 ('8 / 8','Rote LED / 4,7 kOhm 0,5 W','Ausgangsanzeige aus 24 V, je Ausgang ca. 4,5 mA'),
 ('8','Kippschalter EIN/AUS oder Schließertaster','Lokaler Test: +24V_IO -> Schalter -> DIx'),
 ('8 / 8','10 kOhm / 100 kOhm für I/O','Eingangs-Pull-ups / Ausgangs-Pull-downs'),
 ('1 / 1','Trimmer 1 kOhm / 10 kOhm linear','Audiopegel TF1 / TF2'),
 ('1 je','22 kOhm; 4,7 uF und 1 uF Folie','Modem-Audioanpassung, ungepolte Kondensatoren'),
 ('ca. 20','100 nF Keramik','Entkopplung, Eingangsentprellung; plus 3x100 uF, 1x1000 uF / >=10 V'),
 ('1 Satz','1-kOhm-, 10-kOhm- und 4,7-kOhm-Widerstände','Audio, LEDs, Reset, CS; I2C-Pull-ups nur nach Messung ergänzen'),
 ('1 je','3,5-mm-TRS- und TRRS-Stecker mit Löt-/Schraubanschlüssen','Codec Kopfhörer und Modem Headset; Kontakte ausmessen'),
 ('2 x 5 m','100% Kupfer CAT5e U/UTP, AWG24','Je Kabel ein verdrilltes Aderpaar für SPE; kein CCA'),
 ('1','RJ45-Patchkabel zusätzlich','Zwei Patchkabel sind im PSE-Kit enthalten: insgesamt 3 benötigt'),
 ('2','USB-C-Datenkabel','Flashen / Konfiguration; Nano VUSB-Einspeisung beachten'),
 ('1 Satz','DC-Klemmen, 0,75-mm²-Leitung, DC-Schalter, Sicherungshalter','Kein Modemstrom über Breadboard/Dupont; 5,5/2,5-mm-Buchse >=5 A'),
 ('1 Satz','DC-Sicherungen','Haupt 5 A; PSE je1 A; DDR2 A; Switch0,5 A; I/O1 A; 5-V-Modem3 A; Logik1 A'),
 ('1','C13-Netzkabel','Zum externen GST-Netzteil; kein offener 230-V-Aufbau'),
 ('3','2-polige Jumper + Stiftleiste J_RUN','Umschalten externe 5 V / USB; niemals unter Spannung stecken')]
TECH=[
 ('Waveshare ESP32-S3-Nano: Pinbelegung und Schaltplan','https://docs.waveshare.com/ESP32-S3-Nano'),
 ('Nano-Schaltplan: GPIO-Zuordnung und USB-Versorgung','https://files.waveshare.com/wiki/ESP32-S3-Nano/ESP32-S3-Nano-Schematic.pdf'),
 ('ADI CN0575: Aufbau, Versorgung und Jumper','https://analogdevicesinc.github.io/system-level/solutions/reference-designs/eval-cn0575-rpiz/'),
 ('CN0575 Datenblatt','https://www.farnell.com/datasheets/3961693.pdf'),
 ('CN0575 IRQ/Reset: ADI Raspberry-Pi-Overlay','https://github.com/analogdevicesinc/linux/blob/rpi-5.10.y/arch/arm/boot/dts/overlays/rpi-cn0575-overlay.dts'),
 ('DEMO-ADIN1100D2Z: UG-2230, PSE-Einstellungen','https://www.mouser.com/pdfDocs/demo-adin1100d2z.pdf'),
 ('SGTL5000 Audio Shield: Anschlüsse, Warnung zu HP_VGND','https://www.pjrc.com/store/teensy3_audio.html'),
 ('Waveshare SIM7600E-H Handbuch','https://files.waveshare.com/upload/6/6d/SIM7600E-H-4G-HAT-Manual-EN.pdf'),
 ('SIM7600 HAT-Familie: Schaltplan Rev02; Revision am E-H prüfen','https://files.waveshare.com/upload/6/63/SIM7600G-H-4G-HAT-schematic.pdf'),
 ('Bourns LM-NP/LP Audioübertrager: Wicklungen und Pinzählung','https://www.bourns.com/docs/product-datasheets/lmnplp.pdf'),
 ('ESP-SR: Audio Front End / AEC','https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/audio_front_end/README.html'),
 ('Microchip MCP23017: DIP-28-Pinbelegung','https://ww1.microchip.com/downloads/en/DeviceDoc/21952a.pdf'),
 ('ST ULN2803A: Kennwerte und Pinbelegung','https://www.st.com/resource/en/datasheet/uln2803a.pdf'),
 ('Lite-On LTV-847: Datenblatt','https://cdn-reichelt.de/documents/datenblatt/A200/LTV827-LTV847_LIT.pdf')]

def title(s,t,sub,n):
    s.text(35,47,t,30,NAVY,True);s.text(35,79,sub,17,MUTED)
    s.line([(35,100),(1565,100)],BORDER,1)
    s.text(35,1110,'Versuchsaufbau V0.1 | 11.12.2026 | Planung, noch kein erprobtes Notrufgerät',13,MUTED)
    s.text(1565,1110,f'Blatt {n}/5',13,MUTED,False,'end')

def overview():
    s=Scene();title(s,'Drei ESP32-S3, zwei echte Zweidraht-Sprechstellen','Jede Sprechstelle erhält Daten und Energie über genau ein eigenes verdrilltes Aderpaar.',1)
    s.parent(35,140,270,440,'VERSORGUNG')
    s.block(55,215,230,75,'GST120A24-P1M',['Extern: 230 V -> 24 V / 5 A'],ORANGE)
    s.block(55,345,230,75,'DDR-30G-5',['24 V -> 5 V / 6 A'],ORANGE)
    s.lines(55,472,['24 V: beide PSE + Switch','5 V: Modem + Zentrale','I/O-Lasten: eigener Abgang'],17,28)
    s.pair([(170,290),(170,345)],ORANGE)
    s.parent(345,140,880,440,'ZENTRALE IM MASCHINENRAUM','1x ESP32-S3-Nano-M; keine Linux-Platine')
    s.block(365,225,230,90,'ESP32-S3 + W5500',['USB-Konfiguration','OLED / SD / RTC aus Tiny'])
    s.block(655,215,240,70,'5-Port-Switch',['Port1: W5500; Port2/3: PSE'])
    s.block(655,345,240,90,'2x ADIN1100D2Z',['RJ45 -> 10BASE-T1L','SPoE-Speisung (PSE)'])
    s.block(965,225,240,80,'4G SIM7600E-H',['VoLTE + Sprach-SIM'], '#78629C')
    s.block(965,360,240,70,'SGTL5000 + 2 TF',['I2S <-> Modem-Audio'],GREEN)
    s.line([(595,255),(655,255)],BLUE,3)
    s.line([(775,285),(775,345)],BLUE,3)
    s.line([(595,295),(615,295),(615,465),(945,465),(945,395),(965,395)],GREEN,3)
    s.line([(1085,360),(1085,305)],GREEN,3)
    s.line([(595,240),(620,240),(620,190),(1085,190),(1085,225)],BLUE,2)
    s.parent(1260,140,305,440,'I/O-AUFSTECKKARTE')
    s.lines(1280,222,['MCP23017, 0x21','2x LTV-847: 8 Eingänge','ULN2803A: 8 Ausgänge','24-V-Schaltzustände','Ausgänge: gegen 0 V','50 mA je Kanal im Versuch'],18,37)
    s.block(1280,480,265,60,'J_IO: 2x5 Kontakte',['I2C + Versorgung'])
    s.line([(1225,510),(1280,510)],BLUE,4)
    for x,label in [(35,'FAHRKORB'),(855,'MASCHINENRAUM')]:
        s.parent(x,740,710,305,label,'Jeweils 1x ESP32-S3-Nano-M; identischer Aufbau')
        s.block(x+20,815,205,85,'CN0575 / PD',['Zweidraht -> SPI','isolierter 5-V-Ausgang'])
        s.block(x+265,815,180,85,'ESP32-S3',['Audio + Taster + LEDs'])
        s.block(x+485,815,205,85,'INMP441 + MAX98357A',['Mikrofon + Verstärker'],GREEN)
        s.block(x+265,950,425,65,'8-Ohm-Lautsprecher + Taster + 2 LEDs',None,GREEN)
        s.line([(x+225,855),(x+265,855)],BLUE,3)
        s.line([(x+445,855),(x+485,855)],GREEN,3)
        s.line([(x+585,900),(x+585,950)],GREEN,3)
        s.pair([(x+120,900),(x+120,925),(x+355,925),(x+355,900)],ORANGE)
        s.pair([(x+355,925),(x+585,925),(x+585,900)],ORANGE)
    s.pair([(715,435),(715,640),(20,640),(20,855),(55,855)])
    s.pair([(835,435),(835,670),(840,670),(840,855),(875,855)])
    s.text(170,621,'Kabel K1: 2 Adern, Daten + Strom',20,BLUE,True)
    s.text(995,651,'Kabel K2: 2 Adern, Daten + Strom',20,BLUE,True)
    s.text(55,711,'Keine zusätzliche 0-V- oder Versorgungsader zu den Sprechstellen.',18,NAVY,True)
    return s

def central_drawing():
    s=Scene();title(s,'Zentrale: Busse und konkrete Anschlüsse','Alle GPIO-Zahlen sind native ESP32-S3-GPIOs. D/A-Bezeichnungen gelten nur für das gewählte Waveshare-Nano.',2)
    s.parent(35,140,420,870,'ESP32-S3-NANO-M')
    blocks=[(190,'SPI2: Netzwerk + OLED',['SCK 48 / MOSI 38 / MISO 47','W5500 CS21 / IRQ18']),
            (330,'SPI3: SD separat',['SCK11 / MOSI12','MISO13 / CS14']),
            (495,'I2C: vier Adressen',['SDA7 / SCL8','RTC68 / Codec0A / IC1:20 / IC2:21']),
            (660,'I2S0: Codec',['BCLK5 / LRCLK6 / MCLK4','TX9 / RX10']),
            (825,'UART: 4G-Modem',['TX43 -> Modem RXD','RX44 <- Modem TXD'])]
    for y,t,sub in blocks:s.block(55,y,380,110,t,sub)
    s.parent(565,140,1000,225,'SPI-TEILNEHMER')
    s.block(585,210,270,110,'W5500, 3V3_PER',['CS21 / IRQ18','RST = IC1 GPA3'])
    s.block(900,210,300,110,'Tiny OLED SH1107',['CLK48 / DIN38','CS/DC/RST über IC1'])
    s.block(1250,210,295,110,'Tiny SD, VCC=5 V',['Eigener SPI3-Bus','MISO-Pegel <=3,3 V prüfen'])
    s.line([(435,220),(520,220),(520,250),(585,250)],BLUE,3)
    s.line([(855,250),(900,250)],BLUE,3)
    s.line([(435,385),(1230,385),(1230,265),(1250,265)],BLUE,3)
    s.parent(565,425,1000,200,'I2C: 3,3-V-PULL-UPS')
    for x,t,sub in [(585,'DS3231','0x68, 3V3_PER'),(825,'MCP23017 IC1','0x20: OLED / Reset'),(1065,'MCP23017 IC2','0x21: I/O-Karte'),(1305,'SGTL5000','0x0A: Codec')]:s.block(x,495,220,90,t,sub)
    s.line([(435,550),(565,550)],BLUE,3)
    s.parent(565,675,1000,220,'SPRACHPFAD')
    s.block(585,750,340,100,'Teensy Audio Shield Rev D',['3V3_PER; kein Teensy notwendig','DIN7 / DOUT8 / MCLK23 / BCLK21 / LR20'],GREEN)
    s.block(1045,750,500,100,'SIM7600E-H HAT',['Analoge Audioanpassung: Zeichnung Blatt 5','UART und Modem-Versorgung separat'],GREEN)
    s.line([(435,715),(540,715),(540,800),(585,800)],GREEN,3)
    s.line([(925,800),(1045,800)],GREEN,3)
    s.line([(435,880),(1010,880),(1010,830),(1045,830)],BLUE,2)
    s.lines(585,950,['5V_LOGIC -> Nano VUSB + SD + Traco TSR 1-2433 -> 3V3_PER.',
                         'Nano 3V3 OUT bleibt in der Zentrale unverbunden; Reglerausgänge nicht parallel schalten.',
                         'J_RUN offen bei PC-USB-Betrieb; 24 V niemals an Nano VIN/VUSB oder GPIO.'],18,31)
    return s

def station_drawing():
    s=Scene();title(s,'Sprechstelle: identisch zweimal aufbauen','CN0575-Stecker: physische 40-Pin-Nummern. Kein Raspberry Pi und kein passives Durchschleifen nötig.',3)
    s.parent(35,145,410,875,'CN0575 / SPoE-PD')
    s.lines(55,218,['P1.1: Ader A / blau','P1.2: Ader B / weiß-blau','P1.3: frei (kein Schirm)','5 V entstehen aus dem Aderpaar.'],18,31)
    s.parent(660,145,410,875,'ESP32-S3-NANO-M')
    pairs=[('Pin23 SCLK','GPIO48 / D13'),('Pin19 MOSI','GPIO38 / D11'),('Pin21 MISO','GPIO47 / D12'),('Pin24 CS0','GPIO21 / D10'),('Pin22 IRQ','GPIO18 / D9'),('Pin13 RESET','GPIO17 / D8'),('Pin1: 3V3-EINGANG','3V3 OUT'),('Pin2: 5V-AUSGANG','J_RUN -> VUSB'),('Pin6 GND','GND lokal')]
    for i,(l,r) in enumerate(pairs):
        y=385+i*49;s.text(55,y,l,17,ORANGE if i==7 else BLUE,True)
        s.text(685,y,r,17,ORANGE if i==7 else BLUE,True)
        s.line([(290,y-6),(660,y-6)],ORANGE if i==7 else BLUE,2)
    s.lines(55,900,['JP1: 2-3 / JP2: 1-2 (Class12)','JP4/5: Generic SPI, kein SPI-CRC','JP9: Resetleitung verbinden'],16,28)
    s.parent(1130,145,435,875,'LOKALE AUDIO- / BEDIENTEILE')
    s.block(1150,215,395,145,'INMP441 (3,3 V)',['SCK <- GPIO5; WS <- GPIO6','SD -> GPIO10; L/R -> GND','VDD = Nano3V3; 100 nF an VDD'],GREEN)
    s.block(1150,410,395,170,'MAX98357A (5 V vom PD)',['BCLK <- GPIO5; LRC <- GPIO6','DIN <- GPIO9; GAIN offen','SD <- GPIO11 über 1 kOhm','SD -> 100 kOhm -> GND'],GREEN)
    s.block(1150,630,395,85,'8-Ohm-Lautsprecher',['Nur zwischen AMP OUT+ und OUT-'],GREEN)
    s.line([(1350,580),(1350,630)],GREEN,3)
    s.block(1150,770,395,100,'Taster + 2 LEDs',['Taster GPIO4 -> GND, Pull-up 10 kOhm','Gelb GPIO1 / Grün GPIO2; je 1 kOhm'])
    s.line([(1070,280),(1150,280)],GREEN,3)
    s.line([(1070,495),(1150,495)],GREEN,3)
    s.line([(1070,820),(1150,820)],BLUE,3)
    s.lines(1150,930,['Alle GND hier nur lokale Stationsmasse.','100 uF + 100 nF direkt am Verstärker.','I2S-Leitungen möglichst unter 10 cm.'],16,28)
    s.text(55,1060,'K1/K2 werden nur am P1-Paar angeschlossen. Keine Masseleitung zurück zur Zentrale hinzufügen.',19,NAVY,True)
    return s

def io_drawing():
    s=Scene();title(s,'Aufsteckbare 8/8-I/O-Karte: Standardschaltung','Eine Lochrasterbaugruppe für den Versuch; keine gefertigte Industrie-I/O-Platine. Kanalschaltungen jeweils achtmal.',4)
    s.parent(35,145,360,360,'J_IO: 2x5 / 2,54 mm')
    for i,(a,b) in enumerate([('1  +5V_LOGIC (Reserve)','2  GND'),('3  SDA / GPIO7','4  GND'),('5  SCL / GPIO8','6  GND'),('7  3V3_PER','8  GND'),('9  +24V_IO, F=1 A','10 IO0V = GND')]):
        s.text(55,235+i*48,a,14);s.text(245,235+i*48,b,14)
    s.parent(440,145,490,360,'IC2: MCP23017, 0x21')
    s.lines(460,220,['VDD9 -> 3V3_PER; VSS10 -> GND','SDA13 / SCL12; 100 nF an VDD','A0/15 -> 3V3; A1/16, A2/17 -> GND','RESET18 -> 10 kOhm -> 3V3','GPB0..7 / Pins1..8: Eingänge','GPA0..7 / Pins21..28: Ausgänge'],17,38)
    s.parent(975,145,590,360,'EINGANG DI1 (DI2..DI8 GLEICH)')
    s.lines(995,220,['+24V_IO -> Testschalter -> DI1','DI1 -> 1,2 kOhm / 1 W -> Z6V8 (rückwärts)', '-> gelbe LED -> OP1 Anode1; K2 -> IO0V','1N4148 antiparallel zu beiden LEDs in Reihe','Collector16 -> GPB0 + Pull-up10k; E15 -> GND','Z6V8: Kathode zum Widerstand / Anode zur LED'],16,38)
    s.parent(35,550,895,450,'AUSGANG DO1 (DO2..DO8 GLEICH)')
    s.block(55,630,220,90,'IC2 GPA0 / Pin21',['100 kOhm nach GND'])
    s.block(345,630,255,90,'ULN2803A',['IN1 Pin1; OUT1 Pin18'])
    s.block(670,630,240,90,'Test-LED rot',['+24V -> 4,7 kOhm -> LED','LED-Kathode -> DO1'])
    s.line([(275,675),(345,675)],BLUE,3)
    s.line([(600,675),(670,675)],BLUE,3)
    s.line([(790,630),(790,590),(900,590)],ORANGE,3);s.text(795,580,'+24V_IO',16,ORANGE,True)
    s.line([(470,720),(470,765)],ORANGE,3);s.text(470,792,'Pin9 -> IO0V',17,ORANGE,False,'middle')
    s.lines(55,855,['ULN Pin10 COM -> +24V_IO: interne Freilaufdioden nutzen.',
                       'ULN Eingänge1..8 -> GPA0..7; Ausgänge18..11 -> DO1..8.',
                       'Je Ausgang 50 mA inklusive LED. Feldsicherung 1 A; Abwärme prüfen.',
                       'DO1 ist der geschaltete Last-Minuspol. Kein potentialfreier Kontakt.'],18,33)
    s.parent(975,550,590,450,'OP1/OP2: LTV-847, DIP-16')
    s.lines(995,625,['Kanal   Anode / Kathode   Collector / Emitter','1                  1 / 2                       16 / 15','2                  3 / 4                       14 / 13','3                  5 / 6                       12 / 11','4                  7 / 8                       10 / 9','OP1: DI1..4 -> GPB0..3','OP2: DI5..8 -> GPB4..7'],17,39)
    s.text(55,1055,'Kein I/O-Stecken unter Spannung. Steckverbinder codieren; 24-V-Pin darf nie auf Logikpins versetzt werden.',18,NAVY,True)
    return s

def audio_drawing():
    s=Scene();title(s,'Audio zum 4G-Modem: zwei angepasste Sprachwege','SGTL5000-Kopfhörerausgang besitzt eine virtuelle Masse. EAR_N des Modems ist ebenfalls kein Masseanschluss.',5)
    s.parent(35,145,1530,365,'HINWEG: SPRECHSTELLE -> NOTRUFZENTRALE')
    s.block(55,225,290,110,'SGTL Kopfhörerbuchse',['TRS Tip = HP_L','TRS Sleeve = HP_VGND'],GREEN)
    s.block(420,225,300,110,'TF1: LM-NP-1001-B1L',['1-4: Primär / 5-8: Sekundär','HP_L -> 4,7 uF -> Pin1'],GREEN)
    s.block(795,225,325,110,'Pegelabschwächung',['Pin5 -> 22 kOhm -> RV1 oben','RV1 = 1 kOhm; unten -> Pin8'],GREEN)
    s.block(1200,225,345,110,'SIM7600 HAT Headset',['RV1-Schleifer -> 1 uF -> MIC_P','TF1 Pin8 -> MIC-RETURN / AGND'],GREEN)
    for a,b in [(345,420),(720,795),(1120,1200)]:s.line([(a,280),(b,280)],GREEN,3)
    s.lines(55,392,['TF1 Pin4 -> HP_VGND; HP_R bleibt frei. HP_VGND niemals mit Board-GND kurzschließen.',
                        'RV1 zunächst ganz leise einstellen; Ziel am MIC-Eingang etwa 10-30 mVeff. Anpassung messen.',
                        'Maximale Übertragung über RV1 ca. 1/23 (-27 dB), zuzüglich Übertragerverluste.'],19,33)
    s.parent(35,555,1530,365,'RÜCKWEG: NOTRUFZENTRALE -> SPRECHSTELLE')
    s.block(55,635,290,110,'SIM7600 HAT Headset',['EAR_P -> TF2 Pin1','EAR_N -> TF2 Pin4'],GREEN)
    s.block(420,635,300,110,'TF2: LM-NP-1001-B1L',['1-4: Primär / 5-8: Sekundär','Differenzieller HAT-Ausgang'],GREEN)
    s.block(795,635,325,110,'RV2 = 10 kOhm',['Pin5 -> RV2 oben','Pin8 -> RV2 unten + Codec GND'],GREEN)
    s.block(1200,635,345,110,'SGTL Line-In L',['RV2-Schleifer -> LINEIN_L','LINEIN_R bleibt frei'],GREEN)
    for a,b in [(345,420),(720,795),(1120,1200)]:s.line([(a,690),(b,690)],GREEN,3)
    s.lines(55,802,['Ziel am Line-Eingang etwa 0,2-0,5 Veff, ohne Clipping; RV2 zunächst minimale Lautstärke.',
                        'Nicht den hochohmigen Codec-Line-Ausgang zum Treiben des 600-Ohm-Übertragers verwenden.',
                        'Sprachband der Übertrager: kein breitbandiger HiFi-Pfad; DTMF liegt innerhalb des Sprachbands.'],19,33)
    s.rect(35,955,1530,120,PALE,PALE,0,8)
    s.lines(55,986,['Headset-Kontakte auf dem gelieferten E-H-HAT vor dem Anschluss durchmessen:',
                       'Familien-Schaltplan Rev02: PJ1 Pad1 MIC_P, Pad3 EAR_P, Pad2 EAR_N, Pad4 AGND; Pads5/6 Schaltkontakte.',
                       'Das sind Lötpadnummern, keine allgemeine CTIA/TRRS-Kontaktfolge. Bei abweichender Revision Schaltplan anpassen.'],18,31)
    return s

scenes=[overview(),central_drawing(),station_drawing(),io_drawing(),audio_drawing()]
c=canvas.Canvas(str(OUT/'Verdrahtungsplaene_ESP32S3_A3.pdf'),pagesize=(1190.55,841.89))
for scene,name in zip(scenes,['01_System','02_Zentrale','03_Sprechstelle','04_IO_Aufsteckkarte','05_Modem_Audio']):
    scene.svg(OUT/(name+'.svg'));c.saveState();c.scale(1190.55/W,1190.55/W);scene.pdf(c);c.restoreState();c.showPage()
c.save()

ps=ParagraphStyle('normal',fontName='Customer',fontSize=9.4,leading=13,textColor=HexColor(INK),spaceAfter=7)
small=ParagraphStyle('small',parent=ps,fontSize=8,leading=10.4)
class Report:
    def __init__(self,file):
        self.c=canvas.Canvas(str(file),pagesize=(595.276,841.89));self.page=0;self.y=0
    def new(self,t,sub=''):
        if self.page:self.c.showPage()
        self.page+=1;self.y=747
        self.c.setFillColor(HexColor(NAVY));self.c.setFont('CustomerBold',19);self.c.drawString(40,794,t)
        self.c.setFont('Customer',9);self.c.setFillColor(HexColor(MUTED));self.c.drawString(40,773,sub)
        self.c.setStrokeColor(HexColor(BORDER));self.c.line(40,759,555,759)
        self.c.setFont('Customer',8);self.c.drawString(40,25,'ESP32-S3-Versuchsaufbau V0.1 | 11.12.2026 | Planungsstand')
        self.c.drawRightString(555,25,str(self.page))
    def p(self,t):
        p=Paragraph(t,ps);_,h=p.wrap(515,700)
        assert self.y-h>45,(self.page,self.y,h,t[:70])
        p.drawOn(self.c,40,self.y-h);self.y-=h+8
    def h(self,t):
        self.y-=5;self.c.setFillColor(HexColor(BLUE));self.c.setFont('CustomerBold',12);self.c.drawString(40,self.y,t);self.y-=20
    def table(self,heads,rows,widths):
        data=[[Paragraph(escape(str(x)),small) for x in heads]]+[[Paragraph(str(x),small) for x in row] for row in rows]
        t=Table(data,colWidths=widths,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor(PALE)),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,-1),.3,HexColor(BORDER))]))
        _,h=t.wrap(515,700);assert self.y-h>45,(self.page,'table overflow',h,self.y)
        t.drawOn(self.c,40,self.y-h);self.y-=h+12
    def save(self):self.c.save()

r=Report(OUT/'Aufbauanleitung_ESP32S3_Zweidraht.pdf')
r.new('Versuchsaufbau mit drei ESP32-S3','1 Zentrale + 1 Fahrkorb-Sprechstelle + 1 Maschinenraum-Sprechstelle')
r.p('Der Aufbau verwendet drei gleiche <b>Waveshare ESP32-S3-Nano-M</b> mit je 16 MB Flash und 8 MB PSRAM. Die beiden Sprechstellen enthalten Mikrofon, Verstärker, Lautsprecher, Ruftaster und zwei LEDs. Jede ist über <b>genau zwei Betriebsadern</b> mit ihrer eigenen zentralen Speisung verbunden: 10BASE-T1L transportiert Daten, SPoE liefert gleichzeitig Energie.')
r.p('Die Zentrale verbindet beide Sprechstellen über W5500 und einen kleinen Ethernet-Switch. Zwei autonome ADIN1100D2Z-Evaluierungsboards übernehmen die Zweidraht-Speisung. Zwei CN0575-Boards liefern am anderen Ende SPI-Ethernet und isolierte 5 V. Damit wird im ersten Versuch keine eigene Hochfrequenz-/SPoE-Platine benötigt.')
r.p('Die Notrufzentrale wird per <b>4G / VoLTE</b> über ein SIM7600E-H erreicht. Ein SGTL5000-Audiocodec und zwei Audioübertrager koppeln Sprache und P100-Töne ein. OLED, RTC und SD-Modul aus Tiny DLTNG werden weiterverwendet. Eine aufsteckbare Lochrasterkarte ergänzt 8 digitale 24-V-Eingänge und 8 kleine Transistorausgänge.')
r.h('Übernommene Tiny-DLTNG-Bauteile')
r.table(['Menge','Bauteil','Verwendung / Bedingung'],REUSE,[58,170,287])
r.p('Basis der Bestandszuordnung: TESTAUFBAU_PICO_H.md und TESTAUFBAU_DEBUG_RTC_USB.md im Tiny-Projekt. Dies ist ein dokumentierter Komponentenbestand, keine körperliche Inventur. Bei unbekannter Modulrevision zuerst Versorgung und Pinbelegung messen.')
r.p('<b>Grenzen:</b> Das ist ein Entwicklungsversuch, kein einsatzbereites oder abgenommenes Aufzugnotrufsystem. Firmware, P100-Interoperabilität, Echoauslöschung, Notstrom und Fehlerverhalten sind noch zu entwickeln bzw. zu erproben. Kamera und 5G sind nicht Bestandteil dieser Ausbaustufe. Die Zweidraht-Evaluierungsboards bestimmen Preis und Baugröße.')

for page,part in enumerate([BOM[:6],BOM[6:12],BOM[12:]],1):
    r.new(f'Einkaufsliste {page}/3','Webprüfung 11.12.2026; Lageranzeige ist keine Reservierung. Versand separat.')
    for b in part:
        r.h(f"{b['qty']} x {b['name']}")
        price='Preis im Shop prüfen' if b['price'] is None else f"{b['price']:.2f} {b['currency']} je Stück"
        r.p(f"<b>{b['ref']} | {b['shop']} | {price}</b><br/>{escape(b['stock'])}. {escape(b['note'])}<br/><link href='{escape(b['url'],quote=True)}' color='#19789B'>Produktseite öffnen</link>")
    if page==3:
        subtotal=sum(b['qty']*b['price'] for b in BOM if b['currency']=='EUR' and b['price'] is not None)
        r.p(f'<b>EUR-Teilsumme der bezifferten Positionen: {subtotal:.2f} EUR.</b> Dazu kommen 9,80 USD für den Codec, die unbezifferten Kleinteile/Regler sowie Versand, ggf. Einfuhr und Steueranpassung. Die Summe enthält Shoppreise mit unterschiedlicher EU-Umsatzsteuerbasis; sie ist kein verbindliches Angebot. Als vollständiges Einkaufsbudget etwa <b>1.300-1.600 EUR</b> einplanen, ohne Messgeräte, SIM-Kosten und Notstrom.')
        r.p('Die Kernmodule werden im Shop bzw. Distributorangebot als lagernd/bestellbar geführt. Wo nur Katalogdaten oder eine Bestellfunktion vorliegen, steht dies ausdrücklich dabei. Besonders die zwei CN0575-Boards vor dem übrigen Einkauf auf ausreichende Menge prüfen. Alternative Quelle: <link href="https://de.farnell.com/analog-devices/eval-cn0575-rpiz/schaltungs-evaluationsboard-raspberry/dp/4203675" color="#19789B">Farnell, Bestellnummer 4203675</link>.')

for i,part in enumerate([EXTRA[:11],EXTRA[11:]],1):
    r.new(f'Kleinteile und Aufbauzubehör {i}/2','Standardpositionen nach Bestand ergänzen; keine Einzel-Lagerbestätigung.')
    r.table(['Menge','Artikel','Zweck'],part,[53,227,235])

r.new('Zentrale: vollständige GPIO-Zuordnung','Board: Waveshare ESP32-S3-Nano-M, SKU 26752; keine Pico-Pinzuordnung übernehmen.')
r.table(['Funktion','GPIO / Nano-Pin','Ziel / Bedeutung'],CENTRAL,[93,115,307])
r.p('<b>Versorgung:</b> DDR-30G-5 -> 5V_ROOT. Logikabgang über Sicherung und J_RUN -> 5V_LOGIC -> Nano VUSB + SD + TSR 1-2433. Traco Pin1 Eingang 5V_LOGIC, Pin2 GND, Pin3 3V3_PER. W5500, Codec, RTC, OLED und beide MCP23017 aus 3V3_PER versorgen. Nano 3V3 OUT in der Zentrale frei lassen: keine zwei 3,3-V-Reglerausgänge parallel schalten.')
r.p('Codec-Shield-Padnummern sind die zugehörigen Teensy-4-Anschlussnummern, nicht ESP-GPIOs. I2C SDA an Codec-Pad18, SCL an Pad19; Versorgung an beschriftete 3,3-V-/GND-Pads. Der SD-Sockel auf dem Codec-Shield bleibt unbenutzt.')
r.p('Arduino nur mit Einstellung für native GPIO-Nummern oder expliziten GPIO-Konstanten verwenden. GPIO0/3/45/46 nicht für Peripherie einplanen; Flash/PSRAM-Pins ebenfalls frei lassen. GPIO43 kann beim Booten ROM-Ausgaben senden: Modem erst nach UART-Initialisierung einschalten und Anwendungskonsole auf USB legen.')

r.new('OLED, RTC und I/O-Expander','Die alte Pico-To-HAT-Platine wird nicht als ESP32-Adapter verwendet.')
r.table(['Signal / Baugruppe','Konkrete Verbindung'],MCP,[128,387])
r.p('OLED-Kontakte sind die <b>physischen Pico-Steckkontakte auf dem OLED-Modul</b>, keine Pi-HAT-Pins. Die OLED-Platine ohne Pico/Adapter über einen Kabelbaum verbinden. Daten und Takt sind direktes SPI; nur CS/DC/Reset laufen über IC1. CS mit Pull-up beim Start inaktiv halten.')
r.p('Beim SPI-Zugriff zuerst Bus-Mutex sperren, dann CS über MCP setzen und übertragen. OLED auf höchstens etwa zwei Statusbilder pro Sekunde begrenzen. W5500-Treiber und OLED dürfen nicht gleichzeitig aktiv sein. Die vorhandene SD-Platine erhält einen separaten SPI-Controller, weil preiswerte SD-Puffer MISO nicht immer zuverlässig freigeben.')
r.p('RTC an 3V3_PER und GND, SDA7/SCL8; SQW unbenutzt. I2C-Pull-ups ausschließlich nach 3,3 V: zusammen etwa 4,7 kOhm anstreben, vorhandene Widerstände berücksichtigen. Bei DS3231-Modulen mit Ladeschaltung keine CR2032 laden. Batterieschaltung aus Tiny prüfen/übernehmen.')

r.new('Beide Sprechstellen: identische Verdrahtung','Alle CN0575-Nummern sind physische Pins der 40-poligen Host-Leiste.')
r.table(['Nano GPIO / Pin','Ziel','Hinweis'],STATION,[100,175,240])
r.p('CN0575 an SPoE betreiben; die fünf Volt aus Pin2 versorgen Nano VUSB und MAX98357A. Der Nano liefert anschließend 3,3 V an CN0575 Pin1 und INMP441. Nicht versehentlich den Pin1 als Versorgungsausgang des CN0575 behandeln. Stationsmasse bleibt gegenüber der Zentrale getrennt; keine zusätzliche GND-Ader ziehen.')

r.new('Zweidrahtstrecken und PSE-Inbetriebnahme','Zwei Punkt-zu-Punkt-Strecken; die Sprechstellen niemals am selben Aderpaar parallel schalten.')
r.table(['Kabel / Anschluss','Verbindung'],[
 ('RJ45 K0.1','W5500 -> Switch Port1'),('RJ45 K0.2','Switch Port2 -> PSE1 RJ45 P301'),('RJ45 K0.3','Switch Port3 -> PSE2 RJ45 P301'),
 ('SPE K1: 2 Adern','PSE1 P101 Daten/Power-Paar -> Fahrkorb CN0575 P1.1 / P1.2'),
 ('SPE K2: 2 Adern','PSE2 P101 Daten/Power-Paar -> Maschinenraum CN0575 P1.1 / P1.2'),
 ('PSE Versorgung','Jeweils 24 V und 0 V an P1; eigenen Sicherungsabgang verwenden'),
 ('Kabelwahl Versuch','Je 5 m U/UTP, 100% Cu AWG24: blau und weiß-blau verwenden; übrige Adern einzeln isolieren'),
 ('Schirm / Masse','U/UTP: kein Schirm; dritter P101/P1-Kontakt bleibt frei. Kein Logik-GND über die Strecke')],[125,390])
r.p('P101 ist der dreipolige SPE-Stecker am PSE. Die zwei aktiven Daten-/Power-Klemmen gemäß Platinenaufdruck auf P1.1 und P1.2 des CN0575 führen. Die räumliche Reihenfolge des P101-Steckers ist revisionsabhängig vor Ort abzugleichen; Schirmkontakt nicht als Datenader verwenden. Passende dreipolige Gegenstecker sind im PSE-Kit enthalten.')
r.h('Einstellungen vor dem Einschalten')
r.p('<b>PSE ADIN1100D2Z:</b> Werk-Firmware beibehalten. S403 CFG[0..3] = OFF, ON, OFF, OFF (Mode2, Class12). S201 TX1V = OFF, PREF_MSTR = ON. Über 24-V-Eingang betreiben. USB-Power-Jumper entfernen: UG-2230 nennt im Text J650, in Tabelle2 abweichend J601; auf gelieferter Revision eindeutig zuordnen. J1/PWR3V3 bleibt bestückt. Keine SPoE-Vollversorgung aus USB erwarten.')
r.p('<b>CN0575:</b> Class12: JP1 2-3, JP2 1-2; JP4/JP5 Standardstellung Generic SPI ohne SPI-CRC. JP9 verbindet Reset. JP3 offen bedeutet Software-Powerdown nach Reset; Firmware muss das ADIN1110-Powerdown-Bit löschen und die dokumentierte Initialisierung vollständig ausführen.')
r.p('Zunächst Schleifenwiderstand einschließlich Kontakte unter 2 Ohm anstreben, dann 5-V-Spannung und Strom bei maximaler Lautstärke messen. Das ist eine kurze Laborstrecke. Lange Leitungen und bewegtes Hängekabel brauchen eine separate Dimensionierung, EMV-/Mechanikprüfung und Verlustbilanz. Eine allgemeine 100-m-Freigabe ergibt sich daraus nicht.')

r.new('Aufsteckkarte: acht Eingänge und Ausgänge','J_IO ist ein definierter Prototyp-Stecker; die Karte wird auf Lochraster aufgebaut und verschraubt.')
r.p('<b>J_IO, 2x5:</b> 1=5V_LOGIC (Reserve), 2=GND, 3=SDA7, 4=GND, 5=SCL8, 6=GND, 7=3V3_PER, 8=GND, 9=+24V_IO hinter 1-A-Sicherung, 10=IO0V. Pin1 mechanisch markieren und Steckversatz verhindern. IC2 ist ein zweiter MCP23017 an Adresse0x21; Versorgung und Bus wie IC1. Siehe A3 Blatt4.')
r.p('<b>Eingänge:</b> Je DIx -> 1,2 kOhm / 1 W -> BZX55C6V8 in Sperrrichtung (Kathode zum Widerstand) -> gelbe Anzeige-LED -> Optokoppler-Anode; Opto-Kathode -> IO0V. Eine 1N4148 antiparallel zur Reihenschaltung beider LEDs schützt gegen Verpolung (Diodenkathode zur gelben LED-Anode). Acht lokale Schalter führen +24V_IO auf DI1..8. Collector -> IC2 GPBx mit 10 kOhm nach 3V3_PER, Emitter -> GND. Optional 100 nF Collector-GND für Entprellung. Aktiver 24-V-Eingang ergibt logisches LOW am MCP: Firmware invertiert. Festgelegter Versuchsbereich HIGH18..30 V, LOW0..5 V; Zwischenbereich unbestimmt. Das ist noch keine nach IEC61131-2 qualifizierte Eingangsstufe.')
r.table(['Kanal','Optokoppler-Pins A/K/C/E','MCP Eingang'],[
 (str(i+1),f"OP{1+i//4}: {1+2*(i%4)} / {2+2*(i%4)} / {16-2*(i%4)} / {15-2*(i%4)}",f'GPB{i}, DIP-Pin{i+1}') for i in range(8)],[55,260,200])
r.p('<b>Ausgänge:</b> GPA0..7 (MCP-Pins21..28) -> ULN2803A IN1..8 (Pins1..8), je Eingang 100 kOhm nach GND. ULN Pin9 -> IO0V, Pin10 COM -> +24V_IO. ULN Pins18..11 sind DO1..8. Im Versuchsaufbau je +24V_IO -> 4,7 kOhm / 0,5 W -> rote LED-Anode; LED-Kathode -> DOx. Die LED ist die Testlast und leuchtet bei aktivem Ausgang (ca.4,5 mA bei24 V). Externe Last bei Bedarf zusätzlich zwischen +24V_IO und DOx anschließen. Interne Freilaufdioden wirken bei angeschlossenem COM; für lange Lastleitungen zusätzliche Dioden an der Last vorsehen.')
r.p('<b>Versuchsgrenze:</b> 50 mA pro Ausgang einschließlich LED, alle acht gleichzeitig maximal0,4 A. Eingangsstufen zusätzlich ca.0,1 A reservieren, Feldabgang mit1 A absichern. Kleine 24-V-Relais/Lampen prüfen; 500 mA je Kanal ist hier ausdrücklich keine Freigabe. Transistor-Spannungsabfall und Temperatur messen. Ein Ausgang liefert kein +24 V und keinen potentialfreien Kontakt. Bei Start zuerst OLATA=0 setzen, dann GPA als Ausgang freigeben. Hardware-Pull-downs halten die ULN-Eingänge beim Reset aus; bei MCU-Absturz können bereits gesetzte MCP-Ausgänge anbleiben. Für das spätere Produkt externe Watchdog-Abschaltung entwickeln.')
r.p('Eingangsoptokoppler trennen die Signalstufe; wegen gemeinsamer Versorgung/IO0V der Ausgangsstufe ist die gesamte Karte nicht galvanisch vom Zentralgerät isoliert. 24-V-Feldabgang getrennt absichern. Bei Bedarf Lastversorgung abschalten, während Sprache und Logging weiterlaufen.')

r.new('Analoges Modem-Audio und Pegelabgleich','Die Schaltung ist als einfacher Schaltplan auf A3 Blatt5 dargestellt.')
r.p('<b>Modem-UART:</b> Am 40-poligen Pi-Anschluss des HAT: ESP-TX43 -> physisch Pin8 (Modem-RXD); ESP-RX44 <- physisch Pin10 (Modem-TXD). GND an Pin6, Versorgung 5V_ROOT an Pins2/4 und Rückleiter direkt zum Wandler. HAT-Pegeljumper VCCIO auf3,3 V; UART-Auswahl B, A/C entfernen, damit kein USB-UART-Ausgang parallel treibt. HAT-Pin1/3V3 nicht mit 3V3_PER verbinden. Zum ersten Einschalten POWERKEY-Taste des HAT nach Herstelleranleitung verwenden.')
r.p('<b>Uplink:</b> Codec-Kopfhörer HP_L (TRS Tip) -> 4,7-uF-Folienkondensator -> TF1 Pin1. TF1 Pin4 -> HP_VGND (TRS Sleeve); niemals Board-GND. TF1 Pin5 -> 22 kOhm -> oberer Anschluss von RV1 (1 kOhm). RV1 unten -> TF1 Pin8. Schleifer -> 1-uF-Folienkondensator -> Modem MIC_P. TF1 Pin8 -> Modem-Mikrofonreturn / AGND. Zweiter Kopfhörerkanal bleibt frei.')
r.p('<b>Downlink:</b> Modem EAR_P -> TF2 Pin1, Modem EAR_N -> TF2 Pin4. TF2 Pin5 -> RV2 oben (10 kOhm), TF2 Pin8 -> RV2 unten und Codec-Line-GND. RV2-Schleifer -> LINEIN_L am Codec-Shield. LINEIN_R unbenutzt. TF-Wicklungen sind1-4 und5-8, Zählung nach Hersteller-Unteransicht.')
r.p('<b>Revisionsprüfung:</b> Der zugängliche HAT-Familien-Schaltplan Rev02 zeigt PJ1 Lötpads1=MIC_P, 3=EAR_P, 2=EAR_N, 4=AGND. Diese Padnummern sind keine TRRS-Kontaktfolge. Am tatsächlich gelieferten SIM7600E-H mit Durchgangsprüfer die Stecker-/Padzuordnung vor Aufbau bestätigen. Bei abweichender Revision ihren Schaltplan verwenden. EAR_N und HP_VGND nicht auf GND legen. Keine unbekannte CTIA/OMTP-Belegung annehmen.')
r.p('Beide Trimmer zunächst auf minimale Übertragung stellen. Mit Sinus/DTMF und Oszilloskop Uplink etwa10-30 mVeff am MIC-Eingang, Downlink etwa0,2-0,5 Veff am Codec-Line-Eingang einstellen. Übersteuerung und AGC-Wirkung prüfen. Übertrager sind für Sprachband ausgelegt; nicht für HiFi. Codec 3,3-V-Versorgung entkoppeln; Transformatoren vom Schaltregler und LTE-Antennenabgang entfernt montieren.')
r.h('VoLTE und P100 sind eigene Integrationsprüfungen')
r.p('Eine SIM mit <b>Sprachtelefonie und VoLTE</b> im vorgesehenen Netz verwenden; eine reine Daten-SIM genügt nicht. Vor P100 normale ausgehende/eingehende Gespräche im LTE-Netz prüfen und Rückfall auf2G ausschließen. Firmwarestand, Netzbetreiberprofil und SIM müssen zusammenpassen. Antennen aus dem HAT-Lieferumfang korrekt anschließen.')
r.p('P100 steckt nicht fertig im Modem: Zentrale benötigt einen Protokollautomaten mit Kennung, Ereignissen, Quittierungen, Wiederholungen, Timeout, Rufnummernfolgen und Rückruf-/Testabläufen nach verbindlicher Spezifikation der Leitstelle. DTMF im PCM erzeugen/auswerten oder geeignete Modemfunktionen nachweisen; alle16 Zeichen inklusive A-D, Pegel und Timing über VoLTE Ende-zu-Ende testen. Modem-Tonbefehle allein belegen keine vollständige P100-Unterstützung. P100-Testzugang und Abnahme mit der Notrufzentrale gehören zur Entwicklung.')

r.new('Stromversorgung, USB und Aufbaufolge','Keine zusätzliche Stationsversorgung im Betriebsaufbau; alle Feldmodule werden ausgeschaltet verdrahtet.')
r.p('<b>24-V-Verteilung:</b> GST120A24-P1M -> DC-Hauptschalter /5-A-Sicherung -> sternförmig PSE1(1 A), PSE2(1 A), Switch(0,5 A), DDR-30G-5(2 A), I/O-Feld(1 A). DDR-Ausgangminus wird zentrale GND; I/O0V und 24Vminus dort einmal verbinden. Einzelne PSE-/Switch-Rückleiter direkt an24Vminus. Kurzschluss-/Einschaltstromverträglichkeit der vorläufigen Sicherungswerte messen.')
r.p('<b>5-V-Verteilung:</b> DDR -> separater kurzer >=0,75-mm²-Abgang /3 A zum HAT-5-V-Eingang, GND zum HAT. Am Modem1000 uF/10 V plus100 nF vorsehen, Spannung direkt am HAT bei Netzsuche/Senden messen. Zweiter1-A-Abgang -> J_RUN -> 5V_LOGIC für Nano/SD/Traco. Für die Zentrale zunächst maximal1 A Logikzweig und3 A Modemzweig reservieren. PD-Stationslast mit Lautstärkebegrenzung messen; beide PSE nach Class12 betreiben. Das120-W-Netzteil enthält Reserve, ersetzt aber keine Leistungsbilanz am PD.')
r.h('USB: VBUS nicht mit externer 5-V-Quelle parallel schalten')
r.p('<b>RUN:</b> Kein PC-USB, J_RUN gesteckt; Nano aus externer5-V-Schiene. <b>SERVICE Zentrale:</b> Alles ausschalten, J_RUN abziehen, dann USB-C zum PC: USB versorgt Nano und5V_LOGIC einschließlich Peripherie. Erst danach24 V einschalten, wenn Modem/Netzwerk benötigt werden. J_RUN bleibt offen. Service nur ohne USB-Hub mit problematischer Rückspeisung. Nach Service alles aus, USB abziehen, J_RUN wieder stecken. Nano VIN ist nicht für24 V zugelassen.')
r.p('<b>Stationen flashen:</b> Zunächst Nano allein per USB programmieren. SPE und J_RUN getrennt; noch unversorgte externe Signalmodule abstecken. Danach ausschalten, USB entfernen, lokale Baugruppe anschließen und per SPoE betreiben. Für spätere Station-USB-Diagnose einen sauber dimensionierten Power-Multiplexer/USB-VBUS-Trenner nachrüsten; keine improvisierte Parallelversorgung.')
r.h('Reihenfolge der Inbetriebnahme')
for t in [
 '1. Nano-Pinbelegung, Kurzschlussfreiheit und jede Versorgung ohne ICs prüfen; dann USB-Konsole/RTC/OLED/SD einzeln testen.',
 '2. Eine SPE-Strecke mit PSE + CN0575 aufbauen. 5-V-PD-Ausgang unter Ersatzlast prüfen, dann Nano + SPI-Link, dann Audio ergänzen.',
 '3. Beide Stationen mit festen IPs anbinden: Zentrale192.168.50.10, Fahrkorb.11, Maschinenraum.12; /24, kein Gateway nötig.',
 '4. Zunächst Push-to-Talk, dann Freisprechen mit AEC. Taster/LEDs, Paketverlust, SD-Dauerlast und lautes Audio gleichzeitig testen.',
 '5. LTE-Sprachverbindung, Audiopegel und P100 mit Testleitstelle; danach8/8 I/O kanalweise und unter gleichzeitiger Last.',
 '6. Kabelbruch/Kurzschluss, Reset, SD-Fehler, RTC-Verlust und Modem-Neustart gezielt erproben und protokollieren.']:
    r.p(t)

r.new('Firmwareplan und prüfbare Ergebnisse','ESP-IDF / FreeRTOS; Tiny-DLTNG-Funktionalität portieren, UF2/MicroPython-Firmware nicht unverändert übernehmen.')
r.p('<b>Sprechstellen:</b> ADIN1110-Treiber mit Generic-SPI, Reset und IRQ; Netzwerk-/Heartbeat-Task; I2S-Duplex und ESP-SR-AEC mit Mikrofon plus tatsächlichem Wiedergabesignal als Referenz. 16-kHz/16-bit-Mono-Netzaudio, 10-ms-Pakete mit Sequenznummer/Zeitstempel und kleinem Jitterpuffer. Mikrofon-24-Bit-Werte aus32-Bit-I2S-Slots passend skalieren. Beide Wiedergabeslots identisch senden, damit SD-Pin-Kanalauswahl des MAX98357A keine Rolle spielt.')
r.p('<b>Zentrale:</b> W5500-Treiber, zwei Stationssessions, priorisierte Sprachweiterleitung, I2S-Codec SGTL5000 bei48 kHz und32-Bit-Stereoslots; MCLK12,288 MHz/BCLK3,072 MHz. Gefilterte3:1-Abtastratenwandlung auf16 kHz. SGTL5000-Registerinitialisierung ist für ESP-IDF zu portieren; Teensy-Audiobibliothek nicht direkt einsetzbar. Netzwerk/SPI und SD-Schreibpuffer getrennt bedienen. Größere DMA-Puffer in internem RAM; PSRAM für unkritische Puffer. AEC und gleichzeitiges Sprechen müssen am realen Gehäuse geprüft werden.')
r.p('<b>USB:</b> Native USB-CDC als Konfigurations-/Diagnosekanal; versioniertes JSON mit Prüfsumme, transaktionaler Speicherung und validierten Werten. PC-Werkzeug für Rufnummern, Anlagenkennung, RTC-Synchronisierung und Logexport. Firmware darf SD während laufender Notruf-/Loggerfunktion nicht gleichzeitig als schreibbares USB-Laufwerk freigeben. Logexport vorzugsweise überCDC; ein Massenspeichermodus verlangt exklusiven Dateisystembesitz.')
r.p('<b>Logging:</b> UTC aus DS3231, monotone Zeit für Abläufe, Ereignisse gepuffert aufFAT32. Dateien rotieren, Speicherlimit setzen, Schreibfehler sichtbar anzeigen. Ereignisse: Taster, Anrufzustände, P100-Quittierungen, Stations-Heartbeat, I/O-Zustandswechsel, Versorgung/Resetgrund. SD-Fehler dürfen keinen Sprachpfad blockieren. Gesprächsaudio wird standardmäßig nicht gespeichert.')
r.p('<b>Prüfziele:</b> Zwei Stationen ohne Zusatzadern und mit stabilen5 V; hörbare bidirektionale Sprache ohne Dauerschwingen; kein Audiounterlauf bei SD-Schreiben; korrektes Verhalten bei Stationsabbruch; zuverlässige P100-Quittierung mit konkreter Leitstelle; alle8DI/8DO mit definierten Pegeln; Ausgangs-Startzustand aus. Latenz und Verlustquote messen statt aus Komponentenangaben ableiten.')
r.p('<b>Späteres Produkt:</b> Eigene kompakte PSE-/PD-Platinen, Akku/USV mit Überwachung, externe Watchdogs, unabhängige Ausgangsabschaltung, Leitungsschutz, EMV und Temperaturauslegung. Anforderungen an reale Aufzugnotrufe und Leitstellenbetrieb sind gesondert nachzuweisen. Das Evaluierungsdesign liefert dafür ein Testsystem; es ersetzt keine Produktqualifikation.')
r.p('Der dreifache ESP32-S3 ist für diesen Versuch plausibel dimensioniert. Linux wird nicht benötigt. Ausschlaggebend sind verfügbare native USB-, I2S-, SPI- und I2C-Schnittstellen sowie die ESP-SR-Audioverarbeitung. Der Hardwareplan wurde anhand von Unterlagen auf Pinüberschneidungen geprüft, aber noch nicht aufgebaut oder elektrisch vermessen.')

r.new('Technische Quellen und Änderungsstand','Produktlinks und Angebotsangaben stehen in Einkaufsliste.html; alle Quellen am 11.12.2026 recherchiert.')
for label,url in TECH:r.p(f'<link href="{escape(url,quote=True)}" color="#19789B">{escape(label)}</link>')
r.p('Bestandsunterlagen: Z:/Entwicklung/dtco_download/dtco_download_pico/docs/TESTAUFBAU_PICO_H.md und TESTAUFBAU_DEBUG_RTC_USB.md. Der Pinplan übernimmt den dort bestätigten SPI-OLED- und5-V-SD-Aufbau, ersetzt jedoch sämtliche Pico-GPIO-Zuordnungen.')
r.p('Abweichungen zum früheren RP2040-Konzept: drei ESP32-S3 statt Pico; AEC als ESP-SR-Software statt XMOS; zwei autonome PSE-Evaluierungsboards plus Switch; aufsteckbare8/8-Lochrasterkarte mit kleinen Low-Side-Ausgängen statt industrieller High-Side-Karte. Das frühere Hardwarekonzept bleibt als eigene Entwicklungsvariante erhalten.')
r.p('Nicht als sofort lagernde Pflichtposition gewählt: AD-RPI-T1LPSE-SL (kein belastbarer Shopbestand), ESP32-S3-DevKitC-1 N8R8 (wechselnde Verfügbarkeit), fertiges Waveshare26244-Modul (Kamami aktuell4 Wochen). Preis-/Lieferangaben können sich kurzfristig ändern; vor Bestellung Revision, Stückzahl und Versand nach Deutschland abgleichen.')
r.save()

subtotal=sum(b['qty']*b['price'] for b in BOM if b['currency']=='EUR' and b['price'] is not None)
rows=[]
for b in BOM:
    price='offen' if b['price'] is None else f"{b['price']:.2f} {b['currency']}"
    rows.append(f"<tr><td><input type='checkbox'></td><td>{b['qty']}</td><td><a href='{escape(b['url'],quote=True)}'>{escape(b['name'])}</a><small>{escape(b['ref'])} · {escape(b['note'])}</small></td><td>{escape(b['shop'])}</td><td>{price}</td><td>{escape(b['stock'])}</td></tr>")
html='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Einkaufsliste ESP32-S3 Zweidraht</title><style>body{font:16px/1.5 Arial,sans-serif;color:#203e52;max-width:1300px;margin:35px auto;padding:0 20px}h1{font-size:30px}a{color:#19789b}table{border-collapse:collapse;width:100%;margin-bottom:28px}td,th{padding:10px;text-align:left;vertical-align:top;border-bottom:1px solid #b8cbd5}th{background:#edf4f7}small{display:block;color:#586e7a;font-size:12px}.note{padding:18px;background:#edf4f7}@media print{body{font-size:10px}a{color:inherit}input{display:none}tr{break-inside:avoid}}</style>'''
html+='<h1>Einkaufsliste: drei ESP32-S3 mit Zweidraht</h1><p>Versuchsversion 0.1 · Prüfung 11.12.2026 · Keine Bestellung ausgelöst.</p>'
html+='<p class="note">Je Sprechstelle genau ein Aderpaar für Daten und Energie. Zwei ADIN1100D2Z-PSE und zwei CN0575-PD sind zwingend nötig. Ethernet-/PoE-Adapter für vier oder acht Adern sind kein Ersatz. Lieferangaben sind Web-/Katalogangaben, keine Reservierung. Bei einzelnen Positionen ist nur Bestellbarkeit ausgewiesen.</p>'
html+='<table><thead><tr><th></th><th>Menge</th><th>Bauteil / Produktlink</th><th>Bezugsquelle</th><th>Einzelpreis</th><th>Lieferhinweis</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
html+=f'<p><b>Bezifferte EUR-Teilsumme: {subtotal:.2f} EUR</b> plus9,80 USD Codec, offene Positionen und Zubehör. Vollständiges Planbudget ca.1.300-1.600 EUR ohne Messgeräte, SIM und USV. Unterschiedliche EU-Shop-Steuerbasis; US-Preis ohne EU-Einfuhrkosten. Keine Scheingenauigkeit eines verbindlichen Gesamtangebots.</p>'
html+='<h2>Vorhandene Tiny-DLTNG-Komponenten</h2><table>'+''.join('<tr>'+''.join('<td>'+escape(x)+'</td>' for x in row)+'</tr>' for row in REUSE)+'</table>'
html+='<h2>Zubehör ergänzen</h2><p>Standardmaterial; Mengen nach Bestandsprüfung. Lagerbestände dieser Kleinteile wurden nicht einzeln bestätigt.</p><table>'+''.join('<tr>'+''.join('<td>'+escape(x)+'</td>' for x in row)+'</tr>' for row in EXTRA)+'</table>'
html+='<h2>Dokumente</h2><p><a href="Aufbauanleitung_ESP32S3_Zweidraht.pdf">Aufbauanleitung mit allen GPIOs und LED-Testschaltung</a> · <a href="Verdrahtungsplaene_ESP32S3_A3.pdf">Fünf Verdrahtungszeichnungen</a></p><p>P100, VoLTE-Netzverträglichkeit und AEC sind Entwicklungs-/Erprobungsaufgaben. Dieser Einkauf ergibt noch kein betriebsbereites Aufzugnotrufgerät.</p></html>'
(OUT/'Einkaufsliste.html').write_text(html,encoding='utf-8')
data=dict(version='0.1',date='2026-12-11',bom=BOM,reuse=REUSE,central_pins=CENTRAL,station_pins=STATION,mcp_connections=MCP,accessories=EXTRA,technical_sources=TECH,eur_priced_subtotal=round(subtotal,2))
(OUT/'Planungsdaten.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
central_unique=[48,38,47,21,18,11,12,13,14,7,8,5,6,9,10,4,43,44]
station_unique=[48,38,47,21,18,17,5,6,10,9,11,4,1,2]
exposed={1,2,3,4,5,6,7,8,9,10,11,12,13,14,17,18,21,38,43,44,47,48}
assert len(central_unique)==len(set(central_unique)) and set(central_unique)<=exposed
assert len(station_unique)==len(set(station_unique)) and set(station_unique)<=exposed
assert not (set(central_unique+station_unique)&{0,3,45,46})
assert sum(x['qty'] for x in BOM if x['ref']=='U1-U3')==3
print(json.dumps(dict(output=str(OUT),manual_pages=r.page,diagram_pages=5,eur_priced_subtotal=round(subtotal,2),pin_checks='PASS: no unintended GPIO overlap; native exposed pins; no boot straps'),ensure_ascii=False))
