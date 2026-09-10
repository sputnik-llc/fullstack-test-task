import { buildUrl, requestEmpty, requestJson } from "@/api/client";
import type { FileItem } from "@/api/types";

export function getFiles(signal?: AbortSignal): Promise<FileItem[]> {
  return requestJson<FileItem[]>("/files", { signal });
}

export function uploadFile(
  title: string,
  file: File,
  signal?: AbortSignal,
): Promise<FileItem> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);
  return requestJson<FileItem>("/files", {
    method: "POST",
    body: formData,
    signal,
  });
}

export function renameFile(
  id: string,
  title: string,
  signal?: AbortSignal,
): Promise<FileItem> {
  return requestJson<FileItem>(`/files/${id}`, {
    method: "PATCH",
    json: { title },
    signal,
  });
}

export function deleteFile(id: string, signal?: AbortSignal): Promise<void> {
  return requestEmpty(`/files/${id}`, { method: "DELETE", signal });
}

export function downloadUrl(id: string): string {
  return buildUrl(`/files/${id}/download`);
}
