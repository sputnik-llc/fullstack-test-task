import { useCallback, useEffect, useState } from "react";
import { listAlerts } from "@/entities/alert/api/alerts.api";
import type { AlertItem } from "@/entities/alert/model/types";
import { listFiles } from "@/entities/file/api/files.api";
import type { FileItem } from "@/entities/file/model/types";

export function useFilesPage() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [showUploadModal, setShowUploadModal] = useState(false);

  const refresh = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const [nextFiles, nextAlerts] = await Promise.all([
        listFiles(),
        listAlerts(),
      ]);
      setFiles(nextFiles);
      setAlerts(nextAlerts);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function onUploaded() {
    setShowUploadModal(false);
    await refresh();
  }

  return {
    files, alerts, isLoading, errorMessage, refresh, showUploadModal,
    openUploadModal: () => setShowUploadModal(true),
    closeUploadModal: () => setShowUploadModal(false),
    onUploaded, setErrorMessage,
  };
}
