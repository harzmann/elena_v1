"""Power envelope and source-derived mechanical / electrical checks.
© 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import math,json,itertools
R=Path(__file__).resolve().parents[1];E=R/'hardware/elena_cop_v01/engineering';O=R/'output/elena_cop_v01';O.mkdir(exist_ok=True,parents=True)
# Conservative planning loads; actual audio/thermal and inrush tests remain open.
loads={'Notbeleuchtung':3.0,'Piktogramm_gelb':2.4,'Piktogramm_gruen':2.4,'Optionaler_Schleifenverstaerker':3.0,'Logik_Audio_Relais':3.0};eff=.83;res=3*953
mfvs_min=(35-1.4)/(res*1.01);mfvs_max_w=58**2/(res*.99);pd=sum(loads.values())/eff+mfvs_max_w+.06
assert mfvs_min>.011 and pd<20
rows=[]
for vs in [50,55,58]:
 for rl in [0,10,20,25]:
  p=18.;vp=vs if rl==0 else (vs+math.sqrt(vs*vs-4*rl*p))/2;i=p/vp
  assert vp>=35 and i<=.6
  rows.append({'source_v':vs,'loop_ohm':rl,'pd_w':p,'pd_v':round(vp,3),'current_a':round(i,4),'source_w':round(vs*i,3)})
# Coilcraft minimum rated Irms .71A, Class14 max .6A; no unverified kilometre claim.
r_per_m=2*.0175/.5*(1+.00393*(70-20));length=(25-2)/r_per_m
result={'status':'Rechnerische Auslegung, keine Hardwaremessung','loads_secondary_w':loads,'isolated_efficiency_assumption':eff,'pd_planning_total_w':round(pd,3),'pd_design_w':18,'class14_limit_w':20,'mfvs':{'circuit':'3x953R/1%/1W/2010 in Serie PD_OUT -> PD_GND','minimum_a_35v_minus_1_4v_bridge':mfvs_min,'maximum_total_w_58v':mfvs_max_w,'maximum_each_w':mfvs_max_w/3,'timing':'kontinuierlich; unabhängig von MCU, Lampe und SCCP/STBY','thermal':'Je Widerstand >=1W mit geeignetem Derating; Bauteil-/Kupfertemperaturen am Muster prüfen'},'line_table':rows,'cable_example':{'cross_section_mm2':.5,'copper_c':70,'connector_reserve_ohm':2,'loop_limit_ohm':25,'calculated_one_way_m':round(length,1),'note':'Nur DC-Leistungsgrenze, keine Daten-/EMV- oder allgemeine Reichweitenfreigabe'},'central_requirement':{'pse_v':55,'two_ports_pd_w':36,'two_ports_pse_budget_w':50,'converter':'DDR-120B-48, auf55V eingestellt; eigener abgesicherter24V-USV-Zweig','input_branch_min_continuous_a':3.0,'suggested_branch_fuse':'T4A passend zu Leitung/Netzteil; Einschaltstrom messtechnisch prüfen','pse_common_fuse':'T1.6A >=80VDC stattT1A, Leiter-/Steckerstrom prüfen','magnetics_each_port':['SRF0905A-471Y','MSD1048H-683MED'],'native_old_central_approved':False},'mechanics':{'outline_mm':[65,130,24],'mount_pitch_mm':[57,122],'speaker_mic_distance_mm':95.5,'speaker_rear_z_mm':10.2,'pcb_front_z_mm':13.6,'speaker_to_pcb_gap_mm':3.4,'rear_wall_inner_z_mm':23.4,'back_terminal_max_z_mm':22.9,'terminal_rear_margin_mm':.5,'converter_front_z_mm':3.4,'front_carrier_rear_z_mm':1.6,'converter_carrier_gap_mm':1.8},'checks':{'mfvs_current':True,'pd_budget':True,'dc_line_grid':True,'speaker_mic_min90mm':True},'not_validated':['Originalmuster-Passung und OEM-Toleranzen','Akustik/Echo/Schleifenverstärker','Thermik/EMV/Leitung/USV-Laufzeit','SCCP und Lastsprung/Inrush','Firmwaretreiber und Gesamtnotrufablauf','Normkonformität/Austauschfreigabe']}
(E/'Auslegungspruefung.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('MFVS min',round(mfvs_min*1000,2),'mA; PD planning',round(pd,2),'W; DC cases',len(rows))

# Guard the actual nets responsible for classification and reset fail-safe behavior.
m=json.loads((E/'Schaltungsmodell.json').read_text(encoding='utf-8'));pp={p['ref']:p for sh in m['sheets'] for p in sh['parts']}
def net(r,p):return next(q['net'] for q in pp[r]['pins'] if q['num']==p)
stby=net('U40','4');connected={(p['ref'],q['num']) for p in pp.values() for q in p['pins'] if q['net']==stby}
assert connected=={('U40','4'),('U40','5'),('C503','1')},connected
assert net('R507','1')=='PD_OUT'
assert pp['Q46']['value'].startswith('DMN2056')
assert {q['net'] for q in pp['R700']['pins']}=={'CODEC_RST_N','GND'}
assert net('U10','7')=='LINK_HEALTHY' and net('U10','22')=='ADC12V' and net('U10','33')=='ALARM2_N'
result['checks'].update({'stby_no_external_classification_load':True,'remote_enabled_from_switched_output':True,'codec_reset_pulldown':True,'gpio7_link_gpio14_adc_gpio40_alarm2':True})
result['source_counts']={'parts':len(pp),'pins':sum(len(p['pins']) for p in pp.values()),'on_board':sum(not p.get('off_board') for p in pp.values())}
(E/'Auslegungspruefung.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
