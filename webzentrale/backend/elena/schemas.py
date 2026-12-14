from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CustomerInput(Strict):
    name: str = Field(min_length=1, max_length=160)
    contact: str = Field(default="", max_length=500)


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


class P100Input(Strict):
    call_id: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9_.:-]+$")
    endpoint: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    telegram: str = Field(min_length=4, max_length=19)


class CallEvent(Strict):
    call_id: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9_.:-]+$")
    endpoint: str = Field(min_length=1, max_length=80)
    state: Literal["identifying", "waiting", "connected", "ended", "interrupted"]
    outgoing: bool = False
    operator_endpoint: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,80}$")


class DevLogin(Strict):
    password: str
