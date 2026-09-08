import { apiUrl } from "./config";

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) {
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
    throw new ApiError(errorMessage, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
