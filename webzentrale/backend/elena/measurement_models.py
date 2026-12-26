"""Copyright (c) 2026 Jörg Harzmann. Durable block receipts, bounded handoff and independent raw blocks."""

from uuid import uuid4
from sqlalchemy import String, ForeignKey, Integer, BigInteger, LargeBinary, Boolean, JSON, Index, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, UTCDateTime, now


def identity():
    return str(uuid4())


class MeasurementReceipt(Base):
    __tablename__ = "measurement_receipts"
    __table_args__ = (
        Index("ix_receipt_sequence", "device_id", "boot_id", "min_sequence", "max_sequence"),
        Index("ix_receipt_device", "device_id"),
        CheckConstraint("records > 0 AND records <= 1024"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=identity)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    boot_id: Mapped[str] = mapped_column(String(64))
    min_sequence: Mapped[int] = mapped_column(BigInteger)
    max_sequence: Mapped[int] = mapped_column(BigInteger)
    first_received = mapped_column(UTCDateTime, nullable=False)
    last_received = mapped_column(UTCDateTime, nullable=False, index=True)
    records: Mapped[int] = mapped_column(Integer)
    event_bloom: Mapped[bytes] = mapped_column(LargeBinary)
    bloom_hash: Mapped[bytes] = mapped_column(LargeBinary(32))
    event_keys: Mapped[bytes] = mapped_column(LargeBinary)
    keys_hash: Mapped[str] = mapped_column(String(64))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    data_hash: Mapped[str] = mapped_column(String(64))
    source_hash: Mapped[str] = mapped_column(String(64))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at = mapped_column(UTCDateTime, default=now, nullable=False)


class MeasurementBlock(Base):
    __tablename__ = "measurement_blocks"
    __table_args__ = (Index("ix_measurement_block_time", "device_id", "first_effective", "last_effective"),)
    # Same logical ID as the independent receipt, with no deletion cascade.
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"))
    first_effective = mapped_column(UTCDateTime, nullable=False)
    last_effective = mapped_column(UTCDateTime, nullable=False)
    first_received = mapped_column(UTCDateTime, nullable=False)
    last_received = mapped_column(UTCDateTime, nullable=False, index=True)
    records: Mapped[int] = mapped_column(Integer)
    codec: Mapped[str] = mapped_column(String(32))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    data_hash: Mapped[str] = mapped_column(String(64))
    source_hash: Mapped[str] = mapped_column(String(64))
    metadata_hash: Mapped[str] = mapped_column(String(64))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at = mapped_column(UTCDateTime, default=now, nullable=False)


class MeasurementBoot(Base):
    __tablename__ = "measurement_boots"
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"), primary_key=True)
    boot_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    high_sequence: Mapped[int] = mapped_column(BigInteger, default=-1)
    ranges: Mapped[bytes] = mapped_column(LargeBinary)
    ranges_hash: Mapped[str] = mapped_column(String(64))
    anchor: Mapped[bytes] = mapped_column(LargeBinary)
    anchor_hash: Mapped[str] = mapped_column(String(64))
    updated_at = mapped_column(UTCDateTime, default=now, nullable=False)


class MeasurementQueue(Base):
    __tablename__ = "measurement_queue"
    telemetry_id: Mapped[str] = mapped_column(ForeignKey("telemetry.id", ondelete="CASCADE"), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"), index=True)
    created_at = mapped_column(UTCDateTime, default=now, nullable=False, index=True)
    error: Mapped[str] = mapped_column(String(240), default="")
    retry_at = mapped_column(UTCDateTime, nullable=True)


class MeasurementState(Base):
    __tablename__ = "measurement_state"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    cursor: Mapped[str] = mapped_column(String(36), default="")
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at = mapped_column(UTCDateTime, default=now, nullable=False)
