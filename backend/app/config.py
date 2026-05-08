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

    # CORS 允許的前端 origin（T6.4）。
    # 預設含 dev 常用 port（Vite 5173 + Next.js 3000），production 由 env var 覆寫。
    # 多個 origin 用逗號分隔（如 "https://a.com,https://b.com"）。
    cors_allow_origins: str = "http://localhost:5173,http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_allow_origins_list(self) -> list[str]:
        """逗號分隔字串 → list；自動 strip whitespace + 過濾空字串。

        守備：trailing comma / 多餘空白 / 空字串都正確處理（見 test_config）。
        """
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


# 模組層 singleton，import 即取用最新環境變數
settings = Settings()
