import { apiRequest } from "@/shared/api/http";
import type { AlertItem } from "../model/types";

export function listAlerts(signal?: AbortSignal): Promise<AlertItem[]> {
  return apiRequest<AlertItem[]>("/alerts", {
    signal,
    cache: "no-store",
    errorMessage: "Не удалось загрузить алерты",
  });
}
