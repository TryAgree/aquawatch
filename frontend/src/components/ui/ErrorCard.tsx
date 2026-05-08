import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

/**
 * Error 占位卡：顯示 user-friendly 訊息 + 重試按鈕。
 *
 * 訊息建議由呼叫端透過 `useApiError(error).message` 取得（已對映 backend codes）。
 */
interface ErrorCardProps {
  message: string;
  /** 點擊「重試」時呼叫；省略則不顯示按鈕。 */
  onRetry?: () => void;
}

export function ErrorCard({ message, onRetry }: ErrorCardProps) {
  return (
    <Card>
      <div className="flex flex-col gap-3">
        <div className="text-sm text-status-critical">{message}</div>
        {onRetry !== undefined && (
          <div>
            <Button variant="ghost" onClick={onRetry}>
              重試
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}
