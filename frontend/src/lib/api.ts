import { AlertItem, FileItem } from "@/domain/types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function getFiles(): Promise<FileItem[]> {
  const response = await fetch(`${API_BASE_URL}/files`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error("Не удалось загрузить данные");
  }
  return (await response.json()) as FileItem[];
}

export async function getAlerts(): Promise<AlertItem[]> {
  const response = await fetch(`${API_BASE_URL}/alerts`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error("Не удалось загрузить данные");
  }
  return (await response.json()) as AlertItem[];
}

export async function uploadFile(title: string, file: File): Promise<void> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/files`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    throw new Error("Не удалось загрузить файл");
  }
}

export function fileDownloadUrl(id: string): string {
  return `${API_BASE_URL}/files/${id}/download`;
}
