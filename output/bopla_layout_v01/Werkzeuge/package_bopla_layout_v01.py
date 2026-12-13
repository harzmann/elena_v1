"""Validate and deliver the V01 mechanical proposal. No fabrication release."""
from pathlib import Path
import csv, hashlib, itertools, json, shutil, zipfile
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
STAGE = Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\AppData\Local\Temp\notruf-pcb-bopla-v01')
OUT = ROOT / 'output/bopla_layout_v01'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate():
    d = json.loads((STAGE / 'layout_model.json').read_text(encoding='utf-8'))
    src = json.loads((STAGE / 'model.json').read_text(encoding='utf-8'))
    detail = {}
    for b, mod in d['modules'].items():
        original = {p['ref']: p for s in src[b]['sheets'] for p in s['parts']}
        assert all(not p['footprint'] for p in original.values())
        expected = set(original) - ({'A2'} if b == 'Z' else set())
        parts = mod['parts']
        assert len(parts) == len(expected)
        assert {p['ref'] for p in parts} == expected
        for p in parts:
            assert p['value'] == original[p['ref']]['value']
            x1, y1, x2, y2 = p['body_box']
            assert x1 >= 2-1e-8 and y1 >= 2-1e-8
            assert x2 <= mod['width']-2+1e-8 and y2 <= mod['depth']-2+1e-8
        gaps = []
        for a, z in itertools.combinations(parts, 2):
            aa, zz = a['body_box'], z['body_box']
            gap = max(zz[0]-aa[2], aa[0]-zz[2], zz[1]-aa[3], aa[1]-zz[3])
            assert gap >= .45-1e-8, (b, a['ref'], z['ref'], gap)
            gaps.append(gap)
        native = STAGE / 'KiCad_Mechanik' / (b+'_Mechanikentwurf_V01.kicad_pcb')
        txt = native.read_text(encoding='utf-8')
        assert txt.count('(footprint ') == len(parts)
        assert all(token not in txt for token in ['(pad ', '(segment ', '(via ', '(zone '])
        assert (native.parent / (b+'_Mechanik.svg')).stat().st_size > 1000
        detail[b] = {'onboard_refs': len(parts), 'min_body_gap_mm': round(min(gaps), 5),
                     'source_reference_coverage': True, 'no_copper_pads_tracks_vias': True,
                     'native_kicad_sha256': sha(native)}
    with (STAGE / 'Bauteilpositionen_V01.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    assert len(rows) == 518
    assert {(p['Baugruppe'], p['Ref']) for p in rows} == {(b, p['ref']) for b, m in d['modules'].items() for p in m['parts']}
    viewer = json.loads((STAGE / 'Viewer_Standalone_Pruefung.json').read_text(encoding='utf-8'))
    assert viewer['network_requests'] == [] and viewer['js_errors'] == []
    assert viewer['component_counts'] == {'Z':191, 'I':277, 'M':50}
    assert all(viewer[k] for k in ['standalone_html','explosion','transparency','camera','keyboard','no_horizontal_overflow'])
    pages = PdfReader(STAGE/'PDF/Notruf_Bopla_Layout_Gesamt_A3_V01.pdf').pages
    assert len(pages) == 21
    for page in pages:
        assert abs(float(page.mediabox.width)*25.4/72-420) < .02
        assert abs(float(page.mediabox.height)*25.4/72-297) < .02
        assert 'Jörg Harzmann' in page.extract_text()
    report_path = STAGE/'Pruefbericht_Layout_V01.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    report['final_validation'] = {'reference_and_body_checks': detail, 'csv_rows':len(rows),
        'pdf_pages':len(pages), 'pdf_a3_and_copyright': True,
        'native_kicad_import':'3 boards parsed by KiCad 9 CLI; SVG export succeeded',
        'viewer_standalone_offline_desktop_mobile':viewer,
        'visual_review':'All 21 latest A3 pages rendered with Poppler and inspected; source-table overlap and origin-label overlap corrected.',
        'electrical_layout_drc':'Not applicable to this mechanical proposal; no real landpatterns or routed copper.'}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return d


README = '''NOTRUF - CombiNorm Control - V01-MECH - 13.12.2026
© 2026 Jörg Harzmann

STATUS: MECHANISCHER BESTÜCKUNGS- UND GEHÄUSEENTWURF.
KEIN ELEKTRISCH GEROUTETES PCB. KEINE FERTIGUNGSFREIGABE.

Auswahl entsprechend Vorgabe: separate Hutschienenmodule, BOPLA CombiNorm Control.
Zentrale CNC 210.0, I/O CNC 175.0, LTE CNC 105.0.
Anordnung I/O - Zentrale - LTE, jeweils 8 mm Abstand; Elektronikbreite 514,4 mm.
Das externe Netzteil Z:A2 und Kabel-/Arbeitsraum kommen zusätzlich hinzu.

Dateien
-------
PDF/: Drei getrennte Baugruppen-PDFs zu je 3 A3-Blättern; Systemintegration
(3 Blätter), Produktbilder/Ansichten (5), Explosionszeichnungen (4).
Die Gesamtausgabe enthält alle 21 Blätter in A3 quer.
Bei bemaßten Blättern A3 und 100 % / tatsächliche Größe drucken.
Die mechanischen Bestückungspläne sind vergrößert; Maßstab steht im Blatt.
Produkt- und Explosionsbilder sind keine maßstäblichen Fertigungszeichnungen.

Bilder/: 16 PNG-Dateien, jeweils 2400 x 1500 Pixel, aus demselben 3D-Datenmodell.
Vereinfachte Entwurfsvisualisierungen, keine Produktfotos oder Original-Hersteller-CAD.

Explosionszeichnung_Interaktiv.html: lokal in einem aktuellen Browser mit WebGL
öffnen. Vollständig eigenständig; kein Internet und kein Webserver nötig.
Maus/Touch: drehen und zoomen; Regler: Explosionsabstand; Modulwahl;
Kameravorwahl; Gehäusetransparenz; Bauteilwahl und PNG-Speichern.
Die HTML-Datei darf einzeln an einen anderen Ort kopiert werden.

KiCad_Mechanik/: Drei KiCad-9-Leiterplattendateien mit Kontur und mechanischen
Platzhaltern sowie DXF-Konturen und SVG-Ansichten. Diese Dateien enthalten
absichtlich keine elektrischen Pads, Leiterbahnen oder Vias. Die Platzhalter
sind nicht mit fertigen Footprints zu verwechseln. Keine Gerber ausgeben.

Bauteilpositionen_V01.csv: 518 Hüllkörper mit X/Y ab linker unterer PCB-Ecke;
Bauteilmittelpunkte, Maße in mm, nominale Körperabmessungen und Annahmen.
191 Zentrale, 277 I/O, 50 LTE. Z:A2 ist extern und nicht auf einer Leiterplatte.
Modelldaten/: gemeinsame Geometrie, Quellen und V03-Schaltungsmodell als Kopie.
Prüfberichte: Referenzabdeckung, Hüllabstände, PDF-Format, KiCad-Import und
Offline-Viewer-Prüfung. Ein Gehäuse-Musterfit oder elektrischer DRC folgt daraus nicht.
Werkzeuge/: verwendete projektbezogene Generatoren (lokale Stage-Pfade).
Three.js und OrbitControls sind gemäß beiliegender MIT-Lizenz eingebettet.

Technische Grenzen und nächste elektrische Arbeiten
--------------------------------------------------
Alle 519 betroffenen V03-Schaltplanreferenzen haben noch keine Footprints.
Vor einem echten PCB-Layout müssen konkrete Bestelltypen, Landpatterns,
Padnummern, Pin-1-Lagen, Stecker-/Klemmenorientierungen und Lagenaufbau
festgelegt und gegen die Datenblätter geprüft werden. Kleine Gehäuse und
Magnetics sind Hüllvorschläge; der geprüfte Körperabstand 0,45 mm ist kein
elektrischer Isolations- oder Kriechstreckennachweis.
Danach Strompfade, Impedanzen, Kupfer, Rückströme und Isolation auslegen,
routen und DRC sowie EMV, Temperatur und reale Funktion prüfen.

Die BOPLA-Hülle ist aus den angegebenen Maßzeichnungen vereinfacht modelliert.
PCB-Position 1 und Nennkonturen stammen aus den Herstellerzeichnungen;
PCB-Z-Bezug 8,4 mm ist ein Planungswert. Rastungen, Führungen, Einführweg,
Toleranzen, Klemmenabdeckungen und Schutzart am Originalmuster abgleichen.
Paneladapter/Serviceleitungen und Sonderausschnitte sind Vorschläge, keine
freigegebenen Bearbeitungsdaten. Ausführung nach konkretem Adapter festlegen.
I/O-Ausgangswahl 5/12/24 V pro Kanal intern, spannungsfrei bei offener Abdeckung.
USB-C und LAN der Zentrale werden über kurze Paneladapter vorgeschlagen;
der WIZ850io-Anschluss liegt intern. LTE-Antennen über U.FL/SMA-Koaxadapter.
Der bisherige V03-Schaltplan bleibt unverändert; diese Ausgabe bestätigt
keine elektrische Fertigungsreife und keine Gehäusezulassung.
'''


def deliver(d):
    package = STAGE/'Lieferpaket'
    package.mkdir(exist_ok=True)
    for folder in ['PDF','Bilder','KiCad_Mechanik','Modelldaten','Werkzeuge']:
        (package/folder).mkdir(exist_ok=True)
    for p in (STAGE/'PDF').glob('*.pdf'):
        shutil.copy2(p, package/'PDF'/p.name)
    images = [p for p in (STAGE/'Bilder').glob('*.png') if not p.name.startswith('Interaktiv')]
    assert len(images) == 16
    for p in images:
        shutil.copy2(p, package/'Bilder'/p.name)
    for p in (STAGE/'KiCad_Mechanik').iterdir():
        if p.suffix in ['.kicad_pcb','.dxf','.svg']:
            shutil.copy2(p, package/'KiCad_Mechanik'/p.name)
    for name in ['Explosionszeichnung_Interaktiv.html','Bauteilpositionen_V01.csv',
                 'Pruefbericht_Layout_V01.json','Viewer_Pruefung.json',
                 'Viewer_Standalone_Pruefung.json','THREE_MIT_LICENSE.txt']:
        shutil.copy2(STAGE/name, package/name)
    shutil.copy2(STAGE/'layout_model.json', package/'Modelldaten/layout_model.json')
    shutil.copy2(STAGE/'model.json', package/'Modelldaten/Schaltungsmodell_V03_Quelle.json')
    (package/'Modelldaten/Quellen.json').write_text(json.dumps(d['sources'], ensure_ascii=False, indent=2), encoding='utf-8')
    for name in ['build_bopla_layout_v01.py','document_bopla_layout_v01.py',
                 'bopla_explosion_viewer.html','render_bopla_views_v01.cjs',
                 'check_bopla_viewer_v01.cjs','package_bopla_layout_v01.py']:
        shutil.copy2(ROOT/'tools'/name, package/'Werkzeuge'/name)
    (package/'README.txt').write_text(README, encoding='utf-8-sig')
    files = sorted(p for p in package.rglob('*') if p.is_file() and p.name != 'SHA256SUMS.txt')
    manifest = '\n'.join(sha(p)+'  '+p.relative_to(package).as_posix() for p in files)+'\n'
    (package/'SHA256SUMS.txt').write_text(manifest, encoding='utf-8')
    archive = STAGE/'Notruf_Bopla_Layout_V01.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(package.rglob('*')):
            if p.is_file(): z.write(p, 'bopla_layout_v01/'+p.relative_to(package).as_posix())
    with zipfile.ZipFile(archive) as z: assert z.testzip() is None
    shutil.copytree(package, OUT, dirs_exist_ok=True)
    target_zip = ROOT/'output/Notruf_Bopla_Layout_V01.zip'
    shutil.copy2(archive, target_zip)
    for p in files:
        assert sha(p) == sha(OUT/p.relative_to(package))
    assert sha(archive) == sha(target_zip)
    print(json.dumps({'folder':str(OUT), 'files':len(files)+1, 'zip':str(target_zip),
                      'zip_bytes':target_zip.stat().st_size, 'all_copies_verified':True}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    deliver(validate())
