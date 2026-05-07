"""三種輸出 sink：Stdout / File / Http，共用 OutputSink ABC。

# 設計原則
- write() / aclose() 為 async：HttpSink 必須 async；Stdout/File 也包成 async 維持介面一致
- 全部支援 async context manager（__aenter__ / __aexit__）

# 強化重點
- FileSink 顯式 newline="\\n"：Windows 開發、Linux 部署，避免 CRLF 把 jq pipeline 搞壞
- HttpSink 連續失敗計數：到達 _CONSECUTIVE_FAIL_WARN_THRESHOLD 印 stderr 大字警告
- _json_default：naive datetime 強制 raise，避免時序資料系統的隱形殺手
"""

from __future__ import annotations

import abc
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from simulator.streaming import ReadingPayload

# 連續失敗達此閾值印警告（不 raise，繼續跑）
_CONSECUTIVE_FAIL_WARN_THRESHOLD = 10


def _json_default(obj: Any) -> Any:
    """JSON encoder hook。

    datetime → ISO 8601 字串；naive datetime（缺 tzinfo）強制 raise，
    避免時序資料系統把無時區字串寫進 DB / 日誌的隱形災難。
    """
    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            raise ValueError(
                f"datetime must be timezone-aware: {obj!r} "
                f"(naive datetimes are forbidden in this system)"
            )
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _serialize(payload: ReadingPayload) -> str:
    """ReadingPayload → JSON Lines 單行（含結尾換行）。"""
    return json.dumps(payload.to_dict(), default=_json_default, ensure_ascii=False) + "\n"


class OutputSink(abc.ABC):
    """所有 sink 的抽象基類。"""

    @abc.abstractmethod
    async def write(self, payload: ReadingPayload) -> None:
        """寫一筆 reading。失敗策略由各實作決定（不 raise / 累積錯誤等）。"""

    @abc.abstractmethod
    async def aclose(self) -> None:
        """釋放資源（flush 檔案、關 httpx client 等）。"""

    async def __aenter__(self) -> OutputSink:
        return self

    async def __aexit__(self, *_args: Any) -> None:
        await self.aclose()


# ---------------------------------------------------------------------------
# StdoutSink
# ---------------------------------------------------------------------------
class StdoutSink(OutputSink):
    """JSON Lines → stdout。"""

    async def write(self, payload: ReadingPayload) -> None:
        sys.stdout.write(_serialize(payload))
        sys.stdout.flush()

    async def aclose(self) -> None:
        sys.stdout.flush()


# ---------------------------------------------------------------------------
# FileSink
# ---------------------------------------------------------------------------
class FileSink(OutputSink):
    """JSON Lines → append 到指定檔案。

    顯式 newline="\\n"：Python text mode 在 Windows 預設會把 \\n 翻譯成 \\r\\n，
    讓 .jsonl 變 CRLF 結尾。這會讓某些 jq / grep / shell pipeline 出錯。
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._fp = self._path.open("a", encoding="utf-8", newline="\n")

    async def write(self, payload: ReadingPayload) -> None:
        self._fp.write(_serialize(payload))
        self._fp.flush()

    async def aclose(self) -> None:
        self._fp.close()


# ---------------------------------------------------------------------------
# HttpSink
# ---------------------------------------------------------------------------
class HttpSink(OutputSink):
    """POST 到 backend `/api/v1/ponds/{pond_id}/readings`。

    失敗策略（阿恩明示）：
    - 任何 exception 都 log 到 stderr 後繼續，不 raise
    - 連續失敗達 10 次印 stderr 大字警告（不停掉模擬器）
    """

    def __init__(self, base_url: str, timeout_seconds: float = 5.0) -> None:
        # base_url 結尾斜線已由 main.py 的 CLI 驗證去除
        self._base_url = base_url
        self._client = httpx.AsyncClient(timeout=timeout_seconds)
        self._consecutive_failures = 0
        self._warned = False  # 一個閾值只警告一次

    async def write(self, payload: ReadingPayload) -> None:
        url = f"{self._base_url}/api/v1/ponds/{payload.pond_id}/readings"
        body = payload.to_dict()
        body.pop("pond_id", None)  # pond_id 已在 URL，body 不重複

        # 序列化 body（用 _json_default 處理 datetime）
        try:
            body_json = json.dumps(body, default=_json_default)
        except (ValueError, TypeError) as e:  # pragma: no cover  schema 守備下不可達
            # 防線：若上游改動讓 naive datetime 滲入，此處攔截
            self._log_error(payload.pond_id, status="serialize_error", elapsed_ms=0, detail=str(e))
            return

        t0 = time.monotonic()
        try:
            resp = await self._client.post(
                url,
                content=body_json,
                headers={"Content-Type": "application/json"},
            )
        except httpx.HTTPError as e:
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            self._log_error(
                payload.pond_id,
                status="connection_error",
                elapsed_ms=elapsed_ms,
                detail=type(e).__name__,
            )
            self._record_failure()
            return

        elapsed_ms = int((time.monotonic() - t0) * 1000)
        if resp.status_code >= 400:
            self._log_error(
                payload.pond_id,
                status=str(resp.status_code),
                elapsed_ms=elapsed_ms,
            )
            self._record_failure()
        else:
            self._record_success()

    def _log_error(
        self,
        pond_id: int,
        status: str,
        elapsed_ms: int,
        detail: str | None = None,
    ) -> None:
        """統一格式：[HTTP_ERROR] {ts} pond_id={X} status={S} elapsed_ms={Y}"""
        ts = datetime.now().astimezone().isoformat(timespec="seconds")
        line = f"[HTTP_ERROR] {ts} pond_id={pond_id} status={status} elapsed_ms={elapsed_ms}"
        if detail:
            line += f" detail={detail}"
        print(line, file=sys.stderr, flush=True)

    def _record_failure(self) -> None:
        self._consecutive_failures += 1
        if self._consecutive_failures >= _CONSECUTIVE_FAIL_WARN_THRESHOLD and not self._warned:
            print(
                "\n"
                "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!\n"
                f"!! WARNING: {self._consecutive_failures} consecutive HTTP failures.\n"
                "!! Backend API may be down. Simulator will keep producing data.\n"
                "!! Check the backend logs / network connectivity.\n"
                "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!\n",
                file=sys.stderr,
                flush=True,
            )
            self._warned = True

    def _record_success(self) -> None:
        self._consecutive_failures = 0
        self._warned = False  # 恢復後再失敗會再警告

    async def aclose(self) -> None:
        await self._client.aclose()
