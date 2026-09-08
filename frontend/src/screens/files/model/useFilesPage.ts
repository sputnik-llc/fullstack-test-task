import { useCallback, useEffect, useRef, useState } from "react";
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
  const activeRequest = useRef<AbortController | null>(null);

  const refresh = useCallback(async () => {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const [nextFiles, nextAlerts] = await Promise.all([
        listFiles(controller.signal),
        listAlerts(controller.signal),
      ]);
      if (controller.signal.aborted) return;
      setFiles(nextFiles);
      setAlerts(nextAlerts);
    } catch (error) {
      if (!controller.signal.aborted) {
        setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
      }
    } finally {
      if (!controller.signal.aborted) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    return () => activeRequest.current?.abort();
  }, [refresh]);

  function onUploaded() {
    setShowUploadModal(false);
    void refresh();
  }

  return {
    files, alerts, isLoading, errorMessage, refresh, showUploadModal,
    openUploadModal: () => setShowUploadModal(true),
    closeUploadModal: () => setShowUploadModal(false),
    onUploaded,
  };
}
