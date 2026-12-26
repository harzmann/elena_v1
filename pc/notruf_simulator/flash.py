"""Only called after the user selects a COM port and firmware role in the GUI."""
from pathlib import Path
import sys,contextlib,io,os

def images(role):
    if role not in ('zentrale','fahrkorb','maschinenraum'):raise ValueError('Firmware-Rolle')
    if getattr(sys,'frozen',False):base=Path(sys._MEIPASS)/'firmware_bins'
    else:base=Path(os.environ.get('ELENA_FIRMWARE_OUT',str(Path(__file__).resolve().parents[2]/'output/software_v11_10_callfix')))/'firmware'
    files=[base/role/'bootloader.bin',base/role/'partitions.bin',base/role/'firmware.bin']
    if not all(p.is_file() for p in files):raise FileNotFoundError('Firmwaredateien fehlen. Release-Paket vollständig entpacken bzw. zuerst Firmware bauen.')
    return files

def program(port,role,output=print):
    import esptool
    files=images(role)
    class Capture(io.TextIOBase):
        def write(self,s):
            if s.strip():output(s)
            return len(s)
        def flush(self):pass
    # S3 ROM loads the second-stage bootloader in DIO. The bootloader enables
    # runtime QIO itself. Overriding this header with QIO causes ets_loader.c 78.
    args=['--chip','esp32s3','--port',port,'--baud','460800','--before','default_reset','--after','hard_reset','write_flash','--flash_mode','dio','--flash_freq','80m','--flash_size','16MB' if role=='zentrale' else '8MB','0x0',str(files[0]),'0x8000',str(files[1]),'0x10000',str(files[2])]
    try:
        with contextlib.redirect_stdout(Capture()),contextlib.redirect_stderr(Capture()):esptool.main(args)
    except SystemExit as e:
        if e.code:raise RuntimeError(f'esptool beendet mit Fehlercode {e.code}') from e
    return True
