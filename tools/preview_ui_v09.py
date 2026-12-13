"""Documentation fixture: real Tk widgets with public example values; no device/network I/O."""
from pathlib import Path
import sys,tkinter as tk
ROOT=Path(__file__).absolute().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.ui import App
root=tk.Tk();root.withdraw();app=App(root)
app.bind_ip.set('192.0.2.10');app.allowed_ip.set('192.0.2.20')
app.com.set('COM_DEMO - Beispiel, kein Geraet verbunden')
app.role_label.set('Dokumentationsansicht: ZENTRALE 4.3B - kein Gerät verbunden')
values={'ssid':'DEMO-WLAN','central_ip':'192.0.2.20','pc_ip':'192.0.2.10','p100_id':'12345678','sip_port':5070,'pc_sip_port':5080,'rtp_port':40000,'station_port':42000,'touch_transform':0,'mic_gain':2,'speaker_gain':0.15,'mic_slot':0,'tone_ms':100,'gap_ms':100,'max_call_s':180,'test_interval_min':0,'aec_ref_lead_ms':20}
for key,value in values.items():app.fields[key].set(str(value))
app.footer.set('DOKUMENTATIONSANSICHT - Beispielwerte, kein Gerät verbunden, Simulator gestoppt.')
root.title('Notruf-Labor V0.9 - Dokumentationsansicht')
app.duplex.set('full');app.headset.set(True);root.geometry('1360x1040+30+10');root.deiconify();root.mainloop()
