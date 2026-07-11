"use client";

import { useCallback, useEffect, useState } from "react";
import { fetchAlerts } from "../api/alerts";
import { fetchFiles } from "../api/files";
import { AlertItem, FileItem } from "../types/api";

export function useDashboardData() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const [filesData, alertsData] = await Promise.all([fetchFiles(), fetchAlerts()]);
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

  return {
    files,
    alerts,
    isLoading,
    errorMessage,
    setErrorMessage,
    loadData,
  };
}
