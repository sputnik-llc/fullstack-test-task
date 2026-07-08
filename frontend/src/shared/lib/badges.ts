/** Map domain status/level strings to Bootstrap badge variants. */
export type BadgeVariant = "danger" | "warning" | "success" | "secondary";

export function levelVariant(level: string): BadgeVariant {
  if (level === "critical") return "danger";
  if (level === "warning") return "warning";
  return "success";
}

export function processingVariant(status: string): BadgeVariant {
  if (status === "failed") return "danger";
  if (status === "processing") return "warning";
  if (status === "processed") return "success";
  return "secondary";
}
