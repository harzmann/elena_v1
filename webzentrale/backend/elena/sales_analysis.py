"""Copyright (c) 2026 Jörg Harzmann. Explainable, bounded ELENA sales analysis; no call-path dependency."""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from math import ceil
import hashlib
import json
from statistics import median
from threading import BoundedSemaphore
from types import SimpleNamespace
from zoneinfo import ZoneInfo
from sqlalchemy import select
from . import models as m
from .auth import asset_ids, fail
from .db import now

BERLIN = ZoneInfo("Europe/Berlin")
VERSION = "sales-1.4"
SIMULATION_NOTICE = "Daten stammen aus einer Simulation, z.B. Pico Fahrstuhlsimulator o.ä."
POLICY = {"coverage_pct": 90, "comparison_pct": 90, "trend_days": 28, "change_pct": 20, "change_trips": 10}
ROW_READ = BoundedSemaphore(1)
BAD = {"unknown", "estimated", "time_unknown", "time_skew", "archive_review"}
KINDS = {
    "data_review": ("Datenbasis vervollständigen", "Messquelle, Uhrzeit und Datenlücken prüfen."),
    "usage_review": ("Veränderte Nutzung besprechen", "Nutzungsänderung mit dem Betreiber einordnen; bei Bedarf Verkehrsaufnahme planen."),
    "load_review": ("Lastmessung und Nutzung prüfen", "Lastmessung plausibilisieren und kalibrieren; Transportanforderungen besprechen."),
    "service_review": ("Störungsstatus prüfen", "Zusammenhängenden Messverlauf und Wiederherstellung prüfen; Meldungen sind keine Störungsanzahl."),
    "condition_review": ("Technische Bestandsaufnahme vorbereiten", "Baugruppen, Ersatzteilversorgung und bestätigte Störungsbeginne gemeinsam bewerten."),
    "maintenance_window": ("Nutzungsarmes Wartungsfenster abstimmen", "Beobachtetes Zeitfenster und betriebliche Anforderungen mit dem Betreiber abstimmen."),
    "energy_review": ("Energiemessung vorbereiten", "Fahr- und Bereitschaftsverbrauch gezielt messen; bisher liegen keine Energiewerte vor."),
}
REASONS = {
    "archive_review": "Archivierte Stunde benötigt eine Nachprüfung",
    "missing": "Keine Messdaten im Zeitraum",
    "simulation": SIMULATION_NOTICE,
    "coverage": "Zu wenig beobachtete Zeit",
    "counter": "Zu wenig bestätigte Fahrtenzählerintervalle",
    "legacy": "Qualitätsnachweis für ältere Aggregate fehlt",
    "quality": "Unbekannte, geschätzte oder zeitlich unsichere Messwerte",
    "pending": "Nachberechnung ausstehend",
    "source_changed": "Auswertungsquelle im Vergleichszeitraum geändert",
    "clock_change": "Nicht eindeutig paarbare Zeitumstellungsstunden ausgeschlossen",
    "matched": "Zu wenige vergleichbare Stunden oder unzureichend abgedeckte Tage",
    "short": "Kurzes Beobachtungsfenster; noch keine Trendaussage",
    "counter_rejected": "Unplausible Zählerwechsel wurden verworfen",
    "late": "Nachgelieferte Daten enthalten",
    "sequence_gap": "Sequenzlücken gemeldet; Abdeckung gesondert geprüft",
    "partial": "Teilvergleich: Nur beidseitig ausreichend belegte Stunden berücksichtigt. Datenlücken werden nicht hochgerechnet.",
    "unknown": "Messqualität unbekannt",
    "estimated": "Geschätzte statt gemessener Werte",
    "time_unknown": "Zeitstempel fehlen",
    "time_skew": "Zeitstempel sind unplausibel",
    "not_paired": "Keine entsprechende Stunde im anderen Zeitraum",
}


def windows(weeks=4, end=None, month=None, unit="week", hour_end=None):
    instant = now()
    today = instant.astimezone(BERLIN).date()
    if unit not in ("week", "day", "hour", "year") or (month and unit != "week") or (hour_end and unit != "hour"):
        fail(422, "Ungültiger Vergleichszeitraum")
    if unit == "year":
        end_day=end or today
        if end_day>today or (today-end_day).days>1:fail(422,"Jahresvergleich benötigt einen aktuellen abgeschlossenen Zeitraum")
        at=lambda day:datetime.combine(day,time(),BERLIN).astimezone(timezone.utc)
        return {"start":at(end_day-timedelta(days=365)),"end":at(end_day),
            "reference_start":at(end_day-timedelta(days=730)),"reference_end":at(end_day-timedelta(days=365)),
            "days":365,"month":None,"unit":unit,"timezone":"Europe/Berlin","alignment":"previous_365_days"}
    if unit == "hour":
        if end or month: fail(422, "Stundenvergleich verwendet ein Stundenende")
        finish = hour_end or instant.replace(minute=0, second=0, microsecond=0)
        if finish.tzinfo is None: fail(422, "Stundenende benötigt eine Zeitzone")
        finish = finish.astimezone(timezone.utc)
        if finish.minute or finish.second or finish.microsecond or finish > instant.replace(minute=0, second=0, microsecond=0):
            fail(422, "Nur abgeschlossene volle Stunden sind verfügbar")
        start = finish - timedelta(hours=1)
        if instant-start > timedelta(days=650): fail(422, "Vergleich liegt außerhalb des Auswertungsfensters")
        return {"start": start, "end": finish, "reference_start": start-timedelta(hours=1),
                "reference_end": start, "days": 1, "month": None, "unit": unit,
                "timezone": "Europe/Berlin", "alignment": "previous_hour"}
    if unit == "day":
        end_day = end or today+timedelta(days=1)
        start_day = end_day-timedelta(days=1)
        if end_day > today+timedelta(days=1) or (today-start_day).days > 650:
            fail(422, "Ungültiger Vergleichszeitraum")
        start = datetime.combine(start_day, time(), BERLIN).astimezone(timezone.utc)
        finish = datetime.combine(end_day, time(), BERLIN).astimezone(timezone.utc)
        reference = datetime.combine(start_day-timedelta(days=1), time(), BERLIN).astimezone(timezone.utc)
        reference_end = start
        partial_day = start_day == today
        if partial_day:
            finish = instant.replace(minute=0, second=0, microsecond=0)
            reference_end = datetime.combine(start_day-timedelta(days=1), finish.astimezone(BERLIN).timetz(), BERLIN).astimezone(timezone.utc)
        return {"start": start, "end": finish, "reference_start": reference, "reference_end": reference_end,
                "days": 1, "month": None, "unit": unit, "partial_day": partial_day,
                "timezone": "Europe/Berlin", "alignment": "same_hours_previous_day"}
    if month:
        try:
            start_day = date.fromisoformat(month + "-01")
        except ValueError:
            fail(422, "Ungültiger Berichtsmonat")
        end_day = (start_day.replace(day=28) + timedelta(days=4)).replace(day=1)
        if end_day > today:
            fail(422, "Nur abgeschlossene Berichtsmonate sind verfügbar")
        shift = ceil((end_day - start_day).days / 7) * 7
    else:
        end_day = end or today
        if end_day > today or weeks not in (1, 4, 12):
            fail(422, "Ungültiger Vergleichszeitraum")
        start_day = end_day - timedelta(days=weeks * 7)
        shift = weeks * 7
    if (today - start_day).days > 650:
        fail(422, "Vergleich liegt außerhalb des Auswertungsfensters")
    reference = start_day - timedelta(days=shift)
    def at(day):
        return datetime.combine(day, time(), BERLIN).astimezone(timezone.utc)
    return {"start": at(start_day), "end": at(end_day), "reference_start": at(reference),
            "reference_end": at(end_day - timedelta(days=shift)), "days": (end_day - start_day).days,
            "month": month, "unit": unit, "timezone": "Europe/Berlin", "alignment": "same_weekdays"}


def hour_exclusions(row):
    if row is None or row.samples <= 0: return ["missing"]
    reasons = []
    if row.counter_seconds is None or row.counter_invalid == -1: reasons.append("legacy")
    elif row.counter_seconds < 3600 * POLICY["coverage_pct"] / 100: reasons.append("counter")
    if (row.counter_invalid or 0) != 0 and row.counter_invalid != -1: reasons.append("counter_rejected")
    bad = [flag for flag in sorted(BAD) if row.quality_counts.get(flag)]
    reasons.extend(bad)
    if not bad and row.quality_counts.get("measured", 0) + row.quality_counts.get("simulated", 0) < row.samples:
        reasons.append("quality")
    return reasons


def clean_hour(row):
    return not hour_exclusions(row)


def period(rows, start, end, device, pending):
    seconds = (end - start).total_seconds()
    denominator = seconds or 1
    samples = sum(x.samples for x in rows)
    observed = sum(min(3600, x.observed_seconds) for x in rows)
    counter = sum(min(3600, x.counter_seconds or 0) for x in rows)
    quality, sources, floors = Counter(), Counter(), Counter()
    for row in rows:
        quality.update(row.quality_counts)
        sources.update(row.sources)
        floors.update(row.floor_arrivals)
    demo = bool(device and device.kind == "pico" or quality.get("simulated") or sources.get("simulator"))
    legacy = any(x.counter_seconds is None for x in rows)
    reasons = []
    if not samples: reasons.append("missing")
    if demo: reasons.append("simulation")
    if observed / denominator * 100 < POLICY["coverage_pct"]: reasons.append("coverage")
    if counter / denominator * 100 < POLICY["coverage_pct"]: reasons.append("counter")
    if legacy: reasons.append("legacy")
    if samples and (quality.get("measured", 0) + quality.get("simulated", 0) < samples or any(quality.get(key) for key in BAD)): reasons.append("quality")
    if pending: reasons.append("pending")
    state = "simulation" if demo else "missing" if not samples else "limited" if reasons else "usable"
    warnings = [key for key in ("late", "sequence_gap") if quality.get(key)]
    if any((row.counter_invalid or 0) > 0 for row in rows): warnings.append("counter_rejected")
    count_load = sum(x.load_samples for x in rows)
    count_trips = sum(x.trips for x in rows)
    return {"state": state, "data_usable": not any(reason != "simulation" for reason in reasons),
            "reasons": reasons, "warnings": warnings, "samples": samples,
            "coverage_pct": round(min(100, 100 * observed / denominator), 1),
            "counter_coverage_pct": round(min(100, 100 * counter / denominator), 1),
            "trips": count_trips if samples and (counter > 0 or count_trips > 0) else None,
            "average_load_pct": round(sum(x.load_sum for x in rows) / count_load, 1) if count_load else None,
            "max_load_pct": max((x.max_load for x in rows if x.load_samples), default=None),
            "load_samples": count_load, "fault_samples": sum(x.fault_samples for x in rows),
            "fault_episodes": None if legacy or not samples else sum(x.fault_episodes or 0 for x in rows),
            "quality": dict(quality), "sources": dict(sources), "floor_arrivals": dict(floors),
            "floor_assigned_trips": sum(floors.values()),
            "by_hour": {row.bucket.isoformat(): row.trips for row in rows},
            "observed_seconds": observed, "expected_seconds": seconds}


def cells(rows, start):
    result = defaultdict(list)
    day = start.astimezone(BERLIN).date()
    for row in rows:
        at = row.bucket.astimezone(BERLIN)
        result[((at.date() - day).days, at.hour)].append(row)
    return result


def comparison(current, previous, win, a, b, changed):
    left, right = cells(current, win["start"]), cells(previous, win["reference_start"])
    quick = win.get("unit") in ("hour", "day")
    if win.get("unit") == "hour":
        left, right = {(0, 0): current}, {(0, 0): previous}
    matched, daily = [], Counter()
    ambiguous = a["expected_seconds"] != b["expected_seconds"] or any(len(value) > 1 for value in [*left.values(), *right.values()])
    for key in left.keys() & right.keys():
        if len(left[key]) == len(right[key]) == 1 and clean_hour(left[key][0]) and clean_hour(right[key][0]):
            matched.append((left[key][0], right[key][0]))
            daily[key[0]] += 1
    details = None
    if quick:
        blocked = (["source_changed"] if changed else []) + (["pending"] if "pending" in a["reasons"]+b["reasons"] else [])
        details = hour_pairs(a, b, win, blocked)
        matched = [(pair["current"][0], pair["reference"][0]) for pair in details if pair["included"]]
    expected = max(a["expected_seconds"], b["expected_seconds"]) / 3600
    matched_pct = len(matched) / expected * 100 if expected else 0
    # Each day needs coverage; a good total must not conceal a missing weekday.
    def day_hours(start, index):
        day = start.astimezone(BERLIN).date() + timedelta(days=index)
        begin = datetime.combine(day, time(), BERLIN).astimezone(timezone.utc)
        finish = datetime.combine(day+timedelta(days=1), time(), BERLIN).astimezone(timezone.utc)
        return (finish-begin).total_seconds()/3600
    adequate_days = all(daily[index] >= ceil(max(day_hours(win["start"], index), day_hours(win["reference_start"], index)) * POLICY["comparison_pct"] / 100) for index in range(win["days"]))
    allowed = (a["data_usable"] and b["data_usable"] and not changed
               and matched_pct >= POLICY["comparison_pct"] and adequate_days)
    if quick:
        allowed = bool(matched and not changed and "pending" not in a["reasons"]+b["reasons"])
    partial = bool(quick and allowed and (len(matched) < expected or not a["data_usable"] or not b["data_usable"]))
    reasons = []
    if changed: reasons.append("source_changed")
    if ambiguous: reasons.append("clock_change")
    if not allowed: reasons.append("matched")
    if partial: reasons.append("partial")
    if win["days"] < POLICY["trend_days"]: reasons.append("short")
    x, y = (sum(pair[0]["trips"] for pair in matched), sum(pair[1]["trips"] for pair in matched)) if quick else (sum(pair[0].trips for pair in matched), sum(pair[1].trips for pair in matched))
    return {"available": allowed, "partial": partial, "reasons": reasons, "matched_hours": len(matched),
            **({"hour_pairs": details, "hour_required_counter_pct": POLICY["coverage_pct"]} if quick else {}),
            "matched_pct": round(matched_pct, 1), "current_trips": x if allowed else None,
            "reference_trips": y if allowed else None, "delta_trips": x-y if allowed else None,
            "delta_pct": round((x-y) / y * 100, 1) if allowed and y else None,
            "from_zero": bool(allowed and y == 0 and x > 0), "trend_eligible": bool(allowed and not quick and win["days"] >= POLICY["trend_days"])}


def hourly_quality(rows, start, end):
    indexed = {row.bucket: row for row in rows}
    result = []
    at = start
    while at < end:
        row = indexed.get(at)
        exclusions = hour_exclusions(row)
        result.append({"start": at, "end": at+timedelta(hours=1),
            "state": "missing" if "missing" in exclusions else "limited" if exclusions else "usable",
            "reasons": exclusions, "samples": row.samples if row else 0,
            "quality": row.quality_counts if row else {}, "counter_invalid": row.counter_invalid if row else None,
            "coverage_pct": round(min(100, (row.observed_seconds if row else 0)/36), 1),
            "counter_coverage_pct": round(min(100, ((row.counter_seconds or 0) if row else 0)/36), 1),
            "trips": row.trips if row and ((row.counter_seconds or 0) > 0 or row.trips > 0) else None})
        at += timedelta(hours=1)
    return result


def hour_pairs(a, b, win, blocked):
    def grouped(period):
        result = defaultdict(list)
        for hour in period["hourly_quality"]:
            local = hour["start"].astimezone(BERLIN)
            key = 0 if win["unit"] == "hour" else local.hour
            result[key].append(hour)
        return result
    left, right = grouped(a), grouped(b)
    result = []
    for key in sorted(left.keys() | right.keys()):
        current, reference = left[key], right[key]
        reasons = list(blocked)
        if not current or not reference: reasons.append("not_paired")
        if len(current) > 1 or len(reference) > 1: reasons.append("clock_change")
        included = bool(not reasons and len(current) == len(reference) == 1
                        and not current[0]["reasons"] and not reference[0]["reasons"])
        result.append({"current": current, "reference": reference, "included": included, "reasons": reasons})
    return result


def quiet_window(rows, win):
    grouped = cells(rows, win["start"])
    candidates = defaultdict(list)
    day = win["start"].astimezone(BERLIN).date()
    for offset in range(win["days"]):
        for hour in range(22):
            keys = [(offset, hour+i) for i in range(3)]
            if all(len(grouped[key]) == 1 and clean_hour(grouped[key][0]) for key in keys):
                candidates[((day + timedelta(days=offset)).weekday(), hour)].append(sum(grouped[key][0].trips for key in keys))
    values = [(sum(v)/len(v), key, len(v)) for key, v in candidates.items() if len(v) >= 3]
    if not values: return None
    baseline = median(item[0] for item in values)
    value, key, count = min(values)
    if baseline <= 0 or value > baseline / 2: return None
    return {"weekday": key[0], "start_hour": key[1], "end_hour": key[1]+3,
            "average_trips": round(value, 1), "observed_windows": count, "usual_window_trips": round(baseline, 1)}


def recommendations(asset, current, compare, quiet, age):
    result = []
    def add(kind, basis):
        title, step = KINDS[kind]
        result.append({"kind": kind, "title": title, "next_step": step, "basis": basis, "rule_version": VERSION})
    if not current["data_usable"]:
        add("data_review", {"state": current["state"], "reasons": current["reasons"]})
        return result
    if compare["trend_eligible"] and (compare["from_zero"] or compare["delta_pct"] is not None and abs(compare["delta_pct"]) >= POLICY["change_pct"]) and abs(compare["delta_trips"]) >= POLICY["change_trips"]:
        add("usage_review", {key: compare[key] for key in ["current_trips", "reference_trips", "delta_trips", "delta_pct", "matched_hours"]})
    if current["max_load_pct"] is not None and current["max_load_pct"] > 100:
        add("load_review", {"max_load_pct": current["max_load_pct"], "load_samples": current["load_samples"]})
    if current["fault_samples"] or (current["fault_episodes"] or 0):
        add("service_review", {"fault_samples": current["fault_samples"], "confirmed_fault_starts": current["fault_episodes"]})
    if age is not None and age >= 20 and (current["fault_episodes"] or 0) > 0:
        add("condition_review", {"age": age, "confirmed_fault_starts": current["fault_episodes"]})
    if quiet:
        add("maintenance_window", quiet)
        if quiet["average_trips"] == 0:
            add("energy_review", {"quiet_window": quiet, "energy_measured": False})
    return result


def analyse(db, actor, *, customer_id=None, asset_id=None, weeks=4, end=None, month=None, unit="week", hour_end=None):
    ids = asset_ids(db, actor)
    if asset_id and asset_id not in ids: fail(404, "Anlage nicht gefunden")
    statement = select(m.Asset).where(m.Asset.id.in_(ids))
    if asset_id: statement = statement.where(m.Asset.id == asset_id)
    if customer_id: statement = statement.where(m.Asset.customer_id == customer_id)
    assets = list(db.scalars(statement.order_by(m.Asset.name)))
    if customer_id and not assets: fail(404, "Kunde nicht gefunden oder nicht freigegeben")
    win = windows(weeks, end, month, unit, hour_end)
    devices = {d.asset_id: d for d in db.scalars(select(m.Device).where(m.Device.asset_id.in_([a.id for a in assets]), m.Device.enabled, m.Device.analytics_primary))}
    changed = set(db.scalars(select(m.Audit.asset_id).where(m.Audit.asset_id.in_([a.id for a in assets]),
        m.Audit.action == "analytics.source_selected", m.Audit.created_at >= win["reference_start"], m.Audit.created_at < win["end"])))
    pending = list(db.execute(select(m.DirtyBucket.device_id, m.DirtyBucket.bucket).where(
        m.DirtyBucket.device_id.in_([d.id for d in devices.values()]), m.DirtyBucket.bucket >= win["reference_start"], m.DirtyBucket.bucket < win["end"])))
    customers = {c.id: c.name for c in db.scalars(select(m.Customer).where(m.Customer.id.in_([a.customer_id for a in assets])))}
    results = []
    for asset in assets:
        device = devices.get(asset.id)
        # Bounded hourly reads avoid competing driver decoders on the small pilot CPU.
        # Plain values also avoid ORM instrumentation in the repeated quality calculations.
        with ROW_READ:
            rows = [SimpleNamespace(**row) for row in db.execute(select(m.Aggregate.__table__).where(
                m.Aggregate.device_id == device.id, m.Aggregate.bucket >= win["reference_start"],
                m.Aggregate.bucket < win["end"]).order_by(m.Aggregate.bucket)).mappings()] if device else []
            # A pinned archive supplies historical business totals. Reassignment
            # cannot expose another customer's old hours through current access.
            archived=list(db.execute(select(m.LongTermHour.bucket,m.LongTermHour.customer_id,m.LongTermHour.asset_id,
                m.LongTermHour.summary,m.LongTermHour.verified,m.LongTermHour.needs_review,m.LongTermHour.summary_hash).where(
                m.LongTermHour.device_id==device.id,m.LongTermHour.bucket>=win['reference_start'],
                m.LongTermHour.bucket<win['end'])).mappings()) if device else []
        from .archive_store import digest
        by_bucket={item['bucket']:item for item in archived}
        filtered=[]
        for row in rows:
            stored=by_bucket.get(row.bucket)
            if stored:
                if stored['customer_id']!=asset.customer_id or stored['asset_id']!=asset.id:continue
                if digest(stored['summary'])==stored['summary_hash']:
                    row=SimpleNamespace(bucket=row.bucket,**stored['summary']['aggregate'])
                if digest(stored['summary'])!=stored['summary_hash'] or not stored['verified'] or stored['needs_review']:
                    row.quality_counts={**row.quality_counts,'archive_review':1}
            filtered.append(row)
        present={row.bucket for row in filtered}
        for stored in archived:
            if stored['bucket'] not in present and stored['customer_id']==asset.customer_id and stored['asset_id']==asset.id and digest(stored['summary'])==stored['summary_hash']:
                row=SimpleNamespace(bucket=stored['bucket'],**stored['summary']['aggregate'])
                if not stored['verified'] or stored['needs_review']:row.quality_counts={**row.quality_counts,'archive_review':1}
                filtered.append(row)
        filtered.sort(key=lambda row:row.bucket)
        rows=filtered
        left = [x for x in rows if win["start"] <= x.bucket < win["end"]]
        right = [x for x in rows if win["reference_start"] <= x.bucket < win["reference_end"]]
        def dirty(start, end): return bool(device and any(identity == device.id and start <= at < end for identity, at in pending))
        a = period(left, win["start"], win["end"], device, dirty(win["start"], win["end"]))
        b = period(right, win["reference_start"], win["reference_end"], device, dirty(win["reference_start"], win["reference_end"]))
        for result,start,finish in [(a,win['start'],win['end']),(b,win['reference_start'],win['reference_end'])]:
            valid=[item for item in archived if start<=item['bucket']<finish and item['customer_id']==asset.customer_id
                and item['asset_id']==asset.id and item['verified'] and not item['needs_review'] and digest(item['summary'])==item['summary_hash']]
            seconds=sum(item['summary'].get('load_observed_seconds',0) for item in valid)
            histogram=Counter()
            for item in valid:histogram.update(item['summary'].get('load_histogram',{}))
            result['long_term']={'verified_hours':len(valid),'available_hours':len([row for row in rows if start<=row.bucket<finish]),
                'weighted_load_pct':round(sum(item['summary'].get('weighted_load_sum',0) for item in valid)/seconds,1) if seconds else None,
                'load_observed_seconds':seconds,'load_histogram':dict(histogram),
                'fault_observed_seconds':sum(item['summary'].get('fault_observed_seconds',0) for item in valid)}
        if unit in ("hour", "day"):
            a["hourly_quality"] = hourly_quality(left, win["start"], win["end"])
            b["hourly_quality"] = hourly_quality(right, win["reference_start"], win["reference_end"])
        compare = comparison(left, right, win, a, b, asset.id in changed)
        quiet = quiet_window(left, win) if a["data_usable"] and win["days"] >= 28 else None
        age = win["end"].astimezone(BERLIN).year - asset.commissioned_year if asset.commissioned_year else None
        value = {"asset_id": asset.id, "name": asset.name, "customer_id": asset.customer_id,
            "customer_name": customers[asset.customer_id], "address": asset.address,
            "source": {"id": device.id, "name": device.name, "kind": device.kind} if device else None,
            "commissioned_year": asset.commissioned_year, "rated_load_kg": asset.rated_load_kg,
            "simulation": a["state"] == "simulation" or b["state"] == "simulation",
            "current": a, "reference": b, "comparison": compare, "quiet_window": quiet,
            "recommendations": recommendations(asset, a, compare, quiet, age)}
        value["evidence_hash"] = hashlib.sha256(json.dumps({"window": win, "asset": value}, default=str, sort_keys=True).encode()).hexdigest()
        results.append(value)
    return {"rule_version": VERSION, "policy": POLICY, "generated_at": now(), "window": win, "assets": results,
            "limitations": ["Keine Personenzählung", "Datenlücken sind keine nachgewiesenen Stillstände", "Lastmittel sind messpunktgewichtet", "Keine Energie- oder Ausfallprognose", "Wartungsfenster benötigen Betreiberfreigabe", "Feiertage und geänderte Betriebszeiten sind nicht automatisch bereinigt"]}
