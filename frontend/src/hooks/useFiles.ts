import { useCallback, useState } from "react";

import { api } from "@/api/client";
import type { FileItem, PaginatedResponse } from "@/types";

export function useFiles(initialPage = 1, pageSize = 20) {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(initialPage);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    async (p: number = page) => {
      setIsLoading(true);
      setError(null);
      try {
        const data = await api.get<PaginatedResponse<FileItem>>(
          `/files?page=${p}&page_size=${pageSize}`
        );
        setFiles(data.items);
        setTotal(data.total);
        setPage(data.page);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Не удалось загрузить файлы");
      } finally {
        setIsLoading(false);
      }
    },
    [page, pageSize]
  );

  const upload = useCallback(
    async (title: string, file: File) => {
      const form = new FormData();
      form.append("title", title.trim());
      form.append("file", file);
      await api.post<FileItem>("/files", form);
      await load(1);
    },
    [load]
  );

  return { files, total, page, isLoading, error, load, upload };
}
