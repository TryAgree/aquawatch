"""ORM 模型集中匯出。

任何 import app.models 都會觸發 5 個 model module 註冊到 Base.metadata，
供 init_db.py 與 alembic env.py 收集表結構。
"""

from app.models.alert import Alert, AlertCategory, AlertLevel
from app.models.daily_report import DailyReport
from app.models.pond import Pond, PondStatus, Species
from app.models.reading import Reading, ReadingSource
from app.models.user import User

__all__ = [
    "Alert",
    "AlertCategory",
    "AlertLevel",
    "DailyReport",
    "Pond",
    "PondStatus",
    "Reading",
    "ReadingSource",
    "Species",
    "User",
]
