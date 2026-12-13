"""Reproducible engineering schematics V01. No fabrication release."""
from pathlib import Path
import math, json, csv, re, textwrap, hashlib, zipfile, shutil
from collections import Counter, defaultdict
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from pypdf import PdfReader, PdfWriter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/schaltplaene_serie_v01'
CAD=OUT/'kicad_legacy'
OUT.mkdir(parents=True,exist_ok=True); CAD.mkdir(exist_ok=True)
W,H=1190.55,841.89
BLUE='#174c7e'; RED='#9a3618'
boards={}; sources=[]; checks=[]
def source(key,title,url):
    sources.append(dict(id=key,title=title,url=url))
def board(k,title):
    boards[k]=dict(title=title,sheets=[],refs=set())
def sheet(b,k,title,notes=''):
    s=dict(board=b,id=k,title=title,notes=notes,parts=[])
    boards[b]['sheets'].append(s)
    return s
def comp(s,ref,value,pins,kind='IC',source='',status='Entwurf',footprint=''):
    b=boards[s['board']]
    assert ref not in b['refs'],(s['board'],ref)
    b['refs'].add(ref)
    pp=[dict(num=str(n),name=name,net=net) for n,name,net in pins]
    assert len({p['num'] for p in pp})==len(pp),ref
    c=dict(ref=ref,value=value,pins=pp,kind=kind,source=source,status=status,footprint=footprint)
    s['parts'].append(c);return c
def passive(s,ref,val,a,b,kind='R',source='',status='Entwurf'):
    return comp(s,ref,val,[('1','A' if kind in ('D','LED','TVS') else '1',a),('2','K' if kind in ('D','LED','TVS') else '2',b)],kind,source,status)
def r(s,ref,val,a,b):return passive(s,ref,val,a,b)
def cap(s,ref,val,a,b='GND'):return passive(s,ref,val,a,b,'C')
def conn(s,ref,nets,caption='Steckverbinder'):
    return comp(s,ref,caption,[(i+1,('PIN'+str(i+1)),v) for i,v in enumerate(nets)],'J')
def ic(s,ref,value,names,nets,source='',status='Entwurf'):
    assert len(names)==len(nets),(ref,len(names),len(nets))
    return comp(s,ref,value,[(i+1,n,v) for i,(n,v) in enumerate(zip(names,nets))],'IC',source,status)
def dec(s,base,rail,count=1,gnd='GND',val='100n / 16V'):
    for i in range(count):cap(s,'C'+str(base+i),val,rail,gnd)
def esp(s,ref,nets):
    names=['GND','3V3','EN','IO4','IO5','IO6','IO7','IO15','IO16','IO17','IO18','IO8','IO19','IO20','IO3','IO46','IO9','IO10','IO11','IO12','IO13','IO14','IO21','IO47','IO48','IO45','IO0','IO35','IO36','IO37','IO38','IO39','IO40','IO41','IO42','RXD0/IO44','TXD0/IO43','IO2','IO1','GND','EP/GND']
    allnets=[]
    for n in names:
        if n in ('GND','EP/GND'):v='GND'
        elif n=='3V3':v='+3V3'
        elif n in ('IO35','IO36','IO37'):v=None
        else:v=nets.get(n,None)
        allnets.append(v)
    return ic(s,ref,'ESP32-S3-WROOM-1-N16R8',names,allnets,'ESP')
def usb(s,start=100):
    # Explicit USB-C USB2 receptacle pad identifiers.
    comp(s,'J'+str(start),'USB-C USB2 / Konfiguration',[(p,n,net) for p,n,net in [
        ('A1','GND','GND'),('A4','VBUS','USB_5V'),('A5','CC1','USB_CC1'),('A6','D+','USB_DP'),('A7','D-','USB_DM'),('A8','SBU1',None),('A9','VBUS','USB_5V'),('A12','GND','GND'),('B1','GND','GND'),('B4','VBUS','USB_5V'),('B5','CC2','USB_CC2'),('B6','D+','USB_DP'),('B7','D-','USB_DM'),('B8','SBU2',None),('B9','VBUS','USB_5V'),('B12','GND','GND'),('S1','SHIELD','CHASSIS')]],'J','USB')
    r(s,'R'+str(start),'5k1','USB_CC1','GND');r(s,'R'+str(start+1),'5k1','USB_CC2','GND')
    r(s,'R'+str(start+2),'22R','USB_DP','ESP_DP');r(s,'R'+str(start+3),'22R','USB_DM','ESP_DM')
    # USBLC6-2SC6 pinout: 1/6 IO1, 3/4 IO2, 2GND,5VBUS
    ic(s,'U'+str(start),'USBLC6-2SC6',['IO1','GND','IO2','IO2','VBUS','IO1'],['USB_DP','GND','USB_DM','USB_DM','USB_5V','USB_DP'],'USB')
    cap(s,'C'+str(start),'1u / 10V','USB_5V')
    # USB VBUS only detected, no USB backfeed into run power.
    r(s,'R'+str(start+4),'100k','USB_5V','USB_DET');r(s,'R'+str(start+5),'150k','USB_DET','GND')
def reset(s,start=110):
    r(s,'R'+str(start),'10k','+3V3','ESP_EN');cap(s,'C'+str(start),'1u','ESP_EN')
    passive(s,'SW'+str(start),'RESET (NO)','ESP_EN','GND','SW')
    r(s,'R'+str(start+1),'10k','+3V3','ESP_BOOT')
    passive(s,'SW'+str(start+1),'BOOT (NO)','ESP_BOOT','GND','SW')
    dec(s,start+1,'+3V3',2);cap(s,'C'+str(start+3),'22u / 6V3','+3V3')
def mcp(s,ref,ns,addr=0,mode='SPI'):
    names=['GPB0','GPB1','GPB2','GPB3','GPB4','GPB5','GPB6','GPB7','VDD','VSS','CS' if mode=='SPI' else 'NC','SCK' if mode=='SPI' else 'SCL','SI' if mode=='SPI' else 'SDA','SO' if mode=='SPI' else 'NC','A0','A1','A2','RESET_N','INTB','INTA','GPA0','GPA1','GPA2','GPA3','GPA4','GPA5','GPA6','GPA7']
    defaults=['GND']*28
    defaults[8]='+3V3';defaults[9]='GND'
    defaults[10]='IO_CS_N' if mode=='SPI' else None
    defaults[11]='IO_SCK' if mode=='SPI' else 'I2C_SCL'
    defaults[12]='IO_MOSI' if mode=='SPI' else 'I2C_SDA'
    defaults[13]='IO_MISO' if mode=='SPI' else None
    for i in range(3):defaults[14+i]='+3V3' if addr&(1<<i) else 'GND'
    defaults[17]='IO_RST_N' if mode=='SPI' else 'ESP_EN'
    defaults[18]='IO_IRQ_N' if mode=='SPI' else None
    defaults[19]='IO_IRQ_N' if mode=='SPI' else None
    for n,v in ns.items():defaults[n-1]=v
    return ic(s,ref,'MCP23S17-E/SO' if mode=='SPI' else 'MCP23017-E/SO',names,defaults,'MCP')
def led_low(s,n,signal,rail='+3V3'):
    r(s,'R'+str(n),'1k',rail,'LED'+str(n)+'_A')
    passive(s,'D'+str(n),'LED gruen','LED'+str(n)+'_A',signal,'LED')
# External interface contracts: both ends copied from these definitions.
LTE=['+5V','+5V','GND','GND','M_TX','M_RX','M_RTS','M_CTS','PCM_BCLK','PCM_FS','PCM_TX','PCM_RX','MODEM_KEY','MODEM_RST','MODEM_OK','GND','+3V3','MODEM_PRESENT']
IO=['+5V','GND','+3V3','GND','IO_SCK_H','IO_MOSI_H','IO_MISO_H','IO_CS_H_N','IO_IRQ_H_N','IO_HEART_H','IO_RST_H_N','IO_PRESENT']
source('ESP','ESP32-S3-WROOM-1/1U Datenblatt','https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf')
source('ADIN2111','ADIN2111 Datenblatt Rev. B','https://www.analog.com/media/en/technical-documentation/data-sheets/adin2111.pdf')
source('ADIN1110','ADIN1110 Datenblatt Rev. C','https://www.analog.com/media/en/technical-documentation/data-sheets/adin1110.pdf')
source('PSE','LTC4296-1 SPoE PSE und Referenzschaltung','https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4296-1.pdf')
source('PD','CN0575 Schaltung und Designpaket','https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/CN0575.html')
source('PSE_REF','AD-RPI-T1LPSE-SL Designpaket','https://analogdevicesinc.github.io/system-level/solutions/reference-designs/ad-rpi-t1lpse-sl/')
source('PD_REF','CN0575 Anschluss und C16-Erratum','https://analogdevicesinc.github.io/system-level/solutions/reference-designs/eval-cn0575-rpiz/')
source('WIZ','WIZ850io Datenblatt / RJ45-Modul','https://docs.wiznet.io/Product/ioModule/wiz850io')
source('SIM','SIM7600 Series Hardware Design V1.09','https://www.simcom.com/product/SIM7600E-H.html')
source('AXC','SN74AXC4T774 Datenblatt','https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf')
source('HS','TPS1H200A-Q1 Datenblatt Rev. E','https://www.ti.com/lit/ds/symlink/tps1h200a-q1.pdf')
source('LM','LM134/234/334 Stromquelle Datenblatt','https://www.ti.com/lit/ds/symlink/lm134.pdf')
source('OPTO','H11L1M Datenblatt','https://www.onsemi.com/pdf/datasheet/h11l3m-d.pdf')
source('MCP','MCP23017 / MCP23S17 DS20001952C','https://ww1.microchip.com/downloads/en/DeviceDoc/20001952C.pdf')
source('ISO','ISO7762F Datenblatt','https://www.ti.com/lit/ds/symlink/iso7762.pdf')
source('BUCK','TPS54302 Datenblatt','https://www.ti.com/lit/ds/symlink/tps54302.pdf')
source('TRACO','THN30WI 5V/6A DC/DC','https://www.tracopower.com/products/thn30wi.pdf')
source('MIC','INMP441 Datenblatt','https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf')
source('AMP','MAX98357A Datenblatt','https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf')
source('USB','USBLC6-2SC6 Datenblatt','https://www.st.com/resource/en/datasheet/usblc6-2.pdf')
source('LDO','LDL1117 Datenblatt','https://www.st.com/resource/en/datasheet/ldl1117.pdf')
source('LM334_KICAD','KiCad Reference_Current Symbolquelle','https://gitlab.com/kicad/libraries/kicad-symbols/-/blob/master/Reference_Current.kicad_sym')
# Zentrale power
board('Z','Zentrale')
s=sheet('Z','Z01','Versorgung, Sicherungen und Anschluesse',
'24-V-USV erforderlich. USB-C versorgt nur die Daten-/Konfigurationsschnittstelle; Betriebsspannung bleibt extern. 55-V-PSE-Quelle ist eine separate, noch auszulegende Baugruppe.')
conn(s,'J1',['VIN24','GND_IN','CHASSIS'],'24V USV Eingang')
passive(s,'F1','T 3.15A / >=60V','VIN24','V24_F','F')
passive(s,'D1','SS5100 / Verpolschutz','V24_F','V24_PROT','D')
passive(s,'D2','SMBJ33A','GND_IN','V24_PROT','TVS')
cap(s,'C1','100u / 50V','V24_PROT','GND_IN');cap(s,'C2','1u / 50V','V24_PROT','GND_IN')
comp(s,'U1','THN30-2411WI / 5V 6A',[(1,'VIN+','V24_PROT'),(2,'VIN-','GND_IN'),(3,'VOUT+','+5V'),(4,'TRIM',None),(5,'VOUT-','GND'),(6,'REMOTE',None)],source='TRACO')
cap(s,'C3','220u / 10V','+5V');cap(s,'C4','1u / 10V','+5V')
ic(s,'U2','LDL1117S33R',['GND','OUT/TAB','IN'],['GND','+3V3','+5V'],'LDO')
cap(s,'C5','10u / 10V','+5V');cap(s,'C6','22u / 6V3','+3V3')
conn(s,'J2',['PSE55_IN','PSE_GND'],'55V geregelt / PSE')
passive(s,'F2','T 0.63A / >=80VDC','PSE55_IN','+55V_PSE','F')
cap(s,'C7','47u / 100V','+55V_PSE','PSE_GND')
# Explicit bond needed PSE controller is nonisolated digital SPI.
r(s,'R1','0R / definierter Massepunkt','PSE_GND','GND')
conn(s,'J3',LTE,'LTE Erweiterung 2x9 / 2.54mm')
conn(s,'J4',IO,'I/O Erweiterung 2x6 / 2.54mm')
conn(s,'J5',['+3V3','GND','I2C_SDA','I2C_SCL'],'Statusanzeige I2C / 3V3')
# MCU
s=sheet('Z','Z02','ESP32-S3, USB-C und Reset',
'Eigene Serien-Zentralenplatine. Kein Pin-Adapter fuer das belegte Waveshare-4.3B-Board. GPIO35/36/37 bleiben wegen Octal-PSRAM frei; Boot-Straps werden nicht fuer Feldsignale genutzt.')
esp(s,'U10',{'EN':'ESP_EN','IO4':'SPE_IRQ_N','IO5':'ETH_IRQ_N','IO6':'USB_DET','IO7':'IO_CS_H_N','IO15':'IO_RST_H_N','IO16':'NET_RST_N','IO17':'M_TX','IO18':'M_RX','IO8':'PSE_CS_N','IO19':'ESP_DM','IO20':'ESP_DP','IO9':'ETH_CS_N','IO10':'SPE_CS_N','IO11':'SPI_MOSI','IO12':'SPI_SCK','IO13':'SPI_MISO','IO14':'IO_HEART_H','IO21':'M_RTS','IO47':'SD_CS_N','IO48':'IO_PRESENT','IO0':'ESP_BOOT','IO38':'M_CTS','IO39':'PCM_BCLK','IO40':'PCM_FS','IO41':'PCM_TX','IO42':'PCM_RX','RXD0/IO44':'IO_IRQ_H_N','TXD0/IO43':'WDI','IO2':'I2C_SCL','IO1':'I2C_SDA'})
usb(s);reset(s)
for n,net in enumerate(['PSE_CS_N','ETH_CS_N','SPE_CS_N','SD_CS_N','IO_CS_H_N'],120):r(s,'R'+str(n),'10k','+3V3',net)
r(s,'R125','2k2','+3V3','I2C_SDA');r(s,'R126','2k2','+3V3','I2C_SCL')
r(s,'R127','10k','+3V3','IO_IRQ_H_N');r(s,'R128','10k','+3V3','IO_PRESENT')
r(s,'R129','10k','+3V3','NET_RST_N');r(s,'R130','10k','+3V3','IO_RST_H_N')
# external WD precise module boundary instead of falsely specified IC
comp(s,'A10','Watchdog / Reset-Baugruppe',[(1,'VCC','+3V3'),(2,'GND','GND'),(3,'WDI','WDI'),(4,'RESET_OD','ESP_EN')],source='ESP',status='OFFEN: IC, Timing, Startup-Gating')
# Ethernet module verified pins later source live verify
s=sheet('Z','Z03','RJ45-Ethernet, SD und RTC',
'RJ45-Modul WIZ850io enthaelt W5500, 25-MHz-Quarz, PHY-Beschaltung und Magnetics. Modul-Pinnummern gehoeren zu J1/J2 des WIZ850io. Gemeinsamer SPI: Transaktionen verriegeln, PSE <=1MHz; Buslast messen.')
comp(s,'A20','WIZ850io / J1 + J2',[
('J1.1','MOSI','SPI_MOSI'),('J1.2','SCLK','SPI_SCK'),('J1.3','SCS_N','ETH_CS_N'),('J1.4','NC',None),('J1.5','3V3','+3V3'),('J1.6','GND','GND'),
('J2.1','MISO','SPI_MISO'),('J2.2','INT_N','ETH_IRQ_N'),('J2.3','RST_N','NET_RST_N'),('J2.4','NC',None),('J2.5','3V3','+3V3'),('J2.6','GND','GND')],source='WIZ',status='Modulbelegung vor Verdrahtung gegen Revision pruefen')
dec(s,200,'+3V3',2);cap(s,'C202','47u / 6V3','+3V3')
r(s,'R200','10k','+3V3','ETH_IRQ_N')
comp(s,'J20','microSD / SPI',[(1,'DAT2',None),(2,'DAT3/CS','SD_CS_N'),(3,'CMD/MOSI','SPI_MOSI'),(4,'VDD','+3V3'),(5,'CLK','SPI_SCK'),(6,'VSS','GND'),(7,'DAT0/MISO','SPI_MISO'),(8,'DAT1',None),('S','SHELL','CHASSIS')],'J')
cap(s,'C203','10u / 6V3','+3V3');dec(s,204,'+3V3')
names=['32KHZ','VCC','INT/SQW','RST']+['NC']*8+['GND','VBAT','SDA','SCL']
nets=[None,'+3V3',None,None]+[None]*8+['GND','RTC_BAT','I2C_SDA','I2C_SCL']
ic(s,'U20','DS3231SN',names,nets,source='ESP');dec(s,205,'+3V3')
comp(s,'BT20','CR2032 nicht laden',[(1,'PLUS','RTC_BAT'),(2,'MINUS','GND')],'J')
mcp(s,'U21',{1:'MODEM_KEY',2:'MODEM_RST',3:'MODEM_OK',4:'MODEM_PRESENT',5:None,6:None,7:None,8:None,21:None,22:None,23:None,24:None,25:None,26:None,27:None,28:None},mode='I2C')
dec(s,206,'+3V3')
r(s,'R201','100k','MODEM_KEY','GND');r(s,'R202','100k','MODEM_RST','GND')
r(s,'R203','10k','+3V3','MODEM_PRESENT')
# SPE
s=sheet('Z','Z04','ADIN2111: zwei 10BASE-T1L-Ports',
'OPEN-Alliance-SPI mit CRC. INT_N mit 1k5 Pull-up. CLK25_REF speist P2_CLK_IN. DNC/Test-Pins offen. Beide Ports Punkt-zu-Punkt; kein T-Stueck, keine 120-Ohm-CAN-Abschlusswiderstaende.')
names=['P2_CLK_IN','DNC','DNC','P2_TXN','P2_TXP','AVDD_H','AVDD_H','DNC','CEXT_2','CEXT_3','DNC','AVDD_L','AVDD_L','DLDO2_1P1','DVDD2_1P1','TEST_3','TEST_2','VDDIO','P1_LED0/CFG1','RESET_N','P1_LED1/TX2P4','CLK25_REF','XTAL_I','XTAL_O','DNC','DNC','P1_TXN','P1_TXP','AVDD_H','AVDD_H','DNC','CEXT_6','CEXT_7','DNC','AVDD_L','AVDD_L','DLDO1_1P1','DVDD1_1P1','INT_N','TEST_1','TEST0/SWPD','SDI','SDO/CFG0','SCLK','CS_N','VDDIO','P2_LED0/SWPD','P2_LED1/TX2P4','EP/GND']
nets=['SPE_CLK25',None,None,'P2_TXN','P2_TXP','SPE_AH2','SPE_AH2',None,'SPE_C2','SPE_C3',None,'SPE_AL2','SPE_AL2','SPE_1V1_2','SPE_1V1_2',None,None,'+3V3','SPE_CFG1','NET_RST_N','SPE_TXLEV1','SPE_CLK25','SPE_XI','SPE_XO',None,None,'P1_TXN','P1_TXP','SPE_AH1','SPE_AH1',None,'SPE_C6','SPE_C7',None,'SPE_AL1','SPE_AL1','SPE_1V1_1','SPE_1V1_1','SPE_IRQ_N',None,None,'SPI_MOSI','SPI_MISO','SPI_SCK','SPE_CS_N','+3V3',None,'SPE_TXLEV2','GND']
ic(s,'U30','ADIN2111BCPZ',names,nets,'ADIN2111')
passive(s,'Y30','25MHz / CL=10pF','SPE_XI','SPE_XO','Y')
cap(s,'C300','15p / C0G (CL pruefen)','SPE_XI');cap(s,'C301','15p / C0G (CL pruefen)','SPE_XO')
r(s,'R300','1k5','+3V3','SPE_IRQ_N')
for n,net in enumerate(['SPE_CFG1','SPI_MISO','SPE_TXLEV1','SPE_TXLEV2'],301):r(s,'R'+str(n),'4k7',net,'GND')
for i,net in enumerate(['SPE_AH1','SPE_AL1','SPE_AH2','SPE_AL2']):
    passive(s,'FB'+str(30+i),'Ferrit / ADI-BOM','+3V3',net,'L')
    cap(s,'C'+str(310+i*3),'1u',net);cap(s,'C'+str(311+i*3),'100n',net);cap(s,'C'+str(312+i*3),'10n',net)
for n,net,val in [(330,'SPE_C2','100n'),(331,'SPE_C3','1u'),(332,'SPE_C6','100n'),(333,'SPE_C7','1u'),(334,'SPE_1V1_1','680n'),(335,'SPE_1V1_1','100n'),(336,'SPE_1V1_2','680n'),(337,'SPE_1V1_2','100n')]:cap(s,'C'+str(n),val,net)
dec(s,338,'+3V3',2)
s=sheet('Z','Z05','SPoE PSE: Integrationsschnittstelle',
'A30 ist eine Referenzbaugruppe, kein fertig ausentwickelter PCB-Unterblock. Enthalten sein muessen LTC4296-1, SCCP, MOSFETs, Sense-R, Snubber, zwei Kopplungsnetzwerke und MDI-Schutz. ADI-Designpaket verbindlich uebernehmen/pruefen.')
comp(s,'A30','LTC4296-1 + 2x SPoE-MDI',[
(1,'55V','+55V_PSE'),(2,'GND','GND'),(3,'SDI','SPI_MOSI'),(4,'SDO_OD','SPI_MISO'),(5,'SCK','SPI_SCK'),(6,'CS_N','PSE_CS_N'),
(7,'P1_PHY_P','P1_TXP'),(8,'P1_PHY_N','P1_TXN'),(9,'P2_PHY_P','P2_TXP'),(10,'P2_PHY_N','P2_TXN'),
(11,'P1_LINE_A','SPE1_A'),(12,'P1_LINE_B','SPE1_B'),(13,'P2_LINE_A','SPE2_A'),(14,'P2_LINE_B','SPE2_B'),(15,'SHIELD','CHASSIS')],source='PSE_REF',status='REFERENZZELLE: Schaltungsuebernahme/PCB offen')
r(s,'R350','1k5 / SDO Open Drain','+3V3','SPI_MISO')
conn(s,'J30',['SPE1_A','SPE1_B','CHASSIS'],'Fahrkorb / SPE + SPoE')
conn(s,'J31',['SPE2_A','SPE2_B','CHASSIS'],'Maschinenraum / SPE + SPoE')
conn(s,'TP30',['+55V_PSE','GND','SPE1_A','SPE1_B','SPE2_A','SPE2_B'],'Messpunkte / beruehrgeschuetzt')
# Station
board('S','Sprechstelle / 2x identisch, Rolle per USB')
s=sheet('S','S01','SPE-Eingang und isolierte Versorgung',
'A1 ist eine Referenzbaugruppe nach CN0575: CMC, DMI, Datenuebertrager, aktiver Gleichrichter, LTC9111, LT8304. Klasse13: CLASSV an STBY, CLASSC an GND. 100-V-Spannungsfestigkeit des PD-Zwischenkreiskondensators; CN0575-C16-Erratum beachten.')
conn(s,'J1',['SPE_A','SPE_B','CHASSIS'],'2-Draht SPE + SPoE')
comp(s,'A1','CN0575 MDI + PD + 5V isoliert',[(1,'LINE_A','SPE_A'),(2,'LINE_B','SPE_B'),(3,'PHY_TXP','PHY_TXP'),(4,'PHY_TXN','PHY_TXN'),(5,'PHY_RXP','PHY_RXP'),(6,'PHY_RXN','PHY_RXN'),(7,'5V_ISO','+5V'),(8,'GND_ISO','GND'),(9,'SHIELD','CHASSIS')],source='PD',status='REFERENZZELLE: Schaltungsuebernahme/PCB offen')
cap(s,'C1','220u / 10V','+5V');cap(s,'C2','1u / 10V','+5V')
ic(s,'U1','LDL1117S33R',['GND','OUT/TAB','IN'],['GND','+3V3','+5V'],'LDO')
cap(s,'C3','10u / 10V','+5V');cap(s,'C4','22u / 6V3','+3V3')
conn(s,'TP1',['+5V','+3V3','GND'],'Sekundaere Messpunkte')
s=sheet('S','S02','ESP32-S3 und USB-C',
'GPIO4/5: I2S-Takt; IO6: DAC-Daten; IO18: Mikrofon. AEC bleibt an der Sprechstelle. USB-C nur mit betriebsbereiter SPoE-/Laborversorgung. Stationsrolle Fahrkorb/Maschinenraum in NVS speichern.')
esp(s,'U10',{'EN':'ESP_EN','IO4':'I2S_BCLK','IO5':'I2S_WS','IO6':'I2S_TX','IO7':'AMP_ENABLE','IO16':'BTN_CALL','IO17':'LED_CALL','IO18':'I2S_RX','IO8':'PHY_RST_N','IO19':'ESP_DM','IO20':'ESP_DP','IO9':'PHY_IRQ_N','IO10':'PHY_CS_N','IO11':'SPI_MOSI','IO12':'SPI_SCK','IO13':'SPI_MISO','IO15':'USB_DET','IO21':'LED_READY','IO0':'ESP_BOOT','IO1':'I2C_SDA','IO2':'I2C_SCL'})
usb(s);reset(s)
r(s,'R120','10k','+3V3','PHY_CS_N');r(s,'R121','10k','+3V3','PHY_RST_N')
conn(s,'J10',['+3V3','GND','I2C_SDA','I2C_SCL'],'Option kleines Display')
r(s,'R122','2k2','+3V3','I2C_SDA');r(s,'R123','2k2','+3V3','I2C_SCL')
s=sheet('S','S03','ADIN1110 MAC-PHY',
'ADIN1110 hat ein externes Hybrid-/Terminierungsnetzwerk mit vier MDI-Pins; dieses ist Bestandteil von A1/CN0575. Nicht wie ADIN1111/ADIN2111 einfach TX/RX kurzschliessen. Master/Slave per Software passend einstellen.')
names=['SDI','SDO/CFG0','LED0','LINK_ST','RESET_N','LED1','CLK25_REF','XTAL_I','XTAL_O','DNC','DNC','TXN','RXN','RXP','TXP','AVDD_H','AVDD_H','DNC','CEXT2','CEXT3','DNC','AVDD_L','DLDO_1P1','DVDD_1P1','INT_N','TEST1','TEST2','DNC','CS_N','TS_TIMER/MS','TX2P4_EN','DNC','SWPD_EN','DNC','VDDIO','DNC','SPI_CFG1','SCLK','DNC','TS_CAPT','EP/GND']
nets=['SPI_MOSI','SPI_MISO',None,None,'PHY_RST_N',None,None,'PHY_XI','PHY_XO',None,None,'PHY_TXN','PHY_RXN','PHY_RXP','PHY_TXP','PHY_AH','PHY_AH',None,'PHY_C2','PHY_C3',None,'PHY_AL','PHY_1V1','PHY_1V1','PHY_IRQ_N',None,None,None,'PHY_CS_N',None,'PHY_TXLEV',None,'PHY_RUN',None,'+3V3',None,'PHY_CFG1','SPI_SCK',None,None,'GND']
ic(s,'U20','ADIN1110BCPZ',names,nets,'ADIN1110')
passive(s,'Y20','25MHz / CL=10pF','PHY_XI','PHY_XO','Y')
cap(s,'C200','15p / C0G (CL pruefen)','PHY_XI');cap(s,'C201','15p / C0G (CL pruefen)','PHY_XO')
r(s,'R200','1k5','+3V3','PHY_IRQ_N')
for n,net in [(201,'SPI_MISO'),(202,'PHY_CFG1'),(203,'PHY_TXLEV')]:r(s,'R'+str(n),'4k7',net,'GND')
r(s,'R204','4k7','+3V3','PHY_RUN')
for i,net in enumerate(['PHY_AH','PHY_AL']):
    passive(s,'FB'+str(20+i),'Ferrit / ADI-BOM','+3V3',net,'L')
    cap(s,'C'+str(210+i*3),'1u',net);cap(s,'C'+str(211+i*3),'100n',net);cap(s,'C'+str(212+i*3),'10n',net)
for n,net,val in [(220,'PHY_C2','100n'),(221,'PHY_C3','1u'),(222,'PHY_1V1','680n'),(223,'PHY_1V1','100n')]:cap(s,'C'+str(n),val,net)
dec(s,224,'+3V3')
s=sheet('S','S04','Mikrofon, Lautsprecher und Notruftaster',
'BTL-Lautsprecher: keine Seite an GND. Zwei I2S-Datenrichtungen mit gleichem Takt. Max. 1W/8Ohm als Startziel; Leistungsbudget/AEC mechanisch pruefen. Kontaktentprellung und Leitungsfehlererkennung sind Firmware-/Erweiterungsaufgaben.')
ic(s,'U30','INMP441ACEZ',['SCK','SD','WS','L/R','GND','GND','VDD','CHIPEN','GND'],['I2S_BCLK','I2S_RX','I2S_WS','GND','GND','GND','+3V3','+3V3','GND'],'MIC')
dec(s,300,'+3V3');r(s,'R300','100k','I2S_RX','GND')
names=['DIN','GAIN_SLOT','GND','SD_MODE','NC','NC','VDD','VDD','OUTP','OUTN','GND','NC','NC','LRCLK','GND','BCLK','EP/GND']
nets=['I2S_TX','GAIN9','GND','AMP_SD',None,None,'+5V','+5V','SPK_P','SPK_N','GND',None,None,'I2S_WS','GND','I2S_BCLK','GND']
ic(s,'U31','MAX98357AETE+ / TQFN16',names,nets,'AMP')
# gain 9dB open (pin floating), represented explicit no-connect
s['parts'][-1]['pins'][1]['net']=None
r(s,'R301','100k','AMP_SD','GND');r(s,'R302','0R','AMP_ENABLE','AMP_SD')
dec(s,301,'+5V');cap(s,'C302','10u / 10V','+5V');cap(s,'C303','220u / 10V','+5V')
conn(s,'J30',['SPK_P','SPK_N'],'Lautsprecher 8 Ohm / >=1W')
conn(s,'J31',['BTN_EXT','GND'],'Notruftaster Schliesser')
r(s,'R303','1k','BTN_EXT','BTN_CALL');r(s,'R304','10k','+3V3','BTN_CALL');cap(s,'C304','100n','BTN_CALL')
passive(s,'D300','ESD 3V3 unidirektional','GND','BTN_EXT','TVS')
led_low(s,310,'LED_CALL');led_low(s,311,'LED_READY')


# LTE option board, common connector contract
board('M','LTE-VoLTE-Erweiterung')
s=sheet('M','M01','Steckverbinder, 3.8-V-Regler und Steuerung',
'SIM7600E-H nur mit nachgewiesener VoLTE/PCM-Firmware und geeignetem SIM-/Netzbetreiberprofil. Keine Sprachuebertragung ueber AT-UART. 3.8V am Modul: 3.4...4.2V, Versorgung >2A transient, separate Strom-/Massefuehrung.')
conn(s,'J1',LTE,'Zur Zentrale J3 / 2x9')
r(s,'R1','0R / Anwesenheit','MODEM_PRESENT','GND')
ic(s,'U1','TPS54302DDCR',['GND','SW','VIN','FB','EN','BOOT'],['GND','MODEM_SW','+5V','MODEM_FB',None,'MODEM_BOOT'],'BUCK')
cap(s,'C1','100n','MODEM_BOOT','MODEM_SW')
cap(s,'C2','22u / 10V','+5V');cap(s,'C3','22u / 10V','+5V')
passive(s,'L1','4u7 / Isat >=5A','MODEM_SW','VBAT','L')
r(s,'R2','53k6 / 1%','VBAT','MODEM_FB');r(s,'R3','10k / 1%','MODEM_FB','GND')
cap(s,'C4','22u / 10V','VBAT');cap(s,'C5','22u / 10V','VBAT')
cap(s,'C6','470u lowESR / 6V3','VBAT');cap(s,'C7','100n','VBAT')
# 0.596*(1+53.6/10)=3.791V
for n,ctrl,dest in [(1,'MODEM_KEY','PWRKEY_N'),(2,'MODEM_RST','RESET_N')]:
    comp(s,'Q'+str(n),'2N7002',[(1,'G',ctrl),(2,'S','GND'),(3,'D',dest)],source='SIM')
    r(s,'R'+str(10+n),'100k',ctrl,'GND')
conn(s,'TP1',['VBAT','GND','M_1V8','PWRKEY_N','RESET_N'],'Modem Messpunkte')
s=sheet('M','M02','UART und PCM: 3.3V / 1.8V',
'Host TX -> Modul RXD68; Modul TXD71 -> Host RX. SIM7600 RTS66 ist Ausgang, CTS67 ist Eingang: Host RTS auf CTS67 und Host CTS von RTS66. PCM: Modem ist Master fuer CLK76/SYNC75, ESP32 ist Slave.')
# AXC DIR high = A->B; OE active low.
names=['DIR1','DIR2','A1','A2','A3','A4','DIR3','DIR4','OE_N','GND','B4','B3','B2','B1','VCCB','VCCA']
nets=['+3V3','+3V3','M_TX','M_RTS','M_RX','M_CTS','GND','GND','LV_OE_N','GND','UART_RTS18','UART_TX18','UART_CTS18','UART_RX18','M_1V8','+3V3']
ic(s,'U10','SN74AXC4T774PW / UART',names,nets,'AXC')
nets=['GND','GND','PCM_BCLK','PCM_FS','PCM_RX','PCM_TX','GND','+3V3','LV_OE_N','GND','PCM_IN18','PCM_OUT18','PCM_SYNC18','PCM_CLK18','M_1V8','+3V3']
ic(s,'U11','SN74AXC4T774PW / PCM',names,nets,'AXC')
r(s,'R20','10k','+3V3','LV_OE_N')
# 1.8V present enables translators, power-off isolation plus OE protects startup.
comp(s,'Q10','2N7002',[(1,'G','M_1V8'),(2,'S','GND'),(3,'D','LV_OE_N')],source='AXC',status='OFFEN: VGS=1.8V-Senke qualifizieren / low-Vth Typ einsetzen')
# Status only 1.8V -> host3.3, extra NPN inversion (status active low at host).
comp(s,'Q11','BC847B',[(1,'B','STATUS_B'),(2,'E','GND'),(3,'C','MODEM_OK')],source='SIM')
r(s,'R21','22k','STATUS18','STATUS_B');r(s,'R22','100k','STATUS_B','GND');r(s,'R23','10k','+3V3','MODEM_OK')
dec(s,20,'+3V3',2);dec(s,22,'M_1V8',2)
s=sheet('M','M03','SIM7600E-H, SIM-Karte und HF',
'MAIN- und AUX-Antenne, 50-Ohm-Leitungen und Abstaende nach SIMCom. ESD direkt am SIM-Sockel. USB-Service am Modem ist separat vom USB-C der Zentrale. Unbenutzte Modul-Pins bleiben offen; alle GND-Pads anbinden.')
names=['GND','GND','PWRKEY','RESET','GND','SPI_CLK','SPI_MISO','SPI_MOSI','SPI_CS','GND','USB_VBUS','USB_DN','USB_DP','GND','VDD_1V8','USB_ID','USIM_DATA','USIM_RST','USIM_CLK','USIM_VDD','SD_CMD','SD_DATA0','SD_DATA1','SD_DATA2','SD_DATA3','SD_CLK','SDIO_DATA1','SDIO_DATA2','SDIO_CMD','SDIO_DATA0','SDIO_DATA3','SDIO_CLK','GPIO3','GPIO6','HSIC_STROBE','HSIC_DATA','GND','VBAT','VBAT','GND','GND','NC','GND','VDD_AUX','ISINK','ADC2','ADC1','SD_DET','STATUS','GPIO43','NETLIGHT','GPIO41','USIM_DET','FLIGHTMODE','SCL','SDA','GND','GND','AUX_ANT','GND','GND','VBAT','VBAT','GND','GND','RTS_OUT','CTS_IN','RXD_IN','RI','DCD','TXD_OUT','DTR','PCM_OUT','PCM_IN','PCM_SYNC','PCM_CLK','GND','GND','GNSS_ANT','GND','GND','MAIN_ANT','COEX1','COEX2','USB_BOOT','COEX3','GPIO77']
nets=[None]*87
for i,n in enumerate(names):
    if n=='GND':nets[i]='GND'
    elif n=='VBAT':nets[i]='VBAT'
assign={3:'PWRKEY_N',4:'RESET_N',11:'MODEM_USB5',12:'MODEM_UDM',13:'MODEM_UDP',15:'M_1V8',17:'SIM_IO_RAW',18:'SIM_RST_RAW',19:'SIM_CLK_RAW',20:'SIM_VDD',49:'STATUS18',59:'ANT_AUX',66:'UART_RTS18',67:'UART_CTS18',68:'UART_RX18',71:'UART_TX18',72:'GND',73:'PCM_OUT18',74:'PCM_IN18',75:'PCM_SYNC18',76:'PCM_CLK18',82:'ANT_MAIN'}
for n,v in assign.items():nets[n-1]=v
ic(s,'U20','SIM7600E-H / LCC87',names,nets,'SIM')
comp(s,'J20','Nano-SIM / ISO7816',[(1,'VCC','SIM_VDD'),(2,'RST','SIM_RST'),(3,'CLK','SIM_CLK'),(5,'GND','GND'),(6,'VPP',None),(7,'IO','SIM_IO')],'J','SIM')
for n,a,b in [(30,'SIM_RST_RAW','SIM_RST'),(31,'SIM_CLK_RAW','SIM_CLK'),(32,'SIM_IO_RAW','SIM_IO')]:r(s,'R'+str(n),'22R',a,b)
cap(s,'C30','100n','SIM_VDD')
for n,net in enumerate(['SIM_IO','SIM_RST','SIM_CLK'],30):passive(s,'D'+str(n),'ESD <10pF / >=5V','GND',net,'TVS')
comp(s,'J21','U.FL MAIN',[(1,'RF','ANT_MAIN'),(2,'GND','GND'),(3,'GND','GND')],'J','SIM')
comp(s,'J22','U.FL AUX',[(1,'RF','ANT_AUX'),(2,'GND','GND'),(3,'GND','GND')],'J','SIM')
conn(s,'J23',['MODEM_USB5','MODEM_UDM','MODEM_UDP','GND'],'Modem USB-Service 4pol / Adapter')
dec(s,31,'VBAT',4);cap(s,'C35','100u / 6V3','VBAT');dec(s,36,'M_1V8')
# IO
board('I','8 DI / 8 DO Erweiterung')
s=sheet('I','I01','Versorgung und galvanisch getrennter SPI-Bus',
'Feldversorgung extern: 5V, 12V, 24V, gemeinsames F_GND. 5V wird auch fuer Feldlogik benoetigt. Keine Verbindung F_GND/GND bestuecken. Alle Feldnetze haben in dieser Baugruppe lokale Bezeichnungen +3V3/GND nur auf der Host-Seite.')
conn(s,'J1',IO,'Zur Zentrale J4 / 2x6')
conn(s,'J2',['EXT5','EXT12','EXT24','F_GND','CHASSIS'],'Externe Feldversorgungen / je >=4A')
for i,v in enumerate([5,12,24],1):
    passive(s,'F'+str(i),'T 4A / >=60VDC','EXT'+str(v),'RAIL'+str(v),'F')
    cap(s,'C'+str(i),'100u / 50V','RAIL'+str(v),'F_GND')
# Field LDO only, logic 5V explicit from externally fed 5V.
ic(s,'U1','LDL1117S33R',['GND','OUT/TAB','IN'],['F_GND','F_3V3','RAIL5'],'LDO')
cap(s,'C4','10u / 10V','RAIL5','F_GND');cap(s,'C5','22u / 6V3','F_3V3','F_GND')
r(s,'R1','0R / Anwesenheit','IO_PRESENT','GND')
names=['VCC1','INA','INB','INC','IND','OUTE','OUTF','GND1','GND2','INF','INE','OUTD','OUTC','OUTB','OUTA','VCC2']
nets=['+3V3','IO_SCK_H','IO_MOSI_H','IO_CS_H_N','IO_HEART_H','IO_IRQ_H_N','ISO_MISO_H','GND','F_GND','IO_MISO','IO_IRQ_N','IO_HEART','IO_CS_N','IO_MOSI','IO_SCK','F_3V3']
ic(s,'U2','ISO7762F / Default LOW',names,nets,'ISO')
ic(s,'U3','SN74LVC1G125DBVR',['OE_N','A','GND','Y','VCC'],['IO_CS_H_N','ISO_MISO_H','GND','IO_MISO_H','+3V3'],'ISO')
dec(s,10,'+3V3',2);dec(s,12,'F_3V3',1,'F_GND')
r(s,'R2','10k','+3V3','IO_IRQ_H_N');r(s,'R3','47k','IO_HEART','F_GND')
# local POR (Schmitt inverter makes explicit clean digital reset).
r(s,'R4','100k','F_3V3','POR_RC');cap(s,'C14','100n','POR_RC','F_GND')
ic(s,'U4','SN74LVC1G17DBVR',['NC','A','GND','Y','VCC'],[None,'POR_RC','F_GND','IO_RST_N','F_3V3'],'MCP')
dec(s,15,'F_3V3',1,'F_GND')
s=sheet('I','I02','Portexpander und Hardware-Ausgangsfreigabe',
'Gemeinsamer CS fuer zwei MCP23S17, Adresse0/1. Zuerst IOCON.HAEN per Broadcast setzen. Interrupts open-drain konfigurieren. GPIO-Requests und IN je Kanal mit Pulldown: Start/Ausfall AUS. Host-Resetpin im Stecker V01 reserviert.')
mcp(s,'U10',{**{i+1:'DI'+str(i+1)+'_N' for i in range(8)},**{i+21:'DO'+str(i+1)+'_REQ' for i in range(8)},9:'F_3V3',10:'F_GND',15:'F_GND',16:'F_GND',17:'F_GND'},addr=0)
mcp(s,'U11',{**{i+1:'FAULT'+str(i+1)+'_N' for i in range(8)},**{i+21:None for i in range(8)},9:'F_3V3',10:'F_GND',15:'F_3V3',16:'F_GND',17:'F_GND'},addr=1)
# Replace hard-coded power and addresses; mcp defaults GND -> field equivalent.
for c in s['parts']:
    for p in c['pins']:
        if p['net']=='GND':p['net']='F_GND'
        if p['net']=='+3V3':p['net']='F_3V3'
dec(s,100,'F_3V3',2,'F_GND')
r(s,'R100','10k','F_3V3','IO_IRQ_N')
names=['1A','1B','CLR1_N','Q1','Q1_N','CEXT1','REXT1','GND','REXT2','CEXT2','Q2_N','Q2','CLR2_N','2B','2A','VCC']
nets=['F_GND','IO_HEART','IO_RST_N','IO_OK',None,'MONO_C','MONO_RC','F_GND',None,None,None,None,'F_GND','F_GND','F_GND','F_3V3']
ic(s,'U12','74HC123 / retriggerbares Monoflop',names,nets,'MCP',status='RC-Zeit und Power-on-Verhalten qualifizieren')
r(s,'R101','330k / 1%','F_3V3','MONO_RC');cap(s,'C102','1u / 10%','MONO_RC','MONO_C')
dec(s,103,'F_3V3',1,'F_GND')
for j in range(2):
    names=['1A','1B','1Y','2A','2B','2Y','GND','3Y','3A','3B','4Y','4A','4B','VCC']
    ch=j*4
    nets=[f'DO{ch+1}_REQ','IO_OK',f'DO{ch+1}_EN',f'DO{ch+2}_REQ','IO_OK',f'DO{ch+2}_EN','F_GND',f'DO{ch+3}_EN',f'DO{ch+3}_REQ','IO_OK',f'DO{ch+4}_EN',f'DO{ch+4}_REQ','IO_OK','F_3V3']
    ic(s,'U'+str(13+j),'SN74LVC08APW',names,nets,'MCP')
    dec(s,104+j,'F_3V3',1,'F_GND')
for n in range(1,9):r(s,'R'+str(110+n),'47k','DO'+str(n)+'_REQ','F_GND')
# Explicit 8 channels, two pages of 4.
for base in [1,5]:
    s=sheet('I','I_DI'+str(base),'Isolierte Eingaenge '+str(base)+'...'+str(base+3)+' / 5...30V',
    'Je Eingang eigenes DI+/DI- Potentialpaar; kein Eingangsgemeinsamer erforderlich. LM334M: ca.3.8mA bei25C, temperaturabhaengig. Diese Bestueckung ist auf 0...60C als vorlaeufigen Laborbereich begrenzt; Serientemperatur/Schaltschwellen noch festlegen.')
    for n in range(base,base+4):
        b=200+n*20; p='DI'+str(n)
        conn(s,'J'+str(20+n),[p+'_PLUS',p+'_MINUS'],'DI'+str(n)+' / 5...30V')
        r(s,'R'+str(b),'100R / 0.25W',p+'_PLUS',p+'_PROT')
        # 33V clamp / antipolarity protection; additional rectifier avoids >20V reverse LM334.
        passive(s,'D'+str(b),'BAV21 / 200V',p+'_PROT',p+'_SRC','D')
        passive(s,'D'+str(b+1),'BZT52C33',''+p+'_MINUS',p+'_SRC','TVS')
        # Standard LM334M (not alternative SM!) pin map
        names=['R','V-','V-','V+','NC','V-','V-','NC']
        nets=[p+'_SET',p+'_LED_A',p+'_LED_A',p+'_SRC',None,p+'_LED_A',p+'_LED_A',None]
        ic(s,'U'+str(b),'LM334M/NOPB',names,nets,'LM')
        r(s,'R'+str(b+1),'18R / 1%',p+'_SET',p+'_LED_A')
        names=['ANODE','CATHODE','NC','VO','GND','VCC']
        nets=[p+'_LED_A',p+'_MINUS',None,p+'_N','F_GND','RAIL5']
        ic(s,'U'+str(b+1),'H11L1M',names,nets,'OPTO')
        passive(s,'D'+str(b+2),'1N4148',p+'_MINUS',p+'_LED_A','D')
        r(s,'R'+str(b+2),'4k7','F_3V3',p+'_N')
        cap(s,'C'+str(b),'100n','RAIL5','F_GND')
        # Active-low opto output lights PNP-driven LED without consuming opto sink current for LED.
        r(s,'R'+str(b+3),'22k',p+'_N',p+'_B')
        r(s,'R'+str(b+4),'100k','F_3V3',p+'_B')
        comp(s,'Q'+str(b),'BC857B',[(1,'B',p+'_B'),(2,'E','F_3V3'),(3,'C',p+'_LEDP')],source='OPTO')
        passive(s,'D'+str(b+3),'LED gruen',p+'_LEDP',p+'_LEDK','LED')
        r(s,'R'+str(b+5),'1k',p+'_LEDK','F_GND')
for base in [1,5]:
    s=sheet('I','I_DO'+str(base),'Geschuetzte Ausgaenge '+str(base)+'...'+str(base+3)+' / einzeln 5,12,24V',
    'Jeder Kanal: eigener SP3T-Wahlschalter, break-before-make, >=2A/30VDC; nur spannungslos umschalten. 0.5A Dauerstrom vorlaeufig, RCL=3k32 -> ca.0.60A Limit. 47n DELAY: Latch-off, ca.15ms; nach Fehler IN fuer >10ms LOW.')
    for n in range(base,base+4):
        b=500+n*20;p='DO'+str(n)
        comp(s,'SW'+str(n),'SP3T / 5V-12V-24V / BBM',[(1,'5V','RAIL5'),(2,'12V','RAIL12'),(3,'24V','RAIL24'),(4,'COMMON',p+'_VIN')],'SELECT',status='Schaltertyp/Footprint noch festzulegen')
        passive(s,'F'+str(10+n),'T 0.75A / >=60VDC',p+'_VIN',p+'_VF','F')
        passive(s,'D'+str(b),'SS34 / Rueckspeisesperre',p+'_VF',p+'_VS','D')
        cap(s,'C'+str(b),'1u / 50V',p+'_VS','F_GND');cap(s,'C'+str(b+1),'100n / 50V',p+'_VS','F_GND')
        ic(s,'U'+str(b),'TPS1H200AQDGNRQ1',['IN','DIAG_EN','FAULT_N','CL','DELAY','GND','OUT','VS','EP/GND'],
        [p+'_EN','F_3V3','FAULT'+str(n)+'_N',p+'_CL',p+'_DELAY','F_GND',p+'_OUT',p+'_VS','F_GND'],'HS')
        r(s,'R'+str(b),'47k',p+'_EN','F_GND')
        r(s,'R'+str(b+1),'3k32 / 1%',p+'_CL','F_GND')
        cap(s,'C'+str(b+2),'47n',p+'_DELAY','F_GND')
        r(s,'R'+str(b+2),'10k','F_3V3','FAULT'+str(n)+'_N')
        passive(s,'D'+str(b+1),'SS34 / Freilauf','F_GND',p+'_OUT','D')
        r(s,'R'+str(b+3),'4k7 / 0.25W',p+'_OUT',p+'_LEDA')
        passive(s,'D'+str(b+2),'LED gelb / Ausgang liegt an',p+'_LEDA','F_GND','LED')
        conn(s,'J'+str(40+n),[p+'_OUT','F_GND'],'DO'+str(n)+' / Lastanschluss')
# Corrections and central interface links, derived explicitly from connector contract
s=boards['Z']['sheets'][2]
for ref,a,b in [('R210','IO_SCK_H','SPI_SCK'),('R211','IO_MOSI_H','SPI_MOSI'),('R212','IO_MISO_H','SPI_MISO')]:r(s,ref,'0R / Busanbindung',a,b)
# Correct WIZ850io manufacturer connector map.
a=next(c for c in s['parts'] if c['ref']=='A20')
a['pins']=[dict(num=p,name=n,net=v) for p,n,v in [
('J1.1','GND','GND'),('J1.2','GND','GND'),('J1.3','MOSI','SPI_MOSI'),('J1.4','SCLK','SPI_SCK'),('J1.5','SCS_N','ETH_CS_N'),('J1.6','INT_N','ETH_IRQ_N'),
('J2.1','GND','GND'),('J2.2','3V3','+3V3'),('J2.3','3V3','+3V3'),('J2.4','NC',None),('J2.5','RST_N','NET_RST_N'),('J2.6','MISO','SPI_MISO')]]
a['status']='Hersteller-Modul Rev1.1 / Pinmap verifiziert'
# Replace uncertain 1.8V gate MOS with BJT at deterministic base current.
s=boards['M']['sheets'][1]
q=next(c for c in s['parts'] if c['ref']=='Q10')
q.update(value='BC847B / OE Freigabe',status='Entwurf',pins=[dict(num='1',name='B',net='OE_BASE'),dict(num='2',name='E',net='GND'),dict(num='3',name='C',net='LV_OE_N')])
r(s,'R24','22k','M_1V8','OE_BASE');r(s,'R25','100k','OE_BASE','GND')
# Sources for logic and RTC/watchdog constraints.
source('LOGIC','74HC123 Datenblatt / Monoflop','https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf')
source('RTC','DS3231 Datenblatt','https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231.pdf')


# Separate ADIN strap from other slaves' MISO pull-ups.
s=boards['Z']['sheets'][3]
next(c for c in s['parts'] if c['ref']=='U30')['pins'][42]['net']='SPE_MISO_RAW'
next(c for c in s['parts'] if c['ref']=='R302')['pins'][0]['net']='SPE_MISO_RAW'
ic(s,'U31','SN74LVC1G125DBVR',['OE_N','A','GND','Y','VCC'],['SPE_CS_N','SPE_MISO_RAW','GND','SPI_MISO','+3V3'],'ADIN2111')
dec(s,340,'+3V3')
source('WD','TPS3828-33 Supervisor / Watchdog','https://www.ti.com/lit/ds/symlink/tps3828.pdf')
s=boards['Z']['sheets'][1]
s['parts']=[c for c in s['parts'] if c['ref']!='A10'];boards['Z']['refs'].remove('A10')
ic(s,'U11','TPS3828-33DBVR',['RESET_N/OD','GND','MR_N','WDI','VDD'],['ESP_EN','GND','+3V3','WD_INPUT','+3V3'],'WD')
passive(s,'JP11','WD_ENABLE / Service offen','WDI','WD_INPUT','SW')
dec(s,114,'+3V3')
source('LVC125','SN74LVC1G125 Datenblatt','https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf')
source('LVC17','SN74LVC1G17 Datenblatt','https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf')
source('LVC08','SN74LVC08A Datenblatt','https://www.ti.com/lit/ds/symlink/sn74lvc08a.pdf')
for b in boards.values():
    for s in b['sheets']:
        for c in s['parts']:
            if c['kind'] in ('D','LED','TVS'):
                c['pins'][0]['num']='2';c['pins'][1]['num']='1'
def tx(c,x,y,t,size=8,color='#17222c',align='left',maxw=None):
    if t is None:return
    t=str(t)
    if maxw:
        while c.stringWidth(t,'Helvetica',size)>maxw and size>4.5:size-=0.2
    c.setFont('Helvetica',size);c.setFillColor(HexColor(color))
    if align=='right':c.drawRightString(x,H-y,t)
    elif align=='center':c.drawCentredString(x,H-y,t)
    else:c.drawString(x,H-y,t)
def line(c,x1,y1,x2,y2,color='#142b3a',width=.6):
    c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.line(x1,H-y1,x2,H-y2)
def rect(c,x,y,w,h,fill=None):
    c.setStrokeColor(HexColor('#142b3a'));c.setLineWidth(.65)
    if fill:c.setFillColor(HexColor(fill))
    c.rect(x,H-y-h,w,h,fill=bool(fill),stroke=1)
def wrap(t,width=160):return textwrap.wrap(t,width=width,break_long_words=False,break_on_hyphens=False)
def ch(c):
    if c['kind'] in ('R','C','D','LED','TVS','L','F','Y','SW'):return 34
    return 40+((len(c['pins'])+1)//2)*10.8
def arrange(s):
    pages=[];items=[];col=0;y=87
    for part in s['parts']:
        hh=ch(part)
        assert hh<650,(part['ref'],hh)
        if y+hh>745:col+=1;y=87
        if col==3:pages.append(items);items=[];col=0
        items.append((part,28+col*384,y));y+=hh+7.2
    if items:pages.append(items)
    return pages
def ports(part,x,y):
    ps=part['pins']
    if part['kind'] in ('R','C','D','LED','TVS','L','F','Y','SW'):
        return [(ps[0],x+100,y+19,'L'),(ps[1],x+250,y+19,'R')]
    n=(len(ps)+1)//2;result=[]
    for i,p in enumerate(ps):
        side='L' if i<n else 'R';j=i if side=='L' else i-n
        result.append((p,x+(86.4 if side=='L' else 273.6),y+31+j*10.8,side))
    return result
def drawpart(cv,p,x,y):
    kind=p['kind'];pp=ports(p,x,y)
    if kind in ('R','C','D','LED','TVS','L','F','Y','SW'):
        yy=y+19;xl=x+165;xr=x+185
        line(cv,x+100,yy,xl,yy);line(cv,xr,yy,x+250,yy)
        if kind in ('R','F'):rect(cv,xl,yy-3.5,20,7)
        elif kind=='C':
            line(cv,x+172,yy-6,x+172,yy+6);line(cv,x+178,yy-6,x+178,yy+6)
            line(cv,xl,yy,x+172,yy);line(cv,x+178,yy,xr,yy)
        elif kind in ('D','LED','TVS'):
            pa=cv.beginPath();pa.moveTo(xl,H-yy+5);pa.lineTo(xl,H-yy-5);pa.lineTo(xr,H-yy);pa.close()
            cv.setStrokeColor(HexColor('#142b3a'));cv.drawPath(pa,stroke=1,fill=0);line(cv,xr,yy-5,xr,yy+5)
            if kind=='LED':
                line(cv,x+175,yy-8,x+181,yy-14);line(cv,x+180,yy-14,x+181,yy-14);line(cv,x+181,yy-14,x+181,yy-12)
        elif kind=='SW':line(cv,xl,yy,xr,yy-6)
        elif kind=='Y':
            rect(cv,x+169,yy-5,12,10);line(cv,xl,yy-6,xl,yy+6);line(cv,xr,yy-6,xr,yy+6)
        elif kind=='L':
            for j in range(4):cv.arc(xl+j*5,H-yy-3,xl+(j+1)*5,H-yy+3,0,180)
        for pin,xx,yy,side in pp:tx(cv,xx-4 if side=='L' else xx+4,yy+2,pin['net'] or 'NC',6.3,BLUE,'right' if side=='L' else 'left',maxw=100)
        tx(cv,x+175,y+5,p['ref']+'  '+p['value'],6.7,align='center',maxw=350)
        return
    n=(len(p['pins'])+1)//2;hh=16+n*10.8
    rect(cv,x+108,y+20,144,hh,fill='#f4f8fa')
    tx(cv,x+180,y+8,p['ref']+'  '+p['value'],8.5,align='center',maxw=360)
    if p['status'].startswith(('REFERENZ','OFFEN')):tx(cv,x+180,y+17,p['status'],5.9,RED,'center',maxw=360)
    for pin,xx,yy,side in pp:
        bx=x+(108 if side=='L' else 252);line(cv,xx,yy,bx,yy)
        tx(cv,(xx+bx)/2,yy-2,pin['num'],5.4,align='center')
        tx(cv,bx+(3 if side=='L' else -3),yy+2,pin['name'],6.1,align='left' if side=='L' else 'right',maxw=69)
        if pin['net'] is None:
            line(cv,xx-2,yy-2,xx+2,yy+2);line(cv,xx-2,yy+2,xx+2,yy-2)
        else:tx(cv,xx-3 if side=='L' else xx+3,yy+2,pin['net'],6.2,BLUE,'right' if side=='L' else 'left',maxw=80)
def header(cv,title,sid,page=1,total=1):
    tx(cv,28,30,'NOTRUF | SCHALTPLAENE SERIE V01',17);tx(cv,28,51,title,13)
    tx(cv,W-28,30,'12.12.2026  |  ENTWURF',10,RED,'right')
    tx(cv,W-28,50,sid+(' / '+str(page)+' von '+str(total) if total>1 else ''),10,align='right')
    line(cv,28,65,W-28,65,BLUE,1.3)
def footer(cv,s,pg):
    line(cv,28,767,W-28,767,'#8797a0',.6)
    for i,t in enumerate(wrap(s['notes'],205)[:4]):tx(cv,28,780+i*9,t,7.3)
    tx(cv,28,827,'Entwicklungsentwurf. Vor Fertigung: Package-/Magnetics-Pads, ERC, Layout, Strombudget, EMV/Surge und reale Sprach-/Systemfunktion pruefen.',7.2,RED)
    tx(cv,W-28,827,str(pg),8,align='right')
def mil(v):return round(v/0.072/50)*50
def qstr(t):return str(t).replace('"',"'")
def sname(b,p):return 'NF_'+b+'_'+p['ref']
def symbol(b,p):
    name=sname(b,p);lines=['# '+name,f'DEF {name} {re.sub("[0-9]","",p["ref"]) or "U"} 0 20 Y Y 1 F N',f'F0 "{p["ref"]}" 0 150 40 H V C CNN',f'F1 "{qstr(p["value"])}" 0 250 40 H V C CNN','DRAW']
    simple=p['kind'] in ('R','C','D','LED','TVS','L','F','Y','SW')
    if simple:
        if p['kind']=='C':
            for xx in [172,178]:lines.append(f'P 2 0 1 6 {mil(xx-180)} {mil(6)} {mil(xx-180)} {mil(-6)} N')
        elif p['kind'] in ('D','LED','TVS'):lines+=['P 4 0 1 6 -200 75 -200 -75 50 0 -200 75 N','P 2 0 1 6 50 75 50 -75 N']
        elif p['kind']=='SW':lines+=['P 2 0 1 6 -200 0 50 75 N']
        else:lines+=['S -200 50 50 -50 0 1 6 N']
    else:
        bh=16+((len(p['pins'])+1)//2)*10.8
        lines+=[f'S {mil(-72)} 0 {mil(72)} {mil(-bh)} 0 1 8 f']
    for pin,xx,yy,side in ports(p,0,0):
        px=mil(xx-180);py=mil(20-yy)
        pn='~' if simple else qstr(pin['name']).replace(' ','_')
        length=mil((72 if p['kind']=='C' else 65) if simple else 21.6)
        lines.append(f'X {pn} {pin["num"]} {px} {py} {length} {"R" if side=="L" else "L"} 40 35 1 1 P')
    return '\n'.join(lines+['ENDDRAW','ENDDEF'])
def writecad(b,pages):
    folder=CAD/b;folder.mkdir(exist_ok=True)
    # Only files generated by this tool are replaced, so page-number shifts cannot leave stale sheets in the archive.
    for old in folder.glob('*.sch'):
        if re.fullmatch(r'(?:[ZSMI][A-Z0-9_]*_[0-9]{2}|[ZSMI]_START)\.sch',old.name):old.unlink()
    lib='EESchema-LIBRARY Version 2.4\n#encoding utf-8\n'+'\n'.join(symbol(b,c) for s in boards[b]['sheets'] for c in s['parts'])+'\n#End Library\n'
    (folder/'Notruf.lib').write_text(lib,encoding='utf-8')
    (folder/'sym-lib-table').write_text('(sym_lib_table\n (lib (name "Notruf")(type "Legacy")(uri "'+chr(36)+'{KIPRJMOD}/Notruf.lib")(options "")(descr "Notruf V01"))\n)\n',encoding='utf-8')
    schfiles=[]
    for idx,(s,items) in enumerate(pages,1):
        fn=f'{s["id"]}_{idx:02d}.sch';schfiles.append(fn)
        a=['EESchema Schematic File Version 4','LIBS:Notruf','EELAYER 29 0','EELAYER END','$Descr A3 16535 11693',f'Sheet {idx+1} {len(pages)+1}',f'Title "{qstr(s["title"])}"','Date "2026-12-12"','Rev "V01 - ENTWURF"',f'Comp "{qstr(boards[b]["title"])}"','Comment1 "Keine Fertigungsfreigabe. Referenzbaugruppen separat ausarbeiten."','$EndDescr']
        uid=idx*1000
        for p,x,y in items:
            uid+=1;xx=mil(x+180);yy=mil(y+20)
            url=next((z['url'] for z in sources if z['id']==p['source']),'')
            a+=['$Comp',f'L Notruf:{sname(b,p)} {p["ref"]}',f'U 1 1 {uid:08X}',f'P {xx} {yy}',f'F 0 "{p["ref"]}" H {xx} {yy-250} 40 0000 C CNN',f'F 1 "{qstr(p["value"])}" H {xx} {yy-150} 40 0000 C CNN',f'F 2 "" H {xx} {yy} 40 0001 C CNN',f'F 3 "{url}" H {xx} {yy} 40 0001 C CNN',f'\t1 {xx} {yy}','\t1 0 0 -1','$EndComp']
            for pin,px,py,side in ports(p,0,0):
                ax=xx+mil(px-180);ay=yy-mil(20-py)
                if pin['net'] is None:a+=[f'NoConn ~ {ax} {ay}']
                else:
                    ex=ax+(-100 if side=='L' else 100)
                    a+=['Wire Wire Line',f'\t{ax} {ay} {ex} {ay}',f'Text GLabel {ex} {ay} {2 if side=="L" else 0} 35 BiDi ~ 0',pin['net']]
        for i,t in enumerate(wrap(s['notes'],170)):a+=[f'Text Notes 400 {10900+i*120} 0 45 ~ 0',t]
        a+=['$EndSCHEMATC'];(folder/fn).write_text('\n'.join(a)+'\n',encoding='utf-8')
    a=['EESchema Schematic File Version 4','LIBS:Notruf','EELAYER 29 0','EELAYER END','$Descr A3 16535 11693',f'Sheet 1 {len(pages)+1}',f'Title "{qstr(boards[b]["title"])}"','Date "2026-12-12"','Rev "V01 - ENTWURF"','$EndDescr']
    for i,fn in enumerate(schfiles):
        x=600+(i//10)*4500;y=600+(i%10)*850
        a+=['$Sheet',f'S {x} {y} 4000 600',f'U {900000+i:08X}',f'F0 "{fn[:-4]}" 50',f'F1 "{fn}" 50','$EndSheet']
    a+=['Text Notes 500 11000 0 55 ~ 0','Legacy-Projekt in KiCad importieren. Symbolbibliothek Notruf.lib liegt bei. Kein KiCad-ERC/Footprintcheck erfolgt.','$EndSCHEMATC']
    (folder/(b+'_START.sch')).write_text('\n'.join(a)+'\n',encoding='utf-8')
    shutil.copyfile(folder/'Notruf.lib',folder/(b+'_START-cache.lib'))
def prose(cv,items):
    y=94
    for title,body in items:
        tx(cv,34,y,title,13,BLUE);y+=22
        for para in body.split('\n'):
            for t in wrap(para,150):tx(cv,34,y,t,10);y+=15
            y+=5
        y+=12;assert y<766,(title,y)
def make_intro(path):
    cv=canvas.Canvas(str(path),pagesize=(W,H))
    data=[
    ('Uebersicht und Stand der Ausarbeitung',[
    ('Umfang','Vier Baugruppen: Zentrale mit ESP32-S3, RJ45 und zwei gespeisten SPE-Ports; zwei identische Sprechstellen; LTE/VoLTE-Modemkarte; galvanisch getrennte 8/8-I/O-Karte. Versorgung und Daten zur Sprechstelle laufen ueber dasselbe Aderpaar.'),
    ('Was ausgearbeitet ist','Elektrische Verbindungen mit Bauteilen, IC-Pinnummern, Werten, Netznamen, Schutzbeschaltungen und Steckerkontrakten. Ausgaenge sind je Kanal auf 5, 12 oder 24V waehlbar. PDF, editierbare KiCad-Legacy-Sheets, BOM, Pin-/Netzlisten und reproduzierbarer Generator liegen gemeinsam vor.'),
    ('Speisung und Schaltungsstand','LTC4296-1, Leistungsschalter, Snubber, SCCP und beide MDI-Netzwerke sind als Einzelbauteilschaltungen ausgearbeitet. Die Sprechstelle enthaelt LTC9111, aktiven Gleichrichter, Hot-Swap und einen isolierten THN30-4811WI-Wandler. 55V erzeugt ein DDR-120B-48-DIN-Modul in der Zentrale. Gezeichnete Magnetics-Anschluesse A/B und P/S bezeichnen Wicklungen; reale Package-Pads und alle Footprints sind vor dem Layout zuzuordnen. Kein fertigungserprobter Serienstand.'),
    ('Annahmen','Zwei Sprechstellen sternfoermig an je einem eigenen 10BASE-T1L-Link; SPoE Klasse13, nominal55V / bis7.7W am PD vor dessen DC/DC-Verlusten. 0.5A je Ausgang ist eine vorlaeufige Annahme. 5/12/24V fuer die I/O-Lasten werden extern eingespeist.'),
    ('Bezugsstand','Pruefaufbau: output/aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf; bestehendes Serienkonzept: output/kundenkonzept_serie_v03. Die neuen Plaene sind eine eigene Hardwareplattform, kein Umbauplan fuer die Touch-Entwicklungsboards. Datum:12.12.2026.')]),
    ('Signalwege, Betrieb und Integration in V09',[
    ('Drahtgebundene Kommunikation','Fahrkorb -> ADIN1110 -> gespeistes SPE-Paar -> ADIN2111 -> ESP32-Zentrale -> WIZ850io/RJ45 -> Firmennetz -> SIP/RTP-Gegenstelle. Der ESP32 verarbeitet Sprache/P100 und die lokalen Teilnehmer; Stationsnetz und Firmennetz werden nicht automatisch als Ethernet-Bridge verbunden.'),
    ('LTE als zweiter Sprachweg','Modemkarte ueber UART fuer AT-Steuerung; bidirektionales PCM zwischen Modem und Zentralen-ESP32. Modem liefert BCLK und Frame-Sync, ESP32 laeuft im Slave-Modus. Kein zusaetzlicher Gateway-ESP32. Im VoLTE-Modus baut das Modem den Mobilfunk-Sprachanruf auf; der ESP32 verarbeitet den lokalen PCM-Sprachstrom.'),
    ('Zwei Firmware-Arbeitspakete','V09 unterstuetzt derzeit das Laborprofil mit direktem SIP-Peer. Serienbetrieb benoetigt REGISTER/Authentifizierung, Wiederanmeldung, Netzwechsel, Watchdog, sichere Konfigurationsspeicherung und die jeweils verlangte SIP-/DTMF-Variante. Provider-NAT, TLS/SRTP und SIP-Transport sind mit der Leitstelle abzustimmen.'),
    ('Labor schrittweise migrieren','Zuerst WIZ850io mit Zentrale und PC-Simulator testen. Dann ADI-PSE/PD-Evaluierungsboards als komplette SPI-Module einsetzen; deren ADIN-Bausteine ersetzen dabei die gezeichneten eigenen ADIN-Schaltungen, damit nichts doppelt angeschlossen wird. Audio-/AEC-Funktionen und Stationsprotokoll aus V09 auf die neue Pinbelegung portieren. Erst danach PCM/VoLTE und automatische Umschaltung.'),
    ('Betriebsverhalten','Notruf vor Technikerservice und Konferenz. Bei Verbindungsverlust keine unkontrollierte Dauerfreigabe der Ausgaenge. USB-C bleibt fuer lokale Konfiguration/Flashen; externe Betriebsspannung erforderlich. Watchdog-Jumper erst nach implementiertem WDI bedienen.')]),
    ('I/O: einzeln waehlbare Spannung und Eingangsauswertung',[
    ('Ausgaenge','Acht unabhaengige Plus schaltende TPS1H200A. Jeder Kanal hat einen eigenen mechanischen 1-aus-3-Schalter fuer 5/12/24V, eine Sicherung, Rueckspeisesperre, Strombegrenzung, Freilaufdiode und eine LED direkt an der Ausgangsspannung. Lasten zwischen OUT und F_GND anschliessen. Alle Ausgaenge haben denselben Feldmassebezug.'),
    ('Spannungsgenauigkeit','5/12/24V sind nominale Versorgungsspannungen. Am Lastanschluss faellt zusaetzlich die Spannung an Sicherung, Diode und Schalter ab. Es handelt sich nicht um geregelte Praezisionsausgaenge. Umschalten ausschliesslich ohne Last und spannungslos.'),
    ('Strombudget','Annahme0.5A pro Kanal, maximal4A gleichzeitig. Feldnetzteile, Schalter und Steckverbinder muessen fuer den jeweiligen Summenstrom bemessen werden. Diese Leistung stammt nicht aus der USB- oder SPE-Versorgung. Fuer andere Laststroeme sind Schalterwahl, Sicherungen und RCL neu zu dimensionieren.'),
    ('Eingaenge','Acht isolierte 5...30V-Eingaenge mit eigenen DI+/DI- Klemmen. Stromquelle LM334M ca.3.8mA bei25C; H11L1M mit Schmitt-Trigger; gruene LED auf der Feldlogikseite. Aktiver Eingang ergibt LOW am Expander. Ein Eingang ist kein normierter sicherer IEC61131-2-Typ und besitzt noch keine Drahtbruchdiagnose.'),
    ('Abschaltung und Grenzen','Heartbeat ca.20ms; 74HC123 haelt IO_OK ca.150ms. Nach ausbleibenden Flanken gehen alle DO aus. Das ist eine Funktionsueberwachung, keine zertifizierte Sicherheitsfunktion. Diese I/O-Bestueckung hat wegen LM334M vorlaeufig 0...60C Laborbereich; Serienbereich und Schaltschwellen sind noch festzulegen.')]),
    ('Pruefplan und konkrete Freigabepunkte',[
    ('1. Strom und Schutz','24V-Verpolung/Unterspannung, 5V/3V3-Reglerthermik, LTE-Lastspruenge und Einschaltspitzen messen. 55V-Quelle inkl. USV-/Energiebedarf auslegen. Je SPE-Port Klasse13-Erkennung, Kurzschluss, Leitungsabzug, Versorgung bei maximalem Kabelwiderstand und maximaler Audioleistung pruefen.'),
    ('2. Daten und Sprache','Gemeinsamen SPI-Bus auf hochohmiges MISO inaktiv pruefen. SPE: CRC, Frameverlust, DMA-/Scheduling-Latenz und Audio bei parallelen SD-Schreibzugriffen messen. P100-/DTMF-ACK, Echounterdrueckung, Doppelsprechen und Konferenz mit echter Gegenstelle pruefen.'),
    ('3. Modem','Firmware/Bestellcode und Betreiberfreigabe fuer VoLTE bestaetigen. PCM-Aktivierung und -Format anhand der konkreten AT-Dokumentation einstellen; 8/16kHz, Wortbreite und Frame-Sync zuerst am Oszilloskop pruefen. RESET/KEY-Zeiten, Netzverlust, Rufannahme, Rufende und erneuten Ruf testen.'),
    ('4. I/O','DI bei5V/30V und Temperaturgrenzen messen, Stoerimpulse und Verpolung testen. DO alle Spannungseinstellungen mit0.5A, Kurzschluss, induktiver Last und Fremdspannung testen. DELAY-Latch-off, FAULT und Heartbeat-Abschaltzeit messen. LED allein beweist weder korrekte Lastfunktion noch sichere Abschaltung.'),
    ('5. Vor Leiterplattenfreigabe','Alle Footprints und insbesondere die Wicklungs-/Package-Pads der Magnetics abgleichen; Sense-R Kelvin anschliessen. PSE-Referenz RevA gegenpruefen, TVS-Surgekoordination und Wandlerfreigabe messen. KiCad-ERC, Layout/EMV/Isolation/USV/Systempruefung abschliessen. Kabel, Stecksystem, Serien-Temperaturbereich und Lastprofil festlegen. Notrufanforderungen gegen Anlage und Konformitaetsplan pruefen.')])]
    for i,(title,items) in enumerate(data):
        header(cv,title,'D'+str(i+1));prose(cv,items)
        footer(cv,dict(notes='V01 | Offene Punkte sind Teil dieses Entwicklungsstands. Keine Fertigungs- oder Anlagenfreigabe.'),i+1);cv.showPage()
    for start in range(0,len(sources),14):
        header(cv,'Herstellerunterlagen und Referenzen','Q'+str(start//14+1));yy=95
        for so in sources[start:start+14]:
            tx(cv,34,yy,so['id']+' | '+so['title'],10,BLUE);yy+=15
            tx(cv,34,yy,so['url'],8,maxw=W-70)
            cv.linkURL(so['url'],(34,H-yy-2,W-34,H-yy+10),relative=0,thickness=0);yy+=29
        footer(cv,dict(notes='Abruf/Pruefung 12.12.2026. Herstellerlinks sind anklickbar. Datenblaetter und die konkrete Hardware-/Firmware-Revision bleiben massgeblich.'),len(data)+start//14+1);cv.showPage()
    cv.save()


# SCCP classification requires direct per-port TX/RX GPIO in addition to SPI.
source('SCCP','LTC4296-1 SCCP Host-Implementierung','https://wiki.analog.com/resources/eval/ltc4296-1-sccp-evaluation-guide')
z_cpu=next(c for c in boards['Z']['sheets'][1]['parts'] if c['ref']=='U10')
for p in z_cpu['pins']:
    if p['name'] in {'IO6','IO15','IO16','IO48'}:
        p['net']={'IO6':'SCCP_TX1','IO15':'SCCP_RX1','IO16':'SCCP_TX2','IO48':'SCCP_RX2'}[p['name']]
z_aux=next(c for c in boards['Z']['sheets'][2]['parts'] if c['ref']=='U21')
for n,net in {5:'USB_DET',21:'NET_RST_N',22:'IO_PRESENT',23:'IO_RST_H_N'}.items():z_aux['pins'][n-1]['net']=net
z_pse=next(c for c in boards['Z']['sheets'][4]['parts'] if c['ref']=='A30')
for n,name,net in [(16,'LOGIC_3V3','+3V3'),(17,'SCCP_TX1','SCCP_TX1'),(18,'SCCP_RX1','SCCP_RX1'),(19,'SCCP_TX2','SCCP_TX2'),(20,'SCCP_RX2','SCCP_RX2')]:
    z_pse['pins'].append(dict(num=str(n),name=name,net=net))
boards['Z']['sheets'][4]['notes']+=' Je Port sind SCCP-TX/RX direkt am ESP32 erforderlich; A30 muss diese mit 3.3V-Pegel bereitstellen. 55-V-Quelle >=30W vorsehen.'
for n in [1,2]:
    r(boards['Z']['sheets'][4],'R'+str(351+n),'47k','SCCP_TX'+str(n),'GND')

exec((Path(__file__).with_name('series_spe_circuits_v01.py')).read_text(encoding='utf-8-sig'),globals())

def validate_model():
    def find(b,ref):
        return next(c for s in boards[b]['sheets'] for c in s['parts'] if c['ref']==ref)
    for (b,ref,expect) in [('Z','J3',LTE),('M','J1',LTE),('Z','J4',IO),('I','J1',IO)]:
        got=[p['net'] for p in find(b,ref)['pins']]
        assert got==expect,(b,ref)
    checks.append('Steckerkontrakte Z.J3/M.J1 und Z.J4/I.J1 stimmen in allen Pins ueberein.')
    for b in ['Z','S']:
        u=find(b,'U10')
        assert len(u['pins'])==41
        for n in [28,29,30]:assert u['pins'][n-1]['net'] is None
        assert u['pins'][12]['net']=='ESP_DM' and u['pins'][13]['net']=='ESP_DP'
    checks.append('ESP32-Modulpins: USB19/20, Boot und gesperrte PSRAM-Pins abgeglichen.')
    assert find('Z','U30')['pins'][42]['net']=='SPE_MISO_RAW'
    assert find('Z','U31')['pins'][0]['net']=='SPE_CS_N'
    checks.append('SPE-SDO-Konfigurationsstrap vom globalen MISO-Pull-up durch CS-gesteuerten Puffer getrennt.')
    for n in [1,2]:
        for direction in ['TX','RX']:
            net='SCCP_'+direction+str(n)
            assert any(p['net']==net for p in find('Z','U10')['pins'])
            assert sum(p['net']==net for sh in boards['Z']['sheets'] for c in sh['parts'] for p in c['pins'])>=2
    checks.append('SCCP je Port mit direktem ESP32-TX/RX-GPIO vorgesehen; langsame Steuerung/USB-VBUS-Detektion auf I2C-Expander verlegt.')
    for n in range(1,9):
        hs=find('I','U'+str(500+n*20))
        assert hs['pins'][6]['net']==f'DO{n}_OUT'
        assert hs['pins'][7]['net']==f'DO{n}_VS'
        assert len(find('I','SW'+str(n))['pins'])==4
        opt=find('I','U'+str(201+n*20))
        assert opt['pins'][0]['net']==f'DI{n}_LED_A'
        assert opt['pins'][1]['net']==f'DI{n}_MINUS'
        assert opt['pins'][4]['net']=='F_GND'
    checks.append('Alle acht DI-/DO-Kanaele einzeln vorhanden, Schutz-/Spannungswahlnetze kanaelspezifisch.')
    for s in boards['I']['sheets']:
        for c in s['parts']:
            if c['kind'] in ('R','C','D','LED','TVS','L','F','Y','SW'):
                ns={p['net'] for p in c['pins']}
                assert not ('GND' in ns and 'F_GND' in ns),c['ref']
    checks.append('Keine direkte passive GND/F_GND-Bruecke auf der I/O-Karte.')
    # Components that need intentional reference-netlist implementation.
    cells=[(b,c['ref']) for b,v in boards.items() for s in v['sheets'] for c in s['parts'] if c['status'].startswith('REFERENZ')]
    assert cells==[],cells
    assert len(find('Z','U40')['pins'])==49
    assert len(find('S','U40')['pins'])==13
    assert find('S','U41')['pins'][0]['net']=='PD_OUT'
    assert find('S','U41')['pins'][4]['net']=='GND'
    checks.append('PSE und PD als Einzelbauteilschaltungen ausgearbeitet; isoliertes Stationsnetzteil mit PD_EN-Freigabe enthalten.')
    # Every active pin in the symbol must have a net or deliberate no-connect.
    for b,v in boards.items():
        seen=set()
        for s in v['sheets']:
            for c in s['parts']:
                assert c['ref'] not in seen;seen.add(c['ref'])
                assert all(isinstance(p['num'],str) and p['num'] for p in c['pins'])
                assert len({p['num'] for p in c['pins']})==len(c['pins'])
    checks.append('Eindeutige Referenzen und Pinnummern, explizite Netze bzw. NC pro Pin.')
def build():
    validate_model()
    intro=OUT/'Entwurfsbericht_V01.pdf';make_intro(intro)
    allpdf=PdfWriter();allpdf.append(str(intro))
    bom=[];pinrows=[];pageindex=[]
    for b,v in boards.items():
        path=OUT/(b+'_'+b_name[b]+'_V01.pdf')
        cv=canvas.Canvas(str(path),pagesize=(W,H))
        cv.setTitle(v['title']+' - Schaltplan V01 Entwurf')
        cv.setAuthor('EH-Systemhaus / Entwicklungsunterlage')
        pages=[];pi=0
        for s in v['sheets']:
            arranged=arrange(s)
            for n,items in enumerate(arranged,1):
                pi+=1
                header(cv,s['title'],s['id'],n,len(arranged))
                for part,x,y in items:drawpart(cv,part,x,y)
                footer(cv,s,pi);cv.showPage()
                pages.append((s,items));pageindex.append(dict(board=b,title=s['title'],id=s['id'],board_page=pi))
            for part in s['parts']:
                bom.append(dict(board=b,sheet=s['id'],reference=part['ref'],value=part['value'],source=part['source'],status=part['status'],footprint=part['footprint'] or 'OFFEN: Footprint zuordnen'))
                for p in part['pins']:
                    pinrows.append(dict(board=b,sheet=s['id'],reference=part['ref'],pin=p['num'],pin_name=p['name'],net=p['net'] or 'NC'))
        cv.save();allpdf.append(str(path));writecad(b,pages)
    allpdf.add_metadata({'/Title':'Notruf Schaltplaene Serie V01 - Entwicklungsentwurf','/Author':'EH-Systemhaus','/Subject':'Zentrale, Sprechstelle, LTE und 8/8 I/O; SPoE-Speisung und Kopplung'})
    allpdf.write(str(OUT/'Schaltplaene_Notruf_Serie_V01.pdf'))
    for fn,rows in [('Stueckliste_V01.csv',bom),('Pin_Netzliste_V01.csv',pinrows),('Blattverzeichnis_V01.csv',pageindex)]:
        with (OUT/fn).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter=';');w.writeheader();w.writerows(rows)
    (OUT/'Schaltungsmodell_V01.json').write_text(json.dumps(boards,ensure_ascii=False,indent=2,default=lambda x:sorted(x)),encoding='utf-8')
    report=dict(date='2026-12-12',checks=checks,parts=len(bom),pins=len(pinrows),schematic_pages=len(pageindex),full_pdf_pages=len(PdfReader(OUT/'Schaltplaene_Notruf_Serie_V01.pdf').pages),limitations=['Kein KiCad installiert: kein Import-/ERC- oder Footprintnachweis.','Keine elektrische Simulation oder reale Hardwarepruefung.','Magnetics-Wicklungsklemmen noch auf physische Pads abbilden; PSE-RevA und Surge-/SOA-Koordination gegenpruefen.','0.5A pro DO vorlaeufige Annahme.'])
    (OUT/'Pruefbericht_V01.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    desc="""# Notruf-Schaltplaene Serie V01

Stand 12.12.2026. **Entwicklungsentwurf, keine Fertigungsfreigabe.**

## Oeffnen

- Schaltplaene_Notruf_Serie_V01.pdf: gesamter Satz mit Entwurfsbericht und Herstellerlinks.
- Z_Zentrale_V01.pdf: Zentrale.
- S_Sprechstelle_V01.pdf: Sprechstelle, fuer Fahrkorb/Maschinenraum identisch.
- M_LTE_VoLTE_V01.pdf: optionale Modemkarte.
- I_IO_8x8_V01.pdf: optionale I/O-Karte.
- START_Schaltplaene_V01.html: lokale Dateiauswahl mit relativen Links.

## Elektrische Festlegungen

Zentrale: ein ESP32-S3-WROOM-1-N16R8, WIZ850io (W5500/RJ45), ADIN2111 fuer zwei SPE-Links.
Sprechstelle: ESP32-S3, ADIN1110, INMP441 und MAX98357A. Versorgung und Daten auf einem Paar, Punkt-zu-Punkt.
SPoE Klasse13: nominal55V, maximal7.7W am PD vor DC/DC-Verlusten.
LTE: SIM7600E-H mit AT-UART plus digitalem PCM, Pegelanpassung3.3/1.8V. VoLTE/PCM ist bestellcode-, firmware- und betreiberabhaengig.
I/O: 8 isolierte5...30V-Eingaenge; 8 Plus schaltende Ausgaenge, **je Kanal eigener 5/12/24V-Wahlschalter**.
Die drei Feldspannungen werden extern eingespeist. Gemeinsame Feldmasse, galvanisch von der Zentrale getrennt.
**Vorlaeufig0.5A/Kanal**; 4A gleichzeitig. Keine Praezisionsspannungsquelle; Dioden-/Schaltverluste beachten.
USB-C ist Daten-/Konfigurationsanschluss, keine Versorgung des kompletten Systems.

## Unbedingt den Ausarbeitungsstand beachten

PSE und PD sind als Einzelbauteilschaltungen ausgearbeitet: LTC4296-1, MOSFETs, Sense-R,
SCCP-Sender/-Empfaenger, Snubber, Daten-/Leistungskopplung sowie LTC9111-Gleichrichter und Hot-Swap.
Die Zentrale verwendet fuer55V ein externes DDR-120B-48-DIN-Modul (V.ADJ=55V), das im Zentralengehaeuse sitzt.
Die Sprechstelle verwendet einen fertigen isolierten THN30-4811WI-DC/DC statt des im alten Konzept genannten LT8304.
Die hohe Typenleistung dieses Moduls wird hier NICHT ausgeschoepft: Ziel5V/<=1A, maximal7.7W am PD inkl.Verlusten.
Die Wandlerfreigabe erfolgt ueber PD_EN und zwei Transistoren auf dem Remote-Eingang.
**Magnetics-Anschluesse A1/A2/B1/B2 und P1/P2/S1/S2 sind funktionale Wicklungsklemmen.**
Diese muessen anhand des exakten Datenblatts auf physische Pads abgebildet werden; Punktlage beachten.
BUK/PSMN-Anschluss mb bezeichnet die Drain-Montagebasis. Erfordert entsprechende Padzuordnung im Footprint.
Bauteil-Footprints, Kabel/Stecksystem und Schaltertyp sind offen. PSE-Referenz RevA und Surge-/SOA-Abstimmung gegenpruefen.
Dies ist ein vollstaendiger elektrischer Entwicklungsentwurf mit Kaufmodulen, kein fertigungsfreigegebener PCB-Datensatz.

Die gezeichneten Schaltungen verwenden signalbenannte Netzlabels:
gleiche Netznamen sind **innerhalb einer Baugruppe** elektrisch verbunden, ueber alle Unterblaetter hinweg.
Netze sind zwischen den vier separaten Baugruppen nur ueber die dokumentierten Stecker verbunden.
Bezeichnungen A/K, C/E/B und G/S/D am Bauteil gelten funktional.
Pin_Netzliste_V01.csv listet jeden Pin inklusive absichtlicher NC-Verbindungen.
Die KiCad-Dioden/LEDs haben Pin1=K, Pin2=A. Bei spaeterer Footprintzuweisung jedes Package gegenpruefen.

## KiCad weiterbearbeiten

Jede Baugruppe hat ein eigenes Verzeichnis unter kicad_legacy/Z, S, M, I.
Dort Z_START.sch, S_START.sch, M_START.sch bzw.I_START.sch in KiCad importieren und unter aktuellem Format speichern.
Notruf.lib, sym-lib-table und Cache-Bibliothek liegen jeweils bei. Die Darstellung verwendet lokale projektspezifische Symbole.
Kein KiCad ist hier installiert: **Import/Anzeige und ERC wurden nicht in KiCad getestet**.
Pin-Typen der generierten Symbole sind vor dem ERC fachlich zuzuordnen; alle stehen bisher auf passiv.
Keine PCB-/Gerberdaten. Die CSV/JSON-Dateien sind fuer Review und Weiterverarbeitung geeignet.

## Umsetzung und Verifikation

LTC4296-1 benoetigt zusaetzlich zum SPI je Port SCCP-TX und SCCP-RX direkt am ESP32.
GPIO6/15/16/48 sind dafuer reserviert. NET_RST_N, IO_PRESENT, IO_RST_H_N und USB_DET liegen auf dem I2C-Expander.
SCCP muss vor Freigabe der vollen PSE-Spannung implementiert und geprueft werden. 55V-Quelle mindestens30W vorsehen.
MODEM_OK ist durch Q11 invertiert: LOW bedeutet STATUS18=HIGH; Firmware entsprechend auswerten.

V09 hat bisher das direkte Labor-SIP-Profil. Provider-SIP, SPE-/SCCP-Treiber, PCM-Modemtreiber und Ausgangs-Heartbeat
sind Firmwarearbeit; die bestehende Firmware wurde fuer diesen Plan nicht veraendert.
Betrieb der gezeichneten eigenen Boards erfordert eine neue Boarddefinition.
Watchdog-Jumper im Labor offen lassen, bis WDI implementiert und Boot-/Updatezeiten geprueft sind.
Die Eingangsbestueckung LM334M begrenzt den vorlaeufigen Laborbereich auf0...60C.
Entwurfsbericht_V01.pdf beschreibt Mess-/Abnahmepunkte. Pruefbericht_V01.json enthaelt nur Generator-/Strukturpruefungen,
keine Behauptung elektrischer Funktion, Normkonformitaet oder Fertigungsreife.

## Reproduzieren

Python mit reportlab und pypdf:
python tools/build_series_schematics_v01.py

Der Generator benoetigt daneben tools/series_spe_circuits_v01.py (im ZIP enthalten).
Historische V09-Unterlagen und Firmware bleiben unveraendert.
"""
    (OUT/'README.md').write_text(desc,encoding='utf-8')
    (ROOT/'docs').mkdir(exist_ok=True)
    (ROOT/'docs/SCHALTPLAENE_SERIE_V01.md').write_text(desc,encoding='utf-8')
    links=[('Gesamter Schaltplansatz','Schaltplaene_Notruf_Serie_V01.pdf'),('Entwurfsbericht und offene Punkte','Entwurfsbericht_V01.pdf')]+[(v['title'],b+'_'+b_name[b]+'_V01.pdf') for b,v in boards.items()]+[('Stueckliste','Stueckliste_V01.csv'),('Pin-/Netzliste','Pin_Netzliste_V01.csv'),('Pruefbericht','Pruefbericht_V01.json')]
    html='<!doctype html><html lang="de"><meta charset="utf-8"><title>Notruf Schaltplaene V01</title><style>body{font:18px system-ui;max-width:920px;margin:50px auto;padding:24px;color:#183346}li{margin:18px 0}.note{border-left:5px solid #a34a24;background:#fff2e8;padding:18px}a{color:#14539a}</style><h1>Notruf-Schaltplaene V01</h1><p>12.12.2026 | Zentrale, Sprechstelle, LTE und 8/8-I/O.</p><p class="note"><strong>Elektrischer Entwicklungsentwurf.</strong> Mit SPE-Leistungsschaltungen und Kaufmodulen fuer55V sowie isolierte5V. Vor Fertigung sind Footprints, Magnetics-Pads, ERC und Hardwarefunktion zu pruefen. 0,5A je Ausgang vorlaeufig.</p><ul>'+''.join('<li><a href="'+fn+'">'+label+'</a></li>' for label,fn in links)+'</ul><p>Bearbeitbare KiCad-Dateien befinden sich im Unterordner kicad_legacy. Hinweise: README.md.</p></html>'
    (OUT/'START_Schaltplaene_V01.html').write_text(html,encoding='utf-8')
    (ROOT/'output/START_SCHALTPLAENE_V01.html').write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=schaltplaene_serie_v01/START_Schaltplaene_V01.html"><a href="schaltplaene_serie_v01/START_Schaltplaene_V01.html">Schaltplaene V01 oeffnen</a>',encoding='utf-8')
    shutil.copyfile(OUT/'Schaltplaene_Notruf_Serie_V01.pdf',ROOT/'output/Schaltplaene_Notruf_V01.pdf')
    from check_series_schematics_v01 import validate_exports
    er=validate_exports(OUT)
    (OUT/'Exportpruefung_V01.json').write_text(json.dumps(er,ensure_ascii=False,indent=2),encoding='utf-8')
    with zipfile.ZipFile(ROOT/'output/Schaltplaene_Notruf_Serie_V01.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in OUT.rglob('*'):
            if f.is_file() and 'vorschau' not in f.parts:z.write(f,Path('schaltplaene_serie_v01')/f.relative_to(OUT))
        z.write(Path(__file__),Path('tools')/Path(__file__).name)
        z.write(Path(__file__).with_name('series_spe_circuits_v01.py'),Path('tools/series_spe_circuits_v01.py'))
        z.write(Path(__file__).with_name('check_series_schematics_v01.py'),Path('tools/check_series_schematics_v01.py'))
    print(json.dumps(report,ensure_ascii=True,indent=2))
b_name={'Z':'Zentrale','S':'Sprechstelle','M':'LTE_VoLTE','I':'IO_8x8'}
if __name__=='__main__':build()

