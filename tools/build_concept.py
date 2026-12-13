from pathlib import Path
import json, csv, math, html
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable, KeepTogether
from reportlab.lib.pagesizes import A4

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'hardwarekonzept_v01'
OUT.mkdir(parents=True,exist_ok=True)
DATE='11.12.2026'
SOURCES={
'S01':('Raspberry Pi Pico / RP2040','https://www.raspberrypi.com/products/raspberry-pi-pico/'),
'S02':('ADI ADIN2111, 2-Port-MAC/PHY','https://www.analog.com/en/products/adin2111.html'),
'S03':('ADI ADIN1110, MAC/PHY','https://www.analog.com/en/products/adin1110.html'),
'S04':('ADI LTC4296-1, PSE','https://www.analog.com/en/products/ltc4296-1.html'),
'S05':('ADI LTC9111, PD','https://www.analog.com/en/products/ltc9111.html'),
'S06':('ADI SPoE-Referenz und Klassen','https://developer.analog.com/docs/system-level/solutions/reference-designs/ad-rpi-t1lpse-sl/'),
'S07':('Quectel EG915U','https://www.quectel.com/product/lte-cat-1-bis-eg915u-series/'),
'S08':('Quectel Hardwaredesign','https://quectel.com/content/uploads/2024/02/Quectel_EG915U_Series_Hardware_Design_V1.1.pdf'),
'S09':('TI TLV320AIC3104-Q1','https://www.ti.com/product/TLV320AIC3104-Q1'),
'S10':('XMOS XVF3800','https://www.xmos.com/xvf3800/'),
'S11':('XMOS I2S und Firmware','https://www.xmos.com/documentation/XM-014888-PC/pdf/xvf3800_datasheet_v3.2.1.pdf'),
'S12':('ADI MAX98357A','https://www.analog.com/en/products/max98357a.html'),
'S13':('Infineon IM69D130','https://www.infineon.com/part/IM69D130'),
'S14':('Visaton FRS 5 - 8 Ohm','https://visaton.de/de/produkte/chassis/breitband-systeme/frs-5-8-ohm'),
'S15':('TI ISO1212','https://www.ti.com/product/ISO1212'),
'S16':('ST ISO8200BQ','https://www.st.com/resource/en/datasheet/iso8200bq.pdf'),
'S17':('TI TCA6424A','https://www.ti.com/product/TCA6424A'),
'S18':('TI TPS3431','https://www.ti.com/product/TPS3431'),
'S19':('TI ISO7762','https://www.ti.com/product/ISO7762'),
'S20':('Traco THN 15-2411WI','https://www.tracopower.com/de/model/thn-15-2411wi'),
'S21':('TI TPS62130','https://www.ti.com/product/TPS62130'),
'S22':('Waveshare OLED B','https://www.waveshare.com/product/displays/oled/1.3inch-oled-b.htm'),
'S23':('Swissbit Industrial microSD','https://www.swissbit.com/en/products/flash-storage/industrial-microsd-card'),
'S24':('Phoenix Netzteil 2903148','https://www.phoenixcontact.com/en-gb/products/power-supply-trio-ps-2g1ac24dc5-2903148'),
'S25':('Phoenix USV 2906991','https://www.phoenixcontact.com/en-be/products/uninterruptible-power-supply-quint4-ups-24dc-24dc-5-usb-2906991'),
'S26':('Samtec SFM / TFM','https://www.samtec.com/products/sfm'),
'S27':('2N P100-Profil','https://www.2n.com/pl-PL/faqs/Functionality-of-the-P100-Protocol-in-2N-Lift-Products-kA05x000000XjzICAS'),
'S28':('DIN EN 81-28','https://www.dinmedia.de/de/norm/din-en-81-28/342982620'),
'S29':('ISO1212 Referenzschaltung','https://www.ti.com/lit/ds/symlink/iso1212.pdf'),
'S30':('SPE-Magnetik Referenz','https://wiki.analog.com/_media/resources/eval/user-guides/02-073637-01-c.pdf'),
'S31':('Vertrieb ADIN2111','https://www.digikey.com/en/products/detail/analog-devices-inc/ADIN2111BCPZ-R7/15906312'),
'S32':('Vertrieb XVF3800','https://www.mouser.com/en/ProductDetail/XMOS/XVF3800-QF60B-C?qs=ST9lo4GX8V1LV%2FkzWqKdog%3D%3D'),
'S33':('TI LM5164','https://www.ti.com/product/LM5164'),
'S34':('TI TPS7A20','https://www.ti.com/product/TPS7A20'),
'S35':('TI TCA9534A','https://www.ti.com/product/TCA9534A'),
'S36':('Microchip MCP7940N','https://www.microchip.com/en-us/product/MCP7940N'),
'S37':('Phoenix Akku 2320319','https://www.phoenixcontact.com/en-gb/products/battery-unit-ups-batvrla24dc72ah-2320319'),
}

# Functional development BOM. Explicit groups are not a manufacturing BOM.
BOM=[]
def part(id,group,mpn,n,modules,role,status,source,kind='Bauteil'):
    BOM.append(dict(id=id,group=group,mpn=mpn,per_module=n,modules=modules,total=n*modules,role=role,status=status,source=source,url=SOURCES[source][1] if source else '',kind=kind))
part('Z01','Zentrale','Raspberry Pi Pico (RP2040)',1,1,'MCU, USB, 264 KiB SRAM','Festgelegt','S01','Modul')
part('Z02','Zentrale','ADIN2111BCPZ-R7',1,1,'Zwei getrennte 10BASE-T1L-Datenports','Festgelegt','S02')
part('Z03','Zentrale','LTC4296AUK-1#PBF',1,1,'SPoE-PSE; zwei von fünf Ports genutzt','Festgelegt','S04')
part('Z04','Zentrale','ISO7762FDBQR',1,1,'SPI-Trennung zur PSE-Feldseite, 4 vor / 2 zurück','Pin-/Timingprüfung','S19')
part('Z05','Zentrale','EG915U-EU (VoLTE/Analog-Audio)',1,1,'4G-Sprachverbindung, AT über UART','Firmware/Bestellcode freigeben','S07')
part('Z06','Zentrale','TLV320AIC3104-Q1',1,1,'Analoges Modem-Audio auf I2S','Pegelnetzwerk auslegen','S09')
part('Z07','Zentrale','THN 15-2411WI',1,1,'24 V auf isolierte 5 V / 3 A','Thermik prüfen','S20','Modul')
part('Z08','Zentrale','TPS62130RGTR',1,1,'5 V auf 3,8 V / 3 A für Modem','Referenz-L/C dimensionieren','S21')
part('Z09','Zentrale','LM5164DDAR',1,1,'24 V auf 3,3 V für PSE-Logikseite','Referenz-L/C dimensionieren','S33')
part('Z10','Zentrale','SN74AXC4T774PWR',1,1,'UART 3,3 V / 1,8 V, feste Richtungen','Pin-/OE-Prüfung','S08')
part('Z11','Zentrale','TPS7A2018PDBVR',1,1,'Saubere 1,8 V für Codec/Level-Shifter','Strombilanz prüfen','S34')
part('Z12','Zentrale','MCP7940N-I/SN',1,1,'RTC wie Tiny DLTNG','Tiny-Referenz','S36')
part('Z13','Zentrale','ABS07-32.768KHZ-7-T',1,1,'RTC-Quarz 7 pF','Lastkapazität abgleichen','S01')
part('Z14','Zentrale','CR1220 + BS-12-B3AA008',1,1,'Nicht aufladbare RTC-Pufferung','Tiny-Referenz','S01','Baugruppe')
part('Z15','Zentrale','DM3AT-SF-PEJM5',1,1,'microSD-Sockel mit Card Detect','Festgelegt','S23')
part('Z16','Zentrale','Swissbit S-56u, 8 GB, Industrial',1,1,'FAT32-Loggerkarte','Exakten SKU/Bestand bestätigen','S23','Modul')
part('Z17','Zentrale','Waveshare 1.3inch OLED (B)',1,1,'128 x 64, SH1106, I2C konfigurieren','Nur Prototyp / Temperatur offen','S22','Modul')
part('Z18','Zentrale','ASE-12.288MHZ-LC-T',1,1,'Codec-MCLK; Codec erzeugt 16-kHz-I2S-Takte','Clock-Register prüfen','S09')
part('Z19','Zentrale','25-MHz-Quarz + Lastnetzwerk',1,1,'ADIN2111-Referenztakt','Referenzdesign-Stückwerte','S02','Netzwerk')
part('Z20','Zentrale','SPE-Koppelnetzwerk Klasse 12',2,1,'Datenübertrager, Bias-T, Schutz je Port','G01: MPNs/EMV offen','S06','Netzwerk')
part('Z21','Zentrale','PSE-Portnetzwerk Klasse 12',2,1,'MOSFETs, Shunts, Snubber je Port','G01: Referenz-BOM übernehmen','S06','Netzwerk')
part('Z22','Zentrale','Nano-SIM-Sockel + SIM-ESD',1,1,'1,8/3-V-SIM-Anschluss','Layout-/SKU-Freigabe','S08','Netzwerk')
part('Z23','Zentrale','LTE-Antenne B1/3/7/8/20/28, SMA',1,1,'Externe 50-Ohm-Antenne','Einbauort/Typ offen','S07','Baugruppe')
part('Z24','Zentrale','U.FL-Buchse + SMA-Pigtail',1,1,'HF-Übergang zum Gehäuse','Kabel/Stecker abstimmen','S08','Baugruppe')
part('Z25','Zentrale','TYPE-C-31-M-12 + USBLC6-2SC6',1,1,'USB-C an Pico TP2/TP3, VBUS an Pin40; Pico-D1 entfernen','Pico-Rework / USB-Messung','S01','Baugruppe')
part('Z26','Zentrale','TFM-110-02-S-D-A',1,1,'20-poliger I/O-Aufsteckverbinder','Paarung/Stapelhöhe prüfen','S26')
part('Z27','Zentrale','Träger-PCB Zentrale, 4 Lagen',1,1,'Ziel 120 x 90 mm, Testpunkte/SWD','Schaltplan/Layout ausstehend','','PCB')
part('Z28','Zentrale','Stütz-/Filter-/Pegel-/Schutznetzwerke',1,1,'Modem-Elkos, AFE, Buck-L/C, Reset, ESD, Portschutz','G02: nach Schaltplan auflösen','','Netzwerk')
part('Z29','Zentrale','TPS62130RGTR',1,1,'Eigene 3,3 V für ADIN/Codec/OLED; Pico-3V3 nicht parallel schalten','Referenz-L/C dimensionieren','S21')
part('Z30','Zentrale','TCA9534APWR',1,1,'USV-Statuskontakte und lokale Reset-/Serviceleitungen','I2C1-Adresse 0x38 vorsehen','S35')
part('S01','Sprechstelle','Raspberry Pi Pico (RP2040)',1,2,'Lokaler Controller, Paketierung und Taster','Festgelegt','S01','Modul')
part('S02','Sprechstelle','ADIN1110BCPZ-R7',1,2,'Ein 10BASE-T1L-Port über SPI','Festgelegt','S03')
part('S03','Sprechstelle','LTC9111RDE#PBF',1,2,'SPoE-PD, Klasse 12','Festgelegt','S05')
part('S04','Sprechstelle','THN 15-2411WI',1,2,'PD-Spannung auf isolierte 5 V; Last begrenzen','Überdimensioniert für gleiche Teile','S20','Modul')
part('S05','Sprechstelle','XVF3800-QF60B-C',1,2,'AEC, AGC und Geräuschminderung','G03: INT-Host-Firmware/Temperatur','S10')
part('S06','Sprechstelle','IM69D130V01XTSA1',4,2,'Vier PDM-Mikrofone je Raum','Akustik/Array-Layout prüfen','S13')
part('S07','Sprechstelle','W25Q32JVSSIQ',1,2,'32-Mbit-XMOS-Bootflash','XMOS-Referenz/Quad-Modus prüfen','S10')
part('S08','Sprechstelle','MAX98357AETE+',1,2,'I2S-Endstufe, 5 V, auf 1 W begrenzt','TQFN statt WLP','S12')
part('S09','Sprechstelle','FRS 5 - 8 Ohm / Visaton 2231',1,2,'Lautsprecher, mechanisch entkoppeln','Akustische Abnahme','S14')
part('S10','Sprechstelle','24-MHz-Quarz + XMOS-Lastnetzwerk',1,2,'XVF-Systemtakt; Audio-PLL in Firmware','Referenzdesign-Stückwerte','S11','Netzwerk')
part('S11','Sprechstelle','25-MHz-Quarz + Lastnetzwerk',1,2,'ADIN1110-Referenztakt','Referenzdesign-Stückwerte','S03','Netzwerk')
part('S12','Sprechstelle','TPS62130RGTR',1,2,'5 V auf 1,0 V XVF-Core','Sequenz/Strom nach XMOS','S21')
part('S13','Sprechstelle','TPS7A2018PDBVR',1,2,'1,8 V für XVF-Clock/Versorgungsdomain','XMOS-Referenz abgleichen','S34')
part('S14','Sprechstelle','SPE-PD-Koppel-/Schutznetzwerk',1,2,'Übertrager, Bias-T, PD-FETs, Schutz','G01: Referenz-BOM übernehmen','S05','Netzwerk')
part('S15','Sprechstelle','Potentialfreier NO-Notruftaster',1,2,'Mit Widerstands-Endbeschaltung am Taster','Typ/Mechanik nach Einbauort','','Baugruppe')
part('S16','Sprechstelle','10 kOhm 1% / 10 kOhm 1% / 1 kOhm 1%',1,2,'Pull-up, Endwiderstand, Tasterzweig','ADC-Schwellen prüfen','','Netzwerk')
part('S17','Sprechstelle','Gelbe + grüne LED mit Vorwiderständen',1,2,'Anforderung angenommen / Sprache bestätigt','Strom/Optik auslegen','','Netzwerk')
part('S18','Sprechstelle','Sprechstellen-PCB, 4 Lagen',1,2,'Ziel 85 x 85 mm; vier Mikrofonöffnungen','Schaltplan/Layout ausstehend','','PCB')
part('S19','Sprechstelle','Lokale Versorgungs-/ESD-/Resetnetzwerke',1,2,'Pico und Peripherie getrennt mit 3,3 V versorgen; Testpads','G02: nach Schaltplan auflösen','','Netzwerk')
part('S20','Sprechstelle','TPS62130RGTR',1,2,'Eigene 3,3 V für ADIN/XVF-I/O/Mikrofone; Pico-3V3 bleibt getrennt','Referenz-L/C dimensionieren','S21')
part('I01','IO 8/8','TCA6424ARGJR',1,1,'24-Bit-I2C-Portexpander','Festgelegt','S17')
part('I02','IO 8/8','ISO1212DBQR',4,1,'8 isolierte digitale 24-V-Eingänge','Typ-3-Beschaltung auslegen','S15')
part('I03','IO 8/8','ISO8200BQ',1,1,'8 isolierte High-Side-Ausgänge','0,5 A/Kanal; 2 A gesamt als Ziel','S16')
part('I04','IO 8/8','TPS3431SDRBR',1,1,'Hardware-Timeout für Ausgangsfreigabe','100 ms Ziel / Toleranz auslegen','S18')
part('I05','IO 8/8','SN74LVC1G08DBVR',1,1,'UND aus ARM und Watchdog-OK','Pull-downs und Reset prüfen','S18')
part('I06','IO 8/8','SFM-110-02-S-D-A',1,1,'Passender 20-poliger Steckverbinder','Paarung/Stapelhöhe prüfen','S26')
part('I07','IO 8/8','8 x DI-Schutz-/Filter-/LED-Netzwerk',1,1,'RSET/RSENSE, RC, TVS je Kanal','G02: Werte nach S29 berechnen','S29','Netzwerk')
part('I08','IO 8/8','8 x DO-Schutz-/LED-Netzwerk',1,1,'Klemmschutz; induktive Energie prüfen','G02: Lastprofile erforderlich','S16','Netzwerk')
part('I09','IO 8/8','24-V-IO-Verpolschutz + Sicherung + TVS',1,1,'Eigene Lastklemmen; keine Last am B2B-Stecker','G02: Fehlerenergie auslegen','','Netzwerk')
part('I10','IO 8/8','Steckbare Industrieklemmen 3,81 mm',1,1,'DI1..8, DO1..8, 24V_IO, COM-DI, 0V_IO','Polzahl/MPNs im Schaltplan','','Baugruppe')
part('I11','IO 8/8','I/O-PCB 4 Lagen + 4 Abstandshalter',1,1,'Ziel 100 x 70 mm; Isolation bleibt frei','Schaltplan/Layout ausstehend','','PCB')
part('P01','Versorgung','TRIO-PS-2G/1AC/24DC/5 / 2903148',1,1,'120-W-Netzteil für Notruf und Akkuladung','DIN-Schienenbaugruppe','S24','Modul')
part('P02','Versorgung','QUINT4-UPS/24DC/24DC/5/USB / 2906991',1,1,'Externe 24-V-USV, Batteriezustand','Statuskontakte vorsehen','S25','Modul')
part('P03','Versorgung','UPS-BAT/VRLA/24DC/7.2AH / 2320319',1,1,'172,8 Wh nominell; Lasttest erforderlich','Externe USV-Baugruppe, Lieferstatus prüfen','S37','Modul')
part('P04','Versorgung','Separates 24-V-IO-Netzteil >= 2,5 A',1,1,'Nur für externe Ausgangslasten','Optional vorhandene Feldversorgung','','Modul')
part('P05','Installation','Geeignetes Aderpaar 2 x >= 0,5 mm2',1,2,'Je Sprechstelle; Kabine im Lift-Hängekabel','Typ/Länge nach Bestandsaufnahme','S06','Leitung')
part('P06','Installation','Gehäuse + SPE-Klemmen + Zugentlastung',1,3,'1 Zentrale, 2 Sprechstellen; Schirm an Chassis','Mechanik/Einbauort bestimmen','','Baugruppe')
part('P07','Installation','VoLTE-fähige SIM mit Leitstellenfreigabe',1,1,'Sprachtarif, Rückruf, keine reine Daten-SIM','Providerfreigabe','S07','Dienst')

PINS_C=[
(0,'UART0 TX','Modem RX','1,8 V über Z10'),(1,'UART0 RX','Modem TX','1,8 V über Z10'),
(2,'UART0 CTS','Modem Flusskontrolle','Über Z10'),(3,'UART0 RTS','Modem Flusskontrolle','Über Z10'),
(4,'I2C0 SDA','Nur I/O-Steckkarte','3,3 V, separater Bus'),(5,'I2C0 SCL','Nur I/O-Steckkarte','100/400 kHz, Timeouts'),
(6,'I2C1 SDA','RTC, OLED, Codec','Getrennt vom I/O-Bus'),(7,'I2C1 SCL','RTC, OLED, Codec','Tiny-RTC-Pins beibehalten'),
(8,'SPI1 RX','SD MISO','Nur SD-Bus'),(9,'GPIO / CS','SD CS','Pull-up'),(10,'SPI1 SCK','SD CLK','Nur SD-Bus'),(11,'SPI1 TX','SD MOSI','Nur SD-Bus'),
(12,'PIO I2S CLK IN','Codec BCLK','Codec ist Clock-Master'),(13,'PIO I2S WS IN','Codec LRCLK','16 kHz, 32-Bit-Slots'),
(14,'PIO I2S DATA OUT','Codec DAC','Modem TX / P100'),(15,'PIO I2S DATA IN','Codec ADC','Modem RX / P100'),
(16,'SPI0 RX','ADIN2111 MISO / PSE MISO','PSE über ISO7762'),(17,'GPIO / CS','ADIN2111 CS','Pull-up'),
(18,'SPI0 SCK','ADIN2111 / PSE SCK','Busmodus je Gerät umschalten'),(19,'SPI0 TX','ADIN2111 / PSE MOSI','20 MHz Ziel für ADIN'),
(20,'GPIO / CS','PSE CS','Über ISO7762, Pull-up'),(21,'IRQ','ADIN2111 INT','PSE wird gepollt'),
(22,'GPIO Heartbeat','I/O-Watchdog','Nur nach erfolgreichem I/O-Zyklus'),
(26,'GPIO OUT','Modem PWRKEY','Open-Drain-FET'),(27,'GPIO OUT','Modem RESET_N','Open-Drain-FET'),
(28,'ADC2 Reserve','Testpunkt','24-V-Messung über isolierte PSE-Telemetrie'),
]
PINS_S=[
(0,'GPIO','Service-Taste','Lokaler Test, kein Alarmersatz'),(1,'GPIO','Reserve','Testpunkt'),
(2,'GPIO OUT','Gelbe LED','Vorwiderstand'),(3,'GPIO OUT','Grüne LED','Vorwiderstand'),
(4,'I2C0 SDA','Reserve','Testpunkt'),(5,'I2C0 SCL','Reserve','Testpunkt'),
(6,'I2C1 SDA','XVF3800-Steuerung','Adresse nach Firmware'),(7,'I2C1 SCL','XVF3800-Steuerung','3,3-V-Domain prüfen'),
(8,'GPIO','Reserve','Kein SD-Speicher an Sprechstelle'),(9,'GPIO','Reserve','Testpunkt'),
(10,'GPIO','Reserve','Testpunkt'),(11,'GPIO','Reserve','Testpunkt'),
(12,'SPI1 RX','ADIN1110 MISO','3,3 V'),(13,'GPIO / CS','ADIN1110 CS','Pull-up'),
(14,'SPI1 SCK','ADIN1110 SCK','20 MHz Ziel'),(15,'SPI1 TX','ADIN1110 MOSI','3,3 V'),
(16,'GPIO OUT','ADIN1110 Reset','Mit POR verknüpfen'),(17,'IRQ','ADIN1110 INT','Link-/RX-Ereignisse'),
(18,'PIO I2S CLK IN','XVF3800 BCLK','48 kHz / 3,072 MHz BCLK'),
(19,'PIO I2S WS IN','XVF3800 LRCLK','INT-Host-Firmware, 32-Bit-Slots'),
(20,'PIO I2S DATA OUT','XVF3800 DATA0','Fernsignal links = AEC-Referenz'),
(21,'PIO I2S DATA IN','XVF3800 DATA1','Aufbereitetes Mikrofonsignal'),
(22,'GPIO OUT','Audio-Mute','Endstufe aus bei Boot/Linkverlust'),
(26,'ADC0','Überwachter Alarmkontakt','Endwiderstände direkt am Taster'),
(27,'GPIO OUT','XVF3800 Reset','Reset nach Versorgungsequenz'),
(28,'ADC2 Reserve','Testpunkt','Keine direkte PD-Messung über die Isolation'),
]
CONNECTOR=[
(1,'3V3_LOGIC','Zentrale -> IO','Bis 150 mA Ziel'),(2,'GND_LOGIC','Bezug','Kein COM-DI / 0V_IO'),
(3,'I2C0_SDA','Bidirektional','RP2040 GP4'),(4,'GND_LOGIC','Bezug','Zwischen Signalen'),
(5,'I2C0_SCL','Zentrale -> IO','RP2040 GP5'),(6,'GND_LOGIC','Bezug','Zwischen Signalen'),
(7,'IO_HEARTBEAT','Zentrale -> IO','GP22, 10-ms-Zyklus als Ziel'),(8,'GND_LOGIC','Bezug','Keine Lastströme'),
(9,'SYS_RESET_N','Zentrale -> IO','Mit RUN/POR, 3,3-V-Logik'),(10,'IO_PRESENT_N','IO -> Zentrale','Optional auslesbar, kein GP fest vergeben'),
(11,'IO_INT_N','IO -> Zentrale','Reserve; V0.1 pollt I/O'),(12,'IO_FAULT_N','IO -> Zentrale','Reserve; über Expander lesbar'),
(13,'RESERVED','Nicht verbinden','Test/Erweiterung'),(14,'GND_LOGIC','Bezug','Kein Feldbezug'),
(15,'RESERVED','Nicht verbinden','Keine 24 V'),(16,'GND_LOGIC','Bezug','Kein Feldbezug'),
(17,'RESERVED','Nicht verbinden','Keine 24 V'),(18,'GND_LOGIC','Bezug','Kein Feldbezug'),
(19,'RESERVED','Nicht verbinden','Keine 24 V'),(20,'GND_LOGIC','Bezug','Kein Feldbezug'),
]
GATES=[
('G01','SPE-Kopplung und PSE/PD-Leistung','Referenz-BOM für Klasse 12 portieren: gekoppelte Induktivitäten, Übertrager, FETs, Shunts, Snubber, TVS. Nicht durch beliebige Ethernet-Magnetik ersetzen.','Laborlink, Kurzschluss, Rückspeisung, EMV und Einschaltstrom testen.'),
('G02','Schaltplan und Fertigungs-BOM','Netzwerkpositionen in Einzel-MPNs auflösen; LDO-Lasten, Widerstände, Toleranzen und Klemmen festlegen.','ERC/DRC, Strom-/Thermikrechnung und unabhängige Schaltplanprüfung.'),
('G03','XVF3800 Firmware und Temperatur','INT-Host-Clock-Master 48 kHz mit bidirektionalem I2S beschaffen/builden. DATA2 zum DAC, AEC-Referenz links. C-Variante ist keine pauschale -40/+85-Grad-Freigabe.','Am XK-VOICE-SQ66 Takte, Kanalrouting, Doppeltalk, Versorgung und Lizenz prüfen.'),
('G04','Modem und P100','EG915U-EU Bestellcode, VoLTE-Firmware, Betreiberprofil, SIM und analoge Audioanbindung mit Anbieter festschreiben.','Alle 16 DTMF-Zeichen bidirektional, Wiederholung, Timeout, Rückruf mit Ziel-Leitstelle.'),
('G05','Hängekabel','Tatsächliche Länge, Schleifenwiderstand warm, Paaraufbau, Isolation, Schirm und Bewegungsfreigabe fehlen.','Schlechtester Kabinenstand, laufender Antrieb, Spannungsabfall und Linkreserve.'),
('G06','Notstrom und Akkualterung','USV-Statuskontakte integrieren; Abschaltung der SPE-Versorgung vor Unterschreiten der freigegebenen PSE-Spannung.','1-h-Lastprofil plus Reserve mit gealtertem/kaltem Akku nachweisen.'),
('G07','8/8-I/O','Eingangsschwellen/Entprellung und reale Lasten einschließlich induktiver Energie festlegen.','8 x 0,5 A einzeln und 2 A gesamt, Kurzschluss, Erwärmung, Start/Reset/Busfehler.'),
('G08','Aufzugnotruf-Gesamtsystem','Anforderungsmatrix EN 81-28, zutreffende Bedien-/Zugänglichkeits- und EMV-Anforderungen.','Prüfplan mit Fachstelle, Leitstelle und Anlagenverantwortlichem abarbeiten.'),
]

SPEC=dict(date=DATE,revision='V0.1',bom=BOM,pins_c=PINS_C,pins_s=PINS_S,connector=CONNECTOR,gates=GATES,sources={k:dict(title=v[0],url=v[1]) for k,v in SOURCES.items()})
(OUT/'hardwarekonzept_daten.json').write_text(json.dumps(SPEC,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'stueckliste.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Pos','Baugruppe','MPN/Typ','pro Modul','Module','Gesamt','Funktion','Freigabe','Quelle','Art'])
    for r in BOM:w.writerow([r['id'],r['group'],r['mpn'],r['per_module'],r['modules'],r['total'],r['role'],r['status'],r['url'],r['kind']])

NAVY=colors.HexColor('#233B50'); BLUE=colors.HexColor('#336B87'); PALE=colors.HexColor('#EDF3F6'); GRAY=colors.HexColor('#55616A')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleX',fontName='Helvetica-Bold',fontSize=24,leading=28,textColor=NAVY,spaceAfter=12))
styles.add(ParagraphStyle(name='H1x',fontName='Helvetica-Bold',fontSize=16,leading=20,textColor=NAVY,spaceAfter=10))
styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=8))
styles.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=8,leading=10.4,spaceAfter=5))
styles.add(ParagraphStyle(name='CellX',fontName='Helvetica',fontSize=8,leading=10))
styles.add(ParagraphStyle(name='HeadX',fontName='Helvetica-Bold',fontSize=8,leading=10,textColor=NAVY))
story=[]
def para(t,style='BodyX'):return Paragraph(t,styles[style])
def p(t):story.append(para(t))
def title(t):story.append(para(t,'H1x'))
def page(t):
    if story:story.append(PageBreak())
    title(t)
def table(head,rows,widths):
    data=[[para(html.escape(str(x)),'HeadX') for x in head]]+[[para(html.escape(str(x)),'CellX') for x in row] for row in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PALE),('LINEBELOW',(0,0),(-1,0),0.7,BLUE),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3),('LINEBELOW',(0,1),(-1,-1),0.2,colors.HexColor('#DDE4E8'))]))
    story.append(t);story.append(Spacer(1,8))
class Architecture(Flowable):
    def __init__(self):super().__init__();self.width=495;self.height=210
    def draw(self):
        c=self.canv
        def box(x,y,w,h,top,sub):
            c.setFillColor(PALE);c.setStrokeColor(BLUE);c.roundRect(x,y,w,h,5,fill=1,stroke=1)
            c.setFillColor(NAVY);c.setFont('Helvetica-Bold',9);c.drawCentredString(x+w/2,y+h-17,top)
            c.setFont('Helvetica',8);c.drawCentredString(x+w/2,y+12,sub)
        box(0,142,220,58,'ZENTRALE RP2040','4G/P100, OLED, SD, RTC, ADIN2111')
        box(275,142,220,58,'I/O-AUFSTECKKARTE','8 DI / 8 DO, isolierte Feldseite')
        c.setStrokeColor(BLUE);c.line(220,171,275,171);c.setFont('Helvetica',7);c.drawCentredString(247,181,'I2C + WD')
        box(0,10,220,62,'FAHRKORB','RP2040, ADIN1110, AEC, Mikrofonarray')
        box(275,10,220,62,'MASCHINENRAUM','Gleiche Sprechstellenhardware')
        c.line(75,142,75,72);c.line(170,142,170,107);c.line(170,107,385,107);c.line(385,107,385,72)
        c.setFillColor(NAVY);c.setFont('Helvetica-Bold',8);c.drawString(81,112,'2 Adern');c.drawString(280,113,'2 Adern')
        c.setFont('Helvetica',7);c.drawString(81,99,'Daten + SPoE');c.drawString(280,99,'Daten + SPoE')
story.append(para('RP2040-Notrufprototyp','TitleX'))
p('Fest eingeplante Zweidrahtanbindung, zwei Sprechstellen und aufsteckbare 8/8-I/O-Erweiterung. Hardwarekonzept V0.1 vom '+DATE+'.')
story.append(Architecture())
p('<b>Umfang:</b> 1 Zentrale, 2 identische aktive Sprechstellen, 1 I/O-Steckkarte. Je Sprechstelle ein eigenes Aderpaar und ein eigener geschützter Speiseport. Ein externer VoLTE-Sprachkanal. Lokale Gegensprechverbindung auch ohne Mobilfunk.')
p('<b>Entwicklungsstand:</b> Bauteil- und Schnittstellenkonzept mit prüfbarer Pinplanung und Mengenstückliste. Noch kein Schaltplan, kein Platinenlayout und keine Fertigungsfreigabe. Die als Netzwerke bezeichneten Stücklistenpositionen sind vor Bestellung der kundenspezifischen PCBs in Einzelteile aufzulösen.')
p('Verbindlich vorgesehen: 10BASE-T1L-Datenstrecke mit SPoE-Stromversorgung. RP2040 auf allen drei Rechnerknoten. USB-Konfiguration, OLED, SD und RTC an der Zentrale. Die 24-V-Ausgangslasten werden separat versorgt.')

page('1  Zweidrahtstrecke und Leitungsauslegung')
p('Die Zentrale verwendet einen ADIN2111 mit zwei 10BASE-T1L-Ports und einen LTC4296-1 als PSE. Jede Sprechstelle verwendet einen ADIN1110 und einen LTC9111 als PD. Daten- und Speiseteil werden über eine vollständige SPoE-Koppelschaltung verbunden. Vier Leitungsenden benötigen jeweils ein qualifiziertes Koppelnetzwerk. [S02-S06]')
table(['Anforderung','V0.1-Festlegung'],[
('Topologie','Zwei Punkt-zu-Punkt-Strecken. Keine Parallelschaltung der Sprechstellen.'),('Leitungen','Je Strecke genau zwei Betriebsadern. Optionaler Schirm wird am Chassis angeschlossen und ist keine Betriebsader.'),('Versorgung','SPoE-Klasse 12, 24 V nominell. PSE-Ausgang innerhalb 20-30 V.'),('Leistungsgrenze','Klasse 12: bis 8,4 W am PD bei Einhaltung der Klassenbedingungen. Geplante Sprechstelle: höchstens 5 W hinter dem isolierten Wandler.'),('Leitungswiderstand','Klasse-12-Grenze: 9,5 Ohm Schleifenwiderstand. Warmer Leiter und Steckkontakte sind einzurechnen.'),('Erster Prüfkorridor','Bis 100 m je Strecke, Kupfer >= 0,5 mm2 je Ader; Daten- und Bewegungsfreigabe des konkreten Kabels zusätzlich erforderlich.')],[125,370])
p('Beispiel: R20 = 2 x 0,0175 x 100 / 0,5 = 7,0 Ohm. Bei 70 Grad C ergibt sich mit alpha = 0,00393/K etwa 8,38 Ohm. Mit 0,5 Ohm Kontaktreserve: 8,88 Ohm. Bei 0,632 A und 20 V PSE bleiben rechnerisch etwa 14,39 V am PD. Das ist eine Planungsrechnung, kein Kabelnachweis. [S06 für Klassengrenzen]')
p('Die Hersteller-Referenz AD-RPI-T1LPSE-SL dient als Schaltungsgrundlage für PSE und Datenkopplung, nicht als direkt auf den Pico steckbares Modul. Ihr SPI-/SCCP-Steuerteil muss auf den RP2040 portiert werden. Magnetik, Speiseinduktivitäten, Shunts und Schutzbauteile sind nach Klasse 12 zu übernehmen und zu prüfen. [S06]')
p('Der 24-V-USV-Ausgang ist nicht über den gesamten Batterieentladebereich automatisch PSE-konform. Ein Sperrpunkt mit Reserve über 20 V und eine Unterspannungsmeldung sind vorgesehen. Die Spannungsreserve ist unter Last zu messen.')

page('2  Zentrale und Mobilfunk')
table(['Block','Konkrete Ausführung'],[
('Rechenkern','Pico/RP2040 als bestücktes Modul auf eigener 4-Lagen-Trägerplatine. Kein USB-Host für das Modem.'),('Mobilfunk','EG915U-EU, UART mit RTS/CTS und 1,8-V-Level-Shifter. Eigener 3,8-V-/3-A-Zweig. Modem-Service-USB an separaten Testanschluss.'),('Audio-Brücke','TLV320AIC3104-Q1: differentielles analoges Modem-Audio, I2S zum RP2040. MCLK 12,288 MHz. Codec erzeugt BCLK/LRCLK für 16 kHz.'),('Datenports','ADIN2111 am SPI0. LTC4296-1 teilt sich diesen SPI-Bus mit eigenem CS und galvanischer SPI-Trennung.'),('Speicher','microSD auf separatem SPI1. RTC MCP7940N. Konfiguration zusätzlich intern im Flash mit A/B-Kopie und CRC.'),('Anzeige','Waveshare OLED (B), SH1106, I2C. Gezielter Treiberport statt unveränderter Nutzung des SH1107-Treibers.'),('Versorgung','THN 15-2411WI trennt die gesamte lokale Logik inklusive Modem galvanisch von der 24-V-Speise-/Feldseite.')],[115,380])
p('Das Modem bleibt für den digitalen Audiopfad offen, V0.1 nutzt jedoch bewusst den dokumentierten analogen Audioanschluss. Damit hängt das Grundkonzept nicht von einer noch ungeprüften PCM-Firmwareoption ab. DTMF-Erzeugung und Auswertung erfolgen im nativen Audiopfad beziehungsweise über den nachgewiesenen Modem-Ereignispfad. [S07-S09]')
p('Die Audio-Pegel dürfen nicht direkt verbunden werden: differenzielle Mikrofon-/Ausgangspegel, Common-Mode, Kopplungskondensatoren, Dämpfung und Bias sind nach beiden Datenblättern festzulegen. P100 wird vor Sprach-Nachbearbeitung ausgewertet. Für die Protokollphase werden Nutzermikrofone stumm geschaltet.')
p('USB-C wird beim Pico-Prototyp über kurze Leitungen an TP2 (USB D-) und TP3 (USB D+) sowie VBUS an Pin 40 angeschlossen. D1 auf diesem neuen Pico-Modul wird entfernt, damit USB-VBUS den VSYS-Zweig nicht speist. Der originale Micro-USB-Port wird nicht gleichzeitig verwendet. Nodes werden ebenfalls nur extern versorgt; USB-Programmierzugang mit entferntem D1 oder SWD vorsehen. Pin-/Padzuordnung vor Aufbau gegen die konkrete Pico-Revision prüfen. Gerätebetrieb und Logexport laufen über CDC; die Live-SD wird Windows nicht als beschreibbares Laufwerk übergeben.')
p('Ein TCA9534A an I2C1 erfasst die potentialfreien USV-Meldekontakte ohne Verbindung zur USV-Masse und steuert Reset-/Serviceleitungen. Die 24-V-Spannung wird über die bereits isolierte PSE-Telemetrie erfasst, nicht über einen ADC-Spannungsteiler über die Isolationsgrenze. Eigene 3,3-V-Regler versorgen die Peripherie und werden nicht mit dem Pico-3V3-Ausgang parallel geschaltet.')

page('3  Zwei identische aktive Sprechstellen')
p('Jede Sprechstelle besteht aus Pico/RP2040, ADIN1110, LTC9111, isolierter Versorgung und eigenem Audiozweig. Das Viermikrofon-Array entspricht dem XVF3800-Ansatz. Vier Mikrofone sind Teil dieser konkreten AEC-Lösung und keine allgemeine Voraussetzung für einen Notruf. [S03, S05, S10-S14]')
table(['Audiofunktion','Festlegung'],[
('Mikrofone','4 x IM69D130 je Sprechstelle. PDM direkt zum XVF3800. Keine langen Mikrofonleitungen zwischen den Räumen.'),('Echounterdrückung','XVF3800 je Raum. AEC berücksichtigt den eigenen Lautsprecher auch beim lokalen Gespräch.'),('I2S','Geplante INT-Host-Firmware als Clock-Master mit 48 kHz und 32-Bit-Stereoslots; RP2040 als Slave. Freigabepunkt G03.'),('Lautsprecher','XVF-DATA2 zum MAX98357A. 8-Ohm-Visaton FRS 5. Software-/Gain-Begrenzung auf zunächst 1 W.'),('Netzaudio','16 kHz / 16 Bit / mono. Umrechnung zwischen 48-kHz-I2S und 16-kHz-Paketen im RP2040.'),('Taster','Potentialfreier Kontakt. Endwiderstand direkt am Taster. Eingangsüberwachung über ADC, nicht über die allgemeine I/O-Karte.'),('Anzeigen','Gelb für angenommene Anforderung, Grün erst nach definiertem Verbindungszustand. Link-/Audiofehler melden.')],[112,383])
p('Der RP2040 sendet das Fernsignal auf den linken Referenzkanal des XVF3800 und erhält aufbereitetes Mikrofon-Audio zurück. Das an den Verstärker ausgegebene DATA2-Signal muss mit dem AEC-Referenzpfad übereinstimmen. Reine Mikrofonaufnahme ohne funktionierende Referenz wäre keine Freisprechlösung. [S11]')
p('Die Firmware-Taktrolle ist zwingend vor dem eigenen Layout zu bestätigen. Eine beliebige USB-Firmware ist nicht automatisch ein bidirektionales I2S-INT-Host-Image. Für den ersten Audio-Nachweis sind zwei XMOS XK-VOICE-SQ66 sinnvoll; sie ersetzen in dieser Testphase DSP, Mikrofone und Bootnetzwerk und werden nicht zusätzlich in die kompakte Hardware eingebaut. [S10]')
p('Geplanter Tasterzweig: 10-kOhm-Pull-up lokal, 10-kOhm-Endwiderstand, 1-kOhm-Zweig über den Schließer. Idealwerte: Ruhe 1,65 V, betätigt etwa 0,28 V, Kurzschluss 0 V, Leitungsbruch 3,3 V. Schwellen mit Toleranzen/Leitung/EMV auslegen. Kein Anschluss an fremdgespeiste Tasterkontakte.')

page('4  Aufsteckbare 8/8-I/O-Karte')
p('Die Karte sitzt an einem eigenen RP2040-I2C0-Bus. Ein TCA6424A stellt die lokalen Steuerleitungen bereit; vier ISO1212 erfassen acht 24-V-Eingänge. Der ISO8200BQ schaltet acht High-Side-Ausgänge. Der 20-polige Steckverbinder führt ausschließlich Logiksignale und Logikversorgung. [S15-S18]')
table(['Funktion','Spezifikation als Entwicklungsziel'],[
('Digitale Eingänge','24 V DC nominell, 0-30 V Betrieb. Typ-3-Auslegung: LOW bis 5 V, HIGH ab 11 V. 5-V-Logik ist kein garantierter HIGH-Zustand.'),('Eingangsgruppen','Vier Zweiergruppen gemäß ISO1212-Beschaltung. Feldbezüge nicht mit GND_LOGIC verbinden. Keine zugesicherte Einzelkanaltrennung innerhalb jeder Zweiergruppe.'),('Potentialfreie Kontakte','Über schaltbare oder steckbare 24-V-Abfragespeisung nutzbar. Keine automatische Drahtbruchdiagnose einfacher Kontakte.'),('Ausgänge','8 x geschaltetes +24 V, jeweils Ziel 0,5 A. Vorläufig 2 A Summenstrom. Keine potentialfreien Kontakte.'),('Lastversorgung','Eigene Klemme 24V_IO / 0V_IO. Separates Netzteil oder vorhandene Feldversorgung. Externe Lasten hängen nicht am Notrufakku.'),('Diagnose','Gemeinsame FAULT-Meldung des ISO8200BQ, Kommunikationsfehler und Logikzustand. Kein zugesicherter Istspannungs-/Laststromnachweis je Kanal.'),('Start/Fehler','Alle Ausgänge aus bei Boot, Reset und fehlendem Heartbeat. Neu-Freigabe erst nach gültigem Initialisierungslauf.')],[118,377])
p('Portbelegung des TCA6424A: P00-P07 = DI1-DI8; P10-P17 = DO1-DO8; P20 = ARM; P21 = FAULT_N; P22 = optional IO_24V_OK über isolierte Erfassung; P23-P27 = Reserve. Rücklesen eines Ausgangsregisters ist keine Messung der tatsächlich geschalteten Lastspannung.')
p('Ein TPS3431 überwacht einen dedizierten GP22-Heartbeat. Ein Logik-UND verknüpft Watchdog-OK und ARM mit OUT_EN. ARM und die Ausgangsdaten bekommen Pull-downs. Die Firmware schreibt zunächst alle Ausgangsregister auf 0, bevor sie Pins als Ausgänge schaltet. Watchdog-Timeout-Ziel: 100 ms mit ausgerechneter Toleranz. Der interne Isolations-Watchdog des Ausgangstreibers ersetzt diese Überwachung nicht.')
p('Die galvanische Trennung gilt nur bei erhaltener Masseführung: USB/MCU/Codec liegen auf GND_LOGIC; PSE und Eingang der isolierten Wandler auf GND_24V; die I/O-Lastseite auf 0V_IO. USB-Schirm und Kabelschirme werden nach EMV-Konzept an Chassis geführt. Montagebolzen, Oszilloskopmasse und Messleitungen dürfen die Trennung nicht unbemerkt überbrücken.')

page('5  Pinplan der Zentrale')
p('Die folgende Belegung nutzt ausschließlich die herausgeführten Pico-GPIOs. GP23/24/25 werden nicht für externe Funktionen verplant. USB D+/D- und SWD sind zusätzliche dedizierte Anschlüsse. PIO-Programme und DMA-Prioritäten sind noch zu implementieren.')
table(['GP','Funktion','Anschluss','Bedingung'],PINS_C,[28,111,170,186])
p('SPI0-Transaktionen zu ADIN und PSE werden begrenzt und mit getrennten Chip-Selects ausgeführt. SPI1 gehört ausschließlich der SD. Ein langsamer oder defekter Datenträger darf den Audiopfad nicht sperren. ADIN- und PSE-Reset folgen der POR-/RUN-Schaltung; Software-Reset erfolgt zusätzlich über Register.')

page('6  Pinplan der Sprechstellen')
table(['GP','Funktion','Anschluss','Bedingung'],PINS_S,[28,111,170,186])
p('Lokale Audio- und Netzwerktakte sind unabhängig. Der RP2040 benötigt eine FIFO-/Taktabweichungsregelung und Abtastratenumsetzung. Ein starrer Paketpuffer allein verhindert auf Dauer keine Über-/Unterläufe. Bei Linkverlust Endstufe stummschalten und den Fehler lokal anzeigen.')

page('7  Stecker und externe Anschlüsse')
p('J_IO: Samtec TFM/SFM, 2 x 10, Raster 1,27 mm. Pinplan als Projektdefinition; mechanische Paarung und Stapelhöhe vor Layout prüfen. Vier Abstandshalter nehmen Kabel- und Steckkräfte auf. Die Karte wird spannungslos gesteckt. [S26]')
table(['Pin','Signal','Richtung','Hinweis'],CONNECTOR,[29,111,125,230])
table(['Außenanschluss','Belegung'],[
('J_PWR','24V_NOTRUF / 0V_24V / Chassis, externe USV'),('J_CAB','SPE1+ / SPE1-; Schirmkontakt separat am Chassis'),('J_MR','SPE2+ / SPE2-; Schirmkontakt separat am Chassis'),('J_IO_PWR','24V_IO / 0V_IO auf der I/O-Karte'),('J_DI / J_DO','8 Eingänge mit Gruppenbezug; 8 Ausgänge mit Lastbezug'),('USB-C','Service-Daten zum RP2040, keine Gesamtversorgung'),('SMA','Externe LTE-Antenne'),('Testanschlüsse','SWD an allen RP2040, Modem-USB, Audio, Versorgung und SPI')],[110,385])

page('8  Leistungsbudget, Akku und Fehlerverhalten')
table(['Verbraucher','Annahme / Grenze'],[
('Zentrale hinter 5-V-Isolation','Bis 12 W einschließlich Modem-Spitzen als Planungsbudget; 15-W-Wandler mit Temperatur-Derating prüfen.'),('Sprechstellen','Je 5 W hinter dem Wandler, Wirkungsgrad zunächst 85% angenommen: je 5,88 W am PD. Unter Klasse-12-Grenze 8,4 W.'),('PSE + Leitung + Reserven','Auslegung bis 2 x 12,63 W PSE-Leistung sowie zentrale Wandlungsverluste. Reservierter USV-Lastwert: 40 W.'),('Notrufakku','24 V x 7,2 Ah = 172,8 Wh nominell. Mit 85% nutzbarem Pfadwirkungsgrad und 60% Kapazitätsfaktor: 88,1 Wh.'),('Rechnerische Laufzeit','88,1 Wh / 40 W = etwa 2,20 h. Last-, Temperatur- und Alterungstest bleiben erforderlich.'),('I/O-Lasten','24 V x 2 A = 48 W zusätzlich; eigene Versorgung. Bei 4 A wären es 96 W und eine neue thermische Auslegung.')],[143,352])
p('Der 40-W-Wert ist ein reserviertes Entwicklungsbudget, kein Messwert. Die 60% sind eine konservative Annahme für nutzbare Kapazität einschließlich Alterung/Temperatur, kein Hersteller-Akkukennwert. Wenn die USV-Wandlung bereits im gemessenen Lastwert enthalten ist, darf sie bei der endgültigen Rechnung nicht doppelt berücksichtigt werden.')
p('Die 24-V-/5-A-Netzteilreserve berücksichtigt den Notrufbetrieb und Akkuladung. Netzteil, USV und Akku sind externe DIN-Schienenbaugruppen und nicht im kompakten Zentralgehäuse enthalten. Temperatur, USV-Abschaltpunkt und Entladekurve müssen zusammen geprüft werden. [S24-S25]')
table(['Fehler','Vorgesehenes Verhalten'],[
('SD fehlt / hängt','Notruf bleibt aktiv. Logverlust anzeigen, SD-Aufträge abbrechen.'),('I/O-Bus hängt','Eigenen Bus zurücksetzen; I/O-Heartbeat endet, Ausgänge aus. Notruf läuft weiter.'),('Eine Sprechstelle kurzgeschlossen','Nur ihr PSE-Port wird abgeschaltet. Zweiter Port bleibt verfügbar, gemeinsamer Controller bleibt ein Ausfallpunkt.'),('RTC ungültig','UTC als unbekannt kennzeichnen; monotone Zeiten weiterführen. Notruf nicht sperren.'),('Mobilfunk ausgefallen','Lokale Kommunikation bleibt möglich; Störung anzeigen und Wiederanmeldung versuchen.')],[135,360])

page('9  Firmware, P100 und Bedienung')
p('Native C/C++-Firmware mit Pico SDK. Audio-DMA/PIO und Paketverarbeitung haben Vorrang. Prototypziel: höchstens 64 KiB für Audio-/Netzpuffer pro RP2040, übriger SRAM für Protokoll, USB und Dateioperationen. Tatsächlicher RAM-Verbrauch, IRQ-Latenz und Worst-Case-SD-Zeiten sind zu messen.')
p('Lokales Netzformat: 16-kHz-Mono-PCM, 16 Bit, 10-ms-Pakete mit 160 Samples = 320 Nutzbytes. Hinzu kommen Kennung, Sequenz und Fehlererkennung. Ethernet-FCS schützt die Strecke; Alarmmeldungen erhalten zusätzlich Bestätigung und Wiederholung. Vier gleichzeitige Richtungen bei zwei Sprechstellen liegen mit Overhead voraussichtlich unter 2 Mbit/s; SPI und MCU werden unter Last geprüft.')
p('Jede Station priorisiert Tasterereignisse gegenüber Audio. Die Zentrale hält Kabinennotruf, Maschinenraumruf, lokalen Sprechbetrieb und Prüfruf als getrennte Zustände. Ein ausbleibender Heartbeat wird als Störung erkannt. Eine lokale Quittung darf keine erfolgreiche Leitstellenannahme vortäuschen.')
p('<b>P100-Profil:</b> Typen für Sprachnotruf, Störung und Prüfruf; Identifikation, Datenlänge und Prüfsumme; Start D, Bestätigung A, Wiederholung C. Die öffentlich dokumentierte 2N-Implementierung ist die erste Testreferenz. Vollständigkeit wird über vereinbartes Leitstellenprofil und reale Gegenstelle definiert, nicht aus der bloßen Existenz von DTMF abgeleitet. [S27]')
p('Zu prüfen sind alle 16 Zeichen, insbesondere A-D, in beiden Richtungen. DTMF-Erkennung als Goertzel-/Filterbank mit Pegel-, Twist- und Zeitprüfung im nativen Audiopfad. Die Auswahl zwischen Audio-Tönen und Modem-Ereignissen erfolgt anhand des End-to-End-Tests. Fehlender Handshake führt zu definierten Wiederholungen und Ersatzrufzielen.')
p('USB-CDC: versionierte Nachrichten für hello, status, time, configure, logs und Testfunktionen. Konfigurationsübernahme atomar und nach Validierung. Aktive Notrufe verhindern Updates/Neustarts. Diagnose und Protokollierung laufen auch ohne SD. Ein Notrufgerät darf beim PC-Anschluss nicht wie das bisherige Downloadgerät in einen exklusiven PC-Dateimodus wechseln.')
p('RTC, SD-Grundlagen und Bedienmuster aus Tiny DLTNG werden portiert. Das bisherige UF2 bleibt ein anderes Hardwareziel. Für SH1106 statt SH1107, zwei SPI-Busse und das eigene Pinprofil ist eine gesonderte Firmware nötig.')

def bom_page(group,label):
    page(label)
    rows=[(r['id'],r['mpn'],str(r['total']),r['role']+'; '+r['status']+((' ['+r['source']+']') if r['source'] else '')) for r in BOM if r['group']==group]
    table(['Pos','Teil / Typ','Menge','Funktion und Freigabe'],rows,[32,155,48,260])
    p('Mengen beziehen sich auf genau ein Gesamtsystem. Bauteile der Pico-Module werden nicht nochmals gezählt. Netzwerkpositionen sind abgegrenzte Funktionsgruppen und noch keine vollständigen Fertigungspositionen. Die Excel-Datei enthält pro-Modul-Mengen, Modulanzahl und berechnete Systemmengen.')
bom_page('Zentrale','10  Stückliste Zentrale')
bom_page('Sprechstelle','11  Stückliste beider Sprechstellen')
bom_page('IO 8/8','12  Stückliste I/O-Steckkarte')
page('13  Versorgung, Installation und Prototypbeschaffung')
table(['Pos','Teil / Typ','Menge','Funktion / Freigabe'],[(r['id'],r['mpn'],str(r['total']),r['role']+'; '+r['status']) for r in BOM if r['group'] in ('Versorgung','Installation')],[32,170,34,259])
p('<b>Empfohlene erste Laborbeschaffung:</b> 3 Pico-Module; 1 AD-RPI-T1LPSE-SL oder EVAL-ADIN2111EBZ mit passender PSE-Evaluation; 2 ADIN1110-Evaluationen mit passender PD-Kopplung; 2 XK-VOICE-SQ66; 1 EG915U-EU-Evaluation mit zugänglichem Analog-Audio; 1 Codec-Evaluation; SD/RTC/OLED und ein strombegrenztes Labornetzteil. Die Pinanschlüsse werden adaptiert. Ein Raspberry-Pi-HAT ist kein direkt passendes Pico-Aufsteckmodul. Exakte Kit-Inhalte und Verfügbarkeit vor Kauf prüfen.')
p('Diese Laborbaugruppen ersetzen die zugehörigen kompakten Schaltungsblöcke während der Verifikation. Sie sind keine zusätzlich zu bestückenden Serienkomponenten. Damit werden Zweidrahtversorgung, Audio und P100 vor dem ersten kundenspezifischen Layout geprüft.')
p('Verfügbarkeit: ADIN2111 und XVF3800 sind bei etablierten Distributoren gelistet; Herstellerseiten führen die ausgewählten Bausteinfamilien. Keine verbindlichen Mengen-/Lieferzeitzusagen oder vollständige Warenkorbprüfung. Modem-Bestellcode, Speicherkarte, Magnetik und Klemmen bleiben gezielte Beschaffungsfreigaben. Preise sind nicht geschätzt und nicht als Angebot dargestellt. [S31-S32]')

page('14  Freigabe- und Prüfplan')
for gid,name,condition,test in GATES:
    story.append(para(gid+'  '+name,'HeadX'));p(condition);story.append(para('Nachweis: '+test,'SmallX'))
p('Normgrundlage für den vorgesehenen Aufzugseinsatz ist insbesondere EN 81-28. Die vollständige Norm und die jeweils zutreffenden ergänzenden Anforderungen sind in eine Anforderungsmatrix zu übertragen. Ein zertifiziertes Einzelmodul macht das neu entwickelte Gesamtsystem nicht automatisch zu einem freigegebenen Aufzugnotrufsystem. [S28]')
p('Temperaturziel für den ersten Laborprototyp: +5 bis +40 Grad C Umgebung, ohne Kondensation. Das ist ein Entwicklungsziel, keine geprüfte Gerätefreigabe. Für die industrielle Serienausführung sind insbesondere XVF3800-C, OLED, Pico-Modul, Akku und Gehäuse als Gesamtheit neu zu bewerten.')

page('15  Quellen und nachvollziehbare Annahmen')
p('Herstellerunterlagen und Distributorlistungen wurden am '+DATE+' recherchiert. Quellen belegen Bauteileigenschaften, nicht die bereits erfolgreiche Integration. Strombudgets, Pinbelegung, Abmessungsziele und Prüfgrenzen sind eigene Entwicklungsfestlegungen. Die detaillierte ADI-Referenz [S06] ist die Grundlage für die SPoE-Klassengrenzen.')
for k,(name,url) in SOURCES.items():
    story.append(para('<b>'+k+' '+html.escape(name)+'</b><br/><link href="'+html.escape(url,quote=True)+'" color="#336B87">'+html.escape(url)+'</link>','SmallX'))
p('Lokale Tiny-Grundlagen: firmware/bench/bench_profile.py; firmware/j2u/rtc_mcp7940.py; firmware/j2u_d7_r2_f4r1/native_dtco.c; hardware/rev_g34j2u_d7_r2_f4r1/BOM.csv. Geprüft wurde die Quellstruktur, kein angeschlossenes Gerät. Das Tiny-Projekt wurde nicht verändert.')

def footer(c,doc):
    c.saveState();c.setStrokeColor(colors.HexColor('#CFDAE0'));c.line(42,40,553,40)
    c.setFont('Helvetica',8);c.setFillColor(GRAY);c.drawString(42,27,'RP2040-Notrufprototyp  |  V0.1  |  '+DATE);c.drawRightString(553,27,str(doc.page));c.restoreState()
pdf=OUT/'Hardwarekonzept_RP2040_Zweidraht_V01.pdf'
SimpleDocTemplate(str(pdf),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=54,title='RP2040-Notrufprototyp mit Zweidraht und 8/8-I/O',author='Hardwarekonzept').build(story,onFirstPage=footer,onLaterPages=footer)
(ROOT/'START_HIER.txt').write_text('RP2040-Notrufprototyp - Hardwarekonzept V0.1, 11.12.2026\n\nErgebnisordner: output/hardwarekonzept_v01\n- Hardwarekonzept_RP2040_Zweidraht_V01.pdf\n- Stueckliste_RP2040_Zweidraht_V01.xlsx\n- stueckliste.csv\n\nFest geplant: 1 Zentrale, 2 aktive Zweidraht-Sprechstellen und 1 aufsteckbare 8/8-I/O-Karte.\nEntwicklungs-BOM mit gekennzeichneten Netzwerkpositionen; noch keine Fertigungsfreigabe.\n',encoding='utf-8')
print(json.dumps({'pdf':str(pdf),'bom_rows':len(BOM),'sources':len(SOURCES)},ensure_ascii=False))
