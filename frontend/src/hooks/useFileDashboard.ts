import { useCallback, useEffect, useState } from "react";
import { listAlerts } from "@/lib/api/alerts";
import { listFiles } from "@/lib/api/files";
import type { AlertItem } from "@/types/alert";
import type { FileItem } from "@/types/file";

export function useFileDashboard() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const [filesData, alertsData] = await Promise.all([listFiles(), listAlerts()]);
      setFiles(filesData);
      setAlerts(alertsData);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return { files, alerts, isLoading, errorMessage, setErrorMessage, refetch: loadData };
}
