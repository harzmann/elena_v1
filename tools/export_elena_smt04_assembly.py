"""Assembly centroid/pin-1 ledger and corrected JLC positions from native geometry.
Copyright 2026 Jörg Harzmann. Supplier model rotation approval is a separate step.
"""
import pathlib,sys,csv,json,pcbnew as k,collections,hashlib
S=pathlib.Path('/work/SMT4')
for v in sys.argv[1:]:
 p=next((S/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));out=p.parent/'Manufacturing';rows=[];pads=[]
 with (out/'Native_CPL.csv').open(newline='') as f:raw={q['Ref']:q for q in csv.DictReader(f)}
 cpl=[]
 for f in sorted(b.GetFootprints(),key=lambda z:z.GetReference()):
  ref=f.GetReference()
  if f.IsDNP() or f.GetAttributes()&k.FP_EXCLUDE_FROM_BOM:continue
  origin=f.GetPosition();x,y=origin.x/1e6,origin.y/1e6;source='Native footprint body centre';fp=f.GetFPIDAsString()
  if ref.startswith('J'):
   shapes=[q.GetBoundingBox() for q in f.GraphicalItems() if isinstance(q,k.PCB_SHAPE) and q.GetLayer() in [k.F_Fab,k.B_Fab]]
   assert shapes,(ref,'missing assembly body drawing')
   x=(min(z.GetX() for z in shapes)+max(z.GetRight() for z in shapes))/2e6;y=(min(z.GetY() for z in shapes)+max(z.GetBottom() for z in shapes))/2e6;source='Manufacturer-derived F.Fab body bounding centre; original origin preserved in ledger'
  pin1=[q for q in f.Pads() if q.GetNumber() in ['1','A1'] and q.GetAttribute()==k.PAD_ATTRIB_SMD]
  pp=pin1[0].GetPosition() if pin1 else None
  assert ref in raw,('missing placement reference',v,ref)
  native=raw[ref];midX=float(native['PosX'])+x-origin.x/1e6;midY=float(native['PosY'])-(y-origin.y/1e6)
  cpl.append([ref,f'{midX:.4f}mm',f'{midY:.4f}mm','Bottom' if f.IsFlipped() else 'Top',native['Rot']])
  rows.append([ref,f.GetFieldText('MPN'),fp,'Bottom' if f.IsFlipped() else 'Top',origin.x/1e6,origin.y/1e6,x,y,native['Rot'],'' if pp is None else pp.x/1e6,'' if pp is None else pp.y/1e6,source,'Align supplier model with Pad_Mapping.csv before assembly approval'])
  for i,q in enumerate(f.Pads()):
   if q.GetNumber():pads.append([ref,f.GetFieldText('MPN'),i+1,q.GetNumber(),q.GetNetname(),q.GetPosition().x/1e6,q.GetPosition().y/1e6,'Bottom' if f.IsFlipped() else 'Top',q.GetSize().x/1e6,q.GetSize().y/1e6,q.GetDrillSize().x/1e6,q.GetAttribute()])
 for name,header,data in [('JLC_CPL.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],cpl),('Assembly_Orientation.csv',['Reference','MPN','Footprint','Side','Origin_X_mm','Origin_Y_mm','Body_Centre_X_mm','Body_Centre_Y_mm','Native_Rotation_deg','Pin1_X_mm','Pin1_Y_mm','Centroid_source','Supplier_model_check'],rows),('Pad_Mapping.csv',['Reference','MPN','Physical_pad_index','Logical_pin','Net','X_mm','Y_mm','Side','Land_X_mm','Land_Y_mm','Drill_mm','KiCad_pad_attribute'],pads)]:
  with (out/name).open('w',newline='',encoding='utf-8-sig') as file:w=csv.writer(file);w.writerow(header);w.writerows(data)
 with (out/'BOM.csv').open(encoding='utf-8-sig',newline='') as file:bom=list(csv.DictReader(file))
 assert {q['Designator'] for q in bom}=={q[0] for q in cpl},'BOM/CPL reference mismatch'
 (out/'Assembly_Audit.json').write_text(json.dumps({'pcb_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'quantity_pcbs':25,'quantity_assembled':25,'BOM_CPL_reference_bijection':True,'populated_references':len(bom),'THT_component_leads':0,'centroid_corrected_references':[r[0] for r in rows if abs(r[4]-r[6])+abs(r[5]-r[7])>.01],'supplier_model_alignment_approved':False,'note':'No supplier catalogue match, purchase or order approval is implied.'},indent=2));print(v,'assembly references',len(rows),'all matched',flush=True)
