import type { AlertLevel, ProcessingStatus, ScanStatus } from "@/api/types";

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

const SCAN_VARIANTS: Record<ScanStatus, string> = {
  pending: "secondary",
  clean: "success",
  suspicious: "warning",
  failed: "danger",
};

export function scanVariant(status: ScanStatus): string {
  return SCAN_VARIANTS[status];
}
