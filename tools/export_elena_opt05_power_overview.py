"""A3 installation power overview; manufacturer terminal names, not invented pins.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
R=Path(__file__).resolve().parents[1];O=R/'output/elena_kosten_v05';O.mkdir(exist_ok=True)
pdfmetrics.registerFont(TTFont('Elena','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('ElenaBold','C:/Windows/Fonts/arialbd.ttf'))
W,H=landscape(A3);c=canvas.Canvas(str(O/'ELENA_OPT05_Versorgung_A3.pdf'),pagesize=(W,H));c.setAuthor('Jörg Harzmann');c.setTitle('ELENA OPT-05 zentrale 24-V-/55-V-SPE-Versorgung')
def txt(x,y,text,size=10,bold=False):c.setFont('ElenaBold' if bold else 'Elena',size);c.drawString(x,y,text)
def block(x,y,w,h,title,lines):
 c.setLineWidth(.8);c.rect(x,y,w,h);txt(x+10,y+h-20,title,12,True)
 for i,line in enumerate(lines):txt(x+10,y+h-40-16*i,line,9)
def wire(points,color=(0,0,0)):
 c.setStrokeColorRGB(*color);c.setLineWidth(1.2)
 for a,b in zip(points,points[1:]):c.line(*a,*b)
 c.setStrokeColorRGB(0,0,0)
txt(35,H-40,'ELENA | OPT-05 | Zentrale 24-V-/55-V-SPE-Versorgung',18,True);txt(35,H-63,'A3 quer | Systemverdrahtung, ergänzend zu den nativen Stromlaufplänen | Stand 17.12.2026',10)
block(40,510,200,125,'24-V-SELV-USV', ['Betrieb 18–30 V DC','Zentrale, LTE und beide COP','Vollausbau: Planungsreserve >=125 W','bei 18 V mindestens 8 A vorsehen','Vorhandene USV separat qualifizieren'])
block(340,540,290,100,'A2 – Mean Well DDR-120B-48',['Eigener abgesicherter USV-Abzweig F20','+Vin / -Vin: 18–30 V aus der USV','+V / -V: auf 55,0 V einstellen','Auslegungsreserve 55 V / 1,5 A'])
block(340,330,290,155,'ELENA Zentrale – vier Lagen',['J1.1 +24 V; J1.2 Rückleiter; J1.3 CHASSIS','J1.4 geschützter AUX, J1.5 Rückleiter','AUX ausdrücklich nicht zur A2-Speisung','J2.1 +55 V; J2.2 PSE_GND','F2: T2A / 125 V DC im 55-V-Eingang','Zwei unabhängige Class-14-PSE-Ports','LM76005: lokale +5 V / 4 A inkl. LTE'])
wire([(240,590),(285,590),(285,610),(340,610)]);txt(245,675,'F20: eigener DC-Abzweig',9);txt(245,660,'7,5 A als Auslegungsansatz*',9)
wire([(240,545),(270,545),(270,440),(340,440)]);txt(45,491,'Beide Leiter (+ / Rückleiter) führen.',9)
wire([(485,540),(485,485)]);txt(495,511,'55 V, getrenntes Leitungspaar zu J2',9)
block(810,490,325,125,'COP-E oder COP-XE – Port 1',['Ein SPE-Aderpaar: Daten + Energie','Class 14; maximal 0,6 A Kabelstrom','PD-Budget 20 W; isolierte 12-V-Versorgung','Audio / Piktogramme / AUX / 3-W-Notlicht','Keine separate lokale Spannungsversorgung'])
block(810,325,325,125,'COP-E oder COP-XE – Port 2',['Zweiter unabhängiger Punkt-zu-Punkt-Port','Gleiche zentrale SPE-Versorgung','Keine passive Parallel- oder Busverdrahtung','Endgerätetyp pro Port frei wählbar','Leitungslänge / Querschnitt separat prüfen'])
wire([(630,445),(725,445),(725,550),(810,550)]);txt(640,559,'SPE-Port 1',9)
wire([(630,405),(725,405),(725,385),(810,385)]);txt(640,416,'SPE-Port 2',9)
block(340,160,290,100,'Optional: ELENA 4G/LTE',['J3.1/2: +5 V; J3.3/4: GND','UART / PCM / Steuersignale über J3','Vorhandene 5-V-Schnittstelle bleibt erhalten','Kein rohes 24 V auf den LTE-Steckverbinder'])
wire([(485,330),(485,260)]);txt(495,292,'5 V + Signale, gemäß Pinbelegungsplan',9)
block(810,160,325,100,'8/8 DI/DO-Erweiterung',['Eigenes 24-V-Netzteil für Feld-IO','J4: Host-Interface und Referenzversorgung','Host-5 V sind keine Versorgung der IO-Lasten','Ausgangsspannungen kanalweise extern'])
wire([(630,355),(750,355),(750,210),(810,210)]);txt(665,265,'J4 Host-Signale',9)
txt(40,112,'* F20, Halter, Leitung (Richtwert 1–1,5 mm²), USV-Kurzschlussverhalten und Umgebungstemperatur gemeinsam dimensionieren.',9)
txt(40,94,'A2 benötigt bei 82,5 W und 18 V ungefähr 5,4 A bei angenommener Effizienz 85 %. J1/F1 (3,15 A) ist dafür nicht ausgelegt.',9)
txt(40,76,'Lastbudget je COP: 13,8 W sekundär; bei 83 % Wandlung plus Mindestlast rechnerisch <20 W. Messung bei Kabelgrenzlast steht aus.',9)
txt(40,58,'Wandler außerhalb des CombiNorm-Gehäuses auf Hutschiene; Hersteller-Derating, EMV und thermische Prüfung bleiben erforderlich.',9)
txt(35,25,'© 2026 Jörg Harzmann | Kommerzielle Nutzung nur mit vorheriger Zustimmung. | Keine Bestellung oder Fertigungsfreigabe.',8)
c.save()
