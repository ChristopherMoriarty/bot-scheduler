from datetime import time
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


class LogLevel(str, Enum):
    """Logging level enumeration."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class BotSettings(BaseModel):
    """Telegram bot configuration."""

    token: str
    parse_mode: str = "HTML"


class AdminSettings(BaseModel):
    """Admin access configuration."""

    telegram_ids: list[int] = Field(default_factory=list)


class LoggerSettings(BaseModel):
    """Logger configuration settings."""

    level: LogLevel = LogLevel.INFO


class DatabaseSettings(BaseModel):
    """SQLite database configuration."""

    url: str = "sqlite+aiosqlite:///./data/bot.db"
    echo: bool = False

    def _resolve_url(self, url: str) -> str:
        """Resolve relative SQLite file paths against the project root."""
        prefix = ":///"
        if prefix not in url:
            return url

        scheme, _, path_part = url.partition(prefix)
        db_path = Path(path_part)
        if not db_path.is_absolute():
            db_path = (PROJECT_ROOT / db_path).resolve()
        return f"{scheme}:///{db_path}"

    @property
    def async_url(self) -> str:
        """Async SQLite URL with an absolute file path."""
        return self._resolve_url(self.url)

    @property
    def sync_url(self) -> str:
        """Sync SQLite URL for Alembic migrations."""
        return self.async_url.replace("sqlite+aiosqlite://", "sqlite://", 1)


class SchedulerSettings(BaseModel):
    """Background scheduler configuration."""

    enabled: bool = True
    timezone: str = "Europe/Kyiv"
    reminder_hours_before: int = Field(default=24, gt=0)
    poll_interval_minutes: int = Field(default=5, gt=0)


class ScheduleSettings(BaseModel):
    """Master working schedule used for slot generation."""

    day_start: time = time(10, 0)
    day_end: time = time(20, 0)
    slot_step_minutes: int = Field(default=15, gt=0)
    buffer_minutes: int = Field(default=0, ge=0)
    lead_time_minutes: int = Field(default=60, ge=0)
    horizon_days: int = Field(default=14, gt=0)
    # Monday=0 ... Sunday=6 (Sunday is a day off)
    workdays: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4, 5])


class Settings(BaseSettings):
    """Application settings."""

    bot: BotSettings
    admin: AdminSettings = AdminSettings()
    logger: LoggerSettings = LoggerSettings()
    database: DatabaseSettings = DatabaseSettings()
    scheduler: SchedulerSettings = SchedulerSettings()
    schedule: ScheduleSettings = ScheduleSettings()

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env"),
        env_nested_delimiter="__",
        env_prefix="",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()  # type: ignore[call-arg]
