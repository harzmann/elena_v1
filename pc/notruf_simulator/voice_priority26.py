"""Copyright (c) 2026 Joerg Harzmann. Per-socket voice priority, no global policy.

Windows needs qWAVE flow classification; IP_TOS readback alone is not evidence
that Windows transmits marked traffic. Failure remains diagnostic, never fatal.
"""
import ctypes,sys,socket

class VoicePriority:
    def __init__(self,traffic_type=4):
        if isinstance(traffic_type,bool) or not isinstance(traffic_type,int) or traffic_type not in (3,4):raise ValueError("qWAVE traffic type must be 3 or 4")
        self.traffic_type=traffic_type;self.dscp=40 if traffic_type==3 else 56;self.tos=160 if traffic_type==3 else 192
        self.handle=None;self.api=None;self.target=None;self.flow=0
        self.status=dict(verified=False,mechanism='unavailable',error=0)
        if sys.platform!='win32':return
        try:
            from ctypes import wintypes as w
            class Version(ctypes.Structure):_fields_=[('major',w.USHORT),('minor',w.USHORT)]
            api=ctypes.WinDLL('qwave',use_last_error=True)
            api.QOSCreateHandle.argtypes=[ctypes.POINTER(Version),ctypes.POINTER(w.HANDLE)];api.QOSCreateHandle.restype=w.BOOL
            api.QOSCloseHandle.argtypes=[w.HANDLE];api.QOSCloseHandle.restype=w.BOOL
            api.QOSAddSocketToFlow.argtypes=[w.HANDLE,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_int,w.DWORD,ctypes.POINTER(w.DWORD)];api.QOSAddSocketToFlow.restype=w.BOOL
            api.QOSQueryFlow.argtypes=[w.HANDLE,w.DWORD,ctypes.c_int,ctypes.POINTER(w.ULONG),ctypes.c_void_p,w.DWORD,ctypes.c_void_p];api.QOSQueryFlow.restype=w.BOOL
            api.QOSRemoveSocketFromFlow.argtypes=[w.HANDLE,ctypes.c_size_t,w.DWORD,w.DWORD];api.QOSRemoveSocketFromFlow.restype=w.BOOL
            handle=w.HANDLE()
            if not api.QOSCreateHandle(ctypes.byref(Version(1,0)),ctypes.byref(handle)):raise ctypes.WinError(ctypes.get_last_error())
            self.handle=handle;self.api=api
        except (OSError,AttributeError) as error:self.status['error']=getattr(error,'winerror',-1) or -1
    def ensure(self,sock,destination):
        key=(sock.fileno(),tuple(destination))
        if self.target==key:return
        if self.flow and self.api:self.api.QOSRemoveSocketFromFlow(self.handle,self.target[0],self.flow,0)
        self.flow=0
        self.target=key
        if not self.api:
            try:
                sock.setsockopt(socket.IPPROTO_IP,socket.IP_TOS,self.tos)
                tos=sock.getsockopt(socket.IPPROTO_IP,socket.IP_TOS)
                self.status=dict(verified=sys.platform!='win32' and tos==self.tos,mechanism='IP_TOS',tos=tos,error=self.status['error'])
            except OSError as error:self.status['error']=getattr(error,'winerror',-1) or -1
            return
        from ctypes import wintypes as w
        class Address(ctypes.Structure):_fields_=[('family',w.USHORT),('port',w.USHORT),('ip',w.ULONG),('zero',ctypes.c_char*8)]
        address=Address(socket.AF_INET,socket.htons(destination[1]),int.from_bytes(socket.inet_aton(destination[0]),'little'))
        flow=w.DWORD(0)
        if not self.api.QOSAddSocketToFlow(self.handle,sock.fileno(),ctypes.byref(address),self.traffic_type,2,ctypes.byref(flow)):
            self.status=dict(verified=False,mechanism='qWAVE',error=ctypes.get_last_error());return
        self.flow=flow.value
        priority=(w.ULONG*4)();size=w.ULONG(ctypes.sizeof(priority))
        if not self.api.QOSQueryFlow(self.handle,flow,1,ctypes.byref(size),priority,0,None):
            self.status=dict(verified=False,mechanism='qWAVE',error=ctypes.get_last_error());return
        self.status=dict(verified=priority[0]==self.dscp,mechanism='qWAVE',dscp=priority[0],layer2=priority[2],error=0)
    def close(self):
        if self.handle and self.api:self.api.QOSCloseHandle(self.handle)
        self.handle=None;self.api=None;self.target=None;self.flow=0
