import { apiUrl } from "./config";

export class ApiError extends Error {
  constructor(message: string, public readonly status: number, public readonly code?: string) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = RequestInit & { errorMessage?: string };

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { errorMessage = "Не удалось выполнить запрос", ...requestOptions } = options;
  // Keep FormData intact: the browser supplies its Content-Type and boundary.
  const response = await fetch(apiUrl(path), requestOptions);

  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null);
    let code: string | undefined;
    if (payload !== null && typeof payload === "object" && "detail" in payload) {
      const detail = payload.detail;
      if (detail !== null && typeof detail === "object" && "code" in detail && typeof detail.code === "string") {
        code = detail.code;
      }
    }
    throw new ApiError(errorMessage, response.status, code);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
