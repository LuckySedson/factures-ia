from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix="FACTURES_",
        extra="ignore",
    )

    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr
    postgres_host: str = "localhost"
    postgres_port: int = 5434
    storage_dir: str = "storage"
    max_upload_mb: int = 20
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    ollama_timeout_s: float = 180.0
    llm_enabled: bool = True
    validation_threshold: float = 0.8
    amount_tolerance: float = 1.0
    n8n_webhook_url: str = "http://localhost:5678/webhook/validation"
    validation_via_n8n: bool = True
    inbox_dir: str = "inbox"
    ocr_include_furniture: bool = True
    ocr_mode: Literal["docling", "hybride"] = "hybride"
    processed_dir: str = "processed"
    duplicates_dir: str = "doublons"
    errors_dir: str = "errors"
    timezone: str = "Indian/Antananarivo"
    live_search: bool = True

    @property
    def storage_path(self) -> Path:
        path = Path(self.storage_dir)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def inbox_path(self) -> Path:
        path = Path(self.inbox_dir)
        return path if path.is_absolute() else BASE_DIR / path

    def _folder(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def processed_path(self) -> Path:
        return self._folder(self.processed_dir)

    @property
    def duplicates_path(self) -> Path:
        return self._folder(self.duplicates_dir)

    @property
    def errors_path(self) -> Path:
        return self._folder(self.errors_dir)

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()