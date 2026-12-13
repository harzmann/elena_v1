import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const root=process.cwd();
const out=path.join(root,'output','hardwarekonzept_v01');
const data=JSON.parse(await fs.readFile(path.join(out,'hardwarekonzept_daten.json'),'utf8'));
const wb=Workbook.create();
const names=['Uebersicht','Stueckliste','GPIO_Zentrale','GPIO_Sprechstelle','IO_Stecker','Leistungsbudget','Freigaben'];
for(const name of names)wb.worksheets.add(name);
function base(name,title,lastCol,lastRow){
 const s=wb.worksheets.getItem(name);s.showGridLines=false;
 const r=s.getRange(`B2:${lastCol}${lastRow}`);r.format.font={name:'Helvetica Neue',size:10,color:'#202C35'};r.format.verticalAlignment='center';r.format.rowHeight=14;
 s.getRange('A:A').format.columnWidth=2.83203125;
 s.getRange('B2').values=[[title]];s.getRange('B2').format.font={size:14,bold:true,color:'#233B50'};
 s.getRange(`B2:${lastCol}2`).format.borders={bottom:{style:'thin',color:'#CBD7DE'}};
 s.getRange('B3').values=[[name]];s.getRange('A2').values=[['x']];s.getRange('A2').format.font={name:'Helvetica Neue',size:10,color:'#BCC7CF'};
 return s;
}
function grid(s,headers,rows,widths){
 s.getRangeByIndexes(5,1,1,headers.length).values=[headers];
 s.getRangeByIndexes(5,1,1,headers.length).format.fill='#F2F2F2';
 s.getRangeByIndexes(5,1,1,headers.length).format.font.bold=true;
 s.getRangeByIndexes(5,1,1,headers.length).format.horizontalAlignment='center';
 s.getRangeByIndexes(6,1,rows.length,headers.length).values=rows;
 for(let c=0;c<widths.length;c++)s.getRangeByIndexes(1,c+1,rows.length+6,1).format.columnWidth=widths[c];
 const body=s.getRangeByIndexes(6,1,rows.length,headers.length);body.format.wrapText=true;
 for(let r=0;r<rows.length;r++)s.getRangeByIndexes(r+6,1,1,headers.length).format.rowHeight=rows[r].some(v=>String(v??'').length>65)?42:28;
 s.freezePanes.freezeRows(6);s.freezePanes.freezeColumns(3);
}
const sum=base('Uebersicht','RP2040-Notrufprototyp V0.1','F',26);
grid(sum,['Festlegung','Ausführung'],[
 ['Stand','11.12.2026'],['System','1 Zentrale, 2 Sprechstellen, 1 I/O-Steckkarte'],
 ['Zweidraht','10BASE-T1L + SPoE Klasse 12, je Sprechstelle eigener Port'],
 ['Mobilfunk','4G/VoLTE, ein externer Gesprächskanal, P100'],
 ['I/O','8 x DI 24 V; 8 x DO +24 V, Ziel 0,5 A/Kanal und 2 A gesamt'],
 ['Lastversorgung','24V_IO separat; externe Lasten nicht am Notrufakku'],
 ['Leitung','Ziel bis 100 m; >= 0,5 mm², tatsächliches Kabel prüfen'],
 ['Entwicklungsstand','Schaltungs-/Schnittstellenkonzept. Netzwerkpositionen vor Fertigung auflösen.'],
 ['RP2040-Module',null],['Sprechstellen',2],['Freigaben','SPE-Kopplung, Audio-Firmware, P100/Provider und Kabel sind vor Layout nachzuweisen.']
 ],[27,90]);
sum.getRange('C15').formulas=[['=SUMIFS(Stueckliste!$G$7:$G$'+(data.bom.length+6)+',Stueckliste!$D$7:$D$'+(data.bom.length+6)+',"Raspberry Pi Pico (RP2040)")']];
sum.freezePanes.unfreeze();
const b=base('Stueckliste','Mengenstückliste für ein Gesamtsystem','K',data.bom.length+8);
const rows=data.bom.map(r=>[r.id,r.group,r.mpn,r.per_module,r.modules,null,r.role,r.status,'',r.source||'']);
grid(b,['Pos','Baugruppe','MPN / Typ','pro Modul','Module','Gesamt','Funktion','Freigabe','', 'Quelle'],rows,[8,17,40,11,9,10,43,43,3,14]);
for(let i=0;i<rows.length;i++)b.getRange(`G${i+7}`).formulas=[[`=E${i+7}*F${i+7}`]];
b.getRange(`E7:G${data.bom.length+6}`).format.horizontalAlignment='right';
b.getRange(`E7:F${data.bom.length+6}`).format.fill='#FFF3D6';
b.getRange(`K7:K${data.bom.length+6}`).format.font={color:'#0563C1',underline:'single'};
b.getRange('B5').values=[['Entwicklungs-BOM: Netzwerkpositionen sind noch keine Fertigungs-Einzelteile.']];
for(const [name,title,entries] of [
 ['GPIO_Zentrale','RP2040-Pinbelegung der Zentrale',data.pins_c],
 ['GPIO_Sprechstelle','RP2040-Pinbelegung je Sprechstelle',data.pins_s],
 ['IO_Stecker','20-poliger Aufsteckverbinder',data.connector]]){
 const s=base(name,title,'E',entries.length+8);grid(s,[name==='IO_Stecker'?'Pin':'GP','Funktion / Signal','Anschluss / Richtung','Bedingung'],entries,[8,27,42,55]);
}
const power=base('Leistungsbudget','Leitungs- und Notstromrechnung','E',40);
const params=[
 ['Akku-Nennspannung',24,'V','Annahme'],['Akku-Kapazität',7.2,'Ah','Ausgewählter 24-V-Akkublock'],
 ['Nutzbarer Pfadwirkungsgrad',.85,'Anteil','Annahme, Messwert ausstehend'],['Nutzbarer Kapazitätsfaktor',.6,'Anteil','Alterung/Temperatur als Annahme'],
 ['Reservierte USV-Last',40,'W','Budget, kein Messwert'],['Ziel-Laufzeit',1,'h','Entwicklungsziel'],
 ['Leitungslänge einfach',100,'m','Tatsächliche Länge einsetzen'],['Leiterquerschnitt',.5,'mm²','Kupfer, je Ader'],
 ['Leitertemperatur',70,'°C','Rechenannahme'],['Kupfer rho bei 20 °C',.0175,'Ohm mm²/m','Rechenwert'],
 ['Temperaturkoeffizient',.00393,'1/K','Rechenwert'],['Kontaktreserve',.5,'Ohm','Schleife gesamt'],
 ['Schleifengrenze Klasse 12',9.5,'Ohm','ADI Klassenreferenz'],['PSE-Minimalspannung',20,'V','Klasse 12'],
 ['Maximaler Klassenstrom',.632,'A','Klasse 12'],['PD-Mindestspannung',14,'V','Klasse 12'],
 ['Sprechstellenlast hinter DC/DC',5,'W','Budget pro Sprechstelle'],['PD-Wandlerwirkungsgrad',.85,'Anteil','Annahme'],
 ['PD-Leistungsgrenze Klasse 12',8.4,'W','ADI Klassenreferenz']];
power.getRange('B5:E5').values=[['Parameter','Wert','Einheit','Grundlage']];power.getRange('B5:E5').format.fill='#F2F2F2';power.getRange('B5:E5').format.horizontalAlignment='center';
power.getRange('B6:E24').values=params;power.getRange('C6:C24').format.fill='#FFF3D6';power.getRange('C6:C24').setNumberFormat('0.000');
power.getRange('C15').setNumberFormat('0.0000');power.getRange('C16').setNumberFormat('0.00000');
power.getRange('B26:E26').values=[['Berechnung','Ergebnis','Einheit','Bedeutung']];power.getRange('B26:E26').format.fill='#F2F2F2';power.getRange('B26:E26').format.horizontalAlignment='center';
const calculations=[
 ['Akkuenergie nominell','=C6*C7','Wh','Keine Laufzeitgarantie'],['Nutzbare Energie','=C27*C8*C9','Wh','Mit Annahmen aus Eingaben'],
 ['Rechnerische Laufzeit','=IFERROR(C28/C10,"n.a.")','h','Lasttest noch erforderlich'],['Laufzeitreserve','=C29-C11','h','Negativ: Ziel rechnerisch unterschritten'],
 ['Leistung am PD','=C22/C23','W','Last inklusive DC/DC-Verlust'],['Schleife bei 20 °C','=2*C15*C12/C13','Ohm','Hin- und Rückleiter'],
 ['Warme Schleife + Kontakte','=C32*(1+C16*(C14-20))+C17','Ohm','Mit Temperaturkorrektur'],
 ['Spannung am PD','=C19-C20*C33','V','Bei maximalem Klassenstrom'],['PD-Spannungsreserve','=C34-C21','V','Negativ: Mindestspannung unterschritten'],
 ['Widerstandsreserve','=C18-C33','Ohm','Negativ: Klassengrenze überschritten'],['PD-Leistungsreserve','=C24-C31','W','Negativ: Leistungsbudget überschritten']];
for(let i=0;i<calculations.length;i++){
 const rr=i+27;power.getRange(`B${rr}:E${rr}`).values=[[calculations[i][0],null,calculations[i][2],calculations[i][3]]];power.getRange(`C${rr}`).formulas=[[calculations[i][1]]];
}
power.getRange('C27:C37').setNumberFormat('0.00');power.getRange('C6:C37').format.horizontalAlignment='right';
for(const rr of [30,35,36,37])power.getRange(`C${rr}`).conditionalFormats.add('cellIs',{operator:'lessThan',formula:0,format:{fill:'#FEE2E2',font:{color:'#B91C1C'}}});
for(const [col,width] of [['B',40],['C',16],['D',16],['E',57]])power.getRange(`${col}2:${col}40`).format.columnWidth=width;
power.getRange('B6:E37').format.rowHeight=24;power.getRange('B6:E37').format.wrapText=true;
const g=base('Freigaben','Offene Nachweise vor Fertigung und Einsatz','E',data.gates.length+8);
grid(g,['ID','Thema','Voraussetzung','Nachweis'],data.gates,[8,27,66,66]);
g.getRange('B7:E14').format.rowHeight=72;
wb.recalculate();
const results={};
const get=(address)=>power.getRange(address).values[0][0];
results.initial_runtime_h=get('C29');
power.getRange('C7').values=[[3.4]];wb.recalculate();results.small_battery_runtime_h=get('C29');
if(Math.abs(results.small_battery_runtime_h-1.0404)>1e-8)throw new Error('Battery recalculation mismatch');
power.getRange('C7').values=[[7.2]];power.getRange('C10').values=[[0]];wb.recalculate();results.zero_load=get('C29');
if(results.zero_load!=='n.a.')throw new Error('Zero-load guard mismatch');
power.getRange('C10').values=[[40]];power.getRange('C12').values=[[150]];wb.recalculate();results.long_cable_reserve_ohm=get('C36');
if(results.long_cable_reserve_ohm>=0)throw new Error('Cable limit did not react');
power.getRange('C12').values=[[100]];wb.recalculate();results.restored_runtime_h=get('C29');
if(Math.abs(results.restored_runtime_h-2.2032)>1e-8)throw new Error('Restored runtime mismatch');
await fs.writeFile(path.join(out,'workbook_recalculation_check.json'),JSON.stringify(results,null,2));
console.log((await wb.inspect({kind:'table',range:'Leistungsbudget!B27:D37',include:'values,formulas',tableMaxRows:12,tableMaxCols:3,maxChars:4000})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!',options:{useRegex:true,maxResults:20},maxChars:1000})).ndjson);
for(const [name,range] of [['Uebersicht','B2:C17'],['Stueckliste','B2:K15'],['GPIO_Zentrale','B2:E17'],['GPIO_Sprechstelle','B2:E17'],['IO_Stecker','B2:E17'],['Leistungsbudget','B2:E37'],['Freigaben','B2:E14']]){
 const preview=await wb.render({sheetName:name,range,scale:1,format:'png'});await fs.writeFile(path.join(out,`preview_${name}.png`),new Uint8Array(await preview.arrayBuffer()));
}
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(path.join(out,'Stueckliste_RP2040_Zweidraht_V01.xlsx'));
console.log('Workbook exported');
