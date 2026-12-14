"""Documentation fixture with public example values; no device or server connection."""
from pathlib import Path
import sys,tkinter as tk
ROOT=Path(__file__).absolute().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from notruf_simulator.ui import App
root=tk.Tk();root.withdraw();app=App(root);app.role='ZENTRALE'
values={'ssid':'DEMO-WLAN','central_ip':'192.168.77.1','pc_ip':'192.168.77.100','p100_id':'12345678','sip_port':5070,'pc_sip_port':5080,'rtp_port':40000,'station_port':42000,'touch_transform':0,'mic_gain':2,'speaker_gain':0.15,'mic_slot':0,'tone_ms':100,'gap_ms':100,'max_call_s':180,'test_interval_min':0,'aec_ref_lead_ms':20}
for key,value in values.items():app.fields[key].set(str(value))
app.ip_mode.set('static');app.network_state();app.lift_enabled.set(True);app.lift_mode.set('2');app.elena_fields['elena_device_id'].set('c2aa1012-4155-4fad-9050-e18c5a670017')
app.bind_ip.set('192.168.77.100');app.allowed_ip.set('192.168.77.1');app.com.set('COM_DEMO – kein Gerät verbunden')
app.role_label.set('Dokumentationsansicht ZENTRALE – kein Gerät verbunden');app.footer.set('DOKUMENTATIONSANSICHT: Beispielwerte. Kein Gerät verbunden, keine Netzwerkverbindung gestartet.')
app.usbbook.select(1)
for child in root.winfo_children():
    if child.winfo_class()=='TNotebook':child.select(app.usbtab)
root.title('ELENA V0.10 – Dokumentationsansicht');root.geometry('1240x920+20+20');root.deiconify();root.after(600000,root.destroy);root.mainloop()
