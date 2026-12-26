"""Copyright (c) 2026 Joerg Harzmann. Private Pi3 central image provisioning, offline only."""
import configparser
import io
import json
from pathlib import Path
import shutil
import sys


def install(root,work,arm,sha):
    assert root.is_mount() and work.resolve()==Path('/work')
    private=json.loads((work/'central-provision.json').read_text())
    config=json.loads((work/'central-config.json').read_text())
    target=root/'opt/elena-simulator'
    def write(name,text,mode=0o644):
        p=root/name.lstrip('/');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);p.chmod(mode);return p
    arm('/usr/bin/apt-get','install','-y','--no-install-recommends','network-manager','dnsmasq-base','iw','wireless-regdb','firmware-brcm80211','firmware-mediatek','rfkill')
    for user in ('elena-central','elena-central-web'):
        arm('/usr/sbin/useradd','--system','--home-dir','/var/lib/'+user,'--shell','/usr/sbin/nologin',user)
    arm('/usr/sbin/usermod','-a','-G','elena-central','elena-central-web')
    write('/etc/elena-central/config.json',json.dumps(config,indent=2)+'\n',0o600)
    arm('/usr/bin/chown','elena-central:elena-central','/etc/elena-central','/etc/elena-central/config.json')
    write('/etc/elena-central/web.json',json.dumps({'web_user':private['web_user'],'web_password_hash':private['web_password_hash']})+'\n',0o640)
    arm('/usr/bin/chown','root:elena-central','/etc/elena-central/web.json')
    data=root/'var/lib/elena-central-web';data.mkdir(exist_ok=True)
    public={'client':{'ssid':private['wifi_ssid'],'enabled':True,'channel':6},'ap':{'ssid':private['service_ap_ssid'],'enabled':True,'channel':6}}
    write('/var/lib/elena-central-web/network-public.json',json.dumps(public)+'\n',0o644)
    arm('/usr/bin/chown','-R','elena-central-web:elena-central','/var/lib/elena-central-web')
    sys.path.insert(0,str(target));from voice.central_network import profile,UUIDS
    for mode,password in [('client',private['wifi_password']),('ap',private['service_ap_password'])]:
        text=profile({'mode':mode,'password':password,**public[mode]})
        if mode=='client':
            c=configparser.ConfigParser(interpolation=None);c.read_string(text)
            c['ipv4']={'method':'manual','address1':private['central_address'],'gateway':private['gateway'],'dns':private['dns']+';','route-metric':'100','dad-timeout':'3000'}
            stream=io.StringIO();c.write(stream,space_around_delimiters=False);text=stream.getvalue()
        write('/etc/NetworkManager/system-connections/elena-central-'+mode+'.nmconnection',text,0o600)
    write('/etc/NetworkManager/system-connections/elena-central-ethernet.nmconnection','[connection]\nid=ELENA recovery LAN\ntype=ethernet\nautoconnect=true\n[ipv4]\nmethod=auto\nroute-metric=600\n[ipv6]\nmethod=disabled\n',0o600)
    write('/etc/udev/rules.d/70-elena-service-wifi.rules','SUBSYSTEM=="net", ACTION=="add", DRIVERS=="rt2800usb", NAME="wlan-service"\n')
    write('/etc/NetworkManager/conf.d/20-elena-wifi.conf','[device]\nwifi.scan-rand-mac-address=no\n[connection]\nwifi.powersave=2\n')
    write('/etc/NetworkManager/NetworkManager.conf','[main]\nplugins=keyfile\n[ifupdown]\nmanaged=false\n')
    write('/var/lib/NetworkManager/NetworkManager.state','[main]\nNetworkingEnabled=true\nWirelessEnabled=true\nWWANEnabled=false\n',0o600)
    write('/etc/systemd/system/elena-central-radio.service','[Unit]\nDescription=ELENA WLAN regulatory country\nBefore=NetworkManager.service\nAfter=systemd-udev-trigger.service\n[Service]\nType=oneshot\nExecStart=/usr/sbin/iw reg set DE\nExecStart=/usr/sbin/rfkill unblock wlan\nRemainAfterExit=yes\n[Install]\nWantedBy=multi-user.target\n')
    for name in ('elena-central.service','elena-central-web.service','elena-central-network.path','elena-central-network.service','elena-central-rx.service','elena-central-rx.timer'):
        shutil.copyfile(target/'voice'/name,root/'etc/systemd/system'/name)
    dispatcher=root/'etc/NetworkManager/dispatcher.d/90-elena-receive-cpu'
    dispatcher.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(target/'voice/90-elena-receive-cpu',dispatcher);dispatcher.chmod(0o755)
    arm('/usr/bin/systemctl','--root','/','disable','elena-simulator.service','elena-voice-lab.service','elena-service-ap.path','elena-vcan.service')
    for name in ('dhcpcd.service','wpa_supplicant.service'):
        if any((root/base/name).exists() for base in ('lib/systemd/system','usr/lib/systemd/system','etc/systemd/system')):
            arm('/usr/bin/systemctl','--root','/','disable',name)
    arm('/usr/bin/systemctl','--root','/','enable','NetworkManager.service','elena-central.service','elena-central-web.service','elena-central-network.path','elena-central-radio.service')
    arm('/usr/bin/systemctl','--root','/','enable','elena-central-rx.service','elena-central-rx.timer')
    arm('/usr/sbin/chpasswd',input=private['linux_user']+':'+private['linux_password']+'\n',text=True)
    write('/etc/ssh/sshd_config.d/20-elena-lab.conf','PasswordAuthentication yes\nPermitRootLogin no\nAllowUsers '+private['linux_user']+'\n')
    write('/etc/hostname','elena-central\n')
    hosts=root/'etc/hosts';hosts.write_text(hosts.read_text().replace('elena-pi-b-lab','elena-central'))
    boot=root/'boot/firmware'
    with (boot/'config.txt').open('a') as f:f.write('\n[all]\narm_64bit=0\ngpu_mem=16\n')
    cmd=boot/'cmdline.txt';text=cmd.read_text().strip();text+=' cfg80211.ieee80211_regdom=DE';cmd.write_text(text+'\n')
    # Keep neither the private provisioning input nor a plaintext password report in /opt.
    receipt=json.loads((target/'build/build-receipt.json').read_text());receipt['central_sha256']=sha(target/'build/libelena_central.so');receipt['machine']='armv7l'
    (target/'build/build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    assert (root/'lib/firmware/brcm/brcmfmac43430-sdio.bin').exists()
    assert any((root/'lib/modules').glob('**/rt2800usb.ko*'))
    assert any((root/'lib/modules').glob('*v7*')),'Pi3 kernel missing'
    write('/etc/elena-central-image.json',json.dumps({'profile':'pi3b-central82','hostname':'elena-central','central_address':private['central_address'],'service_ap_address':'192.168.77.1/24','service_adapter':'RT3070 / rt2800usb','native_sha256':receipt['central_sha256'],'physical_boot_tested':False,'pilot_credentials_embedded':True},indent=2)+'\n')
    print('Pi3 central provisioned: separate RT3070 AP, station/call service and bounded UI',flush=True)
