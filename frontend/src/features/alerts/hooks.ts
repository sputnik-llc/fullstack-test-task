"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/shared/api/client";
import { fetchAlerts } from "./api";
import type { AlertItem } from "./types";

type AlertsState = {
  alerts: AlertItem[];
  isLoading: boolean;
  error: string | null;
  reload: () => Promise<void>;
};

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return "Произошла ошибка при загрузке алертов";
}

export function useAlerts(): AlertsState {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setAlerts(await fetchAlerts());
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

  return { alerts, isLoading, error, reload };
}
