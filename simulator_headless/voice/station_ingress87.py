"""Copyright (c) 2026 Joerg Harzmann. Public-header receive timing; no delivery-policy changes."""
import struct


def kernel_timestamp(sock):
    # SIOCGSTAMPNS reads the last recvfrom timestamp without changing UDP delivery.
    try:
        import fcntl
        data=fcntl.ioctl(sock.fileno(),0x8907,bytes(struct.calcsize('@ll')))
        sec,ns=struct.unpack('@ll',data)
        return sec*1000000000+ns
    except (ImportError,OSError,AttributeError):
        return None

