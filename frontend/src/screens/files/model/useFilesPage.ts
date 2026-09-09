import { useState } from "react";
import { listAlerts } from "@/entities/alert/api/alerts.api";
import { listFiles } from "@/entities/file/api/files.api";
import { useCursorPagination } from "@/shared/model/useCursorPagination";

const PAGE_SIZE = 10;
const loadFiles = (cursor: string | null, signal: AbortSignal) =>
  listFiles({ limit: PAGE_SIZE, cursor }, signal);
const loadAlerts = (cursor: string | null, signal: AbortSignal) =>
  listAlerts({ limit: PAGE_SIZE, cursor }, signal);

export function useFilesPage() {
  const files = useCursorPagination(loadFiles);
  const alerts = useCursorPagination(loadAlerts);
  const [showUploadModal, setShowUploadModal] = useState(false);

  function refresh() {
    void files.refresh();
    void alerts.refresh();
  }

  function onUploaded() {
    setShowUploadModal(false);
    void files.reset();
    void alerts.reset();
  }

  return {
    files, alerts, refresh, showUploadModal,
    openUploadModal: () => setShowUploadModal(true),
    closeUploadModal: () => setShowUploadModal(false),
    onUploaded,
  };
}
