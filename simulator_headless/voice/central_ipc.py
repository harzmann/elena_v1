"""Copyright (c) 2026 Joerg Harzmann. Bounded local UI/control requests, no media processing."""
import json
import os
from pathlib import Path
import secrets
import socket


def request(value,path='/run/elena-central/control.sock',runtime='/run/elena-central-web',timeout=1):
    local=Path(runtime)/('client-'+secrets.token_hex(8)+'.sock')
    sock=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);sock.settimeout(timeout)
    try:
        sock.bind(str(local));os.chmod(local,0o660)
        if getattr(os,'geteuid',lambda:1)()==0:
            # A root network helper must still permit the protected server group to reply.
            os.chown(local,-1,Path(path).stat().st_gid)
        sock.sendto(json.dumps(value).encode(),str(path))
        reply=json.loads(sock.recv(65536))
        if not reply.get('ok'):raise ValueError(reply.get('error','Aktion nicht moeglich'))
        return reply['result']
    finally:sock.close();local.unlink(missing_ok=True)
