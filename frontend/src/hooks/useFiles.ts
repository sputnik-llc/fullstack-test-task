"use client";

import { useCallback, useEffect, useState } from "react";

import { deleteFile, getFiles, renameFile, uploadFile } from "@/api/files";
import { PENDING_PROCESSING_STATUSES, type FileItem } from "@/api/types";
import { MAX_POLL_ATTEMPTS, POLL_INTERVAL_MS } from "@/lib/config";
import { isAbort, toMessage } from "@/lib/errors";

function hasUnfinished(files: FileItem[]): boolean {
  return files.some((file) =>
    PENDING_PROCESSING_STATUSES.includes(file.processing_status),
  );
}

export function useFiles() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (signal?: AbortSignal) => {
    try {
      setFiles(await getFiles(signal));
      setError(null);
    } catch (caught) {
      if (!isAbort(caught)) {
        setError(toMessage(caught));
      }
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const isProcessing = hasUnfinished(files);
  useEffect(() => {
    if (!isProcessing) {
      return;
    }
    let attemptsLeft = MAX_POLL_ATTEMPTS;
    const timer = setInterval(() => {
      attemptsLeft -= 1;
      if (attemptsLeft <= 0) {
        clearInterval(timer);
        return;
      }
      void load();
    }, POLL_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [isProcessing, load]);

  const run = useCallback(
    async (action: () => Promise<unknown>) => {
      try {
        await action();
      } catch (caught) {
        const message = toMessage(caught);
        await load();
        setError(message);
        throw caught;
      }
      await load();
    },
    [load],
  );

  return {
    files,
    isLoading,
    error,
    isProcessing,
    refresh: useCallback(() => load(), [load]),
    upload: useCallback(
      (title: string, file: File) => run(() => uploadFile(title, file)),
      [run],
    ),
    rename: useCallback(
      (id: string, title: string) => run(() => renameFile(id, title)),
      [run],
    ),
    remove: useCallback((id: string) => run(() => deleteFile(id)), [run]),
  };
}
