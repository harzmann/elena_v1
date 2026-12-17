"""Remove obsolete microvia-only rule text from through-via OPT05 projects.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
All active copper constraints are retained.
"""
from pathlib import Path
import sys
for v in sys.argv[1:]:
 p=next((Path('/work/OPT5')/v).glob('*.kicad_dru'));s=p.read_text();lines=s.splitlines();s='\n'.join(q for q in lines if not ('HDI laser microvia annular ring' in q and "A.Via_Type == 'Micro'" in q))+'\n';s=s.replace('SER02 mechanical through POFV annulus','OPT05 conventional through annulus');p.write_text(s);print(v,'through-via rules retained; obsolete microvia-only rule text removed')
