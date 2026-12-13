"""Copy reviewed interactive installation drawings into the publication checkout.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Does not modify native PCB/schematic revisions or previous PDFs.
"""
from pathlib import Path
import json,shutil

R=Path(__file__).resolve().parents[1]
P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1')
assert (P/'.git').is_dir()
report=json.loads((R/'output/elena_cop_v01/Einbau_Viewer_Pruefung.json').read_text(encoding='utf-8'))
assert len(report['results'])==2
for result in report['results']:
    assert not result['jsErrors'] and result['networkRequests']==0
    assert all(result[k] for k in ['modeSwitch','fiveSteps','componentSelection','liveGapWarning','directLink','mobileNoOverflow','explosionRegression','sharedAssemblyModel','remoteAlarmAndLight','remoteContactAndSupplyLeads','remoteComponentSelection','focusViews','notlichtSimulation'])
    assert result['moduleBounds']['withinEnvelope'] and result['moduleBounds']['size']==[65,130,24]

files=[
    'tools/cop_viewer_v01.html','tools/cop_installation_v02.js',
    'tools/build_cop_mechanics_v01.py','tools/check_cop_installation_v02.cjs',
    'tools/publish_cop_installation_v02.py',
    'hardware/elena_cop_v01/README.md','hardware/elena_cop_v01/EINBAU_INTERAKTIV.md',
    'output/elena_cop_v01/Einbau_Viewer_Pruefung.json','output/elena_cop_v01/Bauhoehen_Pruefung_V02.json','output/elena_cop_v01/Paketindex.json',
]
for v in ['E','XE']:
    rel=f'output/elena_cop_v01/ELENA_COP_{v}_Interaktiv.html'
    files.append(rel)
    for image in (R/f'output/elena_cop_v01/Bilder/{v}/Einbau').glob('*.png'):
        files.append(image.relative_to(R).as_posix())
    shutil.copyfile(R/rel,P/f'site/cop/{v.lower()}/index.html')
for rel in files:
    target=P/rel;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(R/rel,target)

page=P/'site/cop/index.html';s=page.read_text(encoding='utf-8')
s=s.replace('Interaktive Explosionszeichnungen','Interaktive Explosions- und Einbauzeichnungen')
s=s.replace('Drehen, zerlegen, Ansichten wählen und Abdeckung transparent darstellen. Beide Modelle sind auch als vollständig eigenständige Offline-HTML enthalten.','Zwischen Explosion und Einbau umschalten. Fünf Montageschritte, Tableau-Transparenz, Teilansicht, Maße und LED-Lichtleiter mit Abstandsanzeige. Beide Viewer sind vollständig eigenständige Offline-HTML.')
notice='<p><strong>Einbauentwurf V02:</strong> COP-E mit Audio und bestückten LEDs an der Platinenbaugruppe; Lichtleiter bei verwendeten Anzeigen. Neue PCB-Revision und Musterpassung stehen aus. Die Explosion und bisherigen CAD/PDFs zeigen V01. <a href="https://github.com/harzmann/elena_v1/blob/main/hardware/elena_cop_v01/EINBAU_INTERAKTIV.md">Maßgrundlage und Bedienung</a>.</p>'
if 'Maßgrundlage und Bedienung</a>' not in s:s=s.replace('</article><article>',notice+'</article><article>',1)
page.write_text(s,encoding='utf-8',newline='\n')

p=P/'README.md';s=p.read_text(encoding='utf-8')
block='''### Neue interaktive Einbauansicht

In beiden [Offline-Viewern](output/elena_cop_v01/) kann zwischen **Explosion** und **Einbau** umgeschaltet werden. Die Einbauansicht enthält fünf Montageschritte, transparente oder teilweise ausgeblendete Tableauwand, Einbaumaße und bestückte LEDs mit optional verwendeten Lichtleitern. Die Tableaustärke ist verstellbar; der Lichtleiterabstand wird berechnet und auf ungeeignete Werte hingewiesen.

[Bedienung, Maßgrundlage und Umsetzungsstand](hardware/elena_cop_v01/EINBAU_INTERAKTIV.md) · [COP-E-Ansichten](output/elena_cop_v01/Bilder/E/Einbau/) · [COP-XE-Ansichten](output/elena_cop_v01/Bilder/XE/Einbau/) · [Browserprüfung](output/elena_cop_v01/Einbau_Viewer_Pruefung.json).

**Die Einbauansicht ist der Entwurf V02.** Die PCB-Audiointegration bei COP-E sowie die Class-14-ECO der Zentrale sind noch umzusetzen. Explosion, native CAD-Dateien und bestehende PDFs bleiben auf V01. Für COP-E gilt im Einbauentwurf jetzt das Maßbild des vom Kunden bereitgestellten Kurz-Handbuchs; die abgesetzten Akustikpositionen bei COP-XE sind Beispiele.

'''
if '### Neue interaktive Einbauansicht' not in s:s=s.replace('## Zielarchitektur und Baugruppen',block+'## Zielarchitektur und Baugruppen')
p.write_text(s,encoding='utf-8',newline='\n')
# Keep the publication text in sync with the shared V02 model on repeated runs.
for path in [P/'README.md',P/'site/cop/index.html']:
    text=path.read_text(encoding='utf-8')
    text=text.replace('Die Explosion und bisherigen CAD/PDFs zeigen V01.','Explosion und Einbau zeigen denselben Aufbau V02. Der Modulbauraum ist geometrisch auf 65 × 130 × 24 mm geprüft. Native CAD-Dateien und bisherige PDFs bleiben auf V01.')
    text=text.replace('Explosion, native CAD-Dateien und bestehende PDFs bleiben auf V01.','Explosion und Einbau verwenden denselben Aufbau V02. Der Modulbauraum ist geometrisch auf **65 × 130 × 24 mm** geprüft. Native CAD-Dateien und bestehende PDFs bleiben auf V01.')
    insert=' Der Notruftaster und die separate Notbeleuchtung sind abgesetzt bei Etagen- und Türtastern dargestellt; ihre Kontakt- und Versorgungsleitungen führen zur Sprechstelle. Größen und Positionen des Bedienfelds sind beispielhaft.'
    if insert.strip() not in text:
        if path.suffix=='.md':text=text.replace('### Neue interaktive Einbauansicht\n','### Neue interaktive Einbauansicht\n\n'+insert.strip()+'\n')
        else:text=text.replace('Zwischen Explosion und Einbau umschalten.','Zwischen Explosion und Einbau umschalten.'+insert)
    path.write_text(text,encoding='utf-8',newline='\n')
print('Copied',len(files),'reviewed files, plus both Pages viewers and navigation documentation')
