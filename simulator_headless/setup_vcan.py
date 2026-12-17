#!/usr/bin/env python3
"""Copyright (c) 2026 Jörg Harzmann. Set up virtual lab buses only; no physical bus changes."""
import subprocess


def main():
    try:
        subprocess.run(['modprobe','vcan'],check=True,capture_output=True)
        for i in range(16):
            name='vcan'+str(i)
            exists=subprocess.run(['ip','link','show','dev',name],capture_output=True).returncode==0
            if not exists:subprocess.run(['ip','link','add','dev',name,'type','vcan'],check=True)
            subprocess.run(['ip','link','set','dev',name,'up'],check=True)
    except (OSError,subprocess.CalledProcessError):
        print('Virtuelles CAN nicht verfügbar. Andere Erfassungswege bleiben betriebsfähig.')


if __name__=='__main__':main()
