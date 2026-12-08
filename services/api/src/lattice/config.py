from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .ai.schemas import FreeApproval


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_prefix="LATTICE_")
    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr
    database_admin_url: SecretStr | None = None
    auth_mode: Literal["local", "supabase"] = "supabase"
    storage_mode: Literal["local", "supabase"] = "supabase"
    secret_key: SecretStr
    supabase_url: str = ""
    supabase_anon_key: SecretStr = SecretStr("")
    supabase_service_key: SecretStr = SecretStr("")
    storage_bucket: str = "lattice-private"
    local_storage: Path = Path(".local/uploads")
    allowed_origins: list[str] = ["http://127.0.0.1:3000", "http://localhost:3000"]
    session_hours: int = Field(8, ge=1, le=24)
    max_upload_bytes: int = Field(10 * 1024 * 1024, ge=1024, le=10 * 1024 * 1024)
    upload_retention_days: int = Field(30, ge=1, le=30)
    rate_limit_per_minute: int = Field(120, ge=1, le=10000)
    auth_limit_per_minute: int = Field(10, ge=1, le=10000)
    worker_batch_size: int = Field(10, ge=1, le=10)
    worker_lease_seconds: int = Field(90, ge=60, le=300)
    global_job_concurrency: int = Field(2, ge=1, le=4)
    worker_token: SecretStr = SecretStr("")
    enable_test_failures: bool = False
    public_api_url: str = "http://127.0.0.1:8000"
    ai_free_approvals: list[FreeApproval] = Field(default_factory=list)
    ai_application_credentials: SecretStr = SecretStr("{}")
    ai_region: str = "unverified"
    ai_max_concurrency: int = Field(2, ge=1, le=2)
    ai_user_daily_calls: int = Field(100, ge=1, le=1000)
    ai_user_daily_tokens: int = Field(100000, ge=1, le=1000000)
    ai_user_monthly_calls: int = Field(1000, ge=1, le=10000)
    ai_user_monthly_tokens: int = Field(1000000, ge=1, le=10000000)

    @model_validator(mode="after")
    def secure_configuration(self):
        key = self.secret_key.get_secret_value()
        if len(key) < 32 or "replace" in key.lower() or "placeholder" in key.lower():
            raise ValueError("Supply an independently generated secret of at least 32 characters")
        if not self.database_url.get_secret_value().startswith("postgresql+asyncpg://"):
            raise ValueError("PostgreSQL asyncpg is required; SQLite is not an isolation substitute")
        if "*" in self.allowed_origins:
            raise ValueError("CORS requires explicit origins")
        if self.environment == "production":
            if self.auth_mode != "supabase" or self.storage_mode != "supabase":
                raise ValueError("Local identity and filesystem storage are prohibited in production")
            if self.enable_test_failures:
                raise ValueError("Controlled test failures are prohibited in production")
            if any(not origin.startswith("https://") for origin in self.allowed_origins):
                raise ValueError("Production browser origins require HTTPS")
            if len(self.worker_token.get_secret_value()) < 32:
                raise ValueError("Production worker invocation requires a separate secret")
            if not self.public_api_url.startswith("https://"):
                raise ValueError("Production signed-access URLs require HTTPS")
        if self.auth_mode == "supabase" or self.storage_mode == "supabase":
            if not self.supabase_url.startswith("https://") or not self.supabase_anon_key.get_secret_value():
                raise ValueError("Configure a fixed HTTPS Supabase URL and public anon/publishable key")
        if self.storage_mode == "supabase" and not self.supabase_service_key.get_secret_value():
            raise ValueError("Private storage requires a server-only Supabase service key")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
