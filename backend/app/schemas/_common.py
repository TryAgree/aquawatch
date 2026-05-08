"""共用 Pydantic validators / annotated types。

T2.6.1 落地：把 reading.py 自持的 datetime validators 升級為跨 schema 共用，
解決 contract drift —— PondRead.created_at / AlertRead.triggered_at 等
原本沒套 ReadDatetime，DB 回讀時 SQLite 不附 tzinfo，導致前端拿到的 ISO
string 時區行為不一致（reading 有 +00:00、pond 沒有）。

# datetime 處理（input vs output 不對稱，與 reading.py 既有契約一致）
input（POST body）：嚴格拒絕 naive datetime
output（GET response）：DB 回 naive datetime 時補 UTC tzinfo

我們系統內存的 100% 是 UTC（input validator + simulator/profiles 守備），
DB 內 100% 是 UTC，只是 SQLite 的 DateTime(timezone=True) 在 SELECT 時
不附 tzinfo（PostgreSQL 會附）。讀回來補上不破壞語意。
"""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator


def _must_be_aware(v: datetime) -> datetime:
    """守備 tz-aware：時序資料系統的隱形殺手防線。

    naive datetime（無 tzinfo）寫進 DateTime(timezone=True) 欄位時，
    SQLite 寬鬆但 PostgreSQL 嚴格；本地時區會被當作 UTC 解讀，導致
    跨時區部署後資料時間錯位。在 schema 層強制拒絕。
    """
    if v.tzinfo is None:
        raise ValueError("datetime must be timezone-aware (e.g. include +00:00 or Z)")
    return v


def _assume_utc_if_naive(v: datetime) -> datetime:
    """DB 回讀時若無 tzinfo，補 UTC（SQLite 行為相容）。

    我們的所有寫入路徑都已驗 tz-aware，DB 內 100% 是 UTC，
    SQLite SELECT 時不附 tzinfo。補上不破壞語意。
    """
    if v.tzinfo is None:
        return v.replace(tzinfo=UTC)
    return v


# Input：嚴格拒絕 naive
AwareDatetime = Annotated[datetime, AfterValidator(_must_be_aware)]
# Output：寬鬆，補 UTC
ReadDatetime = Annotated[datetime, BeforeValidator(_assume_utc_if_naive)]
