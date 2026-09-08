import type { FileItem } from "@/entities/file/model/types";
import { apiRequest } from "@/shared/api/http";

export function uploadFile(title: string, file: File): Promise<FileItem> {
  const body = new FormData();
  body.append("title", title);
  body.append("file", file);

  return apiRequest<FileItem>("/files", {
    method: "POST",
    body,
    errorMessage: "Не удалось загрузить файл",
  });
}
