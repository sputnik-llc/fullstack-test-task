const KB = 1024;
const MB = KB * 1024;

export function formatDate(value: string): string {
  return new Intl.DateTimeFormat("ru-RU", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatSize(size: number): string {
  if (size < KB) {
    return `${size} B`;
  }
  if (size < MB) {
    return `${(size / KB).toFixed(1)} KB`;
  }
  return `${(size / MB).toFixed(1)} MB`;
}
