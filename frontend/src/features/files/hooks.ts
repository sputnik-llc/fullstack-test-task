"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/shared/api/client";
import { fetchFiles } from "./api";
import type { FileItem } from "./types";

type FilesState = {
  files: FileItem[];
  isLoading: boolean;
  error: string | null;
  reload: () => Promise<void>;
};

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return "Произошла ошибка при загрузке файлов";
}

/**
 * Loads files and polls while any are still being processed, so the table
 * reflects scan results without a manual refresh.
 */
export function useFiles(pollIntervalMs = 3000): FilesState {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setFiles(await fetchFiles());
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  const hasPending = files.some(
    (f) => f.processing_status === "uploaded" || f.processing_status === "processing",
  );

  useEffect(() => {
    if (!hasPending) return;
    const timer = setInterval(() => void reload(), pollIntervalMs);
    return () => clearInterval(timer);
  }, [hasPending, reload, pollIntervalMs]);

  return { files, isLoading, error, reload };
}
