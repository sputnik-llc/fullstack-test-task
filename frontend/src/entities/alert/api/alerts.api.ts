import { apiRequest } from "@/shared/api/http";
import type { AlertItem } from "../model/types";

export function listAlerts(): Promise<AlertItem[]> {
  return apiRequest<AlertItem[]>("/alerts", {
    cache: "no-store",
    errorMessage: "Не удалось загрузить алерты",
  });
}
