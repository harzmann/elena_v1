"""Prepare two native COP-V02 projects without changing released V01 files.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,shutil,re,subprocess,sys
R=Path(__file__).resolve().parents[1];H=R/'hardware/elena_cop_v02';E=H/'engineering'
S=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-elektrisch-v02\COP2')
E.mkdir(parents=True,exist_ok=True);S.mkdir(parents=True,exist_ok=True)
old=R/'hardware/elena_cop_v01'
shutil.copytree(old/'KiCad/COP.pretty',H/'KiCad/COP.pretty',dirs_exist_ok=True)
source=json.loads((old/'engineering/Qualifiziertes_Modell.json').read_text(encoding='utf-8'))
for v in ['E','XE']:
 m=json.loads(json.dumps(source));m['revision']='COP-V02';m['variant']=v
 for sh in m['sheets']:
  if v=='E':sh['parts']=[p for p in sh['parts'] if p['ref'] not in ['J700','J900','J910']]
  for p in sh['parts']:
   p['status']='COP-V02 Entwicklungsentwurf'
   if p['ref']=='C706':
    p['value']='100u /25V';p['footprint']=p['footprint'].replace('6.3x7.7','6.3x5.8');p['footprint_source']='Capacitor_SMD:CP_Elec_6.3x5.8';p['mpn']='EEEFT1E101AP';p['manufacturer']='Panasonic';p['height_max_mm']=6.1
   if v=='E' and p['ref'] in ['MIC1','D980','D981']:
    p.pop('off_board',None);p['variant_note']='COP-E: direkt auf der Hauptplatine bestückt'
    p['footprint']='COP:CMA4544PFW_THT' if p['ref']=='MIC1' else 'COP:LED_D5_K1_A2'
   if v=='E' and p['ref']=='J30':
    p['value']='LS1 / feste Loetleitungen / BTL 8Ohm max1W';p['footprint']='COP:Speaker_Wirepads_P3.50'
   if p['ref']=='LS1':p['variant_note']='COP-E: K50FL im PCB-Halter, feste Lötleitungen an J30; COP-XE: extern an J30'
 (E/f'Schaltungsmodell_{v}.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
 folder=H/'KiCad'/v;folder.mkdir(parents=True,exist_ok=True)
 for ext in ['kicad_pcb','kicad_pro','kicad_dru']:
  dest=folder/f'ELENA_COP_{v}_V02.{ext}';text=(old/'KiCad'/v/f'ELENA_COP_{v}_V01.{ext}').read_text(encoding='utf-8').replace(f'ELENA_COP_{v}_V01',f'ELENA_COP_{v}_V02').replace('COP-V01','COP-V02');dest.write_text(text,encoding='utf-8',newline='\n')
gen=(R/'tools/build_cop_schematics_v01.py').read_text(encoding='utf-8')
gen=gen.replace('elena_cop_v01','elena_cop_v02').replace("\\COP');","\\COP2');")
gen=gen.replace("model=json.loads((E/'Schaltungsmodell.json')", "VARIANT=sys.argv[1];model=json.loads((E/('Schaltungsmodell_'+VARIANT+'.json'))")
gen=gen.replace("'elena/cop/v01/'", "'elena/cop/v02/'+VARIANT+'/'")
gen=gen.replace("for variant in ['E','XE']:","for variant in [VARIANT]:").replace("+'_V01'","+'_V02'").replace("Q('COP-V01')","Q('COP-V02')")
gen=gen.replace("(E/'Pintypen.json')","(E/('Pintypen_'+VARIANT+'.json'))").replace("(E/'Geometrie.json')","(E/('Geometrie_'+VARIANT+'.json'))")
gen=gen.replace("if ref in parts and parts[ref].get('off_board'):one(s,'on_board')[1]='no'", "if ref in parts and parts[ref].get('off_board'):one(s,'on_board')[1]='no'\n  if VARIANT=='E' and ref=='J30':one(s,'in_bom')[1]='no'")
# The original generator writes project defaults; preserve the qualified rules.
tmp=R/'tools/build_cop_schematics_v02.py';tmp.write_text(gen,encoding='utf-8',newline='\n')
for v in ['E','XE']:
 pro=H/'KiCad'/v/f'ELENA_COP_{v}_V02.kicad_pro';backup=pro.read_bytes()
 subprocess.run([sys.executable,'-X','utf8',str(tmp),v],check=True);pro.write_bytes(backup)
shutil.copytree(H,S,dirs_exist_ok=True)
print('Prepared COP-V02 models, projects and container staging')
