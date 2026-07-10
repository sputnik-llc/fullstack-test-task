import { apiFetch } from "./client";
import type { AlertItem } from "@/types/alert";

export async function listAlerts(): Promise<AlertItem[]> {
  const response = await apiFetch("/alerts");
  if (!response.ok) {
    throw new Error("Не удалось загрузить данные");
  }
  return response.json() as Promise<AlertItem[]>;
}
