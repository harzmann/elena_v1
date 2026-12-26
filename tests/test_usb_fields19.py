"""Exercise device metadata and mode changes through the real Tk configuration UI."""
import copy
import tkinter as tk
import unittest
from unittest.mock import patch
from notruf_simulator.ui import App


class USBStub:
    def __init__(self):
        self.role='ZENTRALE';self.actual_key='a'*64;self.commands=[]
        self.config=dict(ssid='Test WLAN',wifi_password_set=True,central_ip='192.168.77.1',pc_ip='192.168.1.51',p100_id='12345678',sip_port=5070,pc_sip_port=5080,rtp_port=40000,station_port=42000,touch_transform=0,mic_gain=2,speaker_gain=.15,mic_slot=0,tone_ms=100,gap_ms=100,max_call_s=180,test_interval_min=0,aec_ref_lead_ms=20,mirror_io=True,sender_start=False,duplex_mode='half',aec_enabled=True,ip_mode='dhcp',static_ip='192.168.77.1',netmask='255.255.255.0',gateway='0.0.0.0',dns='0.0.0.0',sip_profile='elena_cloud',simulator_enabled=False,simulator_autostart=False,simulator_mode=0,elena_enabled=False,elena_host='elena.fleeton.info',elena_device_id='',elena_interval_s=10)
    def status(self):return dict(role=self.role,ip='192.168.1.49',wifi_connected=True,wifi_diagnostics=dict(link_key_set=bool(self.actual_key)))
    def connect(self,port):return dict(status=self.status())
    def request(self,command,**args):
        self.commands.append((command,copy.deepcopy(args)))
        if command=='config_get':return dict(config={**self.config,'link_key_set':bool(self.actual_key)})
        if command=='status':return dict(status=self.status())
        if command=='config_set':
            self.config.update(args['config'])
            if args['config'].get('link_key'):self.actual_key=args['config']['link_key']
        return dict(ok=True)
    def close(self):pass


class ConfigurationFieldsTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk();self.root.withdraw();self.app=App(self.root);self.usb=USBStub();self.app.usb=self.usb
        self.app.port_map={'Testgerät':'NO_SERIAL_ACCESS'};self.app.com.set('Testgerät')
        self.app.background=lambda fn,done:done(fn());self.messages=[];self.app.notice=self.messages.append
    def tearDown(self):self.root.destroy()
    def connect(self):self.app.connect_usb();self.root.update_idletasks()
    def test_cloud_load_and_live_mode_switch_preserve_pc_address(self):
        self.connect();a=self.app
        self.assertIn('disabled',a.field_entries['pc_ip'].state())
        self.assertIn('nicht benötigt',a.pc_ip_hint.get())
        a.voice_choice.set('Labor-PC');self.assertNotIn('disabled',a.field_entries['pc_ip'].state())
        self.assertEqual(a.fields['pc_ip'].get(),'192.168.1.51')
        a.voice_choice.set('ELENA über Internet');self.assertIn('disabled',a.field_entries['pc_ip'].state())
        a.voice_choice.set('Direktverbindung (VPN)');self.assertNotIn('disabled',a.field_entries['pc_ip'].state())
        self.assertEqual(a.fields['pc_ip'].get(),'192.168.1.51')
    def test_cloud_save_omits_unused_address_and_hidden_existing_key(self):
        self.connect();self.app.fields['pc_ip'].set('unused invalid text');self.app.save_config()
        saved=next(args['config'] for cmd,args in self.usb.commands if cmd=='config_set')
        self.assertNotIn('pc_ip',saved);self.assertNotIn('link_key',saved)
        self.assertEqual(self.usb.config['pc_ip'],'192.168.1.51');self.assertEqual(self.usb.actual_key,'a'*64)
        self.assertIn('reboot',[cmd for cmd,_ in self.usb.commands])
        self.assertEqual(self.app.role,'');self.assertIn('Kein Gerät verbunden',self.app.link_key_status.get())
    def test_local_save_includes_pc_address(self):
        self.connect();self.app.voice_choice.set('Labor-PC');self.app.fields['pc_ip'].set('192.168.1.52');self.app.save_config()
        self.assertEqual(self.usb.config['pc_ip'],'192.168.1.52')
    def test_stored_key_shown_without_reading_or_echoing_secret(self):
        self.connect();a=self.app
        self.assertEqual(a.fields['link_key'].get(),'');self.assertEqual(a.link_key_status.get(),'Im Gerät gespeichert: ja')
        self.assertEqual(a.field_entries['link_key'].cget('show'),'*')
        self.assertNotIn(self.usb.actual_key,a.link_key_status.get()+' '.join(self.messages))
    def test_new_entry_is_not_device_confirmation(self):
        self.usb.actual_key='';self.connect();a=self.app
        self.assertEqual(a.link_key_status.get(),'Im Gerät gespeichert: nein')
        a.generate_key();self.assertEqual(len(a.fields['link_key'].get()),64)
        self.assertIn('gespeichert: nein',a.link_key_status.get());self.assertIn('beim Speichern übertragen',a.link_key_status.get())
        a.save_config();self.assertIn('Kein Gerät verbunden',a.link_key_status.get())
        self.connect();self.assertIn('gespeichert: ja',a.link_key_status.get())
    def test_live_status_refresh_and_device_switch_do_not_reuse_key_state(self):
        self.connect();self.usb.actual_key='';self.app.read_status()
        self.assertEqual(self.app.link_key_status.get(),'Im Gerät gespeichert: nein')
        self.app.disconnect_usb();self.assertEqual(self.app.link_key_status.get(),'Kein Gerät verbunden')
        self.usb.role='FAHRKORB';self.connect();self.assertEqual(self.app.link_key_status.get(),'Im Gerät gespeichert: nein')
        self.assertIn('disabled',self.app.field_entries['pc_ip'].state())
    def test_old_firmware_without_metadata_shows_unknown(self):
        original=self.usb.request
        def request(cmd,**args):
            result=original(cmd,**args)
            if cmd=='config_get':result['config'].pop('link_key_set')
            return result
        self.usb.request=request;self.connect()
        self.assertEqual(self.app.link_key_status.get(),'Speicherstatus im Gerät: unbekannt')
    def test_import_elena_access_immediately_disables_address(self):
        self.usb.config['sip_profile']='lab_v09';self.connect()
        with patch('notruf_simulator.ui.filedialog.askopenfilename',return_value='no-file-read'),patch('notruf_simulator.elena_config.configuration',return_value=dict(sip_profile='elena_cloud',p100_id='12345678')):
            self.app.import_elena()
        self.assertIn('disabled',self.app.field_entries['pc_ip'].state())
    def test_failed_connection_clears_previous_device_claim(self):
        self.connect();self.usb.connect=lambda port:(_ for _ in ()).throw(RuntimeError('test connection failed'))
        with self.assertRaises(RuntimeError):self.app.connect_usb()
        self.assertEqual(self.app.role,'');self.assertEqual(self.app.link_key_status.get(),'Kein Gerät verbunden')
    def test_busy_connect_keeps_current_device_state(self):
        self.connect();self.app.busy=True;self.app.connect_usb()
        self.assertEqual(self.app.role,'ZENTRALE');self.assertEqual(self.app.link_key_status.get(),'Im Gerät gespeichert: ja')


if __name__=='__main__':unittest.main()
