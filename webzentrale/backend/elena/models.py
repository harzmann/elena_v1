from uuid import uuid4
from sqlalchemy import (
    String,
    ForeignKey,
    Integer,
    BigInteger,
    Float,
    Boolean,
    JSON,
    Text,
    UniqueConstraint,
    CheckConstraint,
    LargeBinary,
    Index,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, UTCDateTime, now

# Copyright (c) 2026 Jörg Harzmann. Register independent long-term archive tables.
from .archive_models import (LongTermHour, ArchiveCase, ArchiveJournal, ArchiveSourceDirty,
                            ArchiveFaultEvent, ArchiveWindow, ArchiveBlob, ArchiveDocument, ArchiveSignal)
from .measurement_models import MeasurementReceipt,MeasurementBlock,MeasurementBoot,MeasurementQueue,MeasurementState


def uid():
    return str(uuid4())


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (Index("uq_customer_number", "customer_number", unique=True),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(160))
    contact: Mapped[str] = mapped_column(String(500), default="")
    customer_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[dict] = mapped_column(JSON, default=dict)
    billing_address: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    phone: Mapped[str] = mapped_column(String(80), default="")
    email: Mapped[str] = mapped_column(String(254), default="")
    website: Mapped[str] = mapped_column(String(500), default="")
    vat_id: Mapped[str] = mapped_column(String(50), default="")
    contacts: Mapped[list] = mapped_column(JSON, default=list)
    notes: Mapped[str] = mapped_column(Text, default="")
    revision: Mapped[int] = mapped_column(Integer, default=1)
    updated_at = mapped_column(UTCDateTime, nullable=True, default=now)
    archived_at = mapped_column(UTCDateTime, nullable=True)
    archived_by: Mapped[str] = mapped_column(String(200), default="")
    archive_reason: Mapped[str] = mapped_column(String(2000), default="")
    created_at = mapped_column(UTCDateTime, default=now)


class CustomerCommunication(Base):
    """Copyright (c) 2026 Jörg Harzmann. Scoped customer communication records with frozen contact names."""
    __tablename__ = "customer_communications"
    __table_args__ = (Index("ix_customer_communication_page", "customer_id", "created_at", "id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    channel: Mapped[str] = mapped_column(String(20))
    direction: Mapped[str] = mapped_column(String(12))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    contact_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    contact_name: Mapped[str] = mapped_column(String(160), default="")
    occurred_at = mapped_column(UTCDateTime)
    author: Mapped[str] = mapped_column(String(200))
    author_name: Mapped[str] = mapped_column(String(160))
    created_at = mapped_column(UTCDateTime, default=now)


class ServiceOrganization(Base):
    __tablename__ = "service_organizations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(160))


class Membership(Base):
    __tablename__ = "memberships"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    subject: Mapped[str] = mapped_column(String(200), index=True)
    role: Mapped[str] = mapped_column(String(30))
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"))
    service_org_id: Mapped[str | None] = mapped_column(ForeignKey("service_organizations.id"))
    display_name: Mapped[str] = mapped_column(String(160), default="")
    sip_endpoint: Mapped[str] = mapped_column(String(80), default="")
    sip_secret: Mapped[str] = mapped_column(String(200), default="")
    expires_at = mapped_column(UTCDateTime, nullable=True)


class UserPreference(Base):
    __tablename__ = "user_preferences"
    __table_args__ = (CheckConstraint("language IN ('de', 'en')", name="ck_user_preference_language"),)
    subject: Mapped[str] = mapped_column(String(200), primary_key=True)
    language: Mapped[str] = mapped_column(String(2), nullable=False, default="de")
    updated_at = mapped_column(UTCDateTime, default=now)


class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    building: Mapped[str] = mapped_column(String(160), default="")
    address: Mapped[str] = mapped_column(String(500), default="")
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    floors: Mapped[dict] = mapped_column(JSON, default=dict)
    contacts: Mapped[list] = mapped_column(JSON, default=list)
    rescue_instructions: Mapped[str] = mapped_column(Text, default="")
    commissioned_year: Mapped[int | None] = mapped_column(Integer)
    rated_load_kg: Mapped[int | None] = mapped_column(Integer)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    updated_at = mapped_column(UTCDateTime, nullable=True, default=now)
    archived_at = mapped_column(UTCDateTime, nullable=True)
    archived_by: Mapped[str] = mapped_column(String(200), default="")
    archive_reason: Mapped[str] = mapped_column(String(2000), default="")


class ServiceGrant(Base):
    __tablename__ = "service_grants"
    __table_args__ = (UniqueConstraint("service_org_id", "asset_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    service_org_id: Mapped[str] = mapped_column(ForeignKey("service_organizations.id"))
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    expires_at = mapped_column(UTCDateTime, nullable=True)


class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (
        Index(
            "uq_primary_device_per_asset",
            "asset_id",
            unique=True,
            postgresql_where=text("analytics_primary = true"),
            sqlite_where=text("analytics_primary = true"),
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(30), default="elena")
    p100_id: Mapped[str | None] = mapped_column(String(8), unique=True)
    sip_endpoint: Mapped[str | None] = mapped_column(String(80), unique=True)
    credential_hash: Mapped[str] = mapped_column(String(64), unique=True)
    check_interval_minutes: Mapped[int] = mapped_column(Integer, default=1440)
    check_grace_minutes: Mapped[int] = mapped_column(Integer, default=15)
    check_calls_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at = mapped_column(UTCDateTime, default=now)
    last_seen = mapped_column(UTCDateTime, nullable=True)
    last_check = mapped_column(UTCDateTime, nullable=True)
    check_due_at = mapped_column(UTCDateTime)
    latest: Mapped[dict] = mapped_column(JSON, default=dict)
    latest_at = mapped_column(UTCDateTime, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    analytics_primary: Mapped[bool] = mapped_column(Boolean, default=True)
    manufacturer: Mapped[str] = mapped_column(String(160), default="")
    model: Mapped[str] = mapped_column(String(160), default="")
    serial_number: Mapped[str] = mapped_column(String(160), default="")
    installation_location: Mapped[str] = mapped_column(String(500), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    revision: Mapped[int] = mapped_column(Integer, default=1)
    updated_at = mapped_column(UTCDateTime, nullable=True, default=now)
    archived_at = mapped_column(UTCDateTime, nullable=True)
    archived_by: Mapped[str] = mapped_column(String(200), default="")
    archive_reason: Mapped[str] = mapped_column(String(2000), default="")


class Telemetry(Base):
    __tablename__ = "telemetry"
    __table_args__ = (
        UniqueConstraint("device_id", "event_id"),
        UniqueConstraint("device_id", "boot_id", "sequence"),
        Index("ix_telemetry_device_time", "device_id", "effective_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    event_id: Mapped[str] = mapped_column(String(36))
    boot_id: Mapped[str] = mapped_column(String(64))
    sequence: Mapped[int] = mapped_column(BigInteger)
    measured_at = mapped_column(UTCDateTime, nullable=True)
    received_at = mapped_column(UTCDateTime, default=now)
    effective_at = mapped_column(UTCDateTime)
    source: Mapped[str] = mapped_column(String(30))
    quality: Mapped[list] = mapped_column(JSON, default=list)
    payload: Mapped[dict] = mapped_column(JSON)
    digest: Mapped[str] = mapped_column(String(64))


class DirtyBucket(Base):
    __tablename__ = "dirty_buckets"
    __table_args__ = (UniqueConstraint("device_id", "bucket"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    bucket = mapped_column(UTCDateTime)


class Aggregate(Base):
    __tablename__ = "aggregates"
    __table_args__ = (UniqueConstraint("device_id", "bucket"),
        Index("ix_aggregate_quality_backfill", "bucket", postgresql_where=text("counter_invalid IS NULL"), sqlite_where=text("counter_invalid IS NULL")),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    bucket = mapped_column(UTCDateTime, index=True)
    samples: Mapped[int] = mapped_column(Integer, default=0)
    trips: Mapped[int] = mapped_column(Integer, default=0)
    load_sum: Mapped[float] = mapped_column(Float, default=0)
    load_samples: Mapped[int] = mapped_column(Integer, default=0)
    max_load: Mapped[float] = mapped_column(Float, default=0)
    fault_samples: Mapped[int] = mapped_column(Integer, default=0)
    observed_seconds: Mapped[float] = mapped_column(Float, default=0)
    moving_seconds: Mapped[float] = mapped_column(Float, default=0)
    floor_arrivals: Mapped[dict] = mapped_column(JSON, default=dict)
    quality_counts: Mapped[dict] = mapped_column(JSON, default=dict)
    sources: Mapped[dict] = mapped_column(JSON, default=dict)
    counter_seconds: Mapped[float | None] = mapped_column(Float)
    counter_invalid: Mapped[int | None] = mapped_column(Integer)
    fault_episodes: Mapped[int | None] = mapped_column(Integer)


class SalesOpportunity(Base):
    """Copyright (c) 2026 Jörg Harzmann. Reviewed findings with immutable opening evidence."""
    __tablename__ = "sales_opportunities"
    __table_args__ = (UniqueConstraint("asset_id", "kind"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default="review")
    owner: Mapped[str] = mapped_column(String(200), default="")
    next_step: Mapped[str] = mapped_column(Text, default="")
    follow_up: Mapped[str | None] = mapped_column(String(10))
    comment: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[dict] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    created_at = mapped_column(UTCDateTime, default=now)
    updated_at = mapped_column(UTCDateTime, default=now)


class CustomerReport(Base):
    """Copyright (c) 2026 Jörg Harzmann. Frozen customer-visible report snapshots."""
    __tablename__ = "customer_reports"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    author: Mapped[str] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(2))
    snapshot: Mapped[dict] = mapped_column(JSON)
    pdf: Mapped[bytes] = mapped_column(LargeBinary)
    csv: Mapped[bytes] = mapped_column(LargeBinary)
    created_at = mapped_column(UTCDateTime, default=now)


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"), index=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id"))
    category: Mapped[str] = mapped_column(String(30), default="alarm")
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(30), default="new")
    assigned_to: Mapped[str | None] = mapped_column(String(200))
    created_at = mapped_column(UTCDateTime, default=now, index=True)
    updated_at = mapped_column(UTCDateTime, default=now)
    rescued_at = mapped_column(UTCDateTime, nullable=True)
    closed_at = mapped_column(UTCDateTime, nullable=True)
    resolution: Mapped[str] = mapped_column(Text, default="")


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), index=True)
    author: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    created_at = mapped_column(UTCDateTime, default=now)


class SipConnection(Base):
    __tablename__ = "sip_connections"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    endpoint: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    encrypted_secrets: Mapped[str] = mapped_column(Text, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    applied_revision: Mapped[int] = mapped_column(Integer, default=0)
    apply_state: Mapped[str] = mapped_column(String(30), default="pending")
    apply_error: Mapped[str] = mapped_column(String(200), default="")
    updated_at = mapped_column(UTCDateTime, default=now)


class ServiceNumber(Base):
    __tablename__ = "service_numbers"
    __table_args__ = (UniqueConstraint("endpoint", "phone_number"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    endpoint: Mapped[str] = mapped_column(String(60))
    phone_number: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(160))
    operators: Mapped[list] = mapped_column(JSON, default=list)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class Call(Base):
    __tablename__ = "calls"
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id"), index=True)
    incident_id: Mapped[str | None] = mapped_column(ForeignKey("incidents.id"))
    endpoint: Mapped[str] = mapped_column(String(80), default="")
    kind: Mapped[str] = mapped_column(String(30), default="unknown")
    state: Mapped[str] = mapped_column(String(30), default="identifying")
    caller_number: Mapped[str] = mapped_column(String(80), default="")
    called_number: Mapped[str] = mapped_column(String(32), default="")
    service_name: Mapped[str] = mapped_column(String(160), default="")
    telegram: Mapped[str | None] = mapped_column(String(32))
    created_at = mapped_column(UTCDateTime, default=now)
    ended_at = mapped_column(UTCDateTime, nullable=True)


class Command(Base):
    __tablename__ = "commands"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"), index=True)
    author: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(30))
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30), default="queued")
    created_at = mapped_column(UTCDateTime, default=now)
    expires_at = mapped_column(UTCDateTime)
    sent_at = mapped_column(UTCDateTime, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSON)


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"))
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"))
    subject: Mapped[str] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(80))
    target: Mapped[str] = mapped_column(String(120))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at = mapped_column(UTCDateTime, default=now, index=True)


class WebTicket(Base):
    __tablename__ = "web_tickets"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    subject: Mapped[str] = mapped_column(String(200))
    expires_at = mapped_column(UTCDateTime)


class OperatorSession(Base):
    """Copyright (c) 2026 Jörg Harzmann. Short-lived workstation presence never replaces PBX call state."""
    __tablename__ = "operator_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    subject: Mapped[str] = mapped_column(String(200), index=True)
    mode: Mapped[str] = mapped_column(String(20), default="pause")
    phone_claimed: Mapped[bool] = mapped_column(Boolean, default=False)
    phone_registered: Mapped[bool] = mapped_column(Boolean, default=False)
    microphone_ready: Mapped[bool] = mapped_column(Boolean, default=False)
    output_ready: Mapped[bool] = mapped_column(Boolean, default=False)
    audio_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    audio_issue: Mapped[str] = mapped_column(String(40), default="untested")
    heartbeat_sequence: Mapped[int] = mapped_column(Integer, default=0)
    active_call_id: Mapped[str | None] = mapped_column(ForeignKey("calls.id"), nullable=True)
    last_seen = mapped_column(UTCDateTime, default=now)
