import unittest
from notruf_simulator.central_address import CentralAddress

class AddressSuggestionTests(unittest.TestCase):
    def test_only_connected_central_can_supply_an_address(self):
        value=CentralAddress()
        for role,connected,ip in [('FAHRKORB',True,'10.20.30.11'),('ZENTRALE',False,'10.20.30.1'),('ZENTRALE',True,'0.0.0.0'),('ZENTRALE',True,'127.0.0.1'),('ZENTRALE',True,'169.254.1.1'),('ZENTRALE',True,'255.255.255.255'),('ZENTRALE',True,'224.0.0.1'),('ZENTRALE',True,'bad address')]:
            value.observe(dict(role=role,wifi_connected=connected,ip=ip));self.assertEqual(value.last_ip,'')
        value.observe(dict(role='ZENTRALE',wifi_connected=True,ip='10.20.30.1'));self.assertEqual(value.last_ip,'10.20.30.1')
    def test_unavailable_central_does_not_replace_last_observed_address(self):
        value=CentralAddress();value.observe(dict(role='ZENTRALE',wifi_connected=True,ip='10.20.30.1'))
        value.observe(dict(role='ZENTRALE',wifi_connected=False,ip='0.0.0.0'));self.assertEqual(value.last_ip,'10.20.30.1')
    def test_proposal_only_replaces_factory_destination_of_unconfigured_station(self):
        value=CentralAddress();value.observe(dict(role='ZENTRALE',wifi_connected=True,ip='10.20.30.1'))
        for role in ['FAHRKORB','MASCHINENRAUM']:
            self.assertEqual(value.prefill(dict(role=role,configured=False),'192.168.77.1'),'10.20.30.1')
            self.assertEqual(value.prefill(dict(role=role,configured=True),'192.168.77.1'),'192.168.77.1')
            self.assertEqual(value.prefill(dict(role=role,configured=False),'10.40.50.1'),'10.40.50.1')

class AddressWidgetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tkinter as tk
        from notruf_simulator.ui import App
        cls.root=tk.Tk();cls.root.withdraw();cls.app=App(cls.root);cls.root.update_idletasks()
    @classmethod
    def tearDownClass(cls):cls.app.usb.close();cls.root.destroy()
    def test_role_changes_and_explicit_adoption(self):
        app=self.app;app.role='ZENTRALE';app.central_ip_state(dict(role='ZENTRALE',wifi_connected=True,ip='10.20.30.1'))
        self.assertIn('disabled',app.field_entries['central_ip'].state())
        app.role='FAHRKORB';app.fields['central_ip'].set('192.168.77.1');app.central_ip_state(dict(role='FAHRKORB',configured=False),allow_prefill=True)
        self.assertNotIn('disabled',app.field_entries['central_ip'].state());self.assertEqual(app.fields['central_ip'].get(),'10.20.30.1')
        app.fields['central_ip'].set('10.40.50.1');app.central_ip_state(dict(role='FAHRKORB',configured=True),allow_prefill=True)
        self.assertEqual(app.fields['central_ip'].get(),'10.40.50.1');app.use_central_ip();self.assertEqual(app.fields['central_ip'].get(),'10.20.30.1')
        app.fields['central_ip'].set('192.168.77.1');app.central_ip_state(dict(role='FAHRKORB',configured=False))
        self.assertEqual(app.fields['central_ip'].get(),'192.168.77.1','Status refresh must not overwrite edits')

if __name__=='__main__':unittest.main()
