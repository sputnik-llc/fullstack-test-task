import { apiRequest } from "./clients";
import type { AlertItem } from "../types/alert";

export function getAlerts(): Promise<AlertItem[]> {
  return apiRequest<AlertItem[]>("/alerts", {
    cache: "no-store",
  });
}
