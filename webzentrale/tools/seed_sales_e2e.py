"""Copyright (c) 2026 Jörg Harzmann. Synthetic browser fixtures for an isolated local sales-e2e.db only."""
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
from sqlalchemy import delete, insert, select
from elena.db import factory, now
from elena import models as m
from elena.sales_analysis import windows, BERLIN
from elena.settings import settings


def main():
    cfg = settings()
    if cfg.environment != "development" or not cfg.database_url.startswith("sqlite:///") or Path(cfg.database_url[10:]).name != "sales-e2e.db":
        raise SystemExit("Synthetic fixtures require the isolated local sales-e2e.db development database")
    win = windows(4)
    with factory()() as db:
        preference = db.get(m.UserPreference, "pilot-admin")
        if preference: preference.language = "de"
        customer = db.scalar(select(m.Customer).where(m.Customer.name == "E2E Sales · Local test"))
        if not customer:
            customer = m.Customer(name="E2E Sales · Local test", contact="Synthetic test fixture")
            db.add(customer); db.flush()
        for label, kind in [("Measured fixture", "logger"), ("Pico fixture", "pico")]:
            asset = db.scalar(select(m.Asset).where(m.Asset.customer_id == customer.id, m.Asset.name == label))
            if not asset:
                asset = m.Asset(customer_id=customer.id, name=label, address="LOCAL TEST ONLY", commissioned_year=1980, rated_load_kg=630)
                db.add(asset); db.flush()
                device = m.Device(asset_id=asset.id, name=label, kind=kind, credential_hash=uuid4().hex*2,
                    check_due_at=now()+timedelta(days=1), check_calls_enabled=False)
                db.add(device); db.flush()
            device = db.scalar(select(m.Device).where(m.Device.asset_id == asset.id))
            db.execute(delete(m.SalesOpportunity).where(m.SalesOpportunity.asset_id == asset.id))
            db.execute(delete(m.Aggregate).where(m.Aggregate.device_id == device.id))
            values = []; at = win["reference_start"]
            while at < now().replace(minute=0,second=0,microsecond=0):
                current = at >= win["start"]
                local = at.astimezone(BERLIN)
                if kind == "pico" and local.hour == 0 and local.date() >= now().astimezone(BERLIN).date()-timedelta(days=1):
                    at += timedelta(hours=1)
                    continue
                trips = 2 if current else 1
                if current and local.weekday() == 1 and 9 <= local.hour < 12: trips = 0
                quality = {"measured": 1, **({"simulated":1} if kind == "pico" else {})}
                values.append({"id":str(uuid4()), "device_id":device.id, "bucket":at, "samples":1, "trips":trips,
                    "load_sum":45, "load_samples":1, "max_load":110 if current and at == win["start"] else 45,
                    "fault_samples":1 if at == win["start"] else 0, "fault_episodes":1 if at == win["start"] else 0,
                    "observed_seconds":3600, "counter_seconds":1800 if kind == "pico" and local.hour == 9 and local.date() == now().astimezone(BERLIN).date()-timedelta(days=1) else 3600, "counter_invalid":0, "moving_seconds":30,
                    "quality_counts":quality, "sources":{"simulator" if kind == "pico" else "elena":1}, "floor_arrivals":{"1":trips}})
                at += timedelta(hours=1)
            db.execute(insert(m.Aggregate), values)
        db.commit()
    print("Isolated sales browser fixtures ready; no production data written")


if __name__ == "__main__":
    main()
