import { useCallback, useEffect, useRef, useState } from "react";
import { listAlerts } from "@/entities/alert/api/alerts.api";
import type { AlertItem } from "@/entities/alert/model/types";
import { listFiles } from "@/entities/file/api/files.api";
import type { FileItem } from "@/entities/file/model/types";

const FILE_PAGE_SIZE = 20;

export function useFilesPage() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [cursorHistory, setCursorHistory] = useState<(string | null)[]>([null]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const activeRequest = useRef<AbortController | null>(null);

  const loadPage = useCallback(async (history: (string | null)[], refreshAlerts = false) => {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const [nextFiles, nextAlerts] = await Promise.all([
        listFiles({ limit: FILE_PAGE_SIZE, cursor: history[history.length - 1] }, controller.signal),
        refreshAlerts ? listAlerts(controller.signal) : Promise.resolve(null),
      ]);
      if (controller.signal.aborted) return;
      setFiles(nextFiles.items);
      setNextCursor(nextFiles.next_cursor);
      setCursorHistory(history);
      if (nextAlerts !== null) setAlerts(nextAlerts);
    } catch (error) {
      if (!controller.signal.aborted) {
        setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
      }
    } finally {
      if (!controller.signal.aborted) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPage([null], true);
    return () => activeRequest.current?.abort();
  }, [loadPage]);

  const refresh = () => loadPage(cursorHistory, true);

  function onUploaded() {
    setShowUploadModal(false);
    void loadPage([null], true);
  }

  return {
    files, alerts, isLoading, errorMessage, refresh, showUploadModal,
    openUploadModal: () => setShowUploadModal(true),
    closeUploadModal: () => setShowUploadModal(false),
    onUploaded,
    pagination: {
      page: cursorHistory.length,
      hasNext: nextCursor !== null,
      onNext: () => {
        if (!isLoading && nextCursor !== null) void loadPage([...cursorHistory, nextCursor]);
      },
      onPrevious: () => {
        if (!isLoading && cursorHistory.length > 1) void loadPage(cursorHistory.slice(0, -1));
      },
    },
  };
}
