"""Independent structural check of generated KiCad legacy symbols and wires. Not an ERC."""
from pathlib import Path
import re,json,sys
def validate_exports(out):
    out=Path(out);model=json.loads((out/'Schaltungsmodell_V01.json').read_text(encoding='utf-8'))
    count=0;pin_count=0;file_count=0
    for b,v in model.items():
        folder=out/'kicad_legacy'/b
        lib=(folder/'Notruf.lib').read_text(encoding='utf-8')
        symbols={}
        for name,block in re.findall(r'^DEF (\S+).*?\n(.*?)^ENDDEF',lib,re.M|re.S):
            pins={}
            for name2,num,x,y,length,orient in re.findall(r'^X (\S+) (\S+) (-?\d+) (-?\d+) (\d+) (\S)',block,re.M):
                pins[num]=(int(x),int(y))
            symbols[name]=pins
        root=(folder/(b+'_START.sch')).read_text(encoding='utf-8')
        children=re.findall(r'^F1 "([^"]+\.sch)"',root,re.M)
        assert set(children)=={p.name for p in folder.glob('*.sch') if p.name!=b+'_START.sch'},('stale or missing sheets',b)
        expect={c['ref']:c for s in v['sheets'] for c in s['parts']}
        seen=set()
        for filename in children:
            text=(folder/filename).read_text(encoding='utf-8');file_count+=1
            ncs={tuple(map(int,m)) for m in re.findall(r'^NoConn ~ (-?\d+) (-?\d+)',text,re.M)}
            wires=[tuple(map(int,m)) for m in re.findall(r'^Wire Wire Line\n\s*(-?\d+) (-?\d+) (-?\d+) (-?\d+)',text,re.M)]
            labels={(int(x),int(y)):net for x,y,net in re.findall(r'^Text GLabel (-?\d+) (-?\d+)[^\n]*\n([^\n]+)',text,re.M)}
            for block in re.findall(r'^\$Comp\n(.*?)^\$EndComp',text,re.M|re.S):
                name,ref=re.search(r'^L Notruf:(\S+) (\S+)',block,re.M).groups()
                x,y=map(int,re.search(r'^P (-?\d+) (-?\d+)',block,re.M).groups())
                assert ref in expect and ref not in seen,(b,filename,ref)
                seen.add(ref);count+=1
                expected={p['num']:p['net'] for p in expect[ref]['pins']}
                assert set(symbols[name])==set(expected),(b,ref,'pin set')
                for num,(px,py) in symbols[name].items():
                    pt=(x+px,y-py);net=expected[num];pin_count+=1
                    if net is None:
                        assert pt in ncs,(b,ref,num,'missing NC')
                    else:
                        ends=[]
                        for x1,y1,x2,y2 in wires:
                            if pt==(x1,y1):ends.append((x2,y2))
                            elif pt==(x2,y2):ends.append((x1,y1))
                        assert len(ends)==1,(b,ref,num,'wire count',len(ends))
                        assert labels.get(ends[0])==net,(b,ref,num,'net mismatch',net,labels.get(ends[0]))
            assert text.count('$Comp')==text.count('$EndComp'),filename
        assert seen==set(expect),(b,'missing components',set(expect)-seen)
    return dict(status='passed',components=count,pins=pin_count,child_sheets=file_count,checks=[
    'Alle Hierarchie-Unterblaetter vorhanden; keine veralteten SCH-Dateien im Projektverzeichnis.',
    'Alle Bauteile genau einmal instanziert und alle Symbol-Pins gegen das Schaltungsmodell abgeglichen.',
    'Jeder verbundene Pin besitzt einen echten Draht zum erwarteten globalen Netzlabel.',
    'Jeder unbenutzte Pin besitzt eine explizite NoConn-Markierung.'],
    limit='Strukturpruefung des Dateiformats und der Netze. Kein KiCad-Import, ERC, Datenblatt-/Footprintnachweis oder elektrischer Funktionstest.')
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'output/schaltplaene_serie_v01'
    r=validate_exports(out)
    (out/'Exportpruefung_V01.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(r,ensure_ascii=True,indent=2))

