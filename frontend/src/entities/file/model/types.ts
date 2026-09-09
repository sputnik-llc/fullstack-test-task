export type ProcessingStatus = "uploaded" | "processing" | "processed" | "failed";

export type ScanStatus = "suspicious" | "clean" | "failed";

export type ScanReason = "suspicious_extension" | "file_too_large" | "pdf_mime_type_mismatch" | "stored_file_not_found";

export type FileItem = {
  id: string;
  title: string;
  original_name: string;
  mime_type: string;
  size: number;
  processing_status: ProcessingStatus;
  scan_status: ScanStatus | null;
  scan_details: string[] | null;
  requires_attention: boolean;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type FilePage = {
  items: FileItem[];
  next_cursor: string | null;
};
