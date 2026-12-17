"""Retain the public build identity in native PE RCDATA without altering icons."""
import ctypes
from ctypes import wintypes
from pathlib import Path
from .binary_identity import RESOURCE_ID, identity, wrapped


def embed(root, executable, target):
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.BeginUpdateResourceW.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
    api.BeginUpdateResourceW.restype = wintypes.HANDLE
    api.UpdateResourceW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, wintypes.WORD, ctypes.c_void_p, wintypes.DWORD]
    api.UpdateResourceW.restype = wintypes.BOOL
    api.EndUpdateResourceW.argtypes = [wintypes.HANDLE, wintypes.BOOL]
    api.EndUpdateResourceW.restype = wintypes.BOOL
    handle = api.BeginUpdateResourceW(str(Path(executable).resolve()), False)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    data = wrapped(identity(root, "windows", target)).encode("utf-8")
    buffer = ctypes.create_string_buffer(data)
    if not api.UpdateResourceW(handle, 10, RESOURCE_ID, 0, buffer, len(data)):
        error = ctypes.get_last_error()
        api.EndUpdateResourceW(handle, True)
        raise ctypes.WinError(error)
    if not api.EndUpdateResourceW(handle, False):
        raise ctypes.WinError(ctypes.get_last_error())
