"""配置：环境变量优先，全部密钥只从 .env 读，不进代码。"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Omega 辅导员数据智能体"
    version: str = "0.1.1"
    host: str = "127.0.0.1"
    port: int = 8000

    db_path: str = "data/app.db"
    uploads_dir: str = "data/uploads"
    outputs_dir: str = "data/outputs"
    audit_log: str = "logs/audit.log"

    max_upload_mb: int = 10
    model: str = "deepseek-chat"

    # v1 匿名（契约 §1.4）；v1.1 R3.6 可打开：OMEGA_AUTH_ENABLED=true
    auth_enabled: bool = False
    secret_key: str = "dev-only-change-me"

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:8010"
    )

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def path(self, key: str) -> Path:
        p = Path(getattr(self, key))
        return p if p.is_absolute() else ROOT / p


settings = Settings()
