"""Native Windows/Tk interface: simulator, serial configuration and commissioning."""
import json,os,queue,secrets,socket,sys,threading,time
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk,messagebox,filedialog,scrolledtext
from PIL import Image,ImageOps,ImageTk
from .server import Simulator,Settings,MODES
from .usb_config import USBDevice,ports
from .central_address import CentralAddress
from .windows_branding import configure_process,configure_window

HELP='ELENA LABOR V0.11 – INBETRIEBNAHME\n\n1. Passende Firmware auf Zentrale, Fahrkorb und Maschinenraum übertragen.\n2. WLAN, gemeinsamen Verbundschlüssel und Adressen per USB einrichten. DHCP ist möglich.\n3. An der Zentrale die RTC mit der PC-Uhr setzen; gültige Uhrzeit ist für TLS erforderlich.\n4. Im Portal ein ELENA-Gerät mit achtstelliger P100-Kennung registrieren.\n   Sprachverbindung: ELENA über Internet. Den einmaligen Gerätezugang speichern.\n5. Im Technikerprogramm Gerätezugang importieren, speichern und lokal neu starten.\n   Audio/P100 und Telemetrie verwenden denselben individuellen Gerätezugang.\n   Die Sprachverbindung läuft ausgehend verschlüsselt über HTTPS-Port 443.\n   Am Router sind keine VPN-Einstellungen oder Portfreigaben erforderlich.\n6. Im Portal das persönliche Browsertelefon verbinden, Headset/Mikrofon freigeben.\n7. Status lesen: voice.ready muss true sein. Kontrollruf, Notruf und Rückruf praktisch testen.\n8. Alternative VoIP-Telefonanlage: Registrar, Domain, Benutzer/Auth-Name, Passwort\n   und Rufziel eintragen. UDP/TCP/TLS, bei TLS vertrauenswürdige CA importieren.\n   Codec PCMA (G.711 A-law), IPv4 und RTP. SIP/TLS verschlüsselt die Signalisierung;\n   SRTP ist im ESP32-TK-Profil nicht implementiert. Öffentliche TK muss Medienrelay/\n   symmetrisches RTP unterstützen; STUN ist optional für UDP. Nicht jede Anbieteroption\n   und kein beliebiger NAT-Sonderfall sind damit automatisch abgedeckt.\n9. P100 aktiv lassen, wenn das Rufziel das Projektprofil unterstützt. Für einen\n   normalen Telefonteilnehmer P100 deaktivieren; dann gibt es keine P100-Quittierung.\n10. Öffentliche Servicerufnummer: Anbieter-SIP-Anschluss am Server einrichten,\n    unter Administration > Servicerufnummern Nummer und Operatoren zuordnen.\n    Normale Anrufer werden als Serviceanruf signalisiert; Caller-ID ist keine Anlagenidentität.\n\nBestehende Labor-/VPN-Profile bleiben wählbar. Kein automatischer Wechsel alter Geräte.\nHardwareaudio/AEC, Stromausfall und längerer Standortbetrieb sind vor Einsatz abzunehmen.\n'

HELP+='\nGRAFISCHE SIMULATION: Schacht, Fahrkorb, Türöffnung und Last laufen parallel zum\nNormalbetrieb. Ein angenommener Fahrkorb-Notruf friert den Modellzustand ein.\nWährenddessen sind Modellbefehle gesperrt. Nach Notrufende ausdrücklich\nFortsetzen wählen; der Zustand bleibt bis dahin eingefroren.\n'

HELP+='\nUSB-KONFIGURATION: Die gemeinsame Schaltfläche „Speichern + Neustart“ steht\noben neben „Trennen“, oberhalb der Einstellungs-Tabs. Sie überträgt alle\nEinstellungen aus Gerät / Audio, Netzwerk und – bei einer Zentrale –\nSimulator / ELENA zusammen. Danach startet das Gerät neu; erneut verbinden.\n'

HELP+='\nVERBUNDSCHLÜSSEL: Der Hinweis am Feld zeigt, ob im verbundenen Gerät bereits\nein Schlüssel gespeichert ist. Eine neue Eingabe bleibt bis zum Speichern\nvorgemerkt; leere Eingaben behalten den gespeicherten Schlüssel bei.\nPC-IP: Bei „ELENA über Internet“ ist dieses Feld deaktiviert. Ein vorhandener\nWert bleibt für einen späteren Wechsel zum lokalen PC-Betrieb erhalten.\n'

class App:
    def __init__(self,root):
        self.root=root;self.root.title('ELENA Labor V0.11.10 – P100-Simulator und USB-Konfiguration');root.geometry('1240x920');root.minsize(1050,760)
        self.work=queue.Queue();self.sim=None;self.usb=USBDevice();self.role='';self.busy=False;self.config={};self.talking=False
        self.central_addresses=CentralAddress()
        style=ttk.Style();style.theme_use('clam');style.configure('TButton',padding=7);style.configure('TLabelframe',padding=10);style.configure('Title.TLabel',font=('Segoe UI',19,'bold'),foreground='#15364a')
        header=ttk.Frame(root);header.pack(fill='x',padx=20,pady=(10,5))
        assets=Path(sys._MEIPASS)/'elena_assets' if getattr(sys,'frozen',False) else Path(__file__).parent/'assets'
        # Render the full original at the display's DPI; subsampling aliases small text.
        logo_scale=max(.75,min(4.,root.winfo_fpixels('1i')/96.))
        with Image.open(assets/'elena-logo.png') as original:
            logo=ImageOps.contain(original.convert('RGBA'),(round(100*logo_scale),round(118*logo_scale)),Image.Resampling.LANCZOS)
        self.app_logo=ImageTk.PhotoImage(logo,master=root)
        self.logo_label=ttk.Label(header,image=self.app_logo,padding=4)
        self.logo_label.pack(side='left',padx=(0,18));configure_window(root,assets/'elena.ico')
        title=ttk.Frame(header);title.pack(side='left',fill='x',expand=True)
        ttk.Label(title,text='ELENA  |  Notruf-Labor V0.11.10',style='Title.TLabel').pack(anchor='w')
        ttk.Label(title,text='USB-Konfiguration · DHCP / feste IP · Pico-Modell · Webzentrale · SIP/P100').pack(anchor='w',pady=(6,0))
        book=ttk.Notebook(root);book.pack(fill='both',expand=True,padx=15,pady=5)
        self.simtab=ttk.Frame(book,padding=12);self.usbtab=ttk.Frame(book,padding=12);self.logtab=ttk.Frame(book,padding=12);self.helptab=ttk.Frame(book,padding=12)
        for frame,title in [(self.simtab,'P100-Simulator'),(self.usbtab,'USB-Konfiguration'),(self.logtab,'Testprotokoll'),(self.helptab,'Hilfe / Benutzerhandbuch')]:book.add(frame,text=title)
        self._sim_ui();self._usb_ui();self._log_ui()
        helpview=scrolledtext.ScrolledText(self.helptab,font=('Consolas',11),wrap='word');helpview.pack(fill='both',expand=True);helpview.insert('end',HELP);helpview.configure(state='disabled')
        self.footer=tk.StringVar(value='Bereit. Simulator lauscht erst nach „Starten“.');ttk.Label(root,textvariable=self.footer).pack(anchor='w',padx=20,pady=10)
        self.root.protocol('WM_DELETE_WINDOW',self.close);self.root.bind('<FocusOut>',self._focus_out);self.root.after(100,self.poll)
    def _field(self,parent,row,col,label,var,width=23,show=None,hint=None):
        ttk.Label(parent,text=label).grid(row=row,column=col,sticky='w',padx=5,pady=4)
        if hint is not None:
            box=ttk.Frame(parent);box.grid(row=row,column=col+1,sticky='ew',padx=5,pady=4)
            e=ttk.Entry(box,textvariable=var,width=width,show=show or '');e.pack(fill='x')
            ttk.Label(box,textvariable=hint,wraplength=310,font=('Segoe UI',9)).pack(anchor='w',pady=(2,0));return e
        e=ttk.Entry(parent,textvariable=var,width=width,show=show or '');e.grid(row=row,column=col+1,sticky='ew',padx=5,pady=4);return e
    def _sim_ui(self):
        net=ttk.LabelFrame(self.simtab,text='1 · Netzwerk und Gegenstelle');net.pack(fill='x')
        ips=sorted({i[4][0] for i in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)});ips=[x for x in ips if x!='127.0.0.1'] or ['127.0.0.1']
        self.bind_ip=tk.StringVar(value=ips[0]);self.allowed_ip=tk.StringVar();self.sip_port=tk.StringVar(value='5080');self.rtp_port=tk.StringVar(value='41000')
        self._field(net,0,0,'PC-IP (lokal)',self.bind_ip);self._field(net,0,2,'Erlaubte Zentrale-IP',self.allowed_ip)
        self._field(net,1,0,'SIP / UDP',self.sip_port);self._field(net,1,2,'RTP / UDP',self.rtp_port)
        test=ttk.LabelFrame(self.simtab,text='2 · P100-Testverhalten und Headset');test.pack(fill='x',pady=12)
        self.mode=tk.StringVar(value=MODES['normal']);ttk.Label(test,text='Fehlerfall').grid(row=0,column=0,sticky='w',padx=5,pady=5)
        ttk.Combobox(test,textvariable=self.mode,values=list(MODES.values()),state='readonly',width=43).grid(row=0,column=1,sticky='w',padx=5)
        self.delay=tk.StringVar(value='4.5');self._field(test,0,2,'Verzögerung / s',self.delay,10)
        self.audio_on=tk.BooleanVar(value=False);ttk.Checkbutton(test,text='Headset-Audio aktivieren (öffnet Mikrofon erst beim Start)',variable=self.audio_on).grid(row=1,column=0,columnspan=4,sticky='w',padx=5,pady=6)
        self.headset=tk.BooleanVar(value=False);ttk.Checkbutton(test,text='Headset angeschlossen: PC-Vollduplex erlauben (kein PC-AEC)',variable=self.headset).grid(row=4,column=0,columnspan=4,sticky='w',padx=5,pady=4)
        self.input_dev=tk.StringVar(value='Systemstandard');self.output_dev=tk.StringVar(value='Systemstandard');self.devices={'Systemstandard':None}
        self.in_combo=ttk.Combobox(test,textvariable=self.input_dev,values=['Systemstandard'],width=44,state='readonly');self.out_combo=ttk.Combobox(test,textvariable=self.output_dev,values=['Systemstandard'],width=44,state='readonly')
        ttk.Label(test,text='Mikrofon').grid(row=2,column=0,sticky='w',padx=5);self.in_combo.grid(row=2,column=1,sticky='w',padx=5,pady=5)
        ttk.Label(test,text='Wiedergabe').grid(row=3,column=0,sticky='w',padx=5);self.out_combo.grid(row=3,column=1,sticky='w',padx=5,pady=5)
        ttk.Button(test,text='Audiogeräte aktualisieren',command=self.refresh_audio).grid(row=3,column=2,columnspan=2,padx=5)
        actions=ttk.Frame(self.simtab);actions.pack(fill='x',pady=5)
        self.start_button=ttk.Button(actions,text='▶ Starten',command=self.start_sim);self.start_button.pack(side='left')
        ttk.Button(actions,text='■ Stoppen',command=self.stop_sim).pack(side='left',padx=8)
        ttk.Button(actions,text='Gespräch beenden',command=lambda:self.sim_command('hangup')).pack(side='left',padx=8)
        call=ttk.LabelFrame(self.simtab,text='3 · Gespräch nach erfolgreicher P100-Quittung');call.pack(fill='x',pady=12)
        self.ptt=ttk.Button(call,text='PC spricht · gedrückt halten');self.ptt.pack(side='left',padx=5,pady=8);self.ptt.bind('<ButtonPress-1>',lambda e:self.talk(True));self.ptt.bind('<ButtonRelease-1>',lambda e:self.talk(False));self.ptt.bind('<Leave>',lambda e:self.talk(False))
        self.station=tk.IntVar(value=1)
        ttk.Button(call,text='Konferenz +MR',command=lambda:self.sim_command('conference',enabled=True)).pack(side='left',padx=5)
        ttk.Button(call,text='Konferenz aus',command=lambda:self.sim_command('conference',enabled=False)).pack(side='left',padx=5)
        self.sim_status=tk.StringVar(value='GESTOPPT');ttk.Label(self.simtab,textvariable=self.sim_status,font=('Segoe UI',15,'bold'),foreground='#147f9b').pack(anchor='w',pady=10)
        self.telegram_text=tk.StringVar(value='Noch kein Telegramm empfangen.');ttk.Label(self.simtab,textvariable=self.telegram_text,wraplength=1050).pack(anchor='w')
        self.dtmf_text=tk.StringVar(value='DTMF: –');ttk.Label(self.simtab,textvariable=self.dtmf_text,font=('Consolas',12)).pack(anchor='w',pady=8)
    def _usb_ui(self):
        top=ttk.Frame(self.usbtab);top.pack(fill='x');self.com=tk.StringVar();self.port_combo=ttk.Combobox(top,textvariable=self.com,width=48,state='readonly');self.port_combo.pack(side='left')
        ttk.Button(top,text='Ports aktualisieren',command=self.refresh_ports).pack(side='left',padx=5);ttk.Button(top,text='Verbinden / Lesen',command=self.connect_usb).pack(side='left',padx=5);ttk.Button(top,text='Trennen',command=self.disconnect_usb).pack(side='left',padx=5)
        self.save_button=ttk.Button(top,text='Speichern + Neustart',command=self.save_config);self.save_button.pack(side='right',padx=(12,0))
        self.role_label=tk.StringVar(value='Gerät: nicht verbunden');ttk.Label(self.usbtab,textvariable=self.role_label,font=('Segoe UI',12,'bold')).pack(anchor='w',pady=8)
        self.usbbook=ttk.Notebook(self.usbtab);self.usbbook.pack(fill='both',expand=True)
        general=ttk.Frame(self.usbbook);network=ttk.Frame(self.usbbook,padding=12);self.central_tab=ttk.Frame(self.usbbook,padding=12)
        self.usbbook.add(general,text='Gerät / Audio');self.usbbook.add(network,text='Netzwerk');self.usbbook.add(self.central_tab,text='Zentrale: Simulator / ELENA')
        canvas=tk.Canvas(general,highlightthickness=0);scroll=ttk.Scrollbar(general,orient='vertical',command=canvas.yview);canvas.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
        body=ttk.Frame(canvas);window=canvas.create_window(0,0,window=body,anchor='nw');body.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))
        cfg=ttk.LabelFrame(body,text='Konfiguration · leere Passwortfelder behalten gespeicherte Geheimnisse');cfg.pack(fill='x')
        self.fields={k:tk.StringVar() for k in ['ssid','wifi_password','link_key','central_ip','pc_ip','p100_id','sip_port','pc_sip_port','rtp_port','station_port','touch_transform','mic_gain','speaker_gain','mic_slot','tone_ms','gap_ms','max_call_s','test_interval_min','aec_ref_lead_ms']}
        rows=[('SSID','ssid','WPA2-Schlüssel','wifi_password'),('Verbundschlüssel (64 Hex)','link_key','Zentralen-IP (Sprechstelle)','central_ip'),('PC-IP (Zentrale)','pc_ip','P100-ID (8 Ziffern)','p100_id'),('Eigener SIP-Port','sip_port','PC-SIP-Port','pc_sip_port'),('Eigener RTP-Port','rtp_port','Stations-UDP-Port','station_port'),('Touch-Korrektur 0..7','touch_transform','Mikrofonverstärkung','mic_gain'),('Lautsprecherpegel 0..1','speaker_gain','Mikrofonslot 0/1','mic_slot'),('DTMF-Ton / ms','tone_ms','DTMF-Pause / ms','gap_ms'),('Max. Gespräch / s','max_call_s','Testintervall / min (0=aus)','test_interval_min')]
        self.field_entries={};self.link_key_stored=None
        self.link_key_status=tk.StringVar(value='Kein Gerät verbunden');self.pc_ip_hint=tk.StringVar()
        for i,(l,k,l2,k2) in enumerate(rows):
            hint=self.link_key_status if k=='link_key' else self.pc_ip_hint if k=='pc_ip' else None
            self.field_entries[k]=self._field(cfg,i,0,l,self.fields[k],27,'*' if k=='link_key' else None,hint=hint);self.field_entries[k2]=self._field(cfg,i,2,l2,self.fields[k2],27,'*' if k2=='wifi_password' else None)
        self.fields['link_key'].trace_add('write',lambda *_:self.device_key_state())
        self.duplex=tk.StringVar(value='half');self.aec=tk.BooleanVar(value=True)
        ttk.Label(cfg,text='Zentrale: Betriebsart').grid(row=9,column=0,sticky='w',padx=5)
        ttk.Combobox(cfg,textvariable=self.duplex,values=['half','full'],state='readonly',width=24).grid(row=9,column=1)
        self._field(cfg,9,2,'AEC-Vorlauf / ms (0..80)',self.fields['aec_ref_lead_ms'],27)
        ttk.Checkbutton(cfg,text='Sprechstelle: Espressif AEC aktiv',variable=self.aec).grid(row=10,column=2,columnspan=2,sticky='w',padx=5)
        self.mirror=tk.BooleanVar(value=True);self.sender_start=tk.BooleanVar(value=False)
        ttk.Checkbutton(cfg,text='Eingänge auf LEDs spiegeln (Zentrale)',variable=self.mirror).grid(row=10,column=0,columnspan=2,sticky='w',padx=5,pady=6)
        ttk.Checkbutton(cfg,text='P100-Sender startet mit D (Sonderprofil)',variable=self.sender_start).grid(row=11,column=2,columnspan=2,sticky='w',padx=5)
        central_hint=ttk.Frame(cfg);central_hint.grid(row=12,column=0,columnspan=4,sticky='ew',padx=5,pady=5)
        self.central_ip_hint=tk.StringVar();ttk.Label(central_hint,textvariable=self.central_ip_hint,wraplength=790).pack(side='left',fill='x',expand=True)
        self.central_ip_button=ttk.Button(central_hint,text='Zentralen-IP übernehmen',command=self.use_central_ip);self.central_ip_button.pack(side='right',padx=5)
        self.central_ip_state()
        bar=ttk.Frame(body);bar.pack(fill='x',pady=8)
        for text,fn in [('Verbundschlüssel erzeugen',self.generate_key),('Schlüssel kopieren',self.copy_key),('Status lesen',self.read_status),('RTC setzen',self.set_time),('I²C-Scan',self.scan),('SD-Log exportieren',self.export_log)]:ttk.Button(bar,text=text,command=fn).pack(side='left',padx=2)
        tests=ttk.Frame(body);tests.pack(fill='x')
        ttk.Button(tests,text='Notruf Fahrkorb',command=lambda:self.usb_cmd('call',type=1,station=1)).pack(side='left',padx=2)
        ttk.Button(tests,text='Service zum Fahrkorb',command=lambda:self.usb_cmd('call',type=1,station=2)).pack(side='left',padx=2)
        ttk.Button(tests,text='Beenden',command=lambda:self.usb_cmd('hangup')).pack(side='left',padx=2)
        ttk.Button(tests,text='P100-Selbsttest',command=lambda:self.usb_cmd('call',type=3,station=0)).pack(side='left',padx=2)
        ttk.Button(tests,text='Störung 200 simulieren',command=lambda:self.usb_cmd('call',type=2,station=0,failure_code='200')).pack(side='left',padx=2)
        ttk.Button(tests,text='Nächste Prüfsumme falsch',command=lambda:self.usb_cmd('corrupt_next')).pack(side='left',padx=2)
        ttk.Button(tests,text='WLAN-Diagnose',command=lambda:self.usb_cmd('wifi_diagnose')).pack(side='left',padx=2)
        out=ttk.Frame(body);out.pack(fill='x',pady=7);ttk.Label(out,text='DO0 / DO1:').pack(side='left');self.leds=[tk.BooleanVar() for _ in range(2)]
        for k,var in enumerate(self.leds):ttk.Checkbutton(out,text=str(k),variable=var,command=self.set_outputs).pack(side='left',padx=3)
        ttk.Button(out,text='Taster spiegeln',command=lambda:self.usb_cmd('outputs',mirror=True)).pack(side='left',padx=10)
        flash=ttk.Frame(body);flash.pack(fill='x');self.flash_role=tk.StringVar(value='zentrale');ttk.Combobox(flash,textvariable=self.flash_role,values=['zentrale','fahrkorb','maschinenraum'],state='readonly',width=19).pack(side='left');ttk.Button(flash,text='Firmware auf gewählten COM-Port flashen …',command=self.flash).pack(side='left',padx=8)
        central_canvas=tk.Canvas(self.central_tab,highlightthickness=0);central_scroll=ttk.Scrollbar(self.central_tab,orient='vertical',command=central_canvas.yview);central_canvas.configure(yscrollcommand=central_scroll.set);central_scroll.pack(side='right',fill='y');central_canvas.pack(side='left',fill='both',expand=True)
        central_body=ttk.Frame(central_canvas);central_window=central_canvas.create_window(0,0,window=central_body,anchor='nw');central_body.bind('<Configure>',lambda e:central_canvas.configure(scrollregion=central_canvas.bbox('all')));central_canvas.bind('<Configure>',lambda e:central_canvas.itemconfigure(central_window,width=e.width))
        self._network_ui(network);self._central_ui(central_body)
        self.refresh_ports()
    def _network_ui(self,parent):
        self.ip_mode=tk.StringVar(value='dhcp');self.network_fields={k:tk.StringVar(value=v) for k,v in dict(static_ip='192.168.77.1',netmask='255.255.255.0',gateway='0.0.0.0',dns='0.0.0.0').items()}
        ttk.Label(parent,text='Adressvergabe',font=('Segoe UI',14,'bold')).pack(anchor='w',pady=10)
        for value,text in [('dhcp','DHCP – Adresse vom Netzwerk beziehen'),('static','Feste IP-Adresse – Betrieb auch ohne DHCP-Server')]:ttk.Radiobutton(parent,text=text,variable=self.ip_mode,value=value,command=self.network_state).pack(anchor='w',pady=5)
        box=ttk.Frame(parent);box.pack(anchor='w',pady=15);self.network_entries=[]
        for row,(key,label) in enumerate([('static_ip','Eigene feste IPv4-Adresse'),('netmask','Netzmaske'),('gateway','Gateway (isoliert: 0.0.0.0)'),('dns','DNS (isoliert: 0.0.0.0)')]):self.network_entries.append(self._field(box,row,0,label,self.network_fields[key],30))
        ttk.Button(parent,text='Vorgaben für angeschlossene Rolle einsetzen',command=self.network_defaults).pack(anchor='w',pady=8)
        ttk.Label(parent,text='Zentrale .1 · Fahrkorb .11 · Maschinenraum .12 im Netz 192.168.77.0/24.\nBei festen Adressen bleibt DHCP aus. Kein automatischer Wechsel bei Verbindungsfehlern.\nFür ELENA über Internet: gültiges Gateway und DNS des tatsächlichen Standortnetzes setzen.',wraplength=950).pack(anchor='w',pady=12)
        self.network_state()
    def network_state(self):
        for entry in self.network_entries:entry.configure(state='normal' if self.ip_mode.get()=='static' else 'disabled')
    def network_defaults(self):
        self.network_fields['static_ip'].set({'ZENTRALE':'192.168.77.1','FAHRKORB':'192.168.77.11','MASCHINENRAUM':'192.168.77.12'}.get(self.role,'192.168.77.1'))
        for k,v in [('netmask','255.255.255.0'),('gateway','0.0.0.0'),('dns','0.0.0.0')]:self.network_fields[k].set(v)
        if self.role and self.role!='ZENTRALE':self.fields['central_ip'].set('192.168.77.1')
    def _central_ui(self,parent):
        self.lift_enabled=tk.BooleanVar();self.lift_autostart=tk.BooleanVar();self.lift_mode=tk.StringVar(value='0');self.elena_enabled=tk.BooleanVar();self.sip_profile=tk.StringVar(value='lab_v09')
        self.elena_fields={k:tk.StringVar(value=v) for k,v in dict(elena_host='elena.fleeton.info',elena_device_id='',elena_token='',elena_interval_s='10').items()}
        sim=ttk.LabelFrame(parent,text='Pico-Fahrstuhlsimulator – Modell direkt in der Zentrale');sim.pack(fill='x')
        ttk.Checkbutton(sim,text='Simulator aktivieren (nach Neustart)',variable=self.lift_enabled).grid(row=0,column=0,sticky='w',padx=5)
        ttk.Checkbutton(sim,text='Nach Boot automatisch starten',variable=self.lift_autostart).grid(row=0,column=1,sticky='w',padx=5)
        ttk.Label(sim,text='Betriebsart 0=Normal, 1=Demo, 2=Manuell').grid(row=1,column=0,sticky='w',padx=5)
        ttk.Combobox(sim,textvariable=self.lift_mode,values=['0','1','2'],state='readonly',width=12).grid(row=1,column=1,sticky='w')
        commands=ttk.Frame(sim);commands.grid(row=2,column=0,columnspan=3,sticky='w',pady=6)
        for label,action in [('Start',0),('Stopp',1),('Pause',2),('Weiter',3),('Fehler löschen',4)]:ttk.Button(commands,text=label,command=lambda a=action:self.usb_cmd('lift_simulator',action=a)).pack(side='left',padx=2)
        floors=ttk.Frame(sim);floors.grid(row=3,column=0,columnspan=3,sticky='w',pady=6)
        for floor in range(5):ttk.Button(floors,text='Etage '+str(floor),command=lambda f=floor:self.usb_cmd('lift_simulator',action=5+f)).pack(side='left',padx=2)
        self.lift_fault=tk.StringVar(value='3 Nothalt');faults=['1 Lichtschranke','2 Überlast','3 Nothalt','4 Netzausfall','5 Brand','6 Inspektion','7 Wartung','8 Türfehler','9 Sicherheit']
        ttk.Combobox(sim,textvariable=self.lift_fault,values=faults,state='readonly',width=28).grid(row=4,column=0,sticky='w',padx=5,pady=5)
        ttk.Button(sim,text='Fehler im Modell auslösen',command=lambda:self.usb_cmd('lift_simulator',action=9+int(self.lift_fault.get().split()[0]))).grid(row=4,column=1,sticky='w')
        cloud=ttk.LabelFrame(parent,text='ELENA-Webzentrale – Gerätezugang, keine Benutzeranmeldung');cloud.pack(fill='x',pady=12)
        ttk.Checkbutton(cloud,text='HTTPS-Telemetrie aktivieren',variable=self.elena_enabled).grid(row=0,column=0,columnspan=2,sticky='w',padx=5)
        for row,(key,label) in enumerate([('elena_host','HTTPS-Hostname'),('elena_device_id','Geräte-ID (UUID)'),('elena_token','Gerätetoken (leer = beibehalten)'),('elena_interval_s','Messintervall / s (1..3600)')],1):self._field(cloud,row,0,label,self.elena_fields[key],58,'*' if key=='elena_token' else None)
        controls=ttk.Frame(cloud);controls.grid(row=5,column=0,columnspan=2,sticky='w',pady=7)
        ttk.Button(controls,text='Gerätezugang importieren',command=self.import_elena).pack(side='left',padx=5)
        ttk.Button(controls,text='Zugang vom PC prüfen',command=self.check_elena).pack(side='left',padx=5)
        ttk.Button(controls,text='Sendepuffer verwerfen …',command=self.reset_elena_queue).pack(side='left',padx=5)
        self.voice_modes={'ELENA über Internet':'elena_cloud','VoIP-Telefonanlage':'sip_account','Direktverbindung (VPN)':'standard_vpn','Labor-PC':'lab_v09'}
        self.voice_choice=tk.StringVar(value='Labor-PC')
        line=ttk.Frame(parent);line.pack(fill='x');ttk.Label(line,text='Sprachverbindung').pack(side='left')
        choice=ttk.Combobox(line,textvariable=self.voice_choice,values=list(self.voice_modes),state='readonly',width=32);choice.pack(side='left',padx=8)
        self.pbx_fields={k:tk.StringVar(value=str(v)) for k,v in dict(sip_registrar='',sip_domain='',sip_user='',sip_auth_user='',sip_password='',sip_target='',sip_proxy='',sip_server_port=5060,sip_proxy_port=5060,sip_register_s=300,sip_stun='',sip_stun_port=3478).items()}
        self.pbx_transport=tk.StringVar(value='udp');self.pbx_p100=tk.BooleanVar(value=True);self.pbx_ca=''
        self.pbx_frame=ttk.LabelFrame(parent,text='Zugangsdaten der VoIP-Telefonanlage')
        self.voice_anchor=ttk.Frame(parent);self.voice_anchor.pack(fill='x')
        labels=[('sip_registrar','Registrar / SIP-Server'),('sip_domain','SIP-Domain (optional)'),('sip_user','Benutzer / Nebenstelle'),('sip_auth_user','Authentifizierungsname (optional)'),('sip_password','SIP-Passwort (leer = beibehalten)'),('sip_target','Rufziel / SIP-Adresse'),('sip_server_port','Serverport'),('sip_proxy','Outbound-Proxy (optional)'),('sip_proxy_port','Proxyport'),('sip_register_s','Anmeldung erneuern / Sekunden'),('sip_stun','STUN-Server (optional, für UDP)'),('sip_stun_port','STUN-Port')]
        for row,(key,label) in enumerate(labels):self._field(self.pbx_frame,row,0,label,self.pbx_fields[key],58,'*' if key=='sip_password' else None)
        line2=ttk.Frame(self.pbx_frame);line2.grid(row=len(labels),column=0,columnspan=2,sticky='w',pady=8)
        ttk.Label(line2,text='SIP-Transport').pack(side='left');ttk.Combobox(line2,textvariable=self.pbx_transport,values=['udp','tcp','tls'],state='readonly',width=8).pack(side='left',padx=8)
        ttk.Checkbutton(line2,text='P100-Quittierung (aus: reiner Sprachruf)',variable=self.pbx_p100).pack(side='left',padx=8)
        ttk.Button(self.pbx_frame,text='Vertrauenswürdiges CA-Zertifikat für SIP/TLS importieren …',command=self.import_sip_ca).grid(row=len(labels)+1,column=0,columnspan=2,sticky='w',pady=8)
        ttk.Label(self.pbx_frame,text='Codec: G.711 A-law (PCMA). TLS schützt die SIP-Anmeldung; dieser TK-Modus verwendet RTP für Audio.\nBei Web-TK einen Anbieter mit Medienrelay / symmetrischem RTP verwenden. P100 muss am Rufziel unterstützt werden.',wraplength=1000).grid(row=len(labels)+2,column=0,columnspan=2,sticky='w',pady=8)
        def mode_changed(*args):
            self.sip_profile.set(self.voice_modes[self.voice_choice.get()])
            if self.sip_profile.get()=='sip_account':self.pbx_frame.pack(fill='x',pady=8,before=self.voice_anchor)
            else:self.pbx_frame.pack_forget()
        self.voice_choice.trace_add('write',mode_changed)
        self.sip_profile.trace_add('write',self.pc_ip_state);self.pc_ip_state()
        ttk.Label(parent,text='ELENA über Internet: Gerätezugang importieren, RTC prüfen und speichern. Sprache und P100 laufen\nverschlüsselt über Port 443; keine VPN-Einrichtung oder Portfreigaben am Router.\nVoIP-Telefonanlage: eigenes SIP-Konto und Rufziel eintragen. Telemetrie ersetzt keinen Kontrollruf.',wraplength=1050).pack(anchor='w',pady=8)
    def import_elena(self):
        path=filedialog.askopenfilename(filetypes=[('ELENA-Gerätezugang','*.json')])
        if not path:return
        try:
            from .elena_config import configuration
            settings=configuration(path)
            for key in ('elena_device_id','elena_token','elena_host'):
                if key in settings:self.elena_fields[key].set(settings[key])
            if settings.get('sip_profile')=='elena_cloud':
                self.voice_choice.set('ELENA über Internet');self.fields['p100_id'].set(settings['p100_id'])
            self.elena_enabled.set(True);self.notice('Gerätezugang importiert. Token wird nicht protokolliert; anschließend speichern.')
        except (ValueError,KeyError,OSError) as error:messagebox.showerror('Gerätezugang',str(error))
    def import_sip_ca(self):
        path=filedialog.askopenfilename(filetypes=[('CA-Zertifikat','*.pem *.crt'),('Alle Dateien','*.*')])
        if not path:return
        try:
            raw=Path(path).read_bytes()
            if len(raw)>4095 or b'-----BEGIN CERTIFICATE-----' not in raw or b'PRIVATE KEY' in raw:raise ValueError('Ein CA-Zertifikat als PEM (maximal 4095 Bytes) ohne privaten Schlüssel wählen.')
            self.pbx_ca=raw.decode('ascii');self.notice('SIP-CA importiert; wird beim Speichern übertragen.')
        except (ValueError,OSError) as error:messagebox.showerror('SIP-Zertifikat',str(error))
    def check_elena(self):
        from .elena_config import check_access
        values=[self.elena_fields[k].get().strip() for k in ('elena_host','elena_device_id','elena_token')]
        self.background(lambda:check_access(*values),self.notice)
    def reset_elena_queue(self):
        if self.role!='ZENTRALE':self.notice('Zuerst die Zentrale per USB verbinden.');return
        if messagebox.askyesno('Sendepuffer verwerfen','Alle noch unbestätigten ELENA-Messungen im Sendepuffer unwiderruflich verwerfen?\nDie SD-Ereignisdatei bleibt erhalten.'):
            self.usb_cmd('elena_queue_reset',confirm=True)
    def _log_ui(self):
        bar=ttk.Frame(self.logtab);bar.pack(fill='x');ttk.Button(bar,text='Ansicht leeren',command=lambda:self.log.delete('1.0','end')).pack(side='left');ttk.Button(bar,text='Ansicht speichern',command=self.save_view).pack(side='left',padx=8)
        self.log=scrolledtext.ScrolledText(self.logtab,font=('Consolas',10),wrap='word');self.log.pack(fill='both',expand=True,pady=8)
    def notice(self,t):self.footer.set(t);self.log.insert('end',datetime.now().strftime('%H:%M:%S')+'  '+t+'\n');self.log.see('end')
    def background(self,fn,done=None):
        if self.busy:self.notice('Eine USB-/Flash-Aktion läuft bereits.');return
        self.busy=True
        def run():
            try:result=fn();self.work.put(('done',done,result))
            except Exception as e:self.work.put(('error',str(e)))
        threading.Thread(target=run,daemon=True).start()
    def refresh_ports(self):
        self.port_map={f'{p} · {d}':p for p,d in ports()};self.port_combo['values']=list(self.port_map)
        if not self.com.get() and self.port_map:self.com.set(next(iter(self.port_map)))
    def refresh_audio(self):
        try:
            import sounddevice as sd
            self.devices={'Systemstandard':None};ins=['Systemstandard'];outs=['Systemstandard']
            for i,d in enumerate(sd.query_devices()):
                name=f'{i}: {d["name"]}';self.devices[name]=i
                if d['max_input_channels']:ins.append(name)
                if d['max_output_channels']:outs.append(name)
            self.in_combo['values']=ins;self.out_combo['values']=outs;self.notice('Audiogeräte aktualisiert; Mikrofon noch geschlossen.')
        except Exception as e:messagebox.showerror('Audiogeräte',str(e))
    def start_sim(self):
        if self.sim and self.sim.running:return
        try:
            mode=next(k for k,v in MODES.items() if v==self.mode.get())
            s=Settings(bind_ip=self.bind_ip.get().strip(),allowed_ip=self.allowed_ip.get().strip(),sip_port=int(self.sip_port.get()),rtp_port=int(self.rtp_port.get()),mode=mode,delay_ack=float(self.delay.get()),audio=self.audio_on.get(),headset=self.headset.get(),input_device=self.devices[self.input_dev.get()],output_device=self.devices[self.output_dev.get()],log_dir=str(Path.home()/'Documents/NotrufLabor/Logs'))
            self.sim=Simulator(s,lambda event:self.work.put(('event',event)));self.sim.start();self.start_button.configure(state='disabled')
        except Exception as e:messagebox.showerror('Simulator konnte nicht starten',str(e))
    def stop_sim(self):
        self.talk(False)
        if self.sim:
            try:self.sim.stop()
            except Exception as e:self.notice(str(e))
        self.start_button.configure(state='normal')
    def sim_command(self,cmd,**args):
        if self.sim and self.sim.running:self.sim.command(cmd,**args)
    def talk(self,enabled):
        self.talking=enabled;self.sim_command('talk',enabled=enabled);self.ptt.configure(text='PC SENDET … loslassen zum Hören' if enabled else 'PC spricht · gedrückt halten')
    def _focus_out(self,event):
        if self.talking:
            self.root.after_idle(lambda:self.talk(False) if self.talking and self.root.focus_displayof() is None else None)
    def connect_usb(self):
        if self.busy:self.notice('USB-/Flash-Aktion läuft noch.');return
        port=self.port_map.get(self.com.get())
        if not port:return
        self.clear_usb_device()
        def connect():
            hello=self.usb.connect(port);config=self.usb.request('config_get')['config'];return hello,config
        def done(result):
            h,c=result;self.config=c;self.role=h['status']['role'];self.role_label.set('Gerät: '+self.role+' · '+h['status']['ip'])
            self.link_key_stored=c.get('link_key_set') if isinstance(c.get('link_key_set'),bool) else None
            for k,v in self.fields.items():
                if k in ('wifi_password','link_key'):continue
                value=c.get(k,'');v.set(hex(value) if k=='lcd_addr' and isinstance(value,int) else str(value))
            self.duplex.set(c.get('duplex_mode','half'));self.aec.set(c.get('aec_enabled',True));
            self.ip_mode.set(c.get('ip_mode','dhcp'))
            for key,var in self.network_fields.items():var.set(c.get(key,{'static_ip':{'ZENTRALE':'192.168.77.1','FAHRKORB':'192.168.77.11','MASCHINENRAUM':'192.168.77.12'}[self.role],'netmask':'255.255.255.0','gateway':'0.0.0.0','dns':'0.0.0.0'}[key]))
            self.network_state();self.usbbook.tab(self.central_tab,state='normal' if self.role=='ZENTRALE' else 'disabled')
            if self.role=='ZENTRALE':
                self.lift_enabled.set(c.get('simulator_enabled',False));self.lift_autostart.set(c.get('simulator_autostart',False));self.lift_mode.set(str(c.get('simulator_mode',0)));self.elena_enabled.set(c.get('elena_enabled',False));self.sip_profile.set(c.get('sip_profile','lab_v09'));self.voice_choice.set(next((label for label,value in self.voice_modes.items() if value==self.sip_profile.get()),'Labor-PC'))
                self.pbx_transport.set(c.get('sip_transport','udp'));self.pbx_p100.set(c.get('sip_p100',True));self.pbx_ca=''
                for key,var in self.pbx_fields.items():var.set('' if key=='sip_password' else str(c.get(key,'')))
                for key,var in self.elena_fields.items():
                    if key!='elena_token':var.set(str(c.get(key,10 if key=='elena_interval_s' else '')))
                self.elena_fields['elena_token'].set('')
            self.mirror.set(c['mirror_io']);self.sender_start.set(c['sender_start']);self.central_ip_state(h['status'],allow_prefill=True);self.pc_ip_state();self.device_key_state();self.notice('USB-Konfiguration gelesen; gespeicherte Geheimnisse bleiben ausgeblendet.')
        self.background(connect,done)
    def disconnect_usb(self):
        if self.busy:return
        self.usb.close();self.clear_usb_device();self.notice('USB getrennt.')
    def clear_usb_device(self):
        self.role='';self.config={};self.link_key_stored=None;self.central_ip_state();self.pc_ip_state();self.device_key_state();self.role_label.set('Gerät: nicht verbunden')
    def pc_ip_state(self,*_):
        cloud=self.sip_profile.get()=='elena_cloud';central=self.role=='ZENTRALE'
        self.field_entries['pc_ip'].configure(state='normal' if central and not cloud else 'disabled')
        self.pc_ip_hint.set('Bei ELENA über Internet nicht benötigt.' if central and cloud else 'Zieladresse für den lokalen PC-/VPN-Betrieb.' if central else 'Nur für den PC-/VPN-Betrieb der Zentrale.')
    def device_key_state(self,stored=None):
        if isinstance(stored,bool):self.link_key_stored=stored
        if not self.role:
            self.link_key_stored=None;message='Kein Gerät verbunden'
        elif self.link_key_stored is True:message='Im Gerät gespeichert: ja'
        elif self.link_key_stored is False:message='Im Gerät gespeichert: nein'
        else:message='Speicherstatus im Gerät: unbekannt'
        if self.fields['link_key'].get().strip():message+='\nFeldeingabe wird beim Speichern übertragen.'
        self.link_key_status.set(message)
    def central_ip_state(self,status=None,allow_prefill=False):
        if status:self.central_addresses.observe(status)
        station=self.role in ('FAHRKORB','MASCHINENRAUM');address=self.central_addresses.last_ip
        self.field_entries['central_ip'].configure(state='normal' if station else 'disabled')
        self.central_ip_button.configure(state='normal' if station and address else 'disabled')
        if self.role=='ZENTRALE':
            self.central_ip_hint.set('Zentrale: Dieses Zielfeld wird nicht benötigt. '+('Ermittelte IP für Sprechstellen gemerkt: '+address if address else 'Die eigene Adresse wird unter Netzwerk festgelegt bzw. per DHCP bezogen.'))
        elif station:
            if allow_prefill and status:self.fields['central_ip'].set(self.central_addresses.prefill(status,self.fields['central_ip'].get()))
            self.central_ip_hint.set(('Vorschlag aus letzter USB-Abfrage: '+address+'. Passende Anlage prüfen; gespeichert wird erst mit „Speichern“.') if address else 'Noch kein IP-Vorschlag: zuerst die Zentrale mit aktiver WLAN-Verbindung per USB auslesen. Manuelle Eingabe bleibt möglich.')
        else:self.central_ip_hint.set('Zentralen-IP ist eine Zieladresse für Sprechstellen. Zuerst ein Gerät verbinden.')
    def use_central_ip(self):
        if self.role in ('FAHRKORB','MASCHINENRAUM') and self.central_addresses.last_ip:
            self.fields['central_ip'].set(self.central_addresses.last_ip);self.notice('Zentralen-IP vorgeschlagen. Zum Übernehmen in das Gerät anschließend speichern.')
    def usb_result(self,result):
        if isinstance(result.get('status'),dict):
            status=result['status'];self.central_ip_state(status)
            diagnostics=status.get('wifi_diagnostics');self.device_key_state(diagnostics.get('link_key_set') if isinstance(diagnostics,dict) else None)
            self.role_label.set('Gerät: '+self.role+' · '+status.get('ip','0.0.0.0'))
        self.notice(json.dumps(result,ensure_ascii=False))
    def generate_key(self):self.fields['link_key'].set(secrets.token_hex(32));self.notice('Neuer Verbundschlüssel erzeugt. Denselben Schlüssel an allen drei Geräten speichern.')
    def copy_key(self):
        key=self.fields['link_key'].get()
        if key:self.root.clipboard_clear();self.root.clipboard_append(key);self.notice('Verbundschlüssel in Zwischenablage. Nach Provisionierung Zwischenablage leeren.')
    def save_config(self):
        if not self.role:messagebox.showinfo('USB','Zuerst verbinden.');return
        patch={}
        try:
            for k,v in self.fields.items():
                if k=='central_ip' and self.role=='ZENTRALE':continue
                if k=='pc_ip' and (self.role!='ZENTRALE' or self.sip_profile.get()=='elena_cloud'):continue
                s=v.get() if k in ('ssid','wifi_password') else v.get().strip()
                if k in ('wifi_password','link_key'):
                    if s:patch[k]=s
                elif k in ('mic_gain','speaker_gain'):patch[k]=float(s)
                elif k in ('ssid','central_ip','pc_ip','p100_id'):patch[k]=s
                else:patch[k]=int(s,0) if k=='lcd_addr' else int(s)
            patch['ip_mode']=self.ip_mode.get()
            patch.update({k:v.get().strip() or ('0.0.0.0' if k in ('gateway','dns') else '') for k,v in self.network_fields.items()})
            if self.role=='ZENTRALE':
                patch['duplex_mode']=self.duplex.get();patch['sip_profile']=self.sip_profile.get()
                if self.sip_profile.get()=='sip_account':
                    for key,var in self.pbx_fields.items():
                        value=var.get() if key=='sip_password' else var.get().strip()
                        if key=='sip_password' and not value:continue
                        patch[key]=int(value) if key in ('sip_server_port','sip_proxy_port','sip_register_s','sip_stun_port') else value
                    patch['sip_transport']=self.pbx_transport.get();patch['sip_p100']=self.pbx_p100.get()
                    if self.pbx_ca:patch['sip_tls_ca']=self.pbx_ca
                patch.update(simulator_enabled=self.lift_enabled.get(),simulator_autostart=self.lift_autostart.get(),simulator_mode=int(self.lift_mode.get()),elena_enabled=self.elena_enabled.get())
                for k,v in self.elena_fields.items():
                    value=v.get().strip()
                    if k=='elena_token' and not value:continue
                    patch[k]=int(value) if k=='elena_interval_s' else value
            else:patch['aec_enabled']=self.aec.get()
            patch['mirror_io']=self.mirror.get();patch['sender_start']=self.sender_start.get()
        except ValueError:messagebox.showerror('Konfiguration','Zahlenfelder prüfen.');return
        def save():
            r=self.usb.request('config_set',config=patch);self.usb.request('reboot');self.usb.close();return r
        def saved(result):
            self.clear_usb_device();self.notice('Gespeichert. Gerät startet neu; anschließend erneut verbinden, um den Speicherstatus zu prüfen.')
        self.background(save,saved)
    def usb_cmd(self,cmd,**args):
        if self.role and self.role!='ZENTRALE':
            if cmd in ('time_set','i2c_scan','outputs','corrupt_next','hangup','log_read','conference','lift_simulator','elena_queue_reset','wifi_diagnose') or cmd=='call' and args.get('type')!=1:
                self.notice('Diese Funktion benötigt die per USB verbundene Zentrale.');return
            if cmd=='call' and args.get('station')!=(1 if self.role=='FAHRKORB' else 2):
                self.notice('Rufsimulation: die Taste für das angeschlossene Gerät verwenden.');return
        self.background(lambda:self.usb.request(cmd,**args),self.usb_result)
    def read_status(self):self.usb_cmd('status')
    def set_time(self):self.usb_cmd('time_set',epoch_utc=int(time.time()))
    def scan(self):self.usb_cmd('i2c_scan')
    def set_outputs(self):self.usb_cmd('outputs',mask=sum(1<<i for i,v in enumerate(self.leds) if v.get()))
    def export_log(self):
        if self.role!='ZENTRALE':self.notice('SD-Export benötigt die Zentrale.');return
        path=filedialog.asksaveasfilename(defaultextension='.csv',initialfile='ESP32_ereignisse.csv',filetypes=[('CSV','*.csv')])
        if path:self.background(lambda:self.usb.export_log(path),lambda n:self.notice(f'SD-Log exportiert: {n} Bytes.'))
    def save_view(self):
        path=filedialog.asksaveasfilename(defaultextension='.txt',filetypes=[('Text','*.txt')])
        if path:Path(path).write_text(self.log.get('1.0','end'),encoding='utf-8')
    def flash(self):
        if self.busy:self.notice('USB-/Flash-Aktion läuft noch.');return
        port=self.port_map.get(self.com.get());role=self.flash_role.get()
        if not port:return
        if not messagebox.askyesno('Firmware flashen',f'{role.upper()} ({"4.3B / 16MB" if role=="zentrale" else "AMOLED 1.32 / 8MB"}) auf {port} schreiben?\nNur das gewünschte ESP32-S3-Board anschließen. Externe Versorgung trennen.\nNormales Flashen erhält den NVS-Konfigurationsbereich.'):return
        self.usb.close();self.clear_usb_device()
        def run():
            from .flash import program
            return program(port,role,lambda line:self.work.put(('flash_line',line)))
        self.background(run,lambda r:self.notice('Flashen abgeschlossen. Normal neu starten und per USB verbinden.'))
    def poll(self):
        while True:
            try:item=self.work.get_nowait()
            except queue.Empty:break
            if item[0]=='done':
                self.busy=False
                if item[1]:item[1](item[2])
            elif item[0]=='error':self.busy=False;self.notice('FEHLER: '+item[1]);messagebox.showerror('Aktion fehlgeschlagen',item[1])
            elif item[0]=='flash_line':self.notice(item[1].rstrip())
            else:
                e=item[1];self.notice(json.dumps(e,ensure_ascii=False))
                if e['event']=='invite':self.station.set(e.get('station',1))
                if e['event']=='telegram':self.telegram_text.set(f"Typ {e['kind']} · Anlage {e['lift_id']} · Prüfsumme {'OK' if e['checksum_ok'] else 'FALSCH'} · Rohdaten {e['raw']}")
        if self.sim:
            s=self.sim.snapshot();self.sim_status.set(f"{s['phase']} / {s['duplex_mode']} {'/ Konferenz' if s['conference'] else ''}   |   Telegramme {s['telegrams']}   |   RTP-Verlust {s['rtp_lost']} / spät {s['rtp_late']}   |   Audio-Aussetzer {s['audio_xruns']}")
            self.dtmf_text.set('DTMF: '+s['digits'])
            if not s['running']:self.start_button.configure(state='normal')
        self.root.after(100,self.poll)
    def close(self):
        if self.busy:messagebox.showinfo('Bitte warten','USB-/Flash-Aktion läuft noch.');return
        self.stop_sim();self.usb.close();self.root.destroy()

def run():
    configure_process();root=tk.Tk();App(root);root.mainloop()
