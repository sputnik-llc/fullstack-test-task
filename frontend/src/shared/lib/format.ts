/** Presentation helpers shared across features. */

export function formatDate(value: string): string {
  return new Intl.DateTimeFormat("ru-RU", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatSize(size: number): string {
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

/** Compact, human-readable summary of the metadata dict produced by the scan. */
export function formatMetadata(metadata: Record<string, unknown> | null): string {
  if (!metadata) return "—";
  const parts: string[] = [];
  if (typeof metadata.line_count === "number") parts.push(`Строк: ${metadata.line_count}`);
  if (typeof metadata.char_count === "number") parts.push(`Символов: ${metadata.char_count}`);
  if (typeof metadata.approx_page_count === "number")
    parts.push(`Страниц: ~${metadata.approx_page_count}`);
  return parts.join(", ") || "—";
}
