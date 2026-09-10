import type { AlertLevel, ProcessingStatus } from "@/api/types";

/** Record по союзу: пропущенный статус — ошибка компиляции, а не тихий дефолт. */
const PROCESSING_VARIANTS: Record<ProcessingStatus, string> = {
  uploaded: "secondary",
  processing: "warning",
  processed: "success",
  failed: "danger",
};

const ALERT_VARIANTS: Record<AlertLevel, string> = {
  info: "success",
  warning: "warning",
  critical: "danger",
};

export function processingVariant(status: ProcessingStatus): string {
  return PROCESSING_VARIANTS[status];
}

export function alertVariant(level: AlertLevel): string {
  return ALERT_VARIANTS[level];
}
