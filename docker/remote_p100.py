"""Actual firmware C++ SIP/P100 core across the Docker bridge to the PC server.
This is native software-in-the-loop, not Xtensa/ESP32 peripheral emulation.
"""
import ctypes,socket,time
from test_software import native
from notruf_simulator import dsp
def call(kind):
    c=native();h=c.core_new();local=socket.gethostbyname(socket.gethostname());peer=socket.gethostbyname('simulator')
    sip=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sip.bind((local,0));sip.setblocking(False)
    media=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);media.bind((local,0));media.setblocking(False)
    c.core_config(h,local.encode(),peer.encode(),sip.getsockname()[1],5080,media.getsockname()[1]);c.core_station(h,1);c.core_dial(h,0)
    start=time.monotonic();due=0;started=False;seq=stamp=rx=0;buf=ctypes.create_string_buffer(8193);rtp=ctypes.create_string_buffer(172);j=dsp.Jitter();phase=0
    try:
        while time.monotonic()-start<15:
            elapsed=time.monotonic()-start;now=int(elapsed*1000);c.core_tick(h,now)
            while True:
                n=c.core_sip_pop(h,buf,len(buf))
                if n<=0:break
                sip.sendto(buf.raw[:n],(peer,5080))
            try:
                while True:data,addr=sip.recvfrom(8192);c.core_sip_rx(h,data,now)
            except BlockingIOError:pass
            if c.core_sip_state(h)==2 and not started:
                c.core_p100_begin(h,kind,('12345678'+('200' if kind==2 else '')).encode(),now,0,0);started=True
            try:
                while True:data,addr=media.recvfrom(2048);j.push(data);rx+=1
            except BlockingIOError:pass
            if started and elapsed>=due:
                due+=.02
                if elapsed-due>.1:due=elapsed+.02
                pcm=j.pop();c.core_audio_rx(h,pcm.ctypes.data,len(pcm),now)
                n=c.core_rtp_out(h,rtp,seq,stamp);media.sendto(rtp.raw[:n],(peer,c.core_remote_rtp(h)));seq=(seq+1)&65535;stamp+=160
            phase=c.core_p100_state(h)
            if phase in (4,5):break
            time.sleep(.001)
        assert phase==(4 if kind==1 else 5),(kind,phase,rx)
        c.core_hangup(h,int((time.monotonic()-start)*1000))
        for _ in range(250):
            now=int((time.monotonic()-start)*1000);c.core_tick(h,now)
            while True:
                n=c.core_sip_pop(h,buf,len(buf))
                if n<=0:break
                sip.sendto(buf.raw[:n],(peer,5080))
            try:
                while True:data,addr=sip.recvfrom(8192);c.core_sip_rx(h,data,now)
            except BlockingIOError:pass
            if c.core_sip_state(h)==0:break
            time.sleep(.005)
        return {'type':kind,'p100_phase':phase,'rtp_packets_received':rx,'sip_state_after_hangup':c.core_sip_state(h),'transport':'separate Docker containers / real UDP'}
    finally:sip.close();media.close();c.core_delete(h)
