"use client";

import { Badge } from "react-bootstrap";
import type { AlertLevel } from "../model/types";

type BadgeVariant = "danger" | "warning" | "success" | "secondary";

const alertBadgeVariants = {
  critical: "danger",
  warning: "warning",
  info: "success",
} satisfies Record<AlertLevel, BadgeVariant>;

const alertLevelLabels = {
  critical: "Критический",
  warning: "Предупреждение",
  info: "Информация",
} satisfies Record<AlertLevel, string>;


function getAlertBadgeVariant(level: string): BadgeVariant {
  return Object.prototype.hasOwnProperty.call(alertBadgeVariants, level)
    ? alertBadgeVariants[level as AlertLevel]
    : "secondary";
}


export function AlertLevelBadge({ level }: { level: AlertLevel }) {
  const label = Object.prototype.hasOwnProperty.call(alertLevelLabels, level)
    ? alertLevelLabels[level]
    : level;
  return <Badge bg={getAlertBadgeVariant(level)}>{label}</Badge>;
}
