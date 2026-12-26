"""Copyright (c) 2026 Jörg Harzmann. Versioned, bounded, lossless measurement blocks."""
import hashlib
import json
import math
import re
import struct
import uuid
from datetime import datetime, timedelta, timezone

import zstandard as zstd

MAGIC = b'ELENAMB1'
MAX_RECORDS = 8192
MAX_RAW_BYTES = 64 * 1024 * 1024
MAX_COLUMNS = 256
MISSING = object()
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
ISO = re.compile(r'\d{4}-\d\d-\d\d([T ])\d\d:\d\d:\d\d(\.\d{1,6})?(Z|[+-]\d\d:\d\d)\Z')
UUID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\Z')


class BlockError(ValueError):
    pass


def validate_json(value, depth=0):
    if depth > 32:
        raise BlockError('JSON nesting exceeds prototype budget')
    kind = type(value)
    if value is None or kind in {str, bool, int}:
        return
    if kind is float and math.isfinite(value):
        return
    if kind is list:
        for item in value:
            validate_json(item, depth + 1)
        return
    if kind is dict and all(type(key) is str for key in value):
        for item in value.values():
            validate_json(item, depth + 1)
        return
    raise BlockError('Only exact native JSON types with finite numbers are accepted')


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def record_digest(records):
    h = hashlib.sha256()
    for row in records:
        h.update(canonical(row) + b'\n')
    return h.hexdigest()


def typed_token(value):
    """Fast, unambiguous type-preserving column identity, including signed zero."""
    if value is MISSING:
        return b'!'
    if value is None:
        return b'N'
    if type(value) is bool:
        return b'T' if value else b'F'
    if type(value) is int:
        return b'i' + str(value).encode('ascii') + b'\n'
    if type(value) is float:
        return b'd' + struct.pack('<d', value)
    if isinstance(value, str):
        raw = value.encode('utf-8')
        return b's' + struct.pack('<I', len(raw)) + raw
    return b'j' + canonical(value) + b'\n'


def flatten(value, prefix=()):
    result = {}
    for key, item in value.items():
        if not isinstance(key, str):
            raise BlockError('JSON object keys must be strings')
        path = prefix + (key,)
        if isinstance(item, dict) and item:
            result.update(flatten(item, path))
        else:
            result[path] = item
    return result


def put(row, path, value):
    for key in path[:-1]:
        row = row.setdefault(key, {})
    row[path[-1]] = value


def uint(value):
    result = bytearray()
    while value > 127:
        result.append((value & 127) | 128)
        value >>= 7
    result.append(value)
    return result


class Cursor:
    def __init__(self, value):
        self.value, self.at = value, 0

    def take(self, count):
        end = self.at + count
        if count < 0 or end > len(self.value):
            raise BlockError('Truncated block')
        value, self.at = self.value[self.at:end], end
        return value

    def uint(self):
        result = shift = 0
        for _ in range(1024):
            value = self.take(1)[0]
            result |= (value & 127) << shift
            if value < 128:
                return result
            shift += 7
        raise BlockError('Oversized integer')


def integers(values):
    result, previous = bytearray(), 0
    for value in values:
        delta = value - previous
        result.extend(uint(delta * 2 if delta >= 0 else -delta * 2 - 1))
        previous = value
    return bytes(result)


def read_integers(cursor, count):
    result, previous = [], 0
    for _ in range(count):
        delta = cursor.uint()
        previous += delta // 2 if delta % 2 == 0 else -(delta // 2) - 1
        result.append(previous)
    return result


def strings(values):
    result = bytearray()
    for value in values:
        raw = value.encode('utf-8')
        result.extend(uint(len(raw)))
        result.extend(raw)
    return bytes(result)


def read_strings(cursor, count):
    return [cursor.take(cursor.uint()).decode('utf-8') for _ in range(count)]


def timestamp(value):
    match = ISO.fullmatch(value) if isinstance(value, str) else None
    if not match:
        return None
    try:
        dt = datetime.fromisoformat(value)
        delta = dt - EPOCH
        microseconds = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
        return microseconds, [match[1], len(match[2]) - 1 if match[2] else 0, match[3]]
    except ValueError:
        return None


def format_time(microseconds, form):
    suffix = form[2]
    offset = timedelta() if suffix == 'Z' else timedelta(hours=int(suffix[1:3]), minutes=int(suffix[4:6])) * (-1 if suffix[0] == '-' else 1)
    value = EPOCH + timedelta(microseconds=microseconds) + offset
    text = f'{value.year:04d}-{value.month:02d}-{value.day:02d}{form[0]}{value.hour:02d}:{value.minute:02d}:{value.second:02d}'
    return text + ('.' + f'{value.microsecond:06d}'[:form[1]] if form[1] else '') + suffix


def encode(records, *, version=3):
    """All supplied fields are retained. The caller must bound the input batch."""
    if version in {2, 3}:
        from .predictive import encode_predictive
        return encode_predictive(records, version=version)
    if version != 1:
        raise BlockError('Unsupported requested block version')
    if not records or len(records) > MAX_RECORDS or any(not isinstance(x, dict) for x in records):
        raise BlockError('Expected 1..8192 JSON objects')
    for row in records:
        validate_json(row)
    original_size = sum(len(canonical(x)) + 1 for x in records)
    if original_size > MAX_RAW_BYTES:
        raise BlockError('Block exceeds uncompressed input budget')
    flat = [flatten(x) for x in records]
    bases = []
    for row in records:
        base = next((t[0] for k in ('measured_at', 'effective_at', 'received_at') if (t := timestamp(row.get(k))) is not None), 0)
        bases.append(base)
    body = bytearray(integers(bases))
    layout, seen = [], {}
    paths = sorted(set().union(*(row.keys() for row in flat)))
    if len(paths) > MAX_COLUMNS or any(len(path) > 16 for path in paths):
        raise BlockError('Schema exceeds prototype column/depth budget')
    for path in paths:
        values = [row.get(path, MISSING) for row in flat]
        # Presence and JSON types are part of the alias fingerprint.
        tokens = [typed_token(v) for v in values]
        fingerprint = hashlib.sha256(b''.join(tokens)).digest()
        if fingerprint in seen:
            layout.append({'path': path, 'alias': seen[fingerprint]})
            continue
        seen[fingerprint] = len(layout)
        descriptor = {'path': path}
        states = bytes(0 if v is MISSING else 1 if v is None else 2 for v in values)
        descriptor['states'] = len(states)
        body.extend(states)
        positions = [i for i, v in enumerate(values) if v is not MISSING and v is not None]
        valid = [values[i] for i in positions]
        kinds = {type(v) for v in valid}
        data = b''
        if not valid:
            descriptor['kind'] = 'empty'
        elif all(tokens[i] == tokens[positions[0]] for i in positions):
            descriptor.update(kind='constant', value=valid[0])
        elif kinds == {int}:
            descriptor['kind'], data = 'integer', integers(valid)
        elif kinds == {bool}:
            descriptor['kind'], data = 'bool', bytes(valid)
        elif kinds == {float}:
            if not all(math.isfinite(v) for v in valid):
                raise BlockError('Non-finite JSON number')
            descriptor['kind'], data = 'float64', b''.join(struct.pack('<d', v) for v in valid)
        elif kinds == {str} and all(UUID.fullmatch(v) for v in valid):
            descriptor['kind'], data = 'uuid', b''.join(uuid.UUID(v).bytes for v in valid)
        elif kinds == {str} and all(timestamp(v) is not None for v in valid):
            times = [timestamp(v) for v in valid]
            forms = []
            codes = []
            for _, form in times:
                if form not in forms:
                    forms.append(form)
                codes.append(forms.index(form))
            descriptor.update(kind='timestamp', forms=forms)
            data = integers([t[0] - bases[i] for t, i in zip(times, positions, strict=True)]) + integers(codes)
        else:
            descriptor['kind'] = 'string' if kinds == {str} else 'json'
            data = strings(valid if kinds == {str} else [canonical(v).decode('utf-8') for v in valid])
        descriptor['bytes'] = len(data)
        body.extend(data)
        layout.append(descriptor)
    header = canonical({'version': 1, 'records': len(records), 'original_bytes': original_size, 'sha256': record_digest(records), 'layout': layout})
    raw = struct.pack('<I', len(header)) + header + body
    if len(raw) > MAX_RAW_BYTES:
        raise BlockError('Encoded working set exceeds block budget')
    return MAGIC + zstd.ZstdCompressor(level=9, write_checksum=True).compress(raw)


def decode(blob):
    if blob.startswith((b'ELENAMB2', b'ELENAMB3')):
        from .predictive import decode_predictive
        return decode_predictive(blob)
    try:
        if not blob.startswith(MAGIC) or len(blob) > MAX_RAW_BYTES:
            raise BlockError('Unknown or oversized block')
        size = zstd.frame_content_size(blob[len(MAGIC):])
        if size < 0 or size > MAX_RAW_BYTES:
            raise BlockError('Decompressed block exceeds budget')
        raw = zstd.ZstdDecompressor(max_window_size=MAX_RAW_BYTES // 1024).decompress(blob[len(MAGIC):], max_output_size=MAX_RAW_BYTES, allow_extra_data=False)
        cursor = Cursor(raw)
        header = json.loads(cursor.take(struct.unpack('<I', cursor.take(4))[0]))
        count = header['records']
        if header['version'] != 1 or not 1 <= count <= MAX_RECORDS or len(header['layout']) > MAX_COLUMNS:
            raise BlockError('Unsupported block version or row count')
        if type(header['original_bytes']) is not int or not count * 2 <= header['original_bytes'] <= MAX_RAW_BYTES:
            raise BlockError('Invalid expanded input-size budget')
        bases = read_integers(cursor, count)
        columns, rows = [], [{} for _ in range(count)]
        expanded_values = 0
        for column in header['layout']:
            if not 1 <= len(column['path']) <= 16 or not all(isinstance(k, str) for k in column['path']):
                raise BlockError('Invalid column path')
            if 'alias' in column:
                if not 0 <= column['alias'] < len(columns):
                    raise BlockError('Invalid column alias')
                values = columns[column['alias']]
            else:
                states = cursor.take(column['states'])
                if len(states) != count or any(x > 2 for x in states):
                    raise BlockError('Invalid presence map')
                positions = [i for i, x in enumerate(states) if x == 2]
                part = Cursor(cursor.take(column['bytes']))
                kind = column['kind']
                n = len(positions)
                if kind == 'constant':
                    valid = [column['value']] * n
                elif kind == 'integer':
                    valid = read_integers(part, n)
                elif kind == 'bool':
                    valid = [bool(x) for x in part.take(n)]
                elif kind == 'float64':
                    valid = [struct.unpack('<d', part.take(8))[0] for _ in range(n)]
                elif kind == 'uuid':
                    valid = [str(uuid.UUID(bytes=part.take(16))) for _ in range(n)]
                elif kind == 'timestamp':
                    offsets, codes = read_integers(part, n), read_integers(part, n)
                    valid = [format_time(offset + bases[i], column['forms'][code]) for offset, i, code in zip(offsets, positions, codes, strict=True)]
                elif kind in {'string', 'json'}:
                    valid = read_strings(part, n)
                    if kind == 'json':
                        valid = [json.loads(v) for v in valid]
                elif kind == 'empty':
                    valid = []
                else:
                    raise BlockError('Unknown column codec')
                if part.at != len(part.value):
                    raise BlockError('Trailing column bytes')
                iterator = iter(valid)
                values = [MISSING if state == 0 else None if state == 1 else next(iterator) for state in states]
            columns.append(values)
            # Aliases/constants can expand far beyond the compressed frame.
            # Charge their full value size before copying any output containers.
            for value in values:
                if value is not MISSING:
                    expanded_values += len(canonical(value))
                    if expanded_values > header['original_bytes']:
                        raise BlockError('Expanded values exceed original input budget')
            for row, value in zip(rows, values, strict=True):
                if value is not MISSING:
                    # Copy JSON containers so aliases never share mutable output values.
                    put(row, column['path'], json.loads(canonical(value)) if isinstance(value, (dict, list)) else value)
        if cursor.at != len(raw) or record_digest(rows) != header['sha256']:
            raise BlockError('Block content verification failed')
        return rows
    except BlockError:
        raise
    except (ValueError, KeyError, IndexError, TypeError, StopIteration, OverflowError, RecursionError, zstd.ZstdError, struct.error) as error:
        raise BlockError('Invalid measurement block') from error
