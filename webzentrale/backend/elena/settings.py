from functools import lru_cache
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ELENA_", env_file=".env", extra="ignore")
    environment: str = "production"
    database_url: str = "postgresql+psycopg://elena@postgres/elena"
    database_pool_size: int = Field(default=5, ge=1, le=20)
    database_max_overflow: int = Field(default=3, ge=0, le=10)
    oidc_issuer: str = "https://localhost/auth/realms/elena"
    oidc_jwks_url: str = ""
    oidc_audience: str = "elena-api"
    oidc_client_id: str = "elena-web"
    public_url: str = "https://localhost"
    dev_password: str = ""
    dev_signing_key: str = ""
    internal_token: str = ""
    telemetry_pepper: str = ""
    mqtt_host: str = "mosquitto"
    mqtt_enabled: bool = True
    mqtt_port: int = 8883
    mqtt_ca: str = "/certs/ca.crt"
    mqtt_cert: str = "/certs/worker.crt"
    mqtt_key: str = "/certs/worker.key"
    ari_url: str = "http://asterisk:8088/ari"
    ari_user: str = "elena"
    ari_password: str = ""
    ari_enabled: bool = True
    media_token: str = ""
    max_customers: int = 10
    max_devices: int = 25
    max_voice_calls: int = 2
    min_free_bytes: int = 8 * 1024**3
    disk_path: str = "/data"
    raw_days: int = 30
    ingest_max_age_days: int = 30
    archive_72h_enabled: bool = False
    identity_days: int = 30
    measurement_hot_compaction_enabled: bool = False
    aggregate_months: int = 24
    history_days: int = 365
    turn_url: str = ""
    turn_secret: str = ""
    telephony_domain: str = ""
    telephony_control_url: str = ""
    ws_origin: str = ""
    sip_management_enabled: bool = False
    sip_secret_key: str = ""
    sip_config_directory: str = "/sip-config"
    sip_ami_host: str = "asterisk"
    sip_ami_port: int = 5038
    sip_ami_user: str = "elena-status"
    sip_ami_password: str = ""
    sip_public_address: str = ""
    voice_relay_enabled: bool = False
    voice_relay_address: str = "172.30.88.20"
    voice_asterisk_address: str = "172.30.88.10"

    @model_validator(mode="after")
    def secure_defaults(self):
        if not 3<=self.identity_days<=365 or self.ingest_max_age_days>self.identity_days:
            raise ValueError('Identity horizon must cover the accepted late-data window (3..365 days)')
        if self.environment not in {"production", "development", "test"}:
            raise ValueError("Invalid environment")
        if self.environment == "production":
            for name in ("internal_token", "telemetry_pepper", "media_token", "ari_password"):
                if len(getattr(self, name)) < 32:
                    raise ValueError(f"{name} requires at least 32 characters")
            if self.dev_password or self.dev_signing_key:
                raise ValueError("Development authentication is forbidden in production")
            if not self.oidc_issuer.startswith("https://"):
                raise ValueError("Production issuer requires HTTPS")
        if self.sip_management_enabled:
            from cryptography.fernet import Fernet
            Fernet(self.sip_secret_key.encode())
            if len(self.sip_ami_password) < 32 or not self.sip_public_address:
                raise ValueError("SIP management requires AMI credentials and public address")
        return self


@lru_cache
def settings():
    return Settings()
