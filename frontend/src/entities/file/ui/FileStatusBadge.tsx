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


function getProcessingBadgeVariant(status: string): BadgeVariant {
  return Object.prototype.hasOwnProperty.call(processingBadgeVariants, status)
    ? processingBadgeVariants[status as ProcessingStatus]
    : "secondary";
}


export function FileStatusBadge({ status }: { status: ProcessingStatus }) {
  return <Badge bg={getProcessingBadgeVariant(status)}>{status}</Badge>;
}

function getScanBadgeVariant(status: string | null): BadgeVariant {
  return status !== null && Object.prototype.hasOwnProperty.call(scanBadgeVariants, status)
    ? scanBadgeVariants[status as ScanStatus]
    : "secondary";
}

export function FileScanStatusBadge({ status }: { status: ScanStatus | null }) {
  return <Badge bg={getScanBadgeVariant(status)}>{status || "unknown"}</Badge>;
}
