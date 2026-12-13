"""Detailed SPE electrical circuits. Called in builder global namespace."""
source('PSU55','DDR-120B-48 DC/DC, auf55V eingestellt','https://www.meanwell-web.com/content/files/pdfs/productPdfs/MW/DDR-120/DDR-120-SPEC.pdf')
source('PSE_MOS','PSMN075-100MSE Pinning und SOA','https://assets.nexperia.com/documents/data-sheet/PSMN075-100MSE.pdf')
source('DMI','MSD7342-683MLC Kopplungsinduktivitaet','https://www.coilcraft.com/en-us/products/power/coupled-inductors/1-1-shielded-coupled/msd/msd7342/')
source('HYBRID','ADIN1110 externes Hybridnetz: Schaltungsreferenz','https://github.com/sparkfun/SparkFun_MicroMod_Single_Pair_Ethernet_Function_Board_ADIN1110')
source('PD_IC','LTC9111 Datenblatt','https://www.analog.com/media/en/technical-documentation/data-sheets/ltc9111.pdf')
source('PD_BRIDGE','BUK9M120-100E Logikpegel-MOSFET','https://assets.nexperia.com/documents/data-sheet/BUK9M120-100E.pdf')
# Former integration cells are replaced by actual controller and coupling circuits.
for bb,ss,ref in [('Z',4,'A30'),('S',0,'A1')]:
    boards[bb]['sheets'][ss]['parts']=[c for c in boards[bb]['sheets'][ss]['parts'] if c['ref']!=ref]
    boards[bb]['refs'].remove(ref)
boards['Z']['sheets'][0]['notes']='24-V-USV, Betrieb extern. A2: separate DIN-Baugruppe in der Zentrale, Ausgang auf55V einstellen; Zweig auf max.30W begrenzen. USB-C nur Daten. EMV-/Surgekoordination am realen Aufbau pruefen.'
boards['Z']['sheets'][4]['title']='SPE-Anschluesse und SCCP-Messpunkte'
boards['Z']['sheets'][4]['notes']='Zwei Punkt-zu-Punkt-Links. Je Port direkter SCCP-TX/RX am ESP32, SPI-Steuerung separat. PSE-Leistungselektronik auf Z06, Kopplung/SCCP auf Z07/Z08. Leitung/Stecker fuer SPoE und EMV qualifizieren.'
conn(boards['Z']['sheets'][4],'TP31',['SCCP_TX1','SCCP_RX1','SCCP_TX2','SCCP_RX2','GND'],'SCCP / 3.3V Messpunkte')
s=boards['Z']['sheets'][0]
comp(s,'A2','DDR-120B-48 / V.ADJ=55.0V',[
('TB1.3','DC_IN+','V24_PROT'),('TB1.2','DC_IN-','GND_IN'),('TB2.3','DC_OUT+','PSE55_IN'),('TB2.4','DC_OUT+','PSE55_IN'),('TB2.1','DC_OUT-','PSE_GND'),('TB2.2','DC_OUT-','PSE_GND'),('TB1.1','FG','CHASSIS')],source='PSU55',status='Fertiges DIN-Modul; kein PCB-Bauteil')
# PSE controller, port0 and1 used, remaining ports disabled.
s=sheet('Z','Z06','LTC4296-1: PSE-Controller und Leistungsschalter',
'Klasse13: Stromgrenze mit0R68 (1%) ca.274mA. AUTO=LOW, unbenutzte Ports deaktivieren. Low-side-Circuit-Breaker hier nicht bestueckt (LSRC/LSNS/OUTM=GND), PD-Applikation isoliert. TVS-Klemmung gegen80V-IC-Grenze im Surge-Test koordinieren.')
names=['OUTP0','HGATE0','HSNSM0','HSNSP0','DNC','IN','CPO','INT_4V3','SDI','SDO_OD','SCK','CS_N','AUTO','WAKEUP','DNC','SW0','SW1','SW2','SW3','SW4','GND','RT','LGATE','LSRC','OUTM0','LSNS0','OUTM1','LSNS1_2','OUTM2','OUTM3','LSNS3_4','OUTM4','OUTP1','HGATE1','HSNSM1','HSNSP1','OUTP2','HGATE2','HSNSM2','HSNSP2','OUTP3','HGATE3','HSNSM3','HSNSP3','OUTP4','HGATE4','HSNSM4','HSNSP4','EP/GND']
nets=['PSE_P1','PSE_G1','PSE_D1','+55V_PSE',None,'+55V_PSE','PSE_CPO','PSE_INT','SPI_MOSI','SPI_MISO','SPI_SCK','PSE_CS_N','GND',None,None,'PSE_SW1','PSE_SW2',None,None,None,'GND','PSE_RT',None,'GND','GND','GND','GND','GND','GND','GND','GND','GND','PSE_P2','PSE_G2','PSE_D2','+55V_PSE',None,None,'+55V_PSE','+55V_PSE',None,None,'+55V_PSE','+55V_PSE',None,None,'+55V_PSE','+55V_PSE','GND']
ic(s,'U40','LTC4296AUK-1#PBF',names,nets,'PSE')
cap(s,'C400','1u / 160V X7R','+55V_PSE')
cap(s,'C401','1n / 16V','PSE_CPO','+55V_PSE')
cap(s,'C402','470n / 10V','PSE_INT')
r(s,'R400','24k3 / 1%','PSE_RT','GND')
passive(s,'D400','SMAJ58A / Klemmpegel pruefen','GND','+55V_PSE','TVS')
for n in [1,2]:
    r(s,'R'+str(400+n),'0R68 / 1% / 0.25W','+55V_PSE','PSE_D'+str(n))
    comp(s,'Q'+str(40+n),'PSMN075-100MSE / LFPAK33',[(1,'S','PSE_P'+str(n)),(2,'S','PSE_P'+str(n)),(3,'S','PSE_P'+str(n)),(4,'G','PSE_G'+str(n)),('mb','D','PSE_D'+str(n))],source='PSE_MOS')
# Magnetic symbols use explicit functional winding terminals. Mapping to physical pads must be done at PCB stage.
def magnet(s,ref,value,entries,sourceid):
    return comp(s,ref,value,entries,source=sourceid,status='Wicklungsanschluesse funktional; physische Pads vor Layout zuordnen')
def mdi(s,prefix,base,linea,lineb,powera,powerb,phy_a,phy_b):
    # CMC: dots same side; differential DC magnetization cancels.
    magnet(s,'L'+str(base),'DR334A-474BE / CMC',[
    ('A1','A_DOT',linea),('A2','A_END',prefix+'_A'),('B1','B_DOT',lineb),('B2','B_END',prefix+'_B')],'PSE')
    r(s,'R'+str(base),'10k / 1206',linea,prefix+'_A')
    r(s,'R'+str(base+1),'10k / 1206',lineb,prefix+'_B')
    # DMI: opposing dot arrangement in two conductors, hence high differential inductance.
    comp(s,'L'+str(base+1),'MSD7342-683MLC / DMI',[(1,'W1_DOT',powera),(3,'W1_END',prefix+'_A'),(2,'W2_DOT',prefix+'_B'),(4,'W2_END',powerb)],source='DMI')
    cap(s,'C'+str(base),'220n / 100V X7R',prefix+'_A',prefix+'_AC_A')
    cap(s,'C'+str(base+1),'220n / 100V X7R',prefix+'_B',prefix+'_AC_B')
    r(s,'R'+str(base+2),'1M / 1206',prefix+'_A',prefix+'_AC_A')
    r(s,'R'+str(base+3),'1M / 1206',prefix+'_B',prefix+'_AC_B')
    magnet(s,'T'+str(base),'ICI70CGI-222N / 1:1',[
    ('P1','P_DOT',phy_a),('P2','P_END',phy_b),('S1','S_DOT',prefix+'_AC_A'),('S2','S_END',prefix+'_AC_B')],'PSE')
for n in [1,2]:
    s=sheet('Z','Z0'+str(n+6),'SPE Port'+str(n)+': Kopplung, Snubber und SCCP',
    'Magnetics: CMC gleiche Punktlage; DMI gegensinnige Punktlage fuer hohe differentielle Induktivitaet. P-/S-/A-/B-Klemmen sind Wicklungsbezeichnungen, keine Package-Pinnummern. PSMN-SOA, Ripple, Droop und Surge pruefen; Hersteller-RevA gegenpruefen.')
    b=500+n*40;p='ZP'+str(n);out='PSE_P'+str(n)
    mdi(s,p,b,'SPE'+str(n)+'_A','SPE'+str(n)+'_B',out,'GND','P'+str(n)+'_TXP','P'+str(n)+'_TXN')
    cap(s,'C'+str(b+2),'100n / 100V',out,p+'_AUX')
    r(s,'R'+str(b+4),'49R9 / 0.5W',p+'_AUX','GND')
    cap(s,'C'+str(b+3),'2u2 / 100V',out,p+'_SN1')
    r(s,'R'+str(b+5),'20R / 1W',p+'_SN1',p+'_SN_D')
    comp(s,'Q'+str(b),'BSS123LT1G',[(1,'G',p+'_SN_G'),(2,'S',p+'_SN_S'),(3,'D',p+'_SN_D')],source='PSE')
    r(s,'R'+str(b+6),'5R1 / 0.25W',p+'_SN_S','GND')
    r(s,'R'+str(b+7),'10k','PSE_SW'+str(n),p+'_SN_G')
    r(s,'R'+str(b+8),'100k','+3V3',p+'_SN_G')
    cap(s,'C'+str(b+4),'2n2 / 100V',p+'_SN_D',p+'_SN_G')
    comp(s,'Q'+str(b+1),'BSS123LT1G',[(1,'G',p+'_TXG'),(2,'S',p+'_TXS'),(3,'D',out)],source='SCCP')
    r(s,'R'+str(b+9),'5R1 / 0.25W',p+'_TXS','GND')
    r(s,'R'+str(b+10),'4k99',p+'_TXG','GND')
    r(s,'R'+str(b+11),'47R','SCCP_TX'+str(n),p+'_TXG')
    cap(s,'C'+str(b+5),'2n2 / 100V',out,p+'_TXG')
    passive(s,'D'+str(b),'BAT54WS',p+'_TXG','+3V3','D')
    passive(s,'D'+str(b+1),'BAT54WS','GND',p+'_TXG','D')
    comp(s,'Q'+str(b+2),'MMBTA06 / 80V',[(1,'B',p+'_RXB'),(2,'E',p+'_RX_RAW'),(3,'C',out)],source='SCCP')
    r(s,'R'+str(b+12),'49k9','+3V3',p+'_RXB')
    r(s,'R'+str(b+13),'47k',p+'_RX_RAW','GND')
    ic(s,'U'+str(b),'SN74LVC1G17DBVR',['NC','A','GND','Y','VCC'],[None,p+'_RX_RAW','GND','SCCP_RX'+str(n),'+3V3'],'LVC17')
    dec(s,b+6,'+3V3')
# Sprechstelle: four-resistor bridge plus cross feedback, then same isolated MDI.
boards['S']['sheets'][0]['notes']='SPE-Datenpfad auf S05, LTC9111 und isolierter 5V-DC/DC auf S06. Primärmasse PD_GND bleibt von GND getrennt. 5V-Last in Firmware auf ca.5W begrenzen; PD-Eingang <=7.7W einschliesslich aller Verluste.'
boards['S']['sheets'][2]['notes']='ADIN1110 mit externem Hybridnetzwerk auf S05. OPEN-Alliance-SPI mit CRC; Strom/Reset/25MHz nach Datenblatt. Rollen und bevorzugte Master/Slave-Zuordnung in Firmware setzen.'
s=sheet('S','S05','SPE-MDI und ADIN1110-Hybridnetz',
'Elektrische Hybridwerte nach ADIN1110-Referenz: 49R9,5k1,10k2; Kreuzkopplung beachten. Magnetics-Padzuordnung vor Layout pruefen. Kein primaerer GND-Anschluss auf der isolierten PHY-Seite des Uebertragers.')
mdi(s,'SP',400,'SPE_A','SPE_B','PD_SNS1','PD_SNS2','HYB_P','HYB_N')
r(s,'R410','49R9 / 1%','PHY_TXP','HYB_P')
r(s,'R411','49R9 / 1%','PHY_TXN','HYB_N')
r(s,'R412','5k1 / 1%','PHY_RXP','HYB_P')
r(s,'R413','5k1 / 1%','PHY_RXN','HYB_N')
r(s,'R414','10k2 / 1%','PHY_RXP','PHY_TXN')
r(s,'R415','10k2 / 1%','PHY_RXN','PHY_TXP')
s=sheet('S','S06','LTC9111, Gleichrichter, Hot-Swap und isolierter DC/DC',
'Klasse13: CLASSV=STBY, CLASSC=PD_GND. Lastbudget <=7.7W am PD, Ziel5V/<=1A. THN30-4811WI wird fuer V01 als fertiger isolierter Wandler eingesetzt. Seine30W-Typenleistung darf hier nicht ausgenutzt werden. C501 100V.')
ic(s,'U40','LTC9111IDE#PBF',['SNS1','SNS2','IN','STBY','CLASSV','EN','SCCP','LGATE2','LGATE1','CLASSC','OUT','GATE','EP/GND'],
['PD_SNS1','PD_SNS2','PD_IN','PD_STBY','PD_STBY','PD_EN','PD_SCCP','PD_LG2','PD_LG1','PD_GND','PD_OUT','PD_GATE','PD_GND'],'PD_IC')
for n in [1,2]:
    passive(s,'D'+str(40+n),'PMEG10020AELRX','PD_SNS'+str(n),'PD_IN','D')
    comp(s,'Q'+str(40+n),'BUK9M120-100E / Gleichrichter',[(1,'S','PD_GND'),(2,'S','PD_GND'),(3,'S','PD_GND'),(4,'G','PD_LG'+str(n)),('mb','D','PD_SNS'+str(n))],source='PD_BRIDGE')
    comp(s,'Q'+str(42+n),'BSS123LT1G',[(1,'G','PD_SCCP'),(2,'S','PD_CLS_S'+str(n)),(3,'D','PD_SNS'+str(n))],source='PD_IC')
    r(s,'R'+str(500+n),'3R3 / 0.25W','PD_CLS_S'+str(n),'PD_GND')
comp(s,'Q45','PSMN075-100MSE / Hot-Swap',[(1,'S','PD_OUT'),(2,'S','PD_OUT'),(3,'S','PD_OUT'),(4,'G','PD_GATE'),('mb','D','PD_IN')],source='PSE_MOS')
cap(s,'C500','47n / 100V','PD_IN','PD_GND')
passive(s,'D43','PTVS58VP1UTP','PD_GND','PD_IN','TVS')
cap(s,'C501','47u / 100V','PD_OUT','PD_GND')
r(s,'R503','10k','PD_GATE','PD_GC');cap(s,'C502','22n / 100V C0G','PD_GC','PD_GND')
cap(s,'C503','2u2 / 10V','PD_STBY','PD_GND')
r(s,'R504','40R / 0.25W','PD_IN','PD_SNUB')
cap(s,'C504','150n / 100V','PD_SNUB','PD_GND')
r(s,'R505','100R','PD_SNS1','PD_DAMP')
cap(s,'C505','47n / 100V','PD_DAMP','PD_SNS2')
# Positive-logic remote is default ON: hold OFF until EN via two-transistor inverter.
r(s,'R506','47k','PD_EN','PD_EN_B')
r(s,'R507','10k','PD_STBY','PD_INV')
comp(s,'Q46','BC847B',[(1,'B','PD_EN_B'),(2,'E','PD_GND'),(3,'C','PD_INV')],source='TRACO')
r(s,'R508','22k','PD_INV','PD_KILL_B')
r(s,'R509','100k','PD_KILL_B','PD_GND')
comp(s,'Q47','BC847B',[(1,'B','PD_KILL_B'),(2,'E','PD_GND'),(3,'C','PD_REMOTE')],source='TRACO')
comp(s,'U41','THN30-4811WI / isoliert5V',[(1,'VIN+','PD_OUT'),(2,'VIN-','PD_GND'),(3,'VOUT+','+5V'),(4,'TRIM',None),(5,'VOUT-','GND'),(6,'REMOTE','PD_REMOTE')],source='TRACO')
# Reword documents produced by the parent builder.
# 3.3V switching regulator avoids >1W linear dissipation with both Ethernet controllers active.
s=boards['Z']['sheets'][0]
u=next(c for c in s['parts'] if c['ref']=='U2')
u.update(value='TPS54302DDCR / 3.3V',source='BUCK',pins=[dict(num=str(i+1),name=name,net=net) for i,(name,net) in enumerate(zip(['GND','SW','VIN','FB','EN','BOOT'],['GND','Z3_SW','+5V','Z3_FB',None,'Z3_BOOT']))])
passive(s,'L3','4u7 / Isat>=5A','Z3_SW','+3V3','L')
cap(s,'C8','100n','Z3_BOOT','Z3_SW')
cap(s,'C9','22u / 6V3','+3V3')
r(s,'R3','45k3 / 1%','+3V3','Z3_FB');r(s,'R4','10k / 1%','Z3_FB','GND')
next(c for c in s['parts'] if c['ref']=='F2')['value']='T 1A / >=80VDC'
# I/O logic gets its own reverse-polarity diode; output rails retain only the per-channel drop.
s=boards['I']['sheets'][0]
passive(s,'D4','SS14 / Feldlogik-Verpolschutz','RAIL5','F_5V','D')
for c in s['parts']:
    if c['ref']=='U1':c['pins'][2]['net']='F_5V'
    elif c['ref']=='C4':c['pins'][0]['net']='F_5V'
    elif c['ref'] in ['C1','C2','C3']:c['value']='10u / 50V MLCC / ungepolt'
    elif c['ref'] in ['F1','F2','F3']:c['value']='T 6.3A / >=60VDC'
s['notes']+=' I/O-SPI <=1MHz. Feldlogik-Verpolschutz D4; Lastversorgung je Rail >=4.1A, gemeinsame Masseklemme >=6A.'
for sh in boards['I']['sheets']:
    for c in sh['parts']:
        if c['value']=='H11L1M':c['pins'][5]['net']='F_5V'
        if sh['id'].startswith('I_DI') and c['kind']=='C':
            for p in c['pins']:
                if p['net']=='RAIL5':p['net']='F_5V'
        if c['kind']=='F' and c['ref'] not in ['F1','F2','F3']:c['value']='T 1A / >=60VDC'
# Align passive diode pad numbering for the new detailed sheets, too.
for bb in boards.values():
    for sh in bb['sheets']:
        for c in sh['parts']:
            if c['kind'] in ('D','LED','TVS'):
                c['pins'][0]['num']='2';c['pins'][1]['num']='1'
for bb in ['Z','S']:
    for sh in boards[bb]['sheets']:
        for c in sh['parts']:
            if c['value']=='DS3231SN':c['source']='RTC'
            if c['value'].startswith('SN74LVC1G125'):c['source']='LVC125'
            if c['value'].startswith('SN74LVC1G17'):c['source']='LVC17'
for sh in boards['I']['sheets']:
    for c in sh['parts']:
        if c['value'].startswith('74HC123'):c['source']='LOGIC'
        elif c['value'].startswith('SN74LVC08'):c['source']='LVC08'
        elif c['value'].startswith('SN74LVC1G125'):c['source']='LVC125'
        elif c['value'].startswith('SN74LVC1G17'):c['source']='LVC17'

