from typing import Literal
from uuid import UUID, uuid4
from urllib.parse import urlsplit
import re
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, model_validator, field_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CustomerAddress(Strict):
    model_config = ConfigDict(str_strip_whitespace=True)
    street: str = Field(default="", max_length=160)
    additional: str = Field(default="", max_length=160)
    postal_code: str = Field(default="", max_length=20)
    city: str = Field(default="", max_length=100)
    country: str = Field(default="Deutschland", max_length=80)


def customer_email(value):
    if value and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise ValueError("Ungültige E-Mail-Adresse")
    return value


class CustomerContact(Strict):
    model_config = ConfigDict(str_strip_whitespace=True)
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1, max_length=160)
    position: str = Field(default="", max_length=100)
    department: str = Field(default="", max_length=100)
    phone: str = Field(default="", max_length=80)
    mobile: str = Field(default="", max_length=80)
    email: str = Field(default="", max_length=254)
    preferred_channel: Literal["none", "phone", "email"] = "none"
    primary: bool = False
    remark: str = Field(default="", max_length=1000)
    _email = field_validator("email")(customer_email)


class CustomerInput(Strict):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=160)
    contact: str = Field(default="", max_length=500)
    customer_number: str | None = Field(default=None, max_length=50)
    address: CustomerAddress = Field(default_factory=CustomerAddress)
    billing_address: CustomerAddress | None = None
    phone: str = Field(default="", max_length=80)
    email: str = Field(default="", max_length=254)
    website: str = Field(default="", max_length=500)
    vat_id: str = Field(default="", max_length=50)
    contacts: list[CustomerContact] = Field(default_factory=list, max_length=50)
    notes: str = Field(default="", max_length=10000)
    _email = field_validator("email")(customer_email)

    @field_validator("customer_number")
    @classmethod
    def number(cls, value):
        return value or None

    @field_validator("website")
    @classmethod
    def website_url(cls, value):
        if value:
            parsed = urlsplit(value)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or any(c.isspace() for c in value):
                raise ValueError("Webseite benötigt eine gültige http- oder https-Adresse")
            try: parsed.port
            except ValueError: raise ValueError("Ungültiger Port in Webseite")
        return value

    @model_validator(mode="after")
    def contact_identity(self):
        if len({c.id for c in self.contacts}) != len(self.contacts): raise ValueError("Ansprechpartner-IDs müssen eindeutig sein")
        if sum(c.primary for c in self.contacts) > 1: raise ValueError("Höchstens ein Hauptansprechpartner")
        return self


class CustomerChange(CustomerInput):
    revision: int = Field(ge=1)


class CustomerArchive(Strict):
    model_config = ConfigDict(str_strip_whitespace=True)
    revision: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=2000)


class CustomerCommunicationInput(Strict):
    model_config = ConfigDict(str_strip_whitespace=True)
    channel: Literal["phone", "email", "meeting", "note", "other"] = "note"
    direction: Literal["inbound", "outbound", "internal"] = "internal"
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    contact_id: UUID | None = None
    occurred_at: AwareDatetime | None = None


class AssetInput(Strict):
    customer_id: str
    name: str = Field(min_length=1, max_length=160)
    building: str = Field(default="", max_length=160)
    address: str = Field(default="", max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    floors: dict[str, str] = Field(default_factory=dict, max_length=100)
    contacts: list[dict[str, str]] = Field(default_factory=list, max_length=20)
    rescue_instructions: str = Field(default="", max_length=10000)
    commissioned_year: int | None = Field(default=None, ge=1900, le=2100)
    rated_load_kg: int | None = Field(default=None, ge=1, le=100000)

    @field_validator("name")
    @classmethod
    def asset_name(cls, value):
        value=value.strip()
        if not value: raise ValueError("Anlagenname darf nicht leer sein")
        return value

    @field_validator("floors")
    @classmethod
    def floor_codes(cls,value):
        if any(not key.strip() for key in value): raise ValueError("Haltestellenkennungen dürfen nicht leer sein")
        return value


class AssetChange(AssetInput):
    revision: int = Field(ge=1)


class AssetArchive(CustomerArchive):
    pass


class DeviceInput(Strict):
    asset_id: str
    name: str = Field(min_length=1, max_length=160)
    kind: Literal["elena", "pico", "logger"] = "elena"
    p100_id: str | None = Field(default=None, pattern=r"^[0-9]{8}$")
    sip_endpoint: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,60}$")
    voice_connection: Literal["manual", "elena_internet"] = "manual"
    check_interval_minutes: int = Field(default=1440, ge=1, le=4320)
    check_grace_minutes: int = Field(default=15, ge=0, le=120)
    check_calls_enabled: bool | None = None


class CheckMonitoringInput(Strict):
    enabled: bool


class DeviceChange(Strict):
    revision: int = Field(ge=1)
    asset_id: str
    name: str = Field(min_length=1, max_length=160)
    manufacturer: str = Field(default="", max_length=160)
    model: str = Field(default="", max_length=160)
    serial_number: str = Field(default="", max_length=160)
    installation_location: str = Field(default="", max_length=500)
    notes: str = Field(default="", max_length=10000)

    @field_validator("name")
    @classmethod
    def device_name(cls,value):
        value=value.strip()
        if not value: raise ValueError("Gerätename darf nicht leer sein")
        return value


class DeviceArchive(CustomerArchive):
    pass


class Metrics(Strict):
    state: str | None = Field(default=None, max_length=40)
    floor: int | None = Field(default=None, ge=-128, le=32767)
    target: int | None = Field(default=None, ge=-128, le=32767)
    position_mm: int | None = Field(default=None, ge=-1000000, le=2000000)
    speed_mm_s: int | None = Field(default=None, ge=-30000, le=30000)
    door_pct: float | None = Field(default=None, ge=0, le=100)
    load_pct: float | None = Field(default=None, ge=0, le=200)
    trips: int | None = Field(default=None, ge=0, le=4294967295)
    counter_bits: Literal[16, 32] = 32
    fault: str | int | None = None
    inputs: int | None = Field(default=None, ge=0, le=255)
    voltage_mv: int | None = Field(default=None, ge=0, le=100000)
    rssi: int | None = Field(default=None, ge=-150, le=0)
    audio_ready: bool | None = None
    aec_ready: bool | None = None
    log_dropped: int | None = Field(default=None, ge=0)
    firmware: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def bounded_fault(self):
        if isinstance(self.fault, str) and len(self.fault) > 80:
            raise ValueError("Fault too long")
        if self.trips is not None and self.trips >= 2**self.counter_bits:
            raise ValueError("Counter exceeds declared width")
        return self


class TelemetryInput(Strict):
    schema_version: Literal[1] = 1
    event_id: UUID
    boot_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9._:-]+$")
    sequence: int = Field(ge=0, le=4294967295)
    measured_at: AwareDatetime | None = None
    source: Literal["elena", "simulator", "csv", "modbus", "digital_io"]
    quality: Literal["measured", "estimated", "unknown", "simulated"] = "measured"
    metrics: Metrics


# Copyright (c) 2026 Jörg Harzmann. Versioned observations preserve V1 wire semantics.
class PointInfo(Strict):
    status: Literal["valid", "stale", "invalid", "unknown"]
    method: Literal["measured", "derived", "model"] = "measured"
    observed_at: AwareDatetime | None = None
    age_ms: int = Field(default=0, ge=0, le=4294967295)


class Acquisition(Strict):
    protocol: Literal["direct", "modbus_tcp", "bacnet_ip", "canopen_lift"]
    origin: Literal["simulated", "physical", "replay"]
    profile: str = Field(min_length=1, max_length=80)
    revision: str = Field(min_length=1, max_length=40)
    connection: Literal["online", "stale", "offline"]


class DoorObservation(Strict):
    side: str = Field(pattern=r"^[A-D]$")
    state: Literal["closed", "opening", "open", "closing", "blocked", "fault", "unknown"]
    open_pct: float | None = Field(default=None, ge=0, le=100)


class MetricsV2(Metrics):
    moving: bool | None = None
    direction: Literal[-1, 0, 1] | None = None
    operation_mode: str | None = Field(default=None, max_length=40)
    doors: list[DoorObservation] | None = Field(default=None, max_length=4)
    calls_up: list[int] | None = Field(default=None, max_length=256)
    calls_down: list[int] | None = Field(default=None, max_length=256)
    calls_car: list[int] | None = Field(default=None, max_length=256)
    trips_resolution: int = Field(default=1, ge=1, le=1000000)
    counter_epoch: str | None = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def bounded_observations(self):
        for calls in [self.calls_up, self.calls_down, self.calls_car]:
            if calls is not None and (len(set(calls)) != len(calls) or any(not 0 <= f <= 32767 for f in calls)):
                raise ValueError("Invalid floor call list")
        if self.doors and len({d.side for d in self.doors}) != len(self.doors):
            raise ValueError("Duplicate door side")
        return self


class TelemetryV2(TelemetryInput):
    schema_version: Literal[2]
    source: Literal["elena", "simulator", "csv", "modbus", "digital_io", "bacnet", "canopen_lift"]
    metrics: MetricsV2
    acquisition: Acquisition
    points: dict[str, PointInfo] = Field(max_length=64)

    @model_validator(mode="after")
    def complete_quality(self):
        values = self.metrics.model_dump(exclude_none=True)
        required = set(values) - {"counter_bits", "trips_resolution", "counter_epoch", "firmware", "log_dropped"}
        if not required.issubset(self.points) or set(self.points)-set(MetricsV2.model_fields):
            raise ValueError("Point quality must match supplied observations")
        if self.acquisition.origin != "physical" and self.quality != "simulated":
            raise ValueError("Synthetic/replayed data must remain simulated")
        if self.acquisition.origin == "physical" and self.quality == "simulated":
            raise ValueError("Physical data must not be relabelled simulated")
        return self


TelemetryEnvelope = TelemetryInput | TelemetryV2


class TelemetryBatch(Strict):
    # Bounded per-device transaction; existing single-record clients remain compatible.
    samples: list[TelemetryEnvelope] = Field(min_length=1, max_length=64)


class IncidentChange(Strict):
    status: Literal["assigned", "speaking", "intervention", "rescued", "closed", "false_alarm"]
    reason: str = Field(default="", max_length=4000)


class NoteInput(Strict):
    text: str = Field(min_length=1, max_length=10000)


class CommandInput(Strict):
    kind: Literal["status", "configure", "test_call"]
    parameters: dict = Field(default_factory=dict)
    ttl_seconds: int = Field(default=300, ge=30, le=900)


class CommandResult(Strict):
    command_id: UUID
    status: Literal["applied", "rejected", "deferred"]
    detail: str = Field(default="", max_length=1000)


class GrantInput(Strict):
    service_org_id: str
    asset_id: str
    expires_at: AwareDatetime | None = None


class MemberInput(Strict):
    subject: str = Field(min_length=1, max_length=200)
    role: Literal[
        "operator_admin", "dispatcher", "sales", "service_manager", "technician", "customer_admin", "customer_reader"
    ]
    customer_id: str | None = None
    service_org_id: str | None = None
    display_name: str = Field(default="", max_length=160)
    expires_at: AwareDatetime | None = None
    language: Literal["de", "en"] | None = None


class LanguagePreference(Strict):
    language: Literal["de", "en"]


class OperatorHeartbeat(Strict):
    session_id: UUID
    sequence: int = Field(default=0,ge=0,le=2147483647)
    mode: Literal["available", "pause", "after_call"] = "pause"
    phone_registered: bool = False
    microphone_ready: bool = False
    output_ready: bool = False
    audio_confirmed: bool = False
    audio_issue: Literal["none", "untested", "permission_denied", "missing_device", "output_error", "device_changed"] = "untested"


class OperatorAction(Strict):
    session_id: UUID


class OperatorLease(OperatorAction):
    take_over: bool = False


class OperatorTakeover(Strict):
    model_config=ConfigDict(str_strip_whitespace=True)
    expected_owner: str | None
    reason: str = Field(min_length=1,max_length=2000)


class P100Input(Strict):
    call_id: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9_.:-]+$")
    endpoint: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    telegram: str = Field(min_length=4, max_length=19)


class CallEvent(Strict):
    call_id: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9_.:-]+$")
    endpoint: str = Field(min_length=1, max_length=80)
    state: Literal["identifying", "waiting", "connecting", "connected", "ended", "interrupted"]
    sip_call_id: str = Field(default="", max_length=160, pattern=r"^[!-~]*$")
    outgoing: bool = False
    operator_endpoint: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,80}$")


class DevLogin(Strict):
    password: str
