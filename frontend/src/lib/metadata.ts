function readNumber(
  metadata: Record<string, unknown>,
  key: string,
): number | null {
  const value = metadata[key];
  return typeof value === "number" ? value : null;
}

export function describeMetadata(
  metadata: Record<string, unknown> | null,
): string | null {
  if (!metadata) {
    return null;
  }

  const parts: string[] = [];
  const lines = readNumber(metadata, "line_count");
  const chars = readNumber(metadata, "char_count");
  const pages = readNumber(metadata, "approx_page_count");

  if (lines !== null) {
    parts.push(`строк: ${lines.toLocaleString("ru-RU")}`);
  }
  if (chars !== null) {
    parts.push(`символов: ${chars.toLocaleString("ru-RU")}`);
  }
  if (pages !== null) {
    parts.push(`страниц: ~${pages}`);
  }

  return parts.length > 0 ? parts.join(", ") : null;
}
