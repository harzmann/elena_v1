"""Publish the two reviewed COP variants without modifying previous hardware revisions."""
from pathlib import Path
import shutil,json
R=Path(__file__).resolve().parents[1];P=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1');assert (P/'.git').exists()
for rel in ['hardware/elena_cop_v01','output/elena_cop_v01']:shutil.copytree(R/rel,P/rel,dirs_exist_ok=True)
for path in (R/'tools').iterdir():
 if 'cop' in path.name and path.is_file():shutil.copyfile(path,P/'tools'/path.name)
for v in ['E','XE']:
 folder=P/'site/cop'/v.lower();folder.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'output/elena_cop_v01'/('ELENA_COP_'+v+'_Interaktiv.html'),folder/'index.html')
site='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ELENA COP-E / COP-XE</title><style>body{margin:40px auto;max-width:950px;padding:0 20px;font:18px/1.6 Arial;color:#10273d;background:#edf2f6}h1{line-height:1.2}article{padding:24px;margin:20px 0;background:white;border-radius:12px}a{color:#155780}.links{display:flex;gap:25px;flex-wrap:wrap}</style><h1>ELENA COP-E / COP-XE</h1><p>Elevator Network Assistent · Zwei zusätzliche SPE-Sprechstellen</p><article><h2>Interaktive Explosionszeichnungen</h2><div class="links"><a href="e/">COP-E · integrierte Audioteile</a><a href="xe/">COP-XE · abgesetzte Audioteile</a></div><p>Drehen, zerlegen, Ansichten wählen und Abdeckung transparent darstellen. Beide Modelle sind auch als vollständig eigenständige Offline-HTML enthalten.</p></article><article><h2>Entwicklungsstand COP-V01</h2><p>Einbauziele 2N919640E /919640XE, Modul65×130×24mm, vierM4 im Raster57×122mm. Sprache, Daten und Versorgung über dasselbe SPE-Aderpaar. Notlichtanschluss vorläufig12V/max3W.</p><p><strong>Hardware-Prototyp, keine bestätigte Austauschfreigabe.</strong> Originalmusterpassung, COP-Gerätefirmware, Akustik, Thermik, EMV und Gesamtsystemprüfung stehen aus. Die Zentrale benötigt die dokumentierte ECO COP-PSE14; der bisherige Class13-Stand ist für die volle Last ungeeignet.</p><p>Beide Varianten: native ERC und DRC ohne Fehler/Warnungen, ohne offene Verbindungen und ohne Schaltplanabweichungen. Die Prüfung bestätigt den gespeicherten CAD-Stand.</p><a href="https://github.com/harzmann/elena_v1/tree/main/hardware/elena_cop_v01">KiCad und technische Unterlagen</a> · <a href="https://github.com/harzmann/elena_v1/tree/main/output/elena_cop_v01/PDF">A3-PDFs und Gesamtpakete</a></article><p>©2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger ausdrücklicher schriftlicher Zustimmung. Rechte an Drittbestandteilen bleiben bestehen.</p><p><a href="../">Zentrale / I/O / LTE</a> · <a href="../sprechstelle/">BoTouch-Sprechstelle</a> · <a href="https://github.com/harzmann/elena_v1">Repository und Lizenz</a></p></html>'''
(P/'site/cop/index.html').write_text(site,encoding='utf-8')
p=P/'site/index.html';s=p.read_text(encoding='utf-8');nav='<a href="https://harzmann.github.io/elena_v1/cop/" style="color:#155780;margin-left:18px">ELENA COP-E / COP-XE</a>'
if nav not in s:s=s.replace('</header>',nav+'</header>');p.write_text(s,encoding='utf-8')
p=P/'README.md';s=p.read_text(encoding='utf-8');block='''## Zusätzliche COP-Sprechstellen E / XE

[**COP-E und COP-XE interaktiv öffnen**](https://harzmann.github.io/elena_v1/cop/) · [KiCad-Quellen, Funktionen und Grenzen](hardware/elena_cop_v01/) · [Prüfstatus mit Dateihashes](hardware/elena_cop_v01/STATUS.json) · [Fertigungsvorgaben](hardware/elena_cop_v01/FERTIGUNG.md)

[**COP-E: vollständige A3-Unterlagen**](output/elena_cop_v01/PDF/ELENA_COP_E_Gesamt_A3_V01.pdf) · [**COP-XE: vollständige A3-Unterlagen**](output/elena_cop_v01/PDF/ELENA_COP_XE_Gesamt_A3_V01.pdf) · [Einzel-PDFs / druckbare Explosionen](output/elena_cop_v01/PDF/)

**Online-Status vom13.12.2026:** Zwei GitHub-Pages-Veröffentlichungen wurden beim Synchronisieren mit einem Timeout beendet. Bis zur erfolgreichen Freischaltung bitte die Offline-Dateien verwenden. [Veröffentlichungsprotokoll](https://github.com/harzmann/elena_v1/actions/runs/49154189856).

[Offline-Viewer COP-E](output/elena_cop_v01/ELENA_COP_E_Interaktiv.html) · [Offline-Viewer COP-XE](output/elena_cop_v01/ELENA_COP_XE_Interaktiv.html)

Für die Offline-Nutzung die HTML-Datei über „Download raw file“ herunterladen und lokal im Browser öffnen. Sämtliche Ressourcen sind enthalten; die Offline-Version benötigt GitHub Pages nicht.

COP-E ist für den Einbau anstelle einer 2N919640E vorgesehen, COP-XE anstelle einer919640XE. Beide verwenden dasselbe65×130×24-mm-Modul, vierM4 im Raster57×122mm und eine vollständig geroutete gemeinsame Hauptplatine. E integriert Lautsprecher/Mikrofon/LEDs, XE verwendet abgesetzte Audioteile und1-m-Kabel. Zwei Adern übertragen SPE-Daten, Sprache und zentrale Versorgung einschließlich Notlicht, vorläufig12V/max3W. Die analoge Telefonleitung wird ersetzt.

Beide native KiCad-Projekte bestehen ERC sowie DRC mit jeweils **0 Fehlern, 0 Warnungen, 0 offenen Verbindungen und 0 Schaltplanabweichungen**. Enthalten sind Stromlaufpläne, Layouts, Stücklisten/Padzuordnung, Gerber/Bohrdaten, Halter-STLs, DXF/SVG, Produktansichten und Offline-Viewer. Fertigung: sechslagiges1+4+1-HDI mit gefüllten/überkupferten VIP- und Laservias.

**Hardware-Prototyp ohne bestätigte1:1-Austauschfreigabe:** Originalmuster und OEM-Toleranzen, COP-Treiber/Firmware, Akustik, Thermik, EMV und vollständiger Notrufablauf sind noch zu qualifizieren. Die Zentrale benötigt ECO COP-PSE14; ihr bisheriger Class13-Stand ist für den Vollausbau nicht geeignet. Kein unveränderter Anschluss an Telefonnetz oder proprietäres2N-Servicezubehör.

'''
if '## Zusätzliche COP-Sprechstellen E / XE' not in s:s=s.replace('## Zielarchitektur und Baugruppen',block+'## Zielarchitektur und Baugruppen')
p.write_text(s,encoding='utf-8')
p=P/'THIRD_PARTY_NOTICES.md';s=p.read_text(encoding='utf-8')
if 'COP-Sprechstellen COP-V01' not in s:s+='\n## COP-Sprechstellen COP-V01\n\nDie Landmusterherkunft wird in hardware/elena_cop_v01/engineering/Footprint_Lizenzen.json und Padzuordnung.csv zugeordnet. Ableitungen aus KiCad behalten CC-BY-SA-4.0 mit KiCad-Bibliotheksausnahme. Die rekonstruierten VOS618A-/MSD1048H-Landmuster, Testflächen, mechanischen Halter, Geometrien und Modelle sind eigene Entwürfe. Hersteller-PDFs/CAD werden nicht mitveröffentlicht. 2N und Modellbezeichnungen dienen nur zur Beschreibung des angestrebten Einbaus; proprietäre Firmware, Ansagen und Servicetools wurden nicht übernommen. Die Viewer enthalten Three.js/OrbitControls unter MIT mit vollständigem Text im HTML und LICENSES/ThreeJS_MIT.txt. Das Verbot kommerzieller Nutzung eigener ELENA-Bestandteile beschränkt keine gesonderten Rechte an diesen Drittbestandteilen.\n'
p.write_text(s,encoding='utf-8');print('Prepared COP source, outputs and three public Pages entries')
