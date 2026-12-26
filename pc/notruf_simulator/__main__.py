import argparse,json,time,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description='ELENA Labor V0.11.10')
    p.add_argument('--headless',action='store_true');p.add_argument('--bind',default='127.0.0.1');p.add_argument('--allowed',default='127.0.0.1');p.add_argument('--sip-port',type=int,default=5080);p.add_argument('--rtp-port',type=int,default=41000);p.add_argument('--duration',type=float,default=0);p.add_argument('--mode',default='normal');p.add_argument('--report');p.add_argument('--smoke-gui',action='store_true')
    a=p.parse_args()
    if not a.headless:
        from .windows_branding import configure_process
        configure_process() # Must precede creation of the first Tk HWND.
    if a.smoke_gui:
        import tkinter as tk
        from .ui import App
        root=tk.Tk();root.withdraw();app=App(root);root.update_idletasks();root.update()
        from .windows_branding import report
        branding=report(root)
        if sys.platform=='win32':assert all(branding[k] for k in ['app_id_correct','large_window_icon_correct','small_window_icon_correct']),branding
        app.role='ZENTRALE';app.fields['pc_ip'].set('192.0.2.51');app.voice_choice.set('ELENA über Internet')
        cloud_disabled='disabled' in app.field_entries['pc_ip'].state();assert cloud_disabled
        app.voice_choice.set('Labor-PC');local_enabled='disabled' not in app.field_entries['pc_ip'].state()
        assert local_enabled and app.fields['pc_ip'].get()=='192.0.2.51'
        app.device_key_state(True);stored_visible=app.link_key_status.get()=='Im Gerät gespeichert: ja';assert stored_visible
        app.device_key_state(False);missing_visible=app.link_key_status.get()=='Im Gerät gespeichert: nein';assert missing_visible
        result={'gui':'ok','tabs':4,'fields':len(app.fields),'windows_branding':branding,'usb_fields':dict(pc_ip_cloud_disabled=cloud_disabled,pc_ip_local_enabled=local_enabled,pc_ip_preserved=True,stored_key_visible=stored_visible,missing_key_visible=missing_visible)};root.destroy()
        if a.report:Path(a.report).write_text(json.dumps(result),encoding='utf-8')
        return
    if a.headless:
        from .server import Simulator,Settings
        s=Simulator(Settings(bind_ip=a.bind,allowed_ip=a.allowed,sip_port=a.sip_port,rtp_port=a.rtp_port,mode=a.mode,log_dir=str(Path(a.report).parent/'logs') if a.report else 'logs'))
        s.start();started=time.monotonic()
        try:
            while s.running and (a.duration<=0 or time.monotonic()-started<a.duration):time.sleep(.05)
        except KeyboardInterrupt:pass
        finally:
            s.stop()
            if a.report:Path(a.report).write_text(json.dumps(dict(status=s.snapshot(),events=s.events,errors=s.errors),ensure_ascii=False,indent=2),encoding='utf-8')
        return
    from .ui import run
    run()

if __name__=='__main__':main()
