import { useCallback, useState } from "react";

import { api } from "@/api/client";
import type { AlertItem, PaginatedResponse } from "@/types";

export function useAlerts(initialPage = 1, pageSize = 20) {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(initialPage);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    async (p: number = page) => {
      setIsLoading(true);
      setError(null);
      try {
        const data = await api.get<PaginatedResponse<AlertItem>>(
          `/alerts?page=${p}&page_size=${pageSize}`
        );
        setAlerts(data.items);
        setTotal(data.total);
        setPage(data.page);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Не удалось загрузить алерты");
      } finally {
        setIsLoading(false);
      }
    },
    [page, pageSize]
  );

  return { alerts, total, page, isLoading, error, load };
}
