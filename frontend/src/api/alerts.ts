import { requestJson } from "@/api/client";
import type { AlertItem } from "@/api/types";

export function getAlerts(signal?: AbortSignal): Promise<AlertItem[]> {
  return requestJson<AlertItem[]>("/alerts", { signal });
}
