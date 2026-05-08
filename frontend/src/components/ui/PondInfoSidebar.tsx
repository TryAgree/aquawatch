import { Card } from "@/components/ui/Card";
import { formatRelativeTime } from "@/lib/formatRelativeTime";
import { SPECIES_LABEL } from "@/lib/species";
import type { PondRead } from "@/types/api";

/**
 * 池基本資料側邊面板（PondDetail 右側 / mobile 全寬）。
 *
 * 對齊 ARCHITECTURE.md §9.2「右側固定面板：池基本資料、放苗天數」。
 */
interface PondInfoSidebarProps {
  pond: PondRead;
}

interface RowProps {
  label: string;
  value: string;
}

function Row({ label, value }: RowProps) {
  return (
    <div className="flex justify-between items-baseline gap-3">
      <span className="text-xs text-text-tertiary">{label}</span>
      <span className="text-sm num text-text-primary text-right">{value}</span>
    </div>
  );
}

export function PondInfoSidebar({ pond }: PondInfoSidebarProps) {
  return (
    <Card>
      <h3 className="text-sm font-semibold mb-4">池資訊</h3>
      <div className="space-y-3">
        <Row label="名稱" value={pond.name} />
        <Row label="物種" value={SPECIES_LABEL[pond.species]} />
        <Row label="水量" value={`${pond.volume_m3.toFixed(0)} m³`} />
        <Row label="放養密度" value={`${pond.stocking_density.toFixed(0)} 尾/m³`} />
        <Row label="放苗日期" value={pond.stocked_at} />
        <Row label="養殖天數" value={formatRelativeTime(pond.stocked_at)} />
        <Row label="狀態" value={pond.status} />
      </div>
    </Card>
  );
}
