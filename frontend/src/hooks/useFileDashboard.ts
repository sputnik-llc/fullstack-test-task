import { useCallback, useEffect, useState } from "react";
import { getFiles, uploadFile } from "../api/files";
import { getAlerts } from "../api/alerts";
import type { AlertItem } from "../types/alert";
import type { FileItem } from "../types/file";

type UseFileDashboardResult = {
  files: FileItem[];
  alerts: AlertItem[];
  isLoading: boolean;
  isSubmitting: boolean;
  errorMessage: string | null;
  loadData: () => Promise<void>;
  submitFile: (title: string, file: File | null) => Promise<boolean>;
};

export function useFileDashboard(): UseFileDashboardResult {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadData = useCallback(async (): Promise<void> => {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const [filesData, alertsData] = await Promise.all([
        getFiles(),
        getAlerts(),
      ]);

      setFiles(filesData);
      setAlerts(alertsData);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Произошла ошибка",
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function submitFile(
    title: string,
    file: File | null,
  ): Promise<boolean> {
    const normalizedTitle = title.trim();

    if (!normalizedTitle || !file) {
      setErrorMessage("Укажите название и выберите файл");
      return false;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      await uploadFile(normalizedTitle, file);
      await loadData();

      return true;
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Произошла ошибка",
      );

      return false;
    } finally {
      setIsSubmitting(false);
    }
  }

  return {
    files,
    alerts,
    isLoading,
    isSubmitting,
    errorMessage,
    loadData,
    submitFile,
  };
}
