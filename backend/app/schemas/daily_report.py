"""DailyReport Pydantic schemas。參見 ARCHITECTURE.md §5.2 daily_reports、§6。"""

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DailyReportBase(BaseModel):
    """共用欄位（不含 id）。"""

    report_date: date = Field(description="報表對應日期")
    summary_json: dict[str, Any] = Field(description="當日均值、極值、警報統計")
    pdf_path: str | None = Field(default=None, description="產出的 PDF 檔案路徑")


class DailyReportCreate(DailyReportBase):
    """由報表產生器內部寫入。"""

    pond_id: int


class DailyReportRead(DailyReportBase):
    """讀取回應。"""

    id: int
    pond_id: int

    model_config = ConfigDict(from_attributes=True)
