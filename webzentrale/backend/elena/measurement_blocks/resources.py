"""Copyright (c) 2026 Jörg Harzmann. Observe prototype cgroup v1/v2 limits without changing them."""
from pathlib import Path


def container_limits():
    root = Path('/sys/fs/cgroup')
    paths = {
        'memory_limit_bytes': ['memory.max', 'memory/memory.limit_in_bytes'],
        'memory_peak_bytes': ['memory.peak', 'memory/memory.max_usage_in_bytes'],
    }
    result = {}
    for key, candidates in paths.items():
        for name in candidates:
            path = root / name
            if path.exists():
                raw = path.read_text().strip()
                result[key] = int(raw) if raw.isdigit() else raw
                break
    cpu = root / 'cpu.max'
    if cpu.exists():
        result['cpu_quota_period'] = cpu.read_text().strip()
    else:
        quota, period = root / 'cpu/cpu.cfs_quota_us', root / 'cpu/cpu.cfs_period_us'
        if quota.exists() and period.exists():
            result['cpu_quota_period'] = quota.read_text().strip() + ' ' + period.read_text().strip()
    return result
