import type { FileItem, ScanReason } from "../model/types";

const reasonMessages: Readonly<Record<string, string>> = {
  suspicious_extension: "suspicious extension",
  file_too_large: "file is larger than 10 MB",
  pdf_mime_type_mismatch: "pdf extension does not match mime type",
  stored_file_not_found: "stored file not found during metadata extraction",
} satisfies Record<ScanReason, string>;

export function formatScanDetails(file: Pick<FileItem, "original_name" | "scan_details">): string {
  if (file.scan_details === null) return "";
  if (file.scan_details.length === 0) return "no threats found";

  const extension = file.original_name.match(/\.[^.]+$/)?.[0].toLowerCase() ?? "";
  return file.scan_details.map((reason) => {
    if (reason === "suspicious_extension") return `${reasonMessages[reason]} ${extension}`.trim();
    return Object.prototype.hasOwnProperty.call(reasonMessages, reason) ? reasonMessages[reason] : reason;
  }).join(", ");
}
