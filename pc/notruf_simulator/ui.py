"""Native Windows/Tk interface: simulator, serial configuration and commissioning."""
import json,os,queue,secrets,socket,sys,threading,time
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk,messagebox,filedialog,scrolledtext
from .server import Simulator,Settings,MODES
from .usb_config import USBDevice,ports

HELP='''NOTRUF-LABOR V0.9.0 – KURZSTART

1. Zentrale, Fahrkorb und Maschinenraum jeweils mit der passenden Firmware flashen.
   Externe Versorgung vor PC-USB trennen. BOOT + RESET nur bei Bedarf zum Flashen.
2. Unter USB-Konfiguration einen konkreten COM-Port wählen und Verbinden drücken.
   Es wird nur der ausgewählte Port geöffnet. Der Gerätetyp kommt aus der Firmware.
3. SSID und WPA2-Schlüssel eintragen. Einen Verbundschlüssel erzeugen und denselben
   64-stelligen Hex-Schlüssel an allen drei Geräten speichern.
4. Zentrale: PC-IP / SIP 5080, eigene SIP 5070 / RTP 40000, P100-ID mit 8 Ziffern.
   Sprechstellen: IP der Zentrale. Stations-UDP an allen Geräten 42000.
   Speichern + Neustart; nach erneutem Verbinden Status lesen.
5. Zentrale 4.3B: RTC setzen übernimmt die UTC-Zeit des PCs in die PCF85063.
   Beide 1,32-Zoll-Sprechstellen übernehmen sie automatisch über WLAN.
   Anzeige: deutsche Ortszeit (CET/CEST), synchron / lokal / unbekannt.
   Nach Neustart ohne gültige Zentrale bleibt die Stationszeit unbekannt.
   Direkte I/O-Demo: Taster DI0/DI1 nach GND, DI COM offen. LEDs mit
   Vorwiderstand an den stromsenkenden Ausgängen DO0/DO1, siehe Aufbauplan.
6. Im Simulator lokale PC-IP und erlaubte Zentralen-IP eintragen. SIP 5080,
   RTP 41000. Mit IT benötigte Freigaben abstimmen. Firewall nicht abschalten.
7. Mit stummer Audioprüfung beginnen. Danach Headset auswählen und Audio aktivieren.
   Testanruf Typ 3 starten. Nach P100-Quittung Notruf Typ 1 mit Sprechstelle testen.
8. PC-Notrufgespräch: Taste „PC spricht“ halten, loslassen zum Hören (Fahrkorb).
   Maschinenraum: „FAHRKORB ANRUFEN“ 2 Sekunden halten. Lokaler Servicekanal
   über die Zentrale, ohne PC/P100. „SPRECHEN HALTEN“ zum Sprechen,
   loslassen zum Hören. „Beenden“ schließt den Servicekanal.
   Fahrkorb-Notruf hat Vorrang und beendet den lokalen Servicekanal.
9. Touch-Notruf: 2 Sekunden halten. Bei WLAN-Ausfall läuft bekannte Zeit lokal
   weiter, als nicht synchron markiert. Unbekannte Uhrzeit sperrt keinen Notruf.
   Fehlerfälle einzeln testen; Simulator neu starten, um den Fehlerfall zu wechseln.
   Telegramme/Prüfsummen und USB-/SD-Status vergleichen. PC-Logs sind JSONL.

Nicht enthalten: SIP-Registrar, Provider-/Internet-Anbindung, TLS/SRTP,
industrielle Notruffreigabe. Diese Software gehört zum WLAN-Laboraufbau V0.8.
An echten Aufzugsanlagen erst nach unabhängiger Hardware-/Protokollprüfung einsetzen.
'''

class App:
    def __init__(self,root):
        self.root=root;self.root.title('Notruf-Labor V0.9.0 – P100-Simulator und USB-Konfiguration');root.geometry('1180x850');root.minsize(1000,720)
        self.work=queue.Queue();self.sim=None;self.usb=USBDevice();self.role='';self.busy=False;self.config={};self.talking=False
        style=ttk.Style();style.theme_use('clam');style.configure('TButton',padding=7);style.configure('TLabelframe',padding=10);style.configure('Title.TLabel',font=('Segoe UI',19,'bold'),foreground='#15364a')
        ttk.Label(root,text='NOTRUF-LABOR  |  ESP32-S3 / P100',style='Title.TLabel').pack(anchor='w',padx=20,pady=(15,5))
        ttk.Label(root,text='Aufbau V0.9 · WLAN / WPA2 · USB-Konfiguration · SIP/RTP mit Inband-DTMF').pack(anchor='w',padx=20,pady=(0,12))
        book=ttk.Notebook(root);book.pack(fill='both',expand=True,padx=15,pady=5)
        self.simtab=ttk.Frame(book,padding=12);self.usbtab=ttk.Frame(book,padding=12);self.logtab=ttk.Frame(book,padding=12);self.helptab=ttk.Frame(book,padding=12)
        for frame,title in [(self.simtab,'P100-Simulator'),(self.usbtab,'USB-Konfiguration'),(self.logtab,'Testprotokoll'),(self.helptab,'Hilfe / Benutzerhandbuch')]:book.add(frame,text=title)
        self._sim_ui();self._usb_ui();self._log_ui()
        helpview=scrolledtext.ScrolledText(self.helptab,font=('Consolas',11),wrap='word');helpview.pack(fill='both',expand=True);helpview.insert('end',HELP);helpview.configure(state='disabled')
        self.footer=tk.StringVar(value='Bereit. Simulator lauscht erst nach „Starten“.');ttk.Label(root,textvariable=self.footer).pack(anchor='w',padx=20,pady=10)
        self.root.protocol('WM_DELETE_WINDOW',self.close);self.root.bind('<FocusOut>',self._focus_out);self.root.after(100,self.poll)
    def _field(self,parent,row,col,label,var,width=23,show=None):
        ttk.Label(parent,text=label).grid(row=row,column=col,sticky='w',padx=5,pady=4)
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
        self.role_label=tk.StringVar(value='Gerät: nicht verbunden');ttk.Label(self.usbtab,textvariable=self.role_label,font=('Segoe UI',12,'bold')).pack(anchor='w',pady=8)
        cfg=ttk.LabelFrame(self.usbtab,text='Konfiguration · leere Passwortfelder behalten gespeicherte Geheimnisse');cfg.pack(fill='x')
        self.fields={k:tk.StringVar() for k in ['ssid','wifi_password','link_key','central_ip','pc_ip','p100_id','sip_port','pc_sip_port','rtp_port','station_port','touch_transform','mic_gain','speaker_gain','mic_slot','tone_ms','gap_ms','max_call_s','test_interval_min','aec_ref_lead_ms']}
        rows=[('SSID','ssid','WPA2-Schlüssel','wifi_password'),('Verbundschlüssel (64 Hex)','link_key','Zentralen-IP (Sprechstelle)','central_ip'),('PC-IP (Zentrale)','pc_ip','P100-ID (8 Ziffern)','p100_id'),('Eigener SIP-Port','sip_port','PC-SIP-Port','pc_sip_port'),('Eigener RTP-Port','rtp_port','Stations-UDP-Port','station_port'),('Touch-Korrektur 0..7','touch_transform','Mikrofonverstärkung','mic_gain'),('Lautsprecherpegel 0..1','speaker_gain','Mikrofonslot 0/1','mic_slot'),('DTMF-Ton / ms','tone_ms','DTMF-Pause / ms','gap_ms'),('Max. Gespräch / s','max_call_s','Testintervall / min (0=aus)','test_interval_min')]
        for i,(l,k,l2,k2) in enumerate(rows):
            self._field(cfg,i,0,l,self.fields[k],27,'*' if k=='link_key' else None);self._field(cfg,i,2,l2,self.fields[k2],27,'*' if k2=='wifi_password' else None)
        self.duplex=tk.StringVar(value='half');self.aec=tk.BooleanVar(value=True)
        ttk.Label(cfg,text='Zentrale: Betriebsart').grid(row=9,column=0,sticky='w',padx=5)
        ttk.Combobox(cfg,textvariable=self.duplex,values=['half','full'],state='readonly',width=24).grid(row=9,column=1)
        self._field(cfg,9,2,'AEC-Vorlauf / ms (0..80)',self.fields['aec_ref_lead_ms'],27)
        ttk.Checkbutton(cfg,text='Sprechstelle: Espressif AEC aktiv',variable=self.aec).grid(row=10,column=2,columnspan=2,sticky='w',padx=5)
        self.mirror=tk.BooleanVar(value=True);self.sender_start=tk.BooleanVar(value=False)
        ttk.Checkbutton(cfg,text='Eingänge auf LEDs spiegeln (Zentrale)',variable=self.mirror).grid(row=10,column=0,columnspan=2,sticky='w',padx=5,pady=6)
        ttk.Checkbutton(cfg,text='P100-Sender startet mit D (Sonderprofil)',variable=self.sender_start).grid(row=11,column=2,columnspan=2,sticky='w',padx=5)
        bar=ttk.Frame(self.usbtab);bar.pack(fill='x',pady=8)
        for text,fn in [('Verbundschlüssel erzeugen',self.generate_key),('Schlüssel kopieren',self.copy_key),('Speichern + Neustart',self.save_config),('Status lesen',self.read_status),('RTC setzen',self.set_time),('I²C-Scan',self.scan),('SD-Log exportieren',self.export_log)]:ttk.Button(bar,text=text,command=fn).pack(side='left',padx=2)
        tests=ttk.Frame(self.usbtab);tests.pack(fill='x')
        ttk.Button(tests,text='Notruf Fahrkorb',command=lambda:self.usb_cmd('call',type=1,station=1)).pack(side='left',padx=2)
        ttk.Button(tests,text='Service zum Fahrkorb',command=lambda:self.usb_cmd('call',type=1,station=2)).pack(side='left',padx=2)
        ttk.Button(tests,text='Beenden',command=lambda:self.usb_cmd('hangup')).pack(side='left',padx=2)
        ttk.Button(tests,text='P100-Selbsttest',command=lambda:self.usb_cmd('call',type=3,station=0)).pack(side='left',padx=2)
        ttk.Button(tests,text='Störung 200 simulieren',command=lambda:self.usb_cmd('call',type=2,station=0,failure_code='200')).pack(side='left',padx=2)
        ttk.Button(tests,text='Nächste Prüfsumme falsch',command=lambda:self.usb_cmd('corrupt_next')).pack(side='left',padx=2)
        out=ttk.Frame(self.usbtab);out.pack(fill='x',pady=7);ttk.Label(out,text='DO0 / DO1:').pack(side='left');self.leds=[tk.BooleanVar() for _ in range(2)]
        for k,var in enumerate(self.leds):ttk.Checkbutton(out,text=str(k),variable=var,command=self.set_outputs).pack(side='left',padx=3)
        ttk.Button(out,text='Taster spiegeln',command=lambda:self.usb_cmd('outputs',mirror=True)).pack(side='left',padx=10)
        flash=ttk.Frame(self.usbtab);flash.pack(fill='x');self.flash_role=tk.StringVar(value='zentrale');ttk.Combobox(flash,textvariable=self.flash_role,values=['zentrale','fahrkorb','maschinenraum'],state='readonly',width=19).pack(side='left');ttk.Button(flash,text='Firmware auf gewählten COM-Port flashen …',command=self.flash).pack(side='left',padx=8)
        self.refresh_ports()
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
        port=self.port_map.get(self.com.get())
        if not port:return
        def connect():
            hello=self.usb.connect(port);config=self.usb.request('config_get')['config'];return hello,config
        def done(result):
            h,c=result;self.config=c;self.role=h['status']['role'];self.role_label.set('Gerät: '+self.role+' · '+h['status']['ip'])
            for k,v in self.fields.items():
                if k in ('wifi_password','link_key'):continue
                value=c.get(k,'');v.set(hex(value) if k=='lcd_addr' and isinstance(value,int) else str(value))
            self.duplex.set(c.get('duplex_mode','half'));self.aec.set(c.get('aec_enabled',True));
            self.mirror.set(c['mirror_io']);self.sender_start.set(c['sender_start']);self.notice('USB-Konfiguration gelesen; gespeicherte Geheimnisse bleiben ausgeblendet.')
        self.background(connect,done)
    def disconnect_usb(self):
        if self.busy:return
        self.usb.close();self.role='';self.role_label.set('Gerät: nicht verbunden');self.notice('USB getrennt.')
    def generate_key(self):self.fields['link_key'].set(secrets.token_hex(32));self.notice('Neuer Verbundschlüssel erzeugt. Denselben Schlüssel an allen drei Geräten speichern.')
    def copy_key(self):
        key=self.fields['link_key'].get()
        if key:self.root.clipboard_clear();self.root.clipboard_append(key);self.notice('Verbundschlüssel in Zwischenablage. Nach Provisionierung Zwischenablage leeren.')
    def save_config(self):
        if not self.role:messagebox.showinfo('USB','Zuerst verbinden.');return
        patch={}
        try:
            for k,v in self.fields.items():
                s=v.get() if k in ('ssid','wifi_password') else v.get().strip()
                if k in ('wifi_password','link_key'):
                    if s:patch[k]=s
                elif k in ('mic_gain','speaker_gain'):patch[k]=float(s)
                elif k in ('ssid','central_ip','pc_ip','p100_id'):patch[k]=s
                else:patch[k]=int(s,0) if k=='lcd_addr' else int(s)
            if self.role=='ZENTRALE':patch['duplex_mode']=self.duplex.get()
            else:patch['aec_enabled']=self.aec.get()
            patch['mirror_io']=self.mirror.get();patch['sender_start']=self.sender_start.get()
        except ValueError:messagebox.showerror('Konfiguration','Zahlenfelder prüfen.');return
        def save():
            r=self.usb.request('config_set',config=patch);self.usb.request('reboot');self.usb.close();return r
        self.background(save,lambda r:self.notice('Gespeichert. Gerät startet neu; anschließend erneut verbinden.'))
    def usb_cmd(self,cmd,**args):
        if self.role and self.role!='ZENTRALE':
            if cmd in ('time_set','i2c_scan','outputs','corrupt_next','hangup','log_read','conference') or cmd=='call' and args.get('type')!=1:
                self.notice('Diese Funktion benötigt die per USB verbundene Zentrale.');return
            if cmd=='call' and args.get('station')!=(1 if self.role=='FAHRKORB' else 2):
                self.notice('Rufsimulation: die Taste für das angeschlossene Gerät verwenden.');return
        self.background(lambda:self.usb.request(cmd,**args),lambda r:self.notice(json.dumps(r,ensure_ascii=False)))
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
        self.usb.close()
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
    root=tk.Tk();App(root);root.mainloop()
