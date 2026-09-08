"use client";

import { Badge } from "react-bootstrap";
import type { ProcessingStatus } from "../model/types";

type BadgeVariant = "danger" | "warning" | "success" | "secondary";

const processingBadgeVariants = {
  uploaded: "secondary",
  processing: "warning",
  processed: "success",
  failed: "danger",
} satisfies Record<ProcessingStatus, BadgeVariant>;


function getProcessingBadgeVariant(status: string): BadgeVariant {
  return Object.prototype.hasOwnProperty.call(processingBadgeVariants, status)
    ? processingBadgeVariants[status as ProcessingStatus]
    : "secondary";
}


export function FileStatusBadge({ status }: { status: ProcessingStatus }) {
  return <Badge bg={getProcessingBadgeVariant(status)}>{status}</Badge>;
}
