import { apiUrl } from "@/shared/api/config";
import { apiRequest } from "@/shared/api/http";
import type { FileItem } from "../model/types";

export function listFiles(signal?: AbortSignal): Promise<FileItem[]> {
  return apiRequest<FileItem[]>("/files", {
    signal,
    cache: "no-store",
    errorMessage: "Не удалось загрузить файлы",
  });
}

export function getFileDownloadUrl(fileId: string): string {
  return apiUrl(`/files/${encodeURIComponent(fileId)}/download`);
}
