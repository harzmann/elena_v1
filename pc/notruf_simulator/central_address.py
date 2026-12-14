"""Session-only suggestions from observed USB status; never a network scan."""
from ipaddress import IPv4Address

class CentralAddress:
    def __init__(self):self.last_ip=''
    def observe(self,status):
        if status.get('role')!='ZENTRALE' or not status.get('wifi_connected'):return
        try:address=IPv4Address(status.get('ip',''))
        except (ValueError,TypeError):return
        first=int(address)>>24
        if first==0 or first>=224 or address.is_loopback or address.is_link_local:return
        self.last_ip=str(address)
    # A remembered USB address may suggest a destination, but never overrule a saved station choice.
    def prefill(self,status,current):
        # A saved/individual station destination always wins over a suggestion.
        if self.last_ip and status.get('role') in ('FAHRKORB','MASCHINENRAUM') and not status.get('configured',True) and current.strip() in ('','192.168.77.1'):return self.last_ip
        return current
