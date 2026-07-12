import { apiRequest } from "./clients";
import type { FileItem } from "../types/file";

export function getFiles(): Promise<FileItem[]> {
  return apiRequest<FileItem[]>("/files", {
    cache: "no-store",
  });
}

export function uploadFile(title: string, file: File): Promise<FileItem> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);

  return apiRequest<FileItem>("/files", {
    method: "POST",
    body: formData,
  });
}
