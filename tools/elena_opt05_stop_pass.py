"""Stop a repetitive controller, then wait for its current CAD writer to finish.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Never kills a writer during SaveBoard; all surviving child work is awaited.
"""
from pathlib import Path
import os,signal,sys,time
root=int(sys.argv[1]);children=[]
for d in Path('/proc').iterdir():
 if not d.name.isdigit():continue
 try:
  if int((d/'stat').read_text().split()[3])==root:children.append(d)
 except (FileNotFoundError,ProcessLookupError):pass
os.kill(root,signal.SIGTERM);print('Controller stopped; awaiting current child', [d.name for d in children],flush=True)
def alive(d):
 try:return (d/'stat').read_text().split()[2]!='Z'
 except FileNotFoundError:return False
while any(alive(d) for d in children):time.sleep(1)
print('CAD writer completed; candidate can be edited',flush=True)
