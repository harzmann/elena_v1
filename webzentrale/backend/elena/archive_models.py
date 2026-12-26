"""Copyright (c) 2026 Jörg Harzmann. Long-lived analysis and self-contained case evidence.

No archive table depends on a telemetry row or an incident being kept alive.
Customer/asset references are captured once, rather than rebound on reassignment.
"""

from uuid import uuid4
from sqlalchemy import (
    String,
    ForeignKey,
    Integer,
    BigInteger,
    Boolean,
    JSON,
    LargeBinary,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, UTCDateTime, now


def identity():
    return str(uuid4())


class LongTermHour(Base):
    __tablename__ = "long_term_hours"
    __table_args__ = (
        UniqueConstraint("device_id", "bucket"),
        Index("ix_long_term_scope", "customer_id", "asset_id", "bucket"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    bucket = mapped_column(UTCDateTime, index=True, nullable=False)
    rule_version: Mapped[str] = mapped_column(String(40))
    revision: Mapped[int] = mapped_column(Integer, default=1)
    source_hash: Mapped[str] = mapped_column(String(64))
    source_samples: Mapped[int] = mapped_column(Integer)
    summary: Mapped[dict] = mapped_column(JSON, default=dict)
    summary_hash: Mapped[str] = mapped_column(String(64))
    facts: Mapped[bytes] = mapped_column(LargeBinary)
    facts_hash: Mapped[str] = mapped_column(String(64))
    facts_count: Mapped[int] = mapped_column(Integer, default=0)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    review_reason: Mapped[str] = mapped_column(String(160), default="")
    raw_retired_at = mapped_column(UTCDateTime, nullable=True)
    updated_at = mapped_column(UTCDateTime, default=now, nullable=False)


class ArchiveCase(Base):
    __tablename__ = "archive_cases"
    __table_args__ = (
        UniqueConstraint("source_kind", "source_id"),
        Index("ix_archive_case_scope", "customer_id", "asset_id", "opened_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(240))
    status: Mapped[str] = mapped_column(String(32), default="open")
    source_kind: Mapped[str] = mapped_column(String(32))
    source_id: Mapped[str] = mapped_column(String(160))
    opened_at = mapped_column(UTCDateTime, index=True, nullable=False)
    closed_at = mapped_column(UTCDateTime, nullable=True)
    due_at = mapped_column(UTCDateTime, nullable=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    event_count: Mapped[int] = mapped_column(Integer, default=0)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    snapshot_hash: Mapped[str] = mapped_column(String(64))
    legal_hold: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(200), default="archive")
    updated_at = mapped_column(UTCDateTime, default=now, nullable=False)


class ArchiveJournal(Base):
    __tablename__ = "archive_journal"
    __table_args__ = (UniqueConstraint("case_id", "position"), UniqueConstraint("source_key"))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    case_id: Mapped[str] = mapped_column(ForeignKey("archive_cases.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    source_key: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(100))
    actor: Mapped[str] = mapped_column(String(200))
    occurred_at = mapped_column(UTCDateTime, nullable=False)
    recorded_at = mapped_column(UTCDateTime, default=now, nullable=False)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    previous_hash: Mapped[str] = mapped_column(String(64), default="")
    digest: Mapped[str] = mapped_column(String(64))


class ArchiveSourceDirty(Base):
    __tablename__ = "archive_source_dirty"
    __table_args__ = (UniqueConstraint("source_kind", "source_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    source_kind: Mapped[str] = mapped_column(String(32))
    source_id: Mapped[str] = mapped_column(String(160))
    created_at = mapped_column(UTCDateTime, default=now, nullable=False)

    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str] = mapped_column(String(240), default="")
    next_attempt_at = mapped_column(UTCDateTime, nullable=True)


class ArchiveSignal(Base):
    __tablename__ = "archive_signals"
    __table_args__ = (Index("ix_archive_signal_source", "source_kind", "source_id", "occurred_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    source_kind: Mapped[str] = mapped_column(String(32))
    source_id: Mapped[str] = mapped_column(String(160))
    action: Mapped[str] = mapped_column(String(100))
    actor: Mapped[str] = mapped_column(String(200))
    occurred_at = mapped_column(UTCDateTime, nullable=False)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    digest: Mapped[str] = mapped_column(String(64))


class ArchiveFaultEvent(Base):
    __tablename__ = "archive_fault_events"
    __table_args__ = (Index("ix_archive_fault_device_time", "device_id", "occurred_at"),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    bucket = mapped_column(UTCDateTime, index=True, nullable=False)
    occurred_at = mapped_column(UTCDateTime, nullable=False)
    boot_id: Mapped[str] = mapped_column(String(64))
    sequence: Mapped[int] = mapped_column(BigInteger)
    kind: Mapped[str] = mapped_column(String(32))
    code: Mapped[dict] = mapped_column(JSON, default=dict)
    onset_known: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    snapshot: Mapped[dict] = mapped_column(JSON)
    digest: Mapped[str] = mapped_column(String(64))


class ArchiveWindow(Base):
    __tablename__ = "archive_windows"
    __table_args__ = (
        UniqueConstraint("case_id", "device_id", "kind"),
        Index("ix_archive_window_device_time", "device_id", "starts_at", "ends_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    case_id: Mapped[str] = mapped_column(ForeignKey("archive_cases.id"), index=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    kind: Mapped[str] = mapped_column(String(32))
    starts_at = mapped_column(UTCDateTime, nullable=False)
    ends_at = mapped_column(UTCDateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    revision: Mapped[int] = mapped_column(Integer, default=0)
    source_revision: Mapped[int] = mapped_column(Integer, default=0)
    manifest: Mapped[list] = mapped_column(JSON, default=list)
    source_hash: Mapped[str] = mapped_column(String(64), default="")
    records: Mapped[int] = mapped_column(Integer, default=0)
    coverage: Mapped[dict] = mapped_column(JSON, default=dict)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    checked_at = mapped_column(UTCDateTime, nullable=True)


class ArchiveBlob(Base):
    __tablename__ = "archive_blobs"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    raw_bytes: Mapped[int] = mapped_column(Integer)
    records: Mapped[int] = mapped_column(Integer)
    created_at = mapped_column(UTCDateTime, default=now, nullable=False)


class ArchiveDocument(Base):
    __tablename__ = "archive_documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    case_id: Mapped[str] = mapped_column(ForeignKey("archive_cases.id"), index=True)
    name: Mapped[str] = mapped_column(String(240))
    content_type: Mapped[str] = mapped_column(String(100))
    digest: Mapped[str] = mapped_column(String(64))
    size: Mapped[int] = mapped_column(Integer)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    author: Mapped[str] = mapped_column(String(200))
    created_at = mapped_column(UTCDateTime, default=now, nullable=False)
