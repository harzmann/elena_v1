import os

os.environ.update(
    ELENA_ENVIRONMENT="test",
    ELENA_INTERNAL_TOKEN="internal-test-" + "x" * 32,
    ELENA_TELEMETRY_PEPPER="pepper-test-" + "x" * 32,
    ELENA_DEV_SIGNING_KEY="sign-test-" + "x" * 32,
    ELENA_MEDIA_TOKEN="media-test-" + "x" * 32,
    ELENA_ARI_PASSWORD="ari-test-" + "x" * 32,
)
from datetime import timedelta
from uuid import uuid4
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from elena.api import app
from elena.db import Base, get_db, make_engine, now
from elena.models import Customer, Asset, Device, Membership
from elena.auth import digest_token
from elena.settings import settings


def headers(subject="operator"):
    token = jwt.encode(
        {"sub": subject, "aud": "elena-dev", "iss": "elena-local", "iat": now(), "exp": now() + timedelta(minutes=10)},
        settings().dev_signing_key,
        algorithm="HS256",
    )
    return {"Authorization": "Bearer " + token}


@pytest.fixture
def db(tmp_path, monkeypatch):
    url = os.environ.get("ELENA_TEST_POSTGRES")
    engine = make_engine(url or "sqlite:///" + (tmp_path / "test.db").as_posix())
    schema = None
    if url:
        schema = "test_" + uuid4().hex
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        engine = engine.execution_options(schema_translate_map={None: schema})
    Base.metadata.create_all(engine)
    maker = sessionmaker(engine, expire_on_commit=False)
    import elena.db

    monkeypatch.setattr(elena.db, "_factory", maker)
    with maker() as session:
        yield session
        session.rollback()
    if schema:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    engine.dispose()


@pytest.fixture
def client(db):
    def override():
        try:
            yield db
        finally:
            db.rollback()

    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def voice_client(db, monkeypatch):
    from elena.protocol.server import app as protocol_app
    monkeypatch.setattr(settings(), "ari_enabled", False)
    with TestClient(protocol_app) as connection:
        yield connection


@pytest.fixture
def dataset(db):
    a, b = Customer(name="Alpha"), Customer(name="Beta")
    db.add_all([a, b])
    db.flush()
    aa, bb = (
        Asset(customer_id=a.id, name="Aufzug A", address="A-Straße", rescue_instructions="VERTRAULICH A"),
        Asset(customer_id=b.id, name="Aufzug B", rescue_instructions="VERTRAULICH B"),
    )
    db.add_all([aa, bb])
    db.flush()
    tokens = ["device-a-" + "x" * 40, "device-b-" + "x" * 40]
    da = Device(
        asset_id=aa.id,
        name="ELENA A",
        p100_id="12345678",
        sip_endpoint="device-a",
        credential_hash=digest_token(tokens[0]),
        check_due_at=now() + timedelta(days=1),
    )
    dbb = Device(
        asset_id=bb.id,
        name="ELENA B",
        p100_id="87654321",
        sip_endpoint="device-b",
        credential_hash=digest_token(tokens[1]),
        check_due_at=now() + timedelta(days=1),
    )
    db.add_all(
        [
            da,
            dbb,
            Membership(subject="operator", role="operator_admin"),
            Membership(subject="dispatcher", role="dispatcher"),
            Membership(subject="reader", role="customer_reader", customer_id=a.id),
            Membership(subject="customer-admin", role="customer_admin", customer_id=a.id),
            Membership(subject="sales", role="sales"),
        ]
    )
    db.commit()
    return {"a": a, "b": b, "aa": aa, "bb": bb, "da": da, "db": dbb, "tokens": tokens}


@pytest.fixture
def sample():
    return {
        "schema_version": 1,
        "event_id": str(uuid4()),
        "boot_id": "boot-1",
        "sequence": 1,
        "measured_at": now().isoformat(),
        "source": "elena",
        "quality": "measured",
        "metrics": {"floor": 0, "trips": 10, "load_pct": 45, "speed_mm_s": 0},
    }
