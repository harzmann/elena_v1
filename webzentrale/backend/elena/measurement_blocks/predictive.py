"""Copyright (c) 2026 Jörg Harzmann. Exact cross-point and byte-plane block encoding.

Version two reconstructs the complete legacy representation before its verified
reader is used. Predictors are reversible integer arithmetic, never resampling.
"""
import json
import lzma
import struct

import numpy as np
import zstandard as zstd

from . import codec as old

MAGIC = b'ELENAMB2'
AGE_MAGIC = b'ELENAMB3'
LZMA_FILTERS = [{'id': lzma.FILTER_LZMA2, 'dict_size': 1024 * 1024, 'lc': 0, 'lp': 0, 'pb': 0}]
def COMPRESS(value):
    return zstd.ZstdCompressor(level=9, write_checksum=True).compress(value)


def inflate(value):
    size = zstd.frame_content_size(value)
    if not 0 <= size <= old.MAX_RAW_BYTES:
        raise old.BlockError('Predictive stream exceeds decode budget')
    return zstd.ZstdDecompressor(max_window_size=old.MAX_RAW_BYTES // 1024).decompress(
        value, max_output_size=old.MAX_RAW_BYTES, allow_extra_data=False)


def packed(values):
    """Select an actually measured exact representation, including metadata cost."""
    if not values or all(v == values[0] for v in values):
        return {'codec': 'constant', 'value': values[0] if values else 0}, b''
    raw_varint = old.integers(values)
    variants = [({'codec': 'varint'}, COMPRESS(raw_varint), raw_varint)]
    if all(-(2**63) <= v < 2**63 for v in values):
        array = np.asarray(values, dtype='<i8')
        for order in range(3):
            if order:
                array = np.diff(array, prepend=np.int64(0))
            raw = array.astype('<i8', copy=False).view(np.uint8).reshape(-1, 8).T.copy().tobytes()
            variants.append(({'codec': 'planes', 'order': order}, COMPRESS(raw), raw))
    best = min(variants, key=lambda x: len(x[1]) + len(old.canonical(x[0])))
    candidates = [(best[0], best[1])]
    for spec, _, raw in [best, variants[0]]:
        candidate = {**spec, 'entropy': 'lzma2', 'raw_bytes': len(raw)}
        candidates.append((candidate, lzma.compress(raw, format=lzma.FORMAT_RAW, filters=LZMA_FILTERS)))
    return min(candidates, key=lambda x: len(x[1]) + len(old.canonical(x[0])))


def unpacked(spec, data, count):
    if spec['codec'] == 'constant':
        if data:
            raise old.BlockError('Constant stream has trailing bytes')
        return [spec['value']] * count
    if spec.get('entropy') == 'lzma2':
        size = spec['raw_bytes']
        if not 0 <= size <= old.MAX_RAW_BYTES:
            raise old.BlockError('Oversized LZMA stream')
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=LZMA_FILTERS)
        raw = decoder.decompress(data, max_length=size + 1)
        if len(raw) != size or not decoder.eof or decoder.unused_data:
            raise old.BlockError('Truncated or oversized LZMA stream')
    elif 'entropy' not in spec:
        raw = inflate(data)
    else:
        raise old.BlockError('Unknown entropy codec')
    if spec['codec'] == 'varint':
        cursor = old.Cursor(raw)
        values = old.read_integers(cursor, count)
        if cursor.at != len(raw):
            raise old.BlockError('Trailing integer bytes')
        return values
    if spec['codec'] != 'planes' or spec['order'] not in {0, 1, 2} or len(raw) != count * 8:
        raise old.BlockError('Invalid integer plane stream')
    array = np.frombuffer(raw, dtype=np.uint8).reshape(8, count).T.copy().reshape(-1).view('<i8')
    # Signed int64 arithmetic deliberately wraps; cumulative sums reverse the
    # same modulo-2**64 differences exactly, including min/max-int crossings.
    for _ in range(spec['order']):
        array = np.cumsum(array, dtype=np.int64)
    return array.tolist()


def vector(values, positions, count):
    result = [None] * count
    for i, value in zip(positions, values, strict=True):
        result[i] = value
    return result


def constants(header, states):
    vectors = {}
    for i, item in enumerate(header['layout']):
        if 'alias' in item:
            continue
        if item['kind'] == 'constant' and type(item['value']) is int:
            vectors[i] = [item['value'] if s == 2 else None for s in states[i]]
    return vectors


def resolve(header, index):
    visited = set()
    while 'alias' in header['layout'][index]:
        if index in visited:
            raise old.BlockError('Cyclic column alias')
        visited.add(index)
        index = header['layout'][index]['alias']
    return index


def age_column(header, index, by_path):
    path = tuple(header['layout'][index]['path'])
    if len(path) >= 2 and path[-1] == 'observed_at':
        found = by_path.get(path[:-1] + ('age_ms',))
        return resolve(header, found) if found is not None else None
    return None


def age_order(numbers, header, states, constants_by_column, bases):
    """Bounded graph of exact age/clock residuals; estimates only choose a model.

    Actual streams still use packed() and carry every residual. No missing value
    or null is replaced in the archive by its temporary predictor fallback zero.
    """
    ages = {i: vector(values, [p for p, s in enumerate(states[i]) if s == 2], len(bases))
            for i, values in numbers.items() if header['layout'][i]['path'][-1] == 'age_ms'}
    done = {i for i in constants_by_column if header['layout'][i]['path'][-1] == 'age_ms'}
    values_by_column = {**constants_by_column, **ages}
    weights = {}
    def estimate(values):
        if not values or all(v == values[0] for v in values):
            return 8
        if all(-(2**63) <= v < 2**63 for v in values):
            array = np.asarray(values, dtype='<i8')
            raw = np.diff(array, prepend=np.int64(0)).view(np.uint8).reshape(-1, 8).T.copy().tobytes()
            return len(COMPRESS(raw))
        return len(COMPRESS(old.integers(values)))
    for index in ages:
        positions = [p for p, s in enumerate(states[index]) if s == 2]
        values = numbers[index]
        refs = [({'kind': 'zero'}, [0] * len(values)),
                ({'kind': 'base_ms'}, [bases[p] // 1000 for p in positions])]
        for ref in ages.keys() | done:
            if ref != index:
                refs.append(({'kind': 'column', 'index': ref}, [values_by_column[ref][p] or 0 for p in positions]))
        weights[index] = sorted((estimate([a-b for a,b in zip(values, values_ref, strict=True)]),
                                 old.canonical(pred), pred) for pred, values_ref in refs)
    ordered = []
    while ages.keys() - done:
        eligible = {i: [entry for entry in options if entry[2]['kind'] != 'column' or entry[2]['index'] in done]
                    for i, options in weights.items() if i not in done}
        index = min(eligible, key=lambda i: (eligible[i][0][0], i))
        # Include two inexpensive models plus old zero/first/previous references
        # in the final measured selection, without quadratic LZMA working sets.
        ordered.append((index, [entry[2] for entry in eligible[index][:2]]))
        done.add(index)
    return ordered


def encode_predictive(records, *, prefer_smallest=True, version=2):
    if version not in {2, 3}:
        raise old.BlockError('Unsupported predictive writer version')
    legacy = old.encode(records, version=1)
    cursor = old.Cursor(inflate(legacy[len(old.MAGIC):]))
    header = json.loads(cursor.take(struct.unpack('<I', cursor.take(4))[0]))
    count = header['records']
    bases = old.read_integers(cursor, count)
    states, opaque, numbers, times = {}, bytearray(), {}, {}
    for index, item in enumerate(header['layout']):
        if 'alias' in item:
            continue
        states[index] = cursor.take(item['states'])
        positions = [i for i, state in enumerate(states[index]) if state == 2]
        data = cursor.take(item['bytes'])
        part = old.Cursor(data)
        if item['kind'] == 'integer':
            numbers[index] = old.read_integers(part, len(positions))
        elif item['kind'] == 'timestamp':
            offsets = old.read_integers(part, len(positions))
            codes = old.read_integers(part, len(positions))
            times[index] = ([v + bases[i] for v, i in zip(offsets, positions, strict=True)], codes)
        else:
            opaque.extend(data)
    if cursor.at != len(cursor.value):
        raise old.BlockError('Legacy encoder produced trailing bytes')
    by_path = {tuple(v['path']): i for i, v in enumerate(header['layout'])}
    vectors = constants(header, states)
    streams = []
    def store(raw):
        streams.append(raw)
        return len(streams) - 1
    def pack(values):
        spec, data = packed(values)
        return {**spec, 'stream': store(data)}
    def choose(values, candidates):
        tested = []
        for name, reference in candidates:
            residual = [value - ref for value, ref in zip(values, reference, strict=True)]
            spec, data = packed(residual)
            tested.append((len(data) + len(old.canonical(spec)) + len(old.canonical(name)), name, spec, data))
        _, name, spec, data = min(tested, key=lambda x: x[0])
        return name, {**spec, 'stream': store(data)}
    base_spec = pack(bases)
    state_stream = store(COMPRESS(b''.join(states.values())))
    opaque_stream = store(COMPRESS(bytes(opaque)))
    specs = []
    prior_ages = []
    order = [(i, []) for i in numbers]
    if version == 3:
        order = [(i, []) for i in numbers if header['layout'][i]['path'][-1] != 'age_ms'] + age_order(numbers, header, states, vectors, bases)
    for index, graph_predictors in order:
        values = numbers[index]
        item = header['layout'][index]
        positions = [i for i, s in enumerate(states[index]) if s == 2]
        path = tuple(item['path'])
        refs = []
        if path[-1] == 'age_ms':
            refs = prior_ages[-1:] + prior_ages[:1]
        elif len(path) == 2 and path[0] == 'payload':
            raw = by_path.get(('payload', '_v2', 'raw_metrics', path[-1]))
            if raw is not None:
                refs = [resolve(header, raw)]
        candidates = [({'kind': 'zero'}, [0] * len(values))]
        if version == 3 and path[-1] == 'age_ms':
            candidates.append(({'kind': 'base_ms'}, [bases[i] // 1000 for i in positions]))
            for pred in graph_predictors:
                if pred['kind'] == 'column':
                    refs.append(pred['index'])
        for ref in dict.fromkeys(refs):
            if ref in vectors:
                candidates.append(({'kind': 'column', 'index': ref}, [vectors[ref][i] or 0 for i in positions]))
        predictor, value_spec = choose(values, candidates)
        specs.append({'column': index, 'kind': 'integer', 'predictor': predictor, 'values': value_spec})
        vectors[index] = vector(values, positions, count)
        if path[-1] == 'age_ms':
            prior_ages.append(index)
    def corrected(index):
        positions = [i for i, s in enumerate(states[index]) if s == 2]
        values = times[index][0]
        age = age_column(header, index, by_path)
        ages = vectors.get(age, [None] * count)
        return positions, [value + ((ages[i] or 0) * 1000) for value, i in zip(values, positions, strict=True)], age
    roots = [i for i in times if header['layout'][i]['path'][-1] != 'observed_at']
    points = [i for i in times if i not in roots]
    points.sort(key=lambda i: float(np.median([value - bases[row] for row, value in zip(corrected(i)[0], corrected(i)[1], strict=True)])))
    previous, first = list(bases), [None] * count
    for index in roots + points:
        positions, values, age = corrected(index)
        is_point = index in points
        candidates = [({'kind': 'zero'}, [0] * len(values)), ({'kind': 'base'}, [bases[i] for i in positions])]
        if is_point:
            candidates += [({'kind': 'previous'}, [previous[i] for i in positions]),
                           ({'kind': 'first'}, [first[i] if first[i] is not None else bases[i] for i in positions])]
        predictor, value_spec = choose(values, candidates)
        specs.append({'column': index, 'kind': 'timestamp', 'point': is_point, 'age': age,
                      'predictor': predictor, 'values': value_spec, 'codes': pack(times[index][1])})
        for i, value in zip(positions, values, strict=True):
            if is_point:
                previous[i] = value
                if first[i] is None:
                    first[i] = value
    description = old.canonical({'version': version, 'legacy': header, 'bases': base_spec, 'states': state_stream,
                                'opaque': opaque_stream, 'specs': specs, 'lengths': [len(v) for v in streams]})
    compressed_header = COMPRESS(description)
    result = (AGE_MAGIC if version == 3 else MAGIC) + struct.pack('<I', len(compressed_header)) + compressed_header + b''.join(streams)
    # Incompressible data and tiny blocks retain the smaller legacy form.
    return result if not prefer_smallest or len(result) < len(legacy) else legacy


def decode_predictive(blob):
    try:
        if len(blob) > old.MAX_RAW_BYTES:
            raise old.BlockError('Oversized predictive block')
        cursor = old.Cursor(blob[len(MAGIC):])
        description = json.loads(inflate(cursor.take(struct.unpack('<I', cursor.take(4))[0])))
        header = description['legacy']
        count = header['records']
        version = description['version']
        if version not in {2, 3} or blob[:8] != (AGE_MAGIC if version == 3 else MAGIC) or header['version'] != 1 or not 1 <= count <= old.MAX_RECORDS or len(header['layout']) > old.MAX_COLUMNS:
            raise old.BlockError('Unsupported predictive block structure')
        if len(description['lengths']) > 4 + 2 * old.MAX_COLUMNS:
            raise old.BlockError('Too many predictive streams')
        streams = [cursor.take(size) for size in description['lengths']]
        if cursor.at != len(cursor.value):
            raise old.BlockError('Trailing predictive bytes')
        def unpack(spec, n):
            return unpacked(spec, streams[spec['stream']], n)
        bases = unpack(description['bases'], count)
        state_cursor = old.Cursor(inflate(streams[description['states']]))
        opaque_cursor = old.Cursor(inflate(streams[description['opaque']]))
        states, data = {}, {}
        for index, item in enumerate(header['layout']):
            if 'alias' in item:
                continue
            states[index] = state_cursor.take(item['states'])
            if len(states[index]) != count or any(v > 2 for v in states[index]):
                raise old.BlockError('Invalid predictive presence map')
            if item['kind'] not in {'integer', 'timestamp'}:
                data[index] = opaque_cursor.take(item['bytes'])
        vectors = constants(header, states)
        previous, first = list(bases), [None] * count
        for spec in description['specs']:
            index = spec['column']
            if index in data:
                raise old.BlockError('Duplicate numeric column')
            positions = [i for i, s in enumerate(states[index]) if s == 2]
            residual = unpack(spec['values'], len(positions))
            pred = spec['predictor']
            if pred['kind'] == 'zero':
                reference = [0] * len(positions)
            elif pred['kind'] == 'base':
                reference = [bases[i] for i in positions]
            elif pred['kind'] == 'base_ms' and version == 3:
                reference = [bases[i] // 1000 for i in positions]
            elif pred['kind'] == 'column':
                reference = [vectors[pred['index']][i] or 0 for i in positions]
            elif pred['kind'] == 'previous':
                reference = [previous[i] for i in positions]
            elif pred['kind'] == 'first':
                reference = [first[i] if first[i] is not None else bases[i] for i in positions]
            else:
                raise old.BlockError('Unknown numeric predictor')
            values = [value + ref for value, ref in zip(residual, reference, strict=True)]
            if spec['kind'] == 'integer':
                data[index] = old.integers(values)
                vectors[index] = vector(values, positions, count)
            elif spec['kind'] == 'timestamp':
                ages = vectors.get(spec['age'], [None] * count)
                absolute = [value - (ages[i] or 0) * 1000 for value, i in zip(values, positions, strict=True)]
                data[index] = old.integers([value - bases[i] for value, i in zip(absolute, positions, strict=True)]) + old.integers(unpack(spec['codes'], len(positions)))
                if spec['point']:
                    for i, value in zip(positions, values, strict=True):
                        previous[i] = value
                        if first[i] is None:
                            first[i] = value
            else:
                raise old.BlockError('Unknown reconstructed field kind')
        if state_cursor.at != len(state_cursor.value) or opaque_cursor.at != len(opaque_cursor.value):
            raise old.BlockError('Unconsumed state or opaque stream')
        legacy_header = old.canonical(header)
        raw = bytearray(struct.pack('<I', len(legacy_header)) + legacy_header + old.integers(bases))
        for index, item in enumerate(header['layout']):
            if 'alias' not in item:
                if len(data[index]) != item['bytes']:
                    raise old.BlockError('Reconstructed column length mismatch')
                raw.extend(states[index])
                raw.extend(data[index])
                if len(raw) > old.MAX_RAW_BYTES:
                    raise old.BlockError('Reconstructed block exceeds budget')
        return old.decode(old.MAGIC + COMPRESS(bytes(raw)))
    except old.BlockError:
        raise
    except (ValueError, KeyError, IndexError, TypeError, OverflowError, RecursionError, struct.error, zstd.ZstdError, lzma.LZMAError) as error:
        raise old.BlockError('Invalid predictive measurement block') from error
