"use client";

import { useCallback, useEffect, useState } from "react";

import { getAlerts } from "@/api/alerts";
import type { AlertItem } from "@/api/types";
import { POLL_INTERVAL_MS } from "@/lib/config";
import { isAbort, toMessage } from "@/lib/errors";

type Options = {
  pollWhile: boolean;
};

export function useAlerts({ pollWhile }: Options) {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (signal?: AbortSignal) => {
    try {
      setAlerts(await getAlerts(signal));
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

  useEffect(() => {
    if (!pollWhile) {
      return;
    }
    const timer = setInterval(() => void load(), POLL_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [pollWhile, load]);

  return {
    alerts,
    isLoading,
    error,
    refresh: useCallback(() => load(), [load]),
  };
}
