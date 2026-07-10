import { apiFetch } from "./client";
import type { FileItem } from "@/types/file";

export async function listFiles(): Promise<FileItem[]> {
  const response = await apiFetch("/files");
  if (!response.ok) {
    throw new Error("Не удалось загрузить данные");
  }
  return response.json() as Promise<FileItem[]>;
}

export async function uploadFile(title: string, file: File): Promise<FileItem> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);

  const response = await apiFetch("/files", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error("Не удалось загрузить файл");
  }

  return response.json() as Promise<FileItem>;
}
