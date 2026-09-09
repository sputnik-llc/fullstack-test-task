import { apiUrl } from "@/shared/api/config";
import { apiRequest } from "@/shared/api/http";
import type { FilePage } from "../model/types";

export function listFiles(
  { limit, cursor }: { limit: number; cursor: string | null },
  signal?: AbortSignal,
): Promise<FilePage> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor !== null) params.set("cursor", cursor);
  return apiRequest<FilePage>(`/files?${params}`, {
    signal,
    cache: "no-store",
    errorMessage: "Не удалось загрузить файлы",
  });
}

export function getFileDownloadUrl(fileId: string): string {
  return apiUrl(`/files/${encodeURIComponent(fileId)}/download`);
}
