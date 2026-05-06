"""環境變數設定（Pydantic Settings）。參見 ARCHITECTURE.md §3.1。"""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """應用層設定，由 .env 與環境變數覆寫預設值。"""

    # 資料庫連線字串。async 模式必須使用 sqlite+aiosqlite scheme。
    database_url: str = "sqlite+aiosqlite:///./aquawatch.db"

    # 執行環境。dev 用於本機開發，prod 用於部署。
    app_env: Literal["dev", "prod"] = "dev"

    # 日誌等級。會在 main.py lifespan 接到 logging.basicConfig。
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# 模組層 singleton，import 即取用最新環境變數
settings = Settings()
