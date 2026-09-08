"use client";

import { Badge } from "react-bootstrap";
import type { AlertLevel } from "../model/types";

type BadgeVariant = "danger" | "warning" | "success" | "secondary";

const alertBadgeVariants = {
  critical: "danger",
  warning: "warning",
  info: "success",
} satisfies Record<AlertLevel, BadgeVariant>;


function getAlertBadgeVariant(level: string): BadgeVariant {
  return Object.prototype.hasOwnProperty.call(alertBadgeVariants, level)
    ? alertBadgeVariants[level as AlertLevel]
    : "secondary";
}


export function AlertLevelBadge({ level }: { level: AlertLevel }) {
  return <Badge bg={getAlertBadgeVariant(level)}>{level}</Badge>;
}
