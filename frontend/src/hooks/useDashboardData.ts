"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchAlerts } from "../api/alerts";
import { fetchFiles } from "../api/files";
import { AlertItem, FileItem } from "../types/api";

/** Backend intermediate statuses while Celery pipeline runs. */
const IN_FLIGHT_STATUSES = new Set(["uploaded", "processing"]);

const POLL_INTERVAL_MS = 1500;
/** Safety stop if worker never finishes a file. */
const POLL_MAX_MS = 120_000;

export type LoadDataOptions = {
  /** When true, do not toggle the full-page/table spinner (background refresh). */
  silent?: boolean;
};

function hasInFlightFiles(files: FileItem[]): boolean {
  return files.some((file) => IN_FLIGHT_STATUSES.has(file.processing_status));
}

export function useDashboardData() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadInFlightRef = useRef(false);
  const pendingSilentRefreshRef = useRef(false);
  const pollStartedAtRef = useRef<number | null>(null);

  const loadData = useCallback(async (options: LoadDataOptions = {}) => {
    const silent = options.silent ?? false;

    // Coalesce concurrent loads: keep latest intent as a queued silent refresh.
    if (loadInFlightRef.current) {
      pendingSilentRefreshRef.current = true;
      return;
    }
    loadInFlightRef.current = true;

    if (silent) {
      setIsRefreshing(true);
    } else {
      setIsLoading(true);
    }
    setErrorMessage(null);

    try {
      const [filesData, alertsData] = await Promise.all([fetchFiles(), fetchAlerts()]);
      setFiles(filesData);
      setAlerts(alertsData);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
    } finally {
      loadInFlightRef.current = false;
      if (silent) {
        setIsRefreshing(false);
      } else {
        setIsLoading(false);
      }

      if (pendingSilentRefreshRef.current) {
        pendingSilentRefreshRef.current = false;
        // Defer to next tick to avoid recursive finally re-entry issues.
        window.setTimeout(() => {
          void loadData({ silent: true });
        }, 0);
      }
    }
  }, []);

  // Initial load
  useEffect(() => {
    void loadData();
  }, [loadData]);

  const needsPolling = useMemo(() => hasInFlightFiles(files), [files]);

  // Poll only while at least one file is still in uploaded/processing.
  useEffect(() => {
    if (!needsPolling) {
      pollStartedAtRef.current = null;
      return;
    }

    if (pollStartedAtRef.current === null) {
      pollStartedAtRef.current = Date.now();
    }

    // Immediate silent refresh shortly after detecting in-flight files,
    // so UI catches processed state without waiting full interval.
    const kickoffId = window.setTimeout(() => {
      void loadData({ silent: true });
    }, 400);

    const intervalId = window.setInterval(() => {
      const startedAt = pollStartedAtRef.current;
      if (startedAt !== null && Date.now() - startedAt > POLL_MAX_MS) {
        return;
      }
      void loadData({ silent: true });
    }, POLL_INTERVAL_MS);

    return () => {
      window.clearTimeout(kickoffId);
      window.clearInterval(intervalId);
    };
  }, [needsPolling, loadData]);

  return {
    files,
    alerts,
    isLoading,
    isRefreshing,
    errorMessage,
    setErrorMessage,
    loadData,
    needsPolling,
  };
}
