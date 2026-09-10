export const PROCESSING_STATUSES = [
  "uploaded",
  "processing",
  "processed",
  "failed",
] as const;
export const SCAN_STATUSES = [
  "pending",
  "clean",
  "suspicious",
  "failed",
] as const;
export const ALERT_LEVELS = ["info", "warning", "critical"] as const;

export type ProcessingStatus = (typeof PROCESSING_STATUSES)[number];
export type ScanStatus = (typeof SCAN_STATUSES)[number];
export type AlertLevel = (typeof ALERT_LEVELS)[number];

export const PENDING_PROCESSING_STATUSES: readonly ProcessingStatus[] = [
  "uploaded",
  "processing",
];

export type FileItem = {
  id: string;
  title: string;
  original_name: string;
  mime_type: string;
  size: number;
  processing_status: ProcessingStatus;
  scan_status: ScanStatus;
  scan_details: string | null;
  metadata_json: Record<string, unknown> | null;
  requires_attention: boolean;
  created_at: string;
  updated_at: string;
};

export type AlertItem = {
  id: number;
  file_id: string;
  level: AlertLevel;
  message: string;
  created_at: string;
};
