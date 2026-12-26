"""Copyright (c) 2026 Joerg Harzmann. Deterministic, offline ESP32 service assets."""
from pathlib import Path
import gzip
from build_support.binary_identity import wrapped


def assets(source, record):
    for name, mime in [('index.html', 'text/html; charset=utf-8'), ('app.css', 'text/css; charset=utf-8'), ('app.js', 'text/javascript; charset=utf-8')]:
        data=(source/name).read_bytes()
        marker=wrapped(record).encode('ascii')
        if name=='index.html':
            data=data.replace(b'</head>',b'<meta name="elena-build-identity" content="'+marker+b'"></head>',1)
        elif name=='app.js':
            data=b'/* '+marker+b' */\n'+data
        yield '/' if name == 'index.html' else '/'+name, mime, gzip.compress(data, compresslevel=9, mtime=0)


def generate(source, directory, record):
    parts = ['#pragma once', '// Generated from canonical firmware service UI sources.', 'namespace web23 {',
             'struct Asset {const char* path;const char* mime;const unsigned char* data;size_t size;};']
    entries = []
    for i, (path, mime, data) in enumerate(assets(source, record)):
        parts.append(f'inline const unsigned char asset{i}[] PROGMEM={{'+','.join(str(v) for v in data)+'};')
        entries.append(f'{{"{path}","{mime}",asset{i},sizeof(asset{i})}}')
    parts += ['inline const Asset assets[]={'+','.join(entries)+'};', '}']
    target = directory/'service_web_assets.h'
    content = '\n'.join(parts)+'\n'
    if not target.exists() or target.read_text(encoding='utf-8') != content:
        target.write_text(content, encoding='utf-8')
