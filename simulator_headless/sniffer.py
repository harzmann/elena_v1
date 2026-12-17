"""Copyright (c) 2026 Jörg Harzmann. Bounded, receive-only dual serial capture.

Independent implementation inspired by diSerial's two-port monitor, not copied
from its C# code. Host timestamps describe USB reads, not individual wire bytes.
"""
from collections import deque
from contextlib import contextmanager
import csv
import io
import json
from pathlib import Path
import queue
import shutil
import sqlite3
import threading
import time
import uuid


def serial_module():
    try:
        import serial
        return serial
    except ImportError as error:
        raise ValueError('Sniffer benötigt python3-serial auf dem Pi') from error


def ports():
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    return [dict(device=p.device, description=p.description, serial_number=p.serial_number,
                 location=p.location) for p in list_ports.comports()]


def validate(value):
    if not isinstance(value, dict):
        raise ValueError('Sniffer-Konfiguration fehlt')
    channels = value.get('channels')
    if not isinstance(channels, list) or len(channels) != 2:
        raise ValueError('Zwei Empfangskanäle A und B erforderlich')
    result = {'channels': []}
    for channel in channels:
        if not isinstance(channel, dict):
            raise ValueError('Ungültiger Kanal')
        device = channel.get('device', '')
        if not isinstance(device, str) or not device or len(device) > 256:
            raise ValueError('Port auswählen')
        baud = channel.get('baud', 9600)
        bits = channel.get('bits', 8)
        stop = channel.get('stop', 1)
        parity = channel.get('parity', 'N')
        if type(baud) is not int or baud not in [300,600,1200,2400,4800,9600,14400,19200,38400,57600,115200,230400,460800,921600]:
            raise ValueError('Ungültige Baudrate')
        if type(bits) is not int or bits not in (5,6,7,8) or parity not in ('N','E','O','M','S') or type(stop) not in (int,float) or stop not in (1,1.5,2):
            raise ValueError('Ungültiges UART-Format')
        alias = channel.get('alias', '')
        if not isinstance(alias, str) or len(alias) > 40 or any(ord(c) < 32 for c in alias):
            raise ValueError('Kanalname maximal 40 Zeichen')
        result['channels'].append(dict(device=device, baud=baud, bits=bits, stop=stop, parity=parity, alias=alias))
    if channels[0]['device'] == channels[1]['device']:
        raise ValueError('A und B benötigen verschiedene Ports')
    for key, default, low, high in [('gap_ms',20,2,1000),('retries',5,1,100),('retry_seconds',3,1,60)]:
        v = value.get(key, default)
        if type(v) is not int or not low <= v <= high:
            raise ValueError('Ungültig: ' + key)
        result[key] = v
    for key, default in [('reconnect',False),('record',True)]:
        if type(value.get(key,default)) is not bool:
            raise ValueError('Ungültig: ' + key)
        result[key] = value.get(key,default)
    return result


class Sniffer:
    MAX_BYTES = 64 * 1024**2

    def __init__(self, directory, factory=None, enumerator=None):
        self.directory = Path(directory) / 'sniffer'
        self.directory.mkdir(parents=True, exist_ok=True)
        self.db = self.directory / 'recordings.sqlite3'
        self.factory = factory
        self.enumerator = enumerator or ports
        self.lock = threading.RLock()
        self.control = threading.Lock()
        self.stop_event = threading.Event()
        self.shutdown = threading.Event()
        self.pending = queue.Queue(256)
        self.frames = deque(maxlen=512)
        self.workers = []
        self.running = False
        self.session = None
        self.sequence = 0
        self.dropped = 0
        self.recording_error = ''
        self.channels = [{},{}]
        self.config = None
        self.config_path = self.directory / 'settings.json'
        if self.config_path.exists():
            try:
                self.config = validate(json.loads(self.config_path.read_text(encoding='utf-8')))
            except (ValueError,TypeError):
                self.recording_error = 'Gespeicherte Einstellungen ungültig'
        with self.connect() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS sessions
                (id TEXT PRIMARY KEY, created REAL, ended REAL, config TEXT, dropped INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS frames
                (id INTEGER PRIMARY KEY, session TEXT, seq INTEGER, mono_ns INTEGER,
                 utc REAL, channel TEXT, kind TEXT, data BLOB, note TEXT);
                CREATE INDEX IF NOT EXISTS by_session ON frames(session,id);''')
            db.execute('UPDATE sessions SET ended=? WHERE ended IS NULL',(time.time(),))
        self.writer = threading.Thread(target=self.write_loop, name='serial-storage', daemon=True)
        self.writer.start()

    @contextmanager
    def connect(self):
        db = sqlite3.connect(str(self.db), timeout=3)
        try:
            db.execute('PRAGMA synchronous=FULL')
            with db:
                yield db
        finally:
            db.close()

    def status(self, after=0):
        with self.lock:
            rows = [v for v in self.frames if v['seq'] > after][:200]
            first = self.frames[0]['seq'] if self.frames else self.sequence+1
            return dict(running=self.running, config=self.config, channels=[dict(v) for v in self.channels],
                        session=self.session, recording_error=self.recording_error,
                        dropped=self.dropped, queue=self.pending.qsize(), sequence=self.sequence,
                        display_gap=max(0,first-after-1) if after else 0, frames=rows,
                        storage_bytes=self.db.stat().st_size, storage_limit=self.MAX_BYTES)

    def emit(self, channel, data=b'', kind='RX', note='', stamp=None):
        with self.lock:
            self.sequence += 1
            row = dict(seq=self.sequence, mono_ns=stamp[0] if stamp else time.monotonic_ns(), utc=stamp[1] if stamp else time.time(),
                       channel=channel, kind=kind, hex=data.hex(' ').upper(), size=len(data), note=note)
            self.frames.append(row)
            if self.session and self.recording_error:
                self.dropped += 1
            elif self.session:
                try:
                    self.pending.put_nowait((self.session, row))
                except queue.Full:
                    self.dropped += 1

    def start(self, value):
        config = validate(value)
        with self.control:
            if self.running:
                raise ValueError('Erfassung zuerst beenden')
            available = {p['device'] for p in self.enumerator()}
            if any(c['device'] not in available for c in config['channels']):
                raise ValueError('Port nicht mehr vorhanden; Portliste aktualisieren')
            # Also reject aliases resolving to the same physical device.
            if Path(config['channels'][0]['device']).resolve() == Path(config['channels'][1]['device']).resolve():
                raise ValueError('A und B zeigen auf denselben Port')
            if self.factory is None:
                serial_module()
            opened = []
            try:
                for c in config['channels']:
                    opened.append(self.open_port(c))
            except Exception:
                for p in opened:
                    p.close()
                raise
            try:
                temp = self.config_path.with_suffix('.new')
                temp.write_text(json.dumps(config,ensure_ascii=False),encoding='utf-8')
                temp.replace(self.config_path)
                session = None
                if config['record']:
                    if self.db.stat().st_size >= self.MAX_BYTES or shutil.disk_usage(self.directory).free < 16*1024**2:
                        raise ValueError('Aufnahmespeicher voll; Aufnahmen exportieren/löschen')
                    session = uuid.uuid4().hex
                    with self.connect() as db:
                        db.execute('INSERT INTO sessions(id,created,config) VALUES(?,?,?)',
                                   (session,time.time(),json.dumps(config,ensure_ascii=False)))
                with self.lock:
                    self.config = config
                    self.session = session
                    self.recording_error = ''
                    self.dropped = 0
                    self.stop_event.clear()
                    self.running = True
                    self.channels = [dict(state='verbunden', bytes=0, error='', retries=0) for _ in range(2)]
                self.emit('-',kind='START',note='Empfang gestartet; Zeitstempel vom USB-Host')
                self.workers = [threading.Thread(target=self.read_loop,args=(i,p),daemon=True,name='serial-'+str(i)) for i,p in enumerate(opened)]
                for thread in self.workers:
                    thread.start()
            except Exception:
                for p in opened:
                    p.close()
                raise

    def open_port(self, config):
        if self.factory:
            return self.factory(config)
        serial = serial_module()
        p = serial.Serial(port=None, baudrate=config['baud'], bytesize=config['bits'],
                          parity=config['parity'], stopbits=config['stop'], timeout=.02,
                          xonxoff=False,rtscts=False,dsrdtr=False)
        p.dtr = False
        p.rts = False
        if hasattr(p,'exclusive'):
            p.exclusive = True
        p.port = config['device']
        try:
            p.open()
        except Exception:
            p.close()
            raise
        return p

    def read_loop(self, index, port):
        label = 'AB'[index]
        config = self.config
        buffer = bytearray()
        stamp = None
        last = time.monotonic()
        failures = 0
        try:
            while not self.stop_event.is_set():
                try:
                    if port is None:
                        if not config['reconnect'] or failures >= config['retries']:
                            break
                        if self.stop_event.wait(config['retry_seconds']):
                            break
                        failures += 1
                        with self.lock:
                            self.channels[index]['retries'] = failures
                        port = self.open_port(config['channels'][index])
                        self.emit(label,kind='GAP',note='USB wieder verbunden; Daten während Unterbrechung unbekannt')
                        with self.lock:
                            self.channels[index].update(state='verbunden',error='')
                    data = port.read(min(4096,max(1,port.in_waiting)))
                    now = time.monotonic()
                    if buffer and (now-last >= config['gap_ms']/1000 or len(buffer)+len(data)>4096):
                        self.emit(label,bytes(buffer),stamp=stamp); buffer.clear()
                    if data:
                        if not buffer:
                            stamp = (time.monotonic_ns(),time.time())
                        buffer.extend(data)
                        last = now
                        with self.lock:
                            self.channels[index]['bytes'] += len(data)
                    if len(buffer)>=4096:
                        self.emit(label,bytes(buffer),stamp=stamp); buffer.clear()
                except (OSError,ValueError) as error:
                    if buffer:
                        self.emit(label,bytes(buffer),stamp=stamp); buffer.clear()
                    self.emit(label,kind='GAP',note='Empfang unterbrochen; Verlustmenge unbekannt')
                    with self.lock:
                        self.channels[index].update(state='getrennt',error=str(error)[:160])
                    if port:
                        port.close()
                    port = None
        finally:
            if buffer:
                self.emit(label,bytes(buffer),stamp=stamp)
            if port:
                port.close()
            with self.lock:
                self.channels[index]['state'] = 'gestoppt'

    def write_loop(self):
        while not self.shutdown.is_set() or not self.pending.empty():
            try:
                first = self.pending.get(timeout=.1)
            except queue.Empty:
                continue
            batch = [first]
            for _ in range(63):
                try:
                    batch.append(self.pending.get_nowait())
                except queue.Empty:
                    break
            try:
                if self.db.stat().st_size >= self.MAX_BYTES or shutil.disk_usage(self.directory).free < 16*1024**2:
                    raise OSError('Aufnahmelimit oder SD-Reserve erreicht')
                with self.connect() as db:
                    for session,row in batch:
                        db.execute('INSERT INTO frames(session,seq,mono_ns,utc,channel,kind,data,note) VALUES(?,?,?,?,?,?,?,?)',
                                   (session,row['seq'],row['mono_ns'],row['utc'],row['channel'],row['kind'],bytes.fromhex(row['hex']),row['note']))
                    with self.lock:
                        if self.session:
                            db.execute('UPDATE sessions SET dropped=? WHERE id=?',(self.dropped,self.session))
            except (OSError,sqlite3.Error) as error:
                with self.lock:
                    self.recording_error = str(error)[:200]
                    self.dropped += len(batch)
            finally:
                for _ in batch:
                    self.pending.task_done()

    def stop(self):
        with self.control:
            self.stop_event.set()
            for thread in self.workers:
                thread.join(3)
            if any(thread.is_alive() for thread in self.workers):
                raise ValueError('Empfang wird noch beendet; erneut versuchen')
            if self.running:
                self.emit('-',kind='STOP',note='Empfang beendet')
            self.pending.join()
            with self.lock:
                session = self.session
                self.session = None
                self.running = False
            if session:
                with self.connect() as db:
                    db.execute('UPDATE sessions SET ended=?,dropped=? WHERE id=?',(time.time(),self.dropped,session))

    def recordings(self):
        with self.connect() as db:
            return [dict(id=r[0],created=r[1],ended=r[2],config=json.loads(r[3]),dropped=r[4])
                    for r in db.execute('SELECT id,created,ended,config,dropped FROM sessions ORDER BY created DESC LIMIT 200')]

    def recorded(self, session, after=0):
        with self.connect() as db:
            return [dict(id=r[0],seq=r[1],mono_ns=r[2],utc=r[3],channel=r[4],kind=r[5],hex=r[6].hex(' ').upper(),size=len(r[6]),note=r[7])
                    for r in db.execute('SELECT id,seq,mono_ns,utc,channel,kind,data,note FROM frames WHERE session=? AND id>? ORDER BY id LIMIT 200',(session,after))]

    def delete(self, session):
        with self.control:
            if self.running:
                raise ValueError('Erfassung vor dem Löschen beenden')
            with self.connect() as db:
                db.execute('DELETE FROM frames WHERE session=?',(session,))
                db.execute('DELETE FROM sessions WHERE id=?',(session,))
                db.commit()
                db.execute('VACUUM')

    def export(self, session, tsv=False):
        with self.connect() as db:
            boundary = db.execute('SELECT COALESCE(MAX(id),0) FROM frames WHERE session=?',(session,)).fetchone()[0]
        fields = ['sequence','host_monotonic_ns','host_utc_epoch','channel','kind','hex','note']
        stream = io.StringIO()
        writer = csv.writer(stream,delimiter='\t' if tsv else ',')
        writer.writerow(fields)
        yield stream.getvalue().encode('utf-8-sig')
        after = 0
        while True:
            rows = [r for r in self.recorded(session,after) if r['id'] <= boundary]
            if not rows:
                break
            for row in rows:
                stream.seek(0);stream.truncate()
                writer.writerow([row['seq'],row['mono_ns'],row['utc'],row['channel'],row['kind'],row['hex'],row['note']])
                yield stream.getvalue().encode('utf-8')
            after = rows[-1]['id']

    def close(self):
        self.stop()
        self.shutdown.set()
        self.writer.join(5)
