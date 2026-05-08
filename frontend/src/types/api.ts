/**
 * AquaWatch API contract types — 1:1 對齊 backend Pydantic schema。
 *
 * 設計決策（ADR-0005）：
 * - 欄位名保留 backend 的 snake_case，前端不做 case 轉換
 * - 每組 type 上方標 // CONTRACT(...) 指向後端對應檔；改 schema 時 grep 找前端
 * - datetime 以 ISO 8601 string 對應；後端 ReadDatetime validator 保證
 *   一律含時區後綴（`+00:00` 或 `Z`）—— T2.6.1 統一守備（backend
 *   tests/api/test_datetime_consistency.py），元件層需 Date 物件再 `new Date()`
 *
 * 後端 envelope 錯誤格式（main.py::_envelope）：
 *   { error: { code: string, message: string, details?: unknown } }
 * 由 src/api/client.ts response interceptor 轉成 ApiError instance。
 */

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/models/pond.py:Species + PondStatus)
// ---------------------------------------------------------------------------
export type Species =
  | "white_shrimp"
  | "tilapia"
  | "grouper"
  | "milkfish"
  | "sea_bass"
  | "other";

export type PondStatus = "active" | "paused" | "harvested";

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/schemas/pond.py:PondBase / PondCreate / PondUpdate / PondRead)
// ---------------------------------------------------------------------------
export interface PondBase {
  name: string;
  species: Species;
  volume_m3: number;
  /** ISO 8601 date (YYYY-MM-DD)。放苗日期，建立後不可改。 */
  stocked_at: string;
  stocking_density: number;
  status: PondStatus;
}

export type PondCreate = PondBase;

/** PATCH /ponds/{id}：所有欄位 optional；刻意排除 stocked_at（不可改）。 */
export interface PondUpdate {
  name?: string;
  species?: Species;
  volume_m3?: number;
  stocking_density?: number;
  status?: PondStatus;
}

export interface PondRead extends PondBase {
  id: number;
  user_id: number;
  /** ISO 8601 datetime with timezone (`+00:00` / `Z`)；T2.6.1 後端 ReadDatetime 保證。 */
  created_at: string;
}

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/models/reading.py:ReadingSource)
// ---------------------------------------------------------------------------
export type ReadingSource = "sensor" | "simulator" | "manual";

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/schemas/reading.py:ReadingBase / ReadingCreate / ReadingBatchCreate / ReadingRead)
// ---------------------------------------------------------------------------
export interface ReadingBase {
  do_mg_l: number;
  ph: number;
  temp_c: number;
  /** 鹽度（ppt），淡水池為 null。 */
  salinity_ppt: number | null;
  source: ReadingSource;
}

export interface ReadingCreate extends ReadingBase {
  /** ISO 8601 datetime；後端嚴格拒絕 naive datetime（必含時區）。 */
  measured_at: string;
}

export interface ReadingBatchCreate {
  readings: ReadingCreate[];
}

export interface ReadingRead extends ReadingBase {
  id: number;
  pond_id: number;
  /** ISO 8601 datetime with timezone (`+00:00` / `Z`)；後端 ReadDatetime 保證。 */
  measured_at: string;
}

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/models/alert.py:AlertLevel / AlertCategory)
// ---------------------------------------------------------------------------
export type AlertLevel = "info" | "warning" | "critical";

export type AlertCategory =
  | "do_critical"
  | "do_warning"
  | "do_predicted"
  | "ph_abnormal"
  | "temp_high"
  | "temp_low"
  | "anomaly"
  | "disease_risk";

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/schemas/alert.py:AlertBase / AlertRead)
// ---------------------------------------------------------------------------
export interface AlertBase {
  level: AlertLevel;
  category: AlertCategory;
  /** 中文人類可讀說明。 */
  message: string;
  /** 觸發當下水質讀數快照（DO/pH/Temp 等）。 */
  metric_snapshot: Record<string, unknown>;
}

export interface AlertRead extends AlertBase {
  id: number;
  pond_id: number;
  /** ISO 8601 datetime with timezone (`+00:00` / `Z`)；T2.6.1 後端 ReadDatetime 保證。 */
  triggered_at: string;
  /** ISO 8601 datetime with timezone；null 表示尚未 resolved。 */
  resolved_at: string | null;
}

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/schemas/latest.py:LatestMetrics / LatestStatusBlock / LatestResponse)
// ---------------------------------------------------------------------------
export interface LatestMetrics {
  do_mg_l: number | null;
  ph: number | null;
  temp_c: number | null;
}

export interface LatestStatusBlock {
  level: "normal" | "warning" | "critical" | null;
  do_trend: "rising" | "falling" | "stable" | null;
  predicted_do_30min: number | null;
  /** 當前活躍的警報 keys。T2.4 警報引擎接通後填值。 */
  warnings: string[];
}

export interface LatestResponse {
  pond_id: number;
  /** ISO 8601 datetime with timezone；無讀數時為 null。 */
  measured_at: string | null;
  metrics: LatestMetrics;
  status: LatestStatusBlock;
}

// ---------------------------------------------------------------------------
// CONTRACT(backend/app/main.py::_envelope) — error envelope shape
// ---------------------------------------------------------------------------
export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    /** 例如 RequestValidationError 會帶 details（陣列）；其他狀況可能省略。 */
    details?: unknown;
  };
}

/** 結構守備：判斷 unknown 是否為 backend envelope error 形態。 */
export function isApiErrorEnvelope(value: unknown): value is ApiErrorEnvelope {
  if (typeof value !== "object" || value === null) return false;
  const obj = value as { error?: unknown };
  if (typeof obj.error !== "object" || obj.error === null) return false;
  const err = obj.error as { code?: unknown; message?: unknown };
  return typeof err.code === "string" && typeof err.message === "string";
}

// ---------------------------------------------------------------------------
// Query params for list endpoints (backend Query() 參數)
// ---------------------------------------------------------------------------

/** CONTRACT(backend/app/api/alerts.py:list_alerts) */
export interface ListAlertsParams {
  /** open=只看未處理；all=含已 resolved。預設 open。 */
  status?: "open" | "all";
  level?: AlertLevel;
  pond_id?: number;
  /** ISO 8601 datetime 含時區。只回 triggered_at >= since 的警報。 */
  since?: string;
}

/** CONTRACT(backend/app/api/readings.py:list_readings) */
export interface ListReadingsParams {
  /** 時間範圍快捷選項；預設 24h。 */
  range?: "1h" | "24h" | "7d";
  /** 最多回傳筆數；省略 = 無限制（hard cap 由後端守）。 */
  limit?: number;
}
