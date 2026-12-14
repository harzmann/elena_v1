"""Give Windows/Tk an ELENA taskbar identity and native icons at both sizes."""
import sys

APP_ID='EHSystemhaus.ELENA.Konfiguration'

def configure_process():
    if sys.platform!='win32':return
    import ctypes
    shell=ctypes.WinDLL('shell32',use_last_error=True)
    shell.SetCurrentProcessExplicitAppUserModelID.argtypes=[ctypes.c_wchar_p]
    shell.SetCurrentProcessExplicitAppUserModelID.restype=ctypes.c_long
    result=shell.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    if result<0:raise OSError('Windows-AppUserModelID konnte nicht gesetzt werden: '+hex(result&0xffffffff))

def _api():
    import ctypes
    from ctypes import wintypes
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];user.GetAncestor.restype=wintypes.HWND
    user.LoadImageW.argtypes=[wintypes.HINSTANCE,wintypes.LPCWSTR,wintypes.UINT,ctypes.c_int,ctypes.c_int,wintypes.UINT];user.LoadImageW.restype=wintypes.HANDLE
    user.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,ctypes.c_size_t,ctypes.c_ssize_t];user.SendMessageW.restype=ctypes.c_ssize_t
    user.DestroyIcon.argtypes=[wintypes.HANDLE];user.DestroyIcon.restype=wintypes.BOOL
    user.GetSystemMetrics.argtypes=[ctypes.c_int];user.GetSystemMetrics.restype=ctypes.c_int
    return user

def configure_window(root,icon):
    configure_process()
    # Set Tk's default as well as this window's icon, including future dialogs.
    root.iconbitmap(default=str(icon));root.iconbitmap(str(icon))
    if sys.platform!='win32':return
    user=_api();handles=[]
    for x,y in [(11,12),(49,50)]: # SM_CX/CYICON and SM_CX/CYSMICON
        handle=user.LoadImageW(None,str(icon),1,user.GetSystemMetrics(x),user.GetSystemMetrics(y),0x10)
        if not handle:
            for existing in handles:user.DestroyIcon(existing)
            raise OSError('ELENA-Fenstersymbol konnte nicht geladen werden.')
        handles.append(handle)
    root._elena_native_icons=handles
    def apply(event=None):
        if event is not None and event.widget is not root:return
        hwnd=user.GetAncestor(root.winfo_id(),2) or root.winfo_id()
        # Tk's winfo_id is its client HWND; the shell uses the wrapper HWND.
        user.SendMessageW(hwnd,0x80,1,handles[0]) # WM_SETICON / ICON_BIG
        user.SendMessageW(hwnd,0x80,0,handles[1]) # WM_SETICON / ICON_SMALL
        root._elena_shell_hwnd=hwnd
    def dispose(event):
        if event.widget is root:
            for handle in handles:user.DestroyIcon(handle)
    root.bind('<Map>',apply,add='+');root.bind('<Destroy>',dispose,add='+');root.after_idle(apply)

def report(root):
    if sys.platform!='win32':return {'platform':sys.platform}
    import ctypes
    shell=ctypes.WinDLL('shell32',use_last_error=True);value=ctypes.c_wchar_p()
    shell.GetCurrentProcessExplicitAppUserModelID.argtypes=[ctypes.POINTER(ctypes.c_wchar_p)]
    shell.GetCurrentProcessExplicitAppUserModelID.restype=ctypes.c_long
    result=shell.GetCurrentProcessExplicitAppUserModelID(ctypes.byref(value))
    identity=value.value if result==0 else ''
    if result==0:
        ole=ctypes.WinDLL('ole32');ole.CoTaskMemFree.argtypes=[ctypes.c_void_p];ole.CoTaskMemFree.restype=None;ole.CoTaskMemFree(ctypes.cast(value,ctypes.c_void_p))
    user=_api();hwnd=user.GetAncestor(root.winfo_id(),2) or root.winfo_id()
    icons=getattr(root,'_elena_native_icons',[None,None])
    return {'app_id':identity,'app_id_correct':identity==APP_ID,'large_window_icon_correct':user.SendMessageW(hwnd,0x7f,1,0)==icons[0],'small_window_icon_correct':user.SendMessageW(hwnd,0x7f,0,0)==icons[1]}
