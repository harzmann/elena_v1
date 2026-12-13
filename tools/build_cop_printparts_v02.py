"""PCB V02 mounting parts, mm. ©2026 Jörg Harzmann, ELENA-NC-1.0.
Run inside the KiCad container (Shapely >=2.1). Fit remains a prototype check.
"""
from pathlib import Path
import sys
source=Path(__file__).with_name('build_cop_printparts_v01.py').read_text(encoding='utf-8')
prefix=source.split('mounts=[(4,4)')[0]
prefix=prefix.replace('orient(p,sign=1)','__import__("shapely").orient_polygons(p)')
prefix=prefix.replace("'outline':list(p.exterior.coords),'holes':[list(r.coords) for r in p.interiors]", "'polygons':[{'outline':list(q.exterior.coords),'holes':[list(r.coords) for r in q.interiors]} for q in (list(p.geoms) if hasattr(p,'geoms') else [p])]")
exec(prefix)
posts=[(-28,0),(28,0),(-2.5,28)]
ears=unary_union([disc(x,y,2) for x,y in posts]+[box(-30,-2,-25,2),box(25,-2,30,2),box(-4.5,25,-.5,30)])
front_holes=unary_union([disc(x,y,.9) for x,y in posts])
ring=disc(0,0,27).difference(disc(0,0,23)).union(ears).difference(front_holes)
write('COP_E_Lautsprecher_Frontring_V02',[(ring,0,.5)],'PA12; assembled z0.5..1.0; three nonmetallic M1.6x5 fasteners, front assembly. Separate front ring permits insertion of the 50mm speaker; test rim/diaphragm clearance.')
pilots=unary_union([disc(x,y,.65) for x,y in posts])
back_holes=unary_union([disc(x,y,.85) for x,y in posts])
wall=disc(0,0,27).difference(disc(0,0,25.2)).union(ears).difference(pilots)
lip=disc(0,0,27).difference(disc(0,0,23.9)).union(ears).difference(pilots)
columns=unary_union([disc(x,y,2) for x,y in posts])
write('COP_E_Lautsprecher_PCB_Korb_V02',[(wall,0,1.2),(lip,1.2,2.4),(columns.difference(pilots),2.4,4.5),(columns,4.5,7.8),(columns.difference(back_holes),7.8,12.6)],'Assembled z1.0..13.6; blind M1.6 front pilots and opposed M2 rear pilots do not intersect. Three plastic M2x6 rear screws through NPTH2.2. Locations relative speaker: (-28,0),(28,0),(-2.5,28). No metallic fasteners across PCB copper.')
write('COP_M4_Distanz_13_6_V02',[(disc(0,0,3.4).difference(disc(0,0,2.25)),0,13.6)],'Four insulating spacers, OD6.8/ID4.5, length13.60±0.05. Existing M4 studs; actual stud length must be checked.')
cup=disc(0,0,3.9).difference(disc(0,0,3.4));stop=disc(0,0,3.9).difference(disc(0,0,2.25))
write('COP_Deckelclip_Anschlag_V02',[(cup,0,1),(stop,1,1.4),(cup,1.4,3.2)],'Four TPU95A clips assembled z19.8..23.0; shoulder z20.8..21.2 seats on round M4 nut OD7x6. ID4.5 clears stud. Adhesive bond and pull retention require sample tests.')
write('COP_Deckel_64_8x129_8_V02',[(box(.1,.1,64.9,129.9),0,.6)],'PC0.60±0.10 sheet, assembled z23.0..23.6. Nominal module65x130x23.6; depth stack worst-case23.95 with documented tolerances. Clip bonding thickness included in assembly reserve; qualify process.')
write('COP_Mikrofon_Schallkanal_V02',[(disc(0,0,4.85).difference(disc(0,0,1)),0,8.95)],'Elastomer acoustic duct, Ø2 opening, assembled z0..8.95 for PCB-mounted CMA4544. No rigid loading of capsule; acoustic seal/compression check required.')
write('COP_Lautsprecher_Dichtung_V02',[(disc(0,0,25).difference(disc(0,0,23)),0,.5)],'Closed-cell acoustic gasket, assembled compressed height0.5, OD50/ID46.')
