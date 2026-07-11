import { API_BASE_URL } from "../config/env";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function parseDetail(response: Response): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail)) {
      return "Ошибка валидации";
    }
  } catch {
    // ignore
  }
  return `Ошибка запроса (${response.status})`;
}

export async function httpGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store" });
  if (!response.ok) {
    throw new ApiError(await parseDetail(response), response.status);
  }
  return (await response.json()) as T;
}

export async function httpPostForm<T>(path: string, body: FormData): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    body,
  });
  if (!response.ok) {
    throw new ApiError(await parseDetail(response), response.status);
  }
  return (await response.json()) as T;
}

export function downloadUrl(fileId: string): string {
  return `${API_BASE_URL}/files/${fileId}/download`;
}
