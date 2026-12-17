"""Copyright (c) 2026 Jörg Harzmann. Bounded durable ELENA outbox and local history."""
import json
import os
import sqlite3
import threading
import time
import zlib


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def stored_payload(text):
    """Lossless disk encoding; wire JSON and logical capacity accounting stay unchanged."""
    raw = text.encode('utf-8')
    packed = b'ELZ1' + zlib.compress(raw, 1)
    return packed if len(packed) < len(raw) else text


def wire_payload(value):
    # Existing TEXT rows and new compressed BLOB rows can coexist without rewriting
    # the pending queue. A replay sends precisely the original UTF-8 JSON.
    if isinstance(value, bytes):
        if not value.startswith(b'ELZ1'):
            raise ValueError('Unbekanntes Journalformat')
        return zlib.decompress(value[4:]).decode('utf-8')
    return value


class Journal:
    def __init__(self, path, max_bytes=32 * 1024**2, max_records=65536, history_bytes=16 * 1024**2):
        self.path = str(path)
        self.lock = threading.RLock()
        self.max_bytes, self.max_records, self.history_bytes = max_bytes, max_records, history_bytes
        self.db = sqlite3.connect(self.path, check_same_thread=False, timeout=5)
        self.db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=FULL;
        PRAGMA wal_autocheckpoint=0;
        PRAGMA journal_size_limit=8388608;
        PRAGMA cache_size=-16384;
        PRAGMA cache_spill=OFF;
        CREATE TABLE IF NOT EXISTS outbox (
          id INTEGER PRIMARY KEY AUTOINCREMENT, lift INTEGER NOT NULL, device TEXT NOT NULL,
          created REAL NOT NULL, payload TEXT NOT NULL, bytes INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS outbox_device ON outbox(device,id);
        CREATE INDEX IF NOT EXISTS outbox_lift ON outbox(lift);
        CREATE TABLE IF NOT EXISTS history (
          id INTEGER PRIMARY KEY, lift INTEGER NOT NULL, kind TEXT NOT NULL,
          created REAL NOT NULL, payload TEXT NOT NULL, bytes INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS rejected (
          id INTEGER PRIMARY KEY AUTOINCREMENT, lift INTEGER NOT NULL, device TEXT NOT NULL,
          created REAL NOT NULL, payload TEXT NOT NULL, reason TEXT NOT NULL);
        INSERT OR IGNORE INTO counters SELECT '__outbox_count',count(*) FROM outbox;
        INSERT OR IGNORE INTO counters SELECT '__outbox_bytes',coalesce(sum(bytes),0) FROM outbox;
        INSERT OR IGNORE INTO counters SELECT '__history_bytes',coalesce(sum(bytes),0) FROM history;
        CREATE TRIGGER IF NOT EXISTS outbox_added AFTER INSERT ON outbox BEGIN
          UPDATE counters SET value=value+1 WHERE name='__outbox_count';
          UPDATE counters SET value=value+new.bytes WHERE name='__outbox_bytes';
        END;
        CREATE TRIGGER IF NOT EXISTS outbox_removed AFTER DELETE ON outbox BEGIN
          UPDATE counters SET value=value-1 WHERE name='__outbox_count';
          UPDATE counters SET value=value-old.bytes WHERE name='__outbox_bytes';
        END;
        CREATE TRIGGER IF NOT EXISTS history_added AFTER INSERT ON history BEGIN
          UPDATE counters SET value=value+new.bytes WHERE name='__history_bytes';
        END;
        CREATE TRIGGER IF NOT EXISTS history_removed AFTER DELETE ON history BEGIN
          UPDATE counters SET value=value-old.bytes WHERE name='__history_bytes';
        END;
        """)
        self.db.commit()
        self.read_lock = threading.Lock()
        self.read_db = sqlite3.connect(self.path, check_same_thread=False, timeout=1)
        self.read_db.execute("PRAGMA query_only=ON")
        self.read_db.execute("PRAGMA cache_size=-8192")
        self.checkpoint_stop = threading.Event()
        self.checkpoint_diagnostics = {}
        self.checkpoint_thread = threading.Thread(target=self.checkpoint_worker,
                                                   name="journal-checkpoint", daemon=True)
        self.checkpoint_thread.start()

    def counter(self, name):
        row = self.db.execute("SELECT value FROM counters WHERE name=?", (name,)).fetchone()
        return row[0] if row else 0

    def increment(self, name, amount=1):
        self.db.execute("INSERT INTO counters VALUES (?,?) ON CONFLICT(name) DO UPDATE SET value=value+excluded.value", (name, amount))

    def store(self, records, acknowledged=()):
        """One short FULL transaction per batch; telemetry IDs remain byte-for-byte unchanged."""
        with self.lock, self.db:
            self._acknowledge_rows(list(acknowledged))
            for record in records:
                kind, lift, device, value = record
                data = compact(value)
                size = len(data.encode("utf-8"))
                encoded = stored_payload(data)
                now = time.time()
                self.db.execute("INSERT INTO history(lift,kind,created,payload,bytes) VALUES(?,?,?,?,?)", (lift, kind, now, encoded, size))
                if kind == "telemetry" and device:
                    self.db.execute("INSERT INTO outbox(lift,device,created,payload,bytes) VALUES(?,?,?,?,?)", (lift, device, now, encoded, size))
            count, size = self.counter("__outbox_count"), self.counter("__outbox_bytes")
            while count > self.max_records or size > self.max_bytes:
                row = self.db.execute("SELECT id,lift,bytes FROM outbox ORDER BY id LIMIT 1").fetchone()
                self.db.execute("DELETE FROM outbox WHERE id=?", (row[0],))
                self.increment("dropped")
                self.increment("dropped_" + str(row[1]))
                count, size = count - 1, size - row[2]
            size = self.counter("__history_bytes")
            while size > self.history_bytes:
                rows = self.db.execute("SELECT id,bytes FROM history ORDER BY id LIMIT 128").fetchall()
                self.db.execute("DELETE FROM history WHERE id<=?", (rows[-1][0],))
                size -= sum(row[1] for row in rows)

    def heads(self, devices=None):
        with self.read_lock:
            if devices is not None:
                # Direct index seeks: four workers must not repeatedly scan the
                # complete device index while a large backlog is being drained.
                rows = [self.read_db.execute("SELECT id,lift,device,payload FROM outbox WHERE device=? ORDER BY id LIMIT 1",
                                        (device,)).fetchone() for device in set(devices) if device]
                rows = sorted((row for row in rows if row), key=lambda row: row[0])
            else:
                rows = self.read_db.execute("SELECT id,lift,device,payload FROM outbox WHERE id IN (SELECT min(id) FROM outbox GROUP BY device) ORDER BY id").fetchall()
            return [(*row[:3], wire_payload(row[3])) for row in rows]

    def batch(self, device, limit=64, max_bytes=256 * 1024):
        """Oldest bounded prefix for one credential, without scanning other payloads."""
        with self.read_lock:
            rows, size = [], 0
            for row in self.read_db.execute(
                    "SELECT id,lift,device,payload,bytes FROM outbox WHERE device=? ORDER BY id LIMIT ?",
                    (device, min(64, max(1, limit)))):
                if rows and size + row[4] > max_bytes:
                    break
                rows.append((*row[:3], wire_payload(row[3])))
                size += row[4]
            return rows

    def acknowledge(self, row_id):
        self.acknowledge_many([row_id])

    def acknowledge_many(self, row_ids):
        with self.lock, self.db:
            self._acknowledge_rows(row_ids)

    def _acknowledge_rows(self, row_ids):
        deleted = 0
        for start in range(0, len(row_ids), 256):
            chunk = row_ids[start:start + 256]
            deleted += self.db.execute("DELETE FROM outbox WHERE id IN (" + ",".join("?" for _ in chunk) + ")", chunk).rowcount
        if deleted:
            self.increment("acknowledged", deleted)

    def drop_counts(self):
        # Writer diagnostics must not queue behind a CSV/status/packet reader.
        with self.lock:
            counters = dict(self.db.execute("SELECT name,value FROM counters WHERE name LIKE 'dropped_%'"))
            return [counters.get("dropped_" + str(i), 0) for i in range(16)]

    def note_ram_losses(self, values):
        if not any(values):
            return
        with self.lock, self.db:
            for i, value in enumerate(values):
                if value > self.counter("ram_dropped_" + str(i)):
                    self.db.execute("INSERT INTO counters VALUES (?,?) ON CONFLICT(name) DO UPDATE SET value=max(value,excluded.value)", ("ram_dropped_" + str(i), value))

    def pending(self, lift):
        with self.lock:
            return self.db.execute("SELECT (SELECT count(*) FROM outbox WHERE lift=?)+(SELECT count(*) FROM rejected WHERE lift=?)", (lift,lift)).fetchone()[0]

    def reject(self,row_id,reason):
        with self.lock,self.db:
            if self.db.execute('SELECT count(*) FROM rejected').fetchone()[0]>=1024:return False
            row=self.db.execute('SELECT lift,device,created,payload FROM outbox WHERE id=?',(row_id,)).fetchone()
            if not row:return False
            size=sum(len(wire_payload(r[0]).encode('utf-8')) for r in self.db.execute('SELECT payload FROM rejected'))
            if size+len(wire_payload(row[3]).encode('utf-8'))>self.history_bytes:return False
            self.db.execute('INSERT INTO rejected(lift,device,created,payload,reason) VALUES(?,?,?,?,?)',(*row,reason))
            self.db.execute('DELETE FROM outbox WHERE id=?',(row_id,))
            return True

    def retry_rejected(self,lift):
        with self.lock,self.db:
            rows=self.db.execute('SELECT id,device,created,payload FROM rejected WHERE lift=? ORDER BY id',(lift,)).fetchall()
            for row_id,device,created,payload in rows:
                size=len(wire_payload(payload).encode('utf-8'))
                if self.counter('__outbox_count')>=self.max_records or self.counter('__outbox_bytes')+size>self.max_bytes:break
                self.db.execute('INSERT INTO outbox(lift,device,created,payload,bytes) VALUES(?,?,?,?,?)',(lift,device,created,payload,size))
                self.db.execute('DELETE FROM rejected WHERE id=?',(row_id,))

    def stats(self):
        # A committed WAL snapshot stays responsive even during a slow FULL write.
        # Fetch counters once, instead of issuing dozens of statements per poll.
        with self.read_lock:
            db = self.read_db
            db.execute("BEGIN")
            try:
                counters = dict(db.execute("SELECT name,value FROM counters"))
                row = db.execute("SELECT created FROM outbox ORDER BY id LIMIT 1").fetchone()
                oldest = row[0] if row else None
                return {"pending": counters["__outbox_count"], "bytes": counters["__outbox_bytes"],
                        "max_bytes": self.max_bytes, "max_records": self.max_records,
                        "rejected": db.execute('SELECT count(*) FROM rejected').fetchone()[0],
                        "rejected_by_lift": dict(db.execute('SELECT lift,count(*) FROM rejected GROUP BY lift')),
                        "oldest_age_s": max(0, time.time() - oldest) if oldest else 0,
                        "dropped": counters.get("dropped", 0), "acknowledged": counters.get("acknowledged", 0),
                        "ram_dropped_by_lift": {i: counters.get("ram_dropped_" + str(i), 0) for i in range(16)},
                        "by_lift": dict(db.execute("SELECT lift,count(*) FROM outbox GROUP BY lift")),
                        "dropped_by_lift": {i: counters.get("dropped_" + str(i), 0) for i in range(16)}}
            finally:
                db.rollback()

    def export(self, lift, kind):
        # A separate read snapshot never holds the writer lock while a browser downloads.
        db = sqlite3.connect(self.path, timeout=5)
        try:
            cursor = db.execute("SELECT created,payload FROM history WHERE lift=? AND kind=? ORDER BY id", (lift, kind))
            for created, payload in cursor:
                yield created, json.loads(wire_payload(payload))
        finally:
            db.close()

    def checkpoint(self):
        # Background maintenance owns the bounded restart window.
        pass

    def checkpoint_worker(self):
        db = sqlite3.connect(self.path, timeout=0)
        try:
            db.execute("PRAGMA busy_timeout=0")
            while not self.checkpoint_stop.wait(2):
                try:
                    size = os.path.getsize(self.path + '-wal')
                    self.checkpoint_diagnostics['wal_bytes'] = size
                    if size < 4 * 1024 * 1024:
                        continue
                    # PASSIVE with uninterrupted writers can copy forever without
                    # allowing WAL reuse. Briefly quiesce our writer/read snapshots;
                    # TRUNCATE then makes the physical journal reusable as well.
                    # External CSV readers cause SQLITE_BUSY, never a forced reset.
                    with self.lock, self.read_lock:
                        started = time.monotonic()
                        self.checkpoint_diagnostics.update(phase='Checkpoint', since=time.time())
                        result = db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                        self.checkpoint_diagnostics.update(phase='wartet', busy=result[0],
                            duration_ms=round((time.monotonic()-started)*1000, 1),
                            wal_bytes=os.path.getsize(self.path + '-wal'))
                except sqlite3.OperationalError:
                    # A foreign reader or maintenance connection may defer reuse.
                    continue
        finally:
            db.close()

    def close(self):
        self.checkpoint_stop.set()
        self.checkpoint_thread.join(timeout=60)
        if self.checkpoint_thread.is_alive():
            raise RuntimeError("Journal-Checkpoint beendet sich nicht")
        with self.read_lock:
            self.read_db.close()
        with self.lock:
            self.db.close()
