"use client";

import { Badge } from "react-bootstrap";
import type { ProcessingStatus, ScanStatus } from "../model/types";

type BadgeVariant = "danger" | "warning" | "success" | "secondary";

const processingBadgeVariants = {
  uploaded: "secondary",
  processing: "warning",
  processed: "success",
  failed: "danger",
} satisfies Record<ProcessingStatus, BadgeVariant>;

const scanBadgeVariants = {
  suspicious: "warning",
  clean: "success",
  failed: "danger",
} satisfies Record<ScanStatus, BadgeVariant>;

const processingStatusLabels = {
  uploaded: "Загружен",
  processing: "Обрабатывается",
  processed: "Обработан",
  failed: "Ошибка",
} satisfies Record<ProcessingStatus, string>;

const scanStatusLabels = {
  suspicious: "Подозрительный",
  clean: "Без замечаний",
  failed: "Ошибка",
} satisfies Record<ScanStatus, string>;


function getProcessingBadgeVariant(status: string): BadgeVariant {
  return Object.prototype.hasOwnProperty.call(processingBadgeVariants, status)
    ? processingBadgeVariants[status as ProcessingStatus]
    : "secondary";
}


export function FileStatusBadge({ status }: { status: ProcessingStatus }) {
  const label = Object.prototype.hasOwnProperty.call(processingStatusLabels, status)
    ? processingStatusLabels[status]
    : status;
  return <Badge bg={getProcessingBadgeVariant(status)}>{label}</Badge>;
}

function getScanBadgeVariant(status: string | null): BadgeVariant {
  return status !== null && Object.prototype.hasOwnProperty.call(scanBadgeVariants, status)
    ? scanBadgeVariants[status as ScanStatus]
    : "secondary";
}

export function FileScanStatusBadge({ status }: { status: ScanStatus | null }) {
  const label = status && Object.prototype.hasOwnProperty.call(scanStatusLabels, status)
    ? scanStatusLabels[status]
    : status || "Неизвестно";
  return <Badge bg={getScanBadgeVariant(status)}>{label}</Badge>;
}
