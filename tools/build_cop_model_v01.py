"""Electrical model for ELENA COP-E / COP-XE (own design, no 2N firmware).
Copyright © 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,copy
R=Path(__file__).resolve().parents[1];O=R/'hardware/elena_cop_v01';E=O/'engineering';E.mkdir(parents=True,exist_ok=True)
old=json.loads((R/'hardware/elena_sprechstelle_v01/engineering/Schaltungsmodell.json').read_text(encoding='utf-8'));allold={p['ref']:p for s in old['sheets'] for p in s['parts']};sheets=[]
def sheet(id,title,parts):
 s={'id':id,'title':title,'parts':parts};sheets.append(s);return s['parts']
def clone(ref):return copy.deepcopy(allold[ref])
for s in old['sheets']:
 if s['id'] not in ['S04','S07']:sheets.append(copy.deepcopy(s))
parts={p['ref']:p for s in sheets for p in s['parts']}
# Replace the old 5V converter output by isolated12V and add two buck rails.
for p in parts.values():
 if p['ref']=='U41':
  p['value']='THN30-4812WI / isoliert12V'
  for pin in p['pins']:
   if pin['net']=='+5V':pin['net']='+12V_ISO'
 if p['ref']=='Q46':
  p['value']='DMN2056U-7';p['source']='https://www.diodes.com/datasheet/download/DMN2056U.pdf';p['electrical_types']={'1':'input','2':'passive','3':'passive'}
  for pp,nn in zip(p['pins'],['G','S','D']):pp['name']=nn
 if p['ref']=='R507':
  p['value']='220k /1% /100V';p['pins'][0]['net']='PD_OUT'
 if p['ref']=='U40':next(q for q in p['pins'] if q['num']=='10')['net']=None
 if p['ref']=='L400':p['value']='SRF0905A-471Y / Class14 CMC'
 if p['ref']=='L401':p['value']='MSD1048H-683MED / Class14 DMI'
# Existing LDO is replaced by switching regulator; keep bypass bank.
sheets[0]['parts']=[p for p in sheets[0]['parts'] if p['ref']!='U1'];parts.pop('U1')
u=parts['U10'];newgpio={'7':'LINK_HEALTHY','22':'ADC12V','24':'CANCEL_DRY_N','25':'CANCEL_V_N','31':'CODEC_RST_N','32':'AUDIO_MCLK','33':'ALARM2_N','34':'RELAY_REMOTE','35':'ALARM1_V_N','36':'PWR_FAULT_N','37':'WDI'}
for p in u['pins']:
 if p['num'] in newgpio:p['net']=newgpio[p['num']]
# Pins35/36/37 in this table are physical module pads GPIO42/44/43;
# Octal PSRAM reservations remain pads28/29/30 (GPIO35/36/37), explicitly NC.
def add(group,ref,value,kind,pins,fp=None,source='',roles=None):
 assert ref not in parts,ref
 p={'ref':ref,'value':value,'kind':kind,'pins':[{'num':str(n),'name':name,'net':net} for n,name,net in pins],'source':source,'status':'COP-V01 Entwicklungsstand'}
 if value=='DMN2056U-7':p['source']='https://www.diodes.com/datasheet/download/DMN2056U.pdf';p['electrical_types']={'1':'input','2':'passive','3':'passive'}
 if fp:p['footprint_source']=fp
 if roles:p['electrical_types']={str(n):v for n,v in roles.items()}
 group.append(p);parts[ref]=p;return p
def passive(g,ref,val,kind,a,z,fp=None):return add(g,ref,val,kind,[(1,'A' if kind in ['D','LED'] else '1',a),(2,'K' if kind in ['D','LED'] else '2',z)],fp)
def Rr(g,n,val,a,z):return passive(g,'R'+str(n),val,'R',a,z)
def Cc(g,n,val,a,z):return passive(g,'C'+str(n),val,'C',a,z)
def Jj(g,n,val,nets):return add(g,'J'+str(n),val,'J',[(i+1,'PIN'+str(i+1),n) for i,n in enumerate(nets)])
def buck(g,idx,out,fb):
 n=600+idx*20;pre='BUCK'+str(idx);add(g,'U'+str(n),'TPS54302DDCR','IC',[(1,'GND','GND'),(2,'SW',pre+'_SW'),(3,'VIN','+12V_ISO' if idx==0 else '+5V'),(4,'FB',pre+'_FB'),(5,'EN',None),(6,'BOOT',pre+'_BST')])
 passive(g,'L'+str(n),'4u7 / >=3A / Isat>=4A','L',pre+'_SW',out,'Inductor_SMD:L_Bourns_SRP5030T')
 Cc(g,n,'100n /25V',pre+'_BST',pre+'_SW');Cc(g,n+1,'10u /25V','+12V_ISO' if idx==0 else '+5V','GND');Cc(g,n+2,'22u /10V',out,'GND');Cc(g,n+3,'22u /10V',out,'GND');Rr(g,n,'100k /1%',out,pre+'_FB');Rr(g,n+1,fb,pre+'_FB','GND')
g=sheet('C07','12V /5V /3V3-Versorgung und Supervisor',[]);buck(g,0,'+5V','13k7 /1%');buck(g,1,'+3V3','22k /1%')
add(g,'U640','TPS3828-33DBVR','IC',[(1,'RESET_N','ESP_EN'),(2,'GND','GND'),(3,'MR_N','+3V3'),(4,'WDI','WD_PIN'),(5,'VDD','+3V3')]);Rr(g,640,'1k','WDI','GND');Cc(g,640,'100n /16V','+3V3','GND')
add(g,'JP640','RUN /offen=SERVICE-WD-disable','J',[(1,'WDI','WDI'),(2,'WD_PIN','WD_PIN')],'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
g=sheet('C08','Analog-Audio-Codec, Mikrofon und BTL-Lautsprecher',[])
pins=[(1,'IOVSS','GND'),(2,'IOVDD','+3V3'),(3,'DVDD','+1V8'),(4,'DOUT','I2S_RX'),(5,'DIN','I2S_TX'),(6,'WCLK','I2S_WS'),(7,'BCLK','I2S_BCLK'),(8,'MCLK','AUDIO_MCLK'),(9,'SDA','I2C_SDA'),(10,'SCL','I2C_SCL'),(11,'VOL_MICDET',None),(12,'MICBIAS','MICBIAS'),(13,'MIC1LP','MIC_ADC'),(14,'MIC1RP',None),(15,'MIC1LM',None),(16,'AVSS','GND'),(17,'AVDD','+3V3'),(18,'DVSS','GND'),(19,'SPKM','AMP_N'),(20,'SPKVSS','GND'),(21,'SPKVDD','+5V'),(22,'SPKP','AMP_P'),(23,'SPKM','AMP_N'),(24,'SPKVDD','+5V'),(25,'SPKVSS','GND'),(26,'SPKP','AMP_P'),(27,'HPL','LOOP_LINE'),(28,'HPVDD','+3V3'),(29,'HPVSS','GND'),(30,'HPR',None),(31,'RESET_N','CODEC_RST_N'),(32,'GPIO1',None),(33,'EP/GND','GND')]
roles={n:('power_in' if name in ['IOVSS','IOVDD','DVDD','AVSS','AVDD','DVSS','SPKVSS','SPKVDD','HPVDD','HPVSS','EP/GND'] else 'output' if name in ['DOUT','MICBIAS','HPL','HPR','SPKP','SPKM'] else 'bidirectional' if name in ['SDA','GPIO1'] else 'input') for n,name,net in pins}
add(g,'U700','TLV320AIC3100IRHBR','IC',pins,'Package_DFN_QFN:Texas_RHB0032E_VQFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm','https://www.ti.com/lit/ds/symlink/tlv320aic3100.pdf',roles)
add(g,'U701','TLV70018DDCR','IC',[(1,'IN','+3V3'),(2,'GND','GND'),(3,'EN','+3V3'),(4,'NC',None),(5,'OUT','+1V8')],'Package_TO_SOT_SMD:SOT-23-5','https://www.ti.com/lit/ds/symlink/tlv700.pdf',{1:'power_in',2:'power_in',3:'input',4:'no_connect',5:'power_out'})
for n,net,val in [(700,'+1V8','1u /10V'),(701,'+3V3','1u /10V'),(702,'+3V3','100n /16V'),(703,'+1V8','100n /16V'),(704,'+5V','100n /16V'),(705,'+5V','100n /16V'),(706,'+5V','100u /10V'),(707,'+3V3','100n /16V'),(712,'+3V3','100n /16V'),(713,'+3V3','1u /10V')]:Cc(g,n,val,net,'GND')
Rr(g,700,'10k','GND','CODEC_RST_N');Rr(g,701,'2k2','MICBIAS','MIC_RAW');Cc(g,708,'1u /16V','MIC_RAW','MIC_ADC');Cc(g,709,'100p /C0G','MIC_RAW','GND');Jj(g,700,'MIC /2-Draht Elektret / geschirmt',['MIC_RAW','GND'])
for n,a,z in [(700,'AMP_P','SPK_P'),(701,'AMP_N','SPK_N')]:passive(g,'FB'+str(n),'BLM21PG221SN1 /2A','L',a,z+'_DAMP');Rr(g,n+3,'1R1 /1% /0.5W',z+'_DAMP',z)
Cc(g,710,'1n /50V','SPK_P','GND');Cc(g,711,'1n /50V','SPK_N','GND');Jj(g,30,'Lautsprecher8Ohm /BTL /max1W',['SPK_P','SPK_N'])
# Low-voltage dry contacts are separate from isolated bipolar voltage inputs.
g=sheet('C09','ALARM1 /ALARM2 /CANCEL – Kontakte und6–30V',[])
for i,(name,net,gpio) in enumerate([('ALARM1','BTN_EXT','BTN_CALL'),('ALARM2','ALARM2_EXT','ALARM2_N'),('CANCEL','CANCEL_EXT','CANCEL_DRY_N')]):
 n=750+i*10;Jj(g,n,name+' potentialfreier NO/NC',['GND',net]);Rr(g,n,'1k',net,gpio);Rr(g,n+1,'10k','+3V3',gpio);Cc(g,n,'100n /16V',gpio,'GND');passive(g,'D'+str(n),'PESD3V3S1BA','TVS',net,'GND')
for i,(name,net) in enumerate([('ALARM1','ALARM1_V_N'),('CANCEL','CANCEL_V_N')]):
 n=800+i*20;pre=name+'_VIN';Jj(g,n,name+'6–30VDC /bipolar',[pre+'A',pre+'B'])
 for off,a,z in [(0,pre+'A',pre+'P'),(1,pre+'B',pre+'P'),(2,pre+'N',pre+'A'),(3,pre+'N',pre+'B')]:passive(g,'D'+str(n+off),'BAS21H /200V','D',a,z)
 Rr(g,n,'1k1 /0.5W',pre+'P',pre+'R');Rr(g,n+1,'1k1 /0.5W',pre+'R',pre+'LED');add(g,'U'+str(n),'VOS618A-3T','IC',[(1,'A',pre+'LED'),(2,'K',pre+'N'),(3,'E','GND'),(4,'C',net)],'COP:Vishay_VOS618A_SSOP4','https://www.vishay.com/docs/83465/vos618a.pdf',{1:'passive',2:'passive',3:'passive',4:'open_collector'});Rr(g,n+2,'47k','+3V3',net);Cc(g,n,'10n /16V',net,'GND')
# Protected12V loads: light always enabled in hardware; pictograms follow GPIO.
g=sheet('C10','Notbeleuchtung und externe Piktogramme',[])
def protected(n,label,enable,out,cl):
 add(g,'U'+str(n),'TPS1H200AQDGNRQ1','IC',[(1,'IN',enable),(2,'DIAG_EN','+12V_ISO' if n==850 else '+3V3'),(3,'FAULT_N','PWR_FAULT_N' if n==850 else None),(4,'CL',out+'_CL'),(5,'DELAY',out+'_DELAY'),(6,'GND','GND'),(7,'OUT',out),(8,'VS','+12V_ISO'),(9,'EP/GND','GND')]);Rr(g,n,cl,out+'_CL','GND');Rr(g,n+5,'100k','+12V_ISO',out+'_DELAY');Cc(g,n+1,'1u /25V','+12V_ISO','GND');Jj(g,n,label,[out,'GND'])
protected(850,'NOTLICHT12V /vorläufig3W','+12V_ISO','LIGHT_12V','5k62 /1%')
protected(860,'PIKTOGELB12V /max200mA','LED_CALL','PICTO_Y','7k5 /1%');protected(870,'PIKTOGRUEN12V /max200mA','LED_READY','PICTO_G','7k5 /1%')
protected(880,'AUX12V /max250mA','+12V_ISO','AUX_12V','6k65 /1%')
Rr(g,850+2,'10k','+3V3','PWR_FAULT_N');Rr(g,853,'100k','+12V_ISO','ADC12V');Rr(g,854,'22k','ADC12V','GND');Cc(g,854,'100n /16V','ADC12V','GND')
# LEDs: active-high controls with low-side MOSFETs, no GPIO cable currents.
g=sheet('C11','Ruf- und Verbindungs-LED / Frontkabelbaum',[])
for i,(name,ctrl) in enumerate([('GELB','LED_CALL'),('GRUEN','LED_READY')]):
 n=900+i*10;add(g,'Q'+str(n),'DMN2056U-7','IC',[(1,'G',ctrl),(2,'S','GND'),(3,'D',name+'_K')]);Rr(g,n,'4k7',ctrl,'GND');Rr(g,n+1,'1k','+3V3',name+'_A');Jj(g,n,'LED'+name+'5mm /2mA',[name+'_A',name+'_K'])
# Two genuine dry relay outputs, the first used as supervised link/availability contact.
g=sheet('C12','Verfügbarkeit / Fernschaltkontakt',[])
add(g,'U930','SN74LVC1G08DBVR','IC',[(1,'A','LINK_HEALTHY'),(2,'B','ESP_EN'),(3,'GND','GND'),(4,'Y','K1_GATE'),(5,'VCC','+3V3')],'Package_TO_SOT_SMD:SOT-23-5','https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf',{1:'input',2:'input',3:'power_in',4:'output',5:'power_in'});Cc(g,930,'100n /16V','+3V3','GND');Rr(g,931,'4k7','LINK_HEALTHY','GND')
for i,ctrl in enumerate(['K1_GATE','RELAY_REMOTE']):
 n=940+i*10;pre='K'+str(i+1);add(g,pre,'G6K-2F-Y DC5','RELAY',[(1,'COIL+','+5V'),(8,'COIL-',pre+'_LO'),(2,'NC',pre+'_NC'),(3,'COM',pre+'_COM'),(4,'NO',pre+'_NO'),(5,'NO2',None),(6,'COM2',None),(7,'NC2',None)],'Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y');add(g,'Q'+str(n),'DMN2056U-7','IC',[(1,'G',ctrl),(2,'S','GND'),(3,'D',pre+'_LO')]);Rr(g,n,'4k7',ctrl,'GND');passive(g,'D'+str(n),'1N4148W','D',pre+'_LO','+5V');Jj(g,n,pre+' SELV24V /1A',[pre+'_COM',pre+'_NO',pre+'_NC'])
# Optional hearing-loop amplifier: isolated supply and AC-coupled analogue audio.
g=sheet('C13','Induktionsschleifen-Verstärker / Service',[]);Cc(g,970,'1u /16V','LOOP_LINE','LOOP_AC');Rr(g,970,'1k','LOOP_AC','LOOP_AUDIO');Rr(g,971,'100k','LOOP_AUDIO','GND');Jj(g,970,'AUDIO AUX /externer Schleifenverstärker',['LOOP_AUDIO','GND']);Jj(g,971,'AUX12V /max250mA /Budget beachten',['AUX_12V','GND'])
# Disallow previously unused amplifier pin; it is now an ADC input.
# Compact field connector, with individual returns and protected positive rails.
for sh in sheets:sh['parts']=[p for p in sh['parts'] if p['ref'] not in ['J860','J870','J880','J971']]
for ref in ['J860','J870','J880','J971']:parts.pop(ref)
j=parts['J850'];j['value']='12V / NOTLICHT-Y-G-AUX / gemeinsame isolierte Versorgung';j['pins']=[{'num':str(i+1),'name':'PIN'+str(i+1),'net':n} for i,n in enumerate(['LIGHT_12V','GND','PICTO_Y','GND','PICTO_G','GND','AUX_12V','GND'])]
g=sheet('C14','Frontgeraete und Kabelsatz E / XE',[])
for ref,val,kind,pins0 in [('LS1','VISATON K50FL 2948 /8Ohm /1W','LS',[(1,'+', 'SPK_P'),(2,'-', 'SPK_N')]),('MIC1','CMA-4544PF-W /Elektret','MIC',[(1,'+', 'MIC_RAW'),(2,'GND','GND')]),('D980','L-53LYD /GELB /5mm','LED',[(2,'A','GELB_A'),(1,'K','GELB_K')]),('D981','L-53LGD /GRUEN /5mm','LED',[(2,'A','GRUEN_A'),(1,'K','GRUEN_K')])]:
 p0=add(g,ref,val,kind,pins0);p0['off_board']=True;p0['variant_note']='E:integriert /XE:Kabelsatz1m; gleiche elektrische Anschluesse'
# Guaranteed maintain-full-voltage signature without timing/CPU dependencies.
# Three distributed 1W/2010 resistors keep >11mA at minimum Class14 voltage.
g=sheet('C15','Autonome MFVS-Mindestlast / PD-Leistung erhalten',[])
Rr(g,990,'953R /1% /1W','PD_OUT','PD_MFVS_R1')
Rr(g,991,'953R /1% /1W','PD_MFVS_R1','PD_MFVS_R2')
Rr(g,992,'953R /1% /1W','PD_MFVS_R2','PD_GND')
# STBY must have no external classification load: the remote inverter is
# powered from switched PD_OUT;12V zener protects the logic-level MOSFET.
passive(g,'DZ508','BZT52C12 /12V','D','PD_GND','PD_INV','Diode_SMD:D_SOD-123')
parts['DZ508']['source']='https://assets.nexperia.com/documents/data-sheet/BZT52_SER.pdf'
model={'title':'ELENA COP-E /COP-XE','sheets':sheets};(E/'Schaltungsmodell.json').write_text(json.dumps(model,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('COP model:',len(parts),'parts /',sum(len(p['pins']) for p in parts.values()),'pins /',len(sheets),'groups')
