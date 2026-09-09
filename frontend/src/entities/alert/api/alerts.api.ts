import { apiRequest } from "@/shared/api/http";
import type { AlertPage } from "../model/types";

export function listAlerts(
  { limit, cursor }: { limit: number; cursor: string | null },
  signal?: AbortSignal,
): Promise<AlertPage> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor !== null) params.set("cursor", cursor);
  return apiRequest<AlertPage>(`/alerts?${params}`, {
    signal,
    cache: "no-store",
    errorMessage: "Не удалось загрузить алерты",
  });
}
