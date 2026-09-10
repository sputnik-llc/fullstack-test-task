import { API_URL } from "@/lib/config";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = {
  method?: string;
  body?: BodyInit;
  json?: unknown;
  signal?: AbortSignal;
};

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const payload = await response.json();
    if (payload && typeof payload.detail === "string") {
      return payload.detail;
    }
  } catch {
    // тело не json или пустое — падать здесь не на чем
  }
  return `Запрос завершился с кодом ${response.status}`;
}

async function request(
  path: string,
  options: RequestOptions = {},
): Promise<Response> {
  const { method = "GET", body, json, signal } = options;

  const response = await fetch(`${API_URL}${path}`, {
    method,
    signal,
    cache: "no-store",
    headers:
      json === undefined ? undefined : { "Content-Type": "application/json" },
    body: json === undefined ? body : JSON.stringify(json),
  });

  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response), response.status);
  }
  return response;
}

export async function requestJson<T>(
  path: string,
  options?: RequestOptions,
): Promise<T> {
  const response = await request(path, options);
  return (await response.json()) as T;
}

export async function requestEmpty(
  path: string,
  options?: RequestOptions,
): Promise<void> {
  await request(path, options);
}

export function buildUrl(path: string): string {
  return `${API_URL}${path}`;
}
