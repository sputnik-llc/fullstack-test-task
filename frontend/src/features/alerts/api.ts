import { apiFetch } from "@/shared/api/client";
import type { AlertItem } from "./types";

export function fetchAlerts(): Promise<AlertItem[]> {
  return apiFetch<AlertItem[]>("/alerts");
}
