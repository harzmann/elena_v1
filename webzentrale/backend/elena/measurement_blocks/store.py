"""Copyright (c) 2026 Jörg Harzmann. Isolated PostgreSQL store for immutable measurement blocks."""
import hashlib
from datetime import datetime, timezone

from sqlalchemy import (BigInteger, CheckConstraint, Column, Index, Integer, LargeBinary, MetaData, String, Table,
                        delete, select, text)
from sqlalchemy.dialects.postgresql import insert

from .codec import BlockError, MAX_RECORDS, canonical, decode, encode, timestamp

SCHEMA = 'elena_block_prototype'
metadata = MetaData(schema=SCHEMA)
blocks = Table(
    'blocks', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('device_id', String(36), nullable=False),
    Column('min_us', BigInteger, nullable=False),
    Column('max_us', BigInteger, nullable=False),
    Column('records', Integer, nullable=False),
    Column('sha256', LargeBinary(32), nullable=False, unique=True),
    Column('data', LargeBinary, nullable=False),
    CheckConstraint('min_us <= max_us AND records > 0 AND records <= 8192'),
)
Index('ix_blocks_device_range', blocks.c.device_id, blocks.c.min_us, blocks.c.max_us)


class Conflict(BlockError):
    pass


class ScopeError(PermissionError):
    pass


def at_us(value):
    parsed = timestamp(value)
    if parsed is None:
        raise BlockError('An exact timezone-aware effective_at is required for range indexing')
    return parsed[0]


def identity(row):
    return row['device_id'], row['boot_id'], row['sequence']


class BlockStore:
    """Explicitly initialized test schema. Never creates or alters production tables.

    The authorization caller supplies device IDs resolved by the server's existing
    asset-rights checks, never directly from an untrusted request body.
    """
    def __init__(self, engine):
        if engine.dialect.name != 'postgresql':
            raise ValueError('The prototype measures real PostgreSQL storage, not SQLite')
        self.engine = engine
        with engine.connect() as db:
            name = db.scalar(text('SELECT current_database()'))
            if name not in {'elena_test', 'elena_block_prototype', 'elena_block_optimization', 'elena_capture_optimization'}:
                raise ValueError('Prototype requires a dedicated explicitly allowed test database')

    def initialize(self):
        with self.engine.begin() as db:
            db.execute(text('CREATE SCHEMA IF NOT EXISTS elena_block_prototype'))
            metadata.create_all(db)

    def restore_snapshot(self, records, *, allowed_devices, progress=None):
        """Restore into an EMPTY isolated store using a temporary identity ledger.

        The ledger is dropped at commit and is NOT part of the compact archive.
        It permits bounded-memory, linear-time validation of a read-only export.
        A failed import leaves the destination empty. Existing rows are untouched.
        """
        accepted = 0
        with self.engine.begin() as db:
            db.execute(text('SELECT pg_advisory_xact_lock(20871123401)'))
            if db.scalar(select(blocks.c.id).limit(1)) is not None:
                raise BlockError('Snapshot restore requires an empty destination')
            db.execute(text('''CREATE TEMP TABLE restore_identities (
                device_id text NOT NULL, boot_id text NOT NULL, sequence bigint NOT NULL,
                event_id text, comparison bytea NOT NULL, PRIMARY KEY(device_id,boot_id,sequence),
                UNIQUE(device_id,event_id)) ON COMMIT DROP'''))
            for batch in bounded_batches(records):
                device = batch[0]['device_id']
                self._allowed(device, allowed_devices)
                ledger = []
                for row in batch:
                    key = identity(row)
                    comparison = canonical({k: v for k, v in row.items() if k not in {'id', 'received_at'}})
                    ledger.append({'device': key[0], 'boot': key[1], 'sequence': key[2], 'event': row.get('event_id'),
                                   'comparison': hashlib.sha256(comparison).digest()})
                # Exported snapshots must be unique. Ambiguous source data fails
                # rather than silently deleting or choosing one of the values.
                db.execute(text('''INSERT INTO restore_identities VALUES
                    (:device,:boot,:sequence,:event,:comparison)'''), ledger)
                blob = encode(batch)
                if [canonical(x) for x in decode(blob)] != [canonical(x) for x in batch]:
                    raise BlockError('Snapshot block round-trip failed')
                times = [at_us(row['effective_at']) for row in batch]
                db.execute(insert(blocks).values(device_id=device, min_us=min(times), max_us=max(times), records=len(batch),
                                                sha256=hashlib.sha256(blob).digest(), data=blob))
                accepted += len(batch)
                if progress:
                    progress(accepted)
        return accepted

    def _allowed(self, device_id, allowed_devices):
        if device_id not in allowed_devices:
            raise ScopeError('Device not in server-resolved access scope')

    def append(self, device_id, records, *, allowed_devices):
        """Atomic verified append; replays are idempotent and conflicting identities fail.

        All historical blocks for the device participate in duplicate detection.
        This intentionally favors correctness over speed in the prototype; a
        compact boot/sequence directory is required before high-rate deployment.
        """
        self._allowed(device_id, allowed_devices)
        if not records or len(records) > MAX_RECORDS:
            raise BlockError('Invalid batch size')
        incoming, events = {}, {}
        for row in records:
            if row.get('device_id') != device_id or not isinstance(row.get('boot_id'), str) or type(row.get('sequence')) is not int:
                raise BlockError('Device/boot/sequence identity missing or inconsistent')
            at_us(row.get('effective_at'))
            key = identity(row)
            # Preserve the first receipt and server row ID on a replay. Never
            # trust a caller-supplied digest in place of comparing actual values.
            compare = canonical({k: v for k, v in row.items() if k not in {'id', 'received_at'}})
            if key in incoming and incoming[key][1] != compare:
                raise Conflict('Sequence reused with different content')
            event = row.get('event_id')
            if event and event in events and events[event] != (key, compare):
                raise Conflict('Event ID reused with different content')
            incoming.setdefault(key, (row, compare))
            if event:
                events[event] = (key, compare)
        with self.engine.begin() as db:
            db.execute(text('SELECT pg_advisory_xact_lock(20871123401)'))
            advisory = int.from_bytes(hashlib.sha256(device_id.encode()).digest()[:8], 'big', signed=True)
            db.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': advisory})
            for existing in db.execute(select(blocks.c.data, blocks.c.sha256).where(blocks.c.device_id == device_id).execution_options(yield_per=1)):
                blob = bytes(existing.data)
                if hashlib.sha256(blob).digest() != bytes(existing.sha256):
                    raise BlockError('Stored block checksum mismatch')
                for row in decode(blob):
                    key = identity(row)
                    old_compare = canonical({k: v for k, v in row.items() if k not in {'id', 'received_at'}})
                    if key in incoming:
                        if incoming[key][1] != old_compare:
                            raise Conflict('Historical sequence reused with different content')
                        del incoming[key]
                    event = row.get('event_id')
                    if event and event in events and events[event] != (key, old_compare):
                        raise Conflict('Historical event ID reused with different content')
            fresh = [value[0] for value in incoming.values()]
            if not fresh:
                return {'accepted': 0, 'duplicates': len(records)}
            blob = encode(fresh)
            # The transaction must never publish an unverified encoding.
            if [canonical(x) for x in decode(blob)] != [canonical(x) for x in fresh]:
                raise BlockError('Precommit round-trip failed')
            times = [at_us(row['effective_at']) for row in fresh]
            db.execute(insert(blocks).values(device_id=device_id, min_us=min(times), max_us=max(times), records=len(fresh),
                                             sha256=hashlib.sha256(blob).digest(), data=blob))
        return {'accepted': len(fresh), 'duplicates': len(records) - len(fresh)}

    def read(self, device_id, start, end, *, allowed_devices):
        self._allowed(device_id, allowed_devices)
        first, last = at_us(start), at_us(end)
        if first >= last:
            raise ValueError('Expected a non-empty half-open range')
        with self.engine.connect() as db:
            query = select(blocks.c.data, blocks.c.sha256).where(blocks.c.device_id == device_id,
                blocks.c.max_us >= first, blocks.c.min_us < last).order_by(blocks.c.min_us, blocks.c.id)
            for stored in db.execute(query.execution_options(yield_per=1)):
                blob = bytes(stored.data)
                if hashlib.sha256(blob).digest() != bytes(stored.sha256):
                    raise BlockError('Stored block checksum mismatch')
                for row in decode(blob):
                    if row.get('device_id') != device_id:
                        raise BlockError('Block device identity mismatch')
                    if first <= at_us(row['effective_at']) < last:
                        yield row

    def purge_expired(self, *, now=None, days=365):
        """Whole blocks only, at least 365 days from the trusted receipt time.

        At least 365 days are retained. Mixed-age blocks can live longer. Unknown
        measured_at values remain explicitly unknown, not invented timestamps.
        Raw clock faults/future point timestamps never extend TTL indefinitely;
        their original values and quality flags remain unchanged in the archive.
        """
        if days < 365:
            raise ValueError('Prototype retention cannot be shorter than 365 days')
        now = now or datetime.now(timezone.utc)
        cutoff = at_us(now.isoformat()) - days * 86_400_000_000
        removed = 0
        with self.engine.begin() as db:
            db.execute(text('SELECT pg_advisory_xact_lock(20871123401)'))
            # Published blocks are immutable; appended blocks are not touched.
            for stored in db.execute(select(blocks).where(blocks.c.max_us < cutoff).execution_options(yield_per=1)):
                blob = bytes(stored.data)
                if hashlib.sha256(blob).digest() != bytes(stored.sha256):
                    raise BlockError('Cannot expire a corrupt block')
                rows = decode(blob)
                # Received_at comes from the server-validated source snapshot.
                # Diagnostic variants without transport times use effective_at.
                anchors = [at_us(row.get('received_at') or row['effective_at']) for row in rows]
                if max(anchors) >= cutoff:
                    continue
                db.execute(delete(blocks).where(blocks.c.id == stored.id))
                removed += 1
        return removed

    def physical_size(self):
        with self.engine.connect() as db:
            row = db.execute(text("""SELECT pg_total_relation_size('elena_block_prototype.blocks') AS total_bytes,
                pg_table_size('elena_block_prototype.blocks') AS table_and_toast_bytes,
                pg_indexes_size('elena_block_prototype.blocks') AS index_bytes,
                coalesce(sum(octet_length(data)),0) AS compressed_bytes, count(*) AS block_count,
                coalesce(sum(records),0) AS record_count FROM elena_block_prototype.blocks""")).mappings().one()
            return {key: int(value) for key, value in row.items()}


def bounded_batches(records, *, max_records=4096, max_bytes=8 * 1024 * 1024):
    """Flush on device/day changes and on a hard input-size/row boundary."""
    if not 1 <= max_records <= MAX_RECORDS or not 1 <= max_bytes <= 8 * 1024 * 1024:
        raise ValueError('Batch limits exceed the prototype working set')
    batch, size, group = [], 0, None
    for row in records:
        key = (row['device_id'], at_us(row['effective_at']) // 86_400_000_000)
        item_size = len(canonical(row)) + 1
        if item_size > max_bytes:
            raise BlockError('One record exceeds the input budget')
        if batch and (key != group or len(batch) >= max_records or size + item_size > max_bytes):
            yield batch
            batch, size = [], 0
        group = key
        batch.append(row)
        size += item_size
    if batch:
        yield batch
