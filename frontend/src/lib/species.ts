import type { Species } from "@/types/api";

/**
 * Species enum 對中文。CONTRACT(backend/app/models/pond.py:Species)。
 *
 * 元件層渲染池資訊時用：`SPECIES_LABEL[pond.species]`。
 * 不對 backend 改 enum value（contract 直連），只在前端 display 層轉中文。
 */
export const SPECIES_LABEL: Record<Species, string> = {
  white_shrimp: "白蝦",
  tilapia: "吳郭魚",
  grouper: "石斑",
  milkfish: "虱目魚",
  sea_bass: "金目鱸",
  other: "其他",
};
