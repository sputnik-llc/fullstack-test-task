export function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

export function toMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Произошла ошибка";
}
