"""User Pydantic schemas。參見 ARCHITECTURE.md §5.2 users、§6。"""

from pydantic import BaseModel, ConfigDict, Field

from app.schemas._common import ReadDatetime


class UserBase(BaseModel):
    """共用欄位（不含 id 與時間戳）。"""

    username: str = Field(description="登入帳號（唯一）")
    line_token: str | None = Field(
        default=None, description="LINE Notify token；明文暫存，T5.1 後加密"
    )


class UserCreate(UserBase):
    """POST /users 用。"""


class UserRead(UserBase):
    """讀取回應。"""

    id: int
    created_at: ReadDatetime

    model_config = ConfigDict(from_attributes=True)
