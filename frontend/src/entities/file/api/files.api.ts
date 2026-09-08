import { apiUrl } from "@/shared/api/config";
import { apiRequest } from "@/shared/api/http";
import type { FileItem } from "../model/types";

export function listFiles(): Promise<FileItem[]> {
  return apiRequest<FileItem[]>("/files", {
    cache: "no-store",
    errorMessage: "Не удалось загрузить данные",
  });
}

export function getFileDownloadUrl(fileId: string): string {
  return apiUrl(`/files/${encodeURIComponent(fileId)}/download`);
}
