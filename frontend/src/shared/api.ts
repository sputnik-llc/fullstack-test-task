import { AlertItem } from "../entities/alert";
import { FileItem } from "../entities/file";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, init);

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export async function fetchDashboardData() {
  const [files, alerts] = await Promise.all([
    request<FileItem[]>("/files", { cache: "no-store" }),
    request<AlertItem[]>("/alerts", { cache: "no-store" }),
  ]);

  return { files, alerts };
}

export async function uploadFile(title: string, file: File): Promise<FileItem> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);

  return request<FileItem>("/files", {
    method: "POST",
    body: formData,
  });
}

export function getDownloadUrl(fileId: string): string {
  return `${API_URL}/files/${fileId}/download`;
}
