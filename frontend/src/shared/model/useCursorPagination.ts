import { useCallback, useEffect, useRef, useState } from "react";

type Page<T> = { items: T[]; next_cursor: string | null };
type LoadPage<T> = (cursor: string | null, signal: AbortSignal) => Promise<Page<T>>;

export function useCursorPagination<T>(loadPage: LoadPage<T>) {
  const [items, setItems] = useState<T[]>([]);
  const [history, setHistory] = useState<(string | null)[]>([null]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const activeRequest = useRef<AbortController | null>(null);

  const load = useCallback(async (nextHistory: (string | null)[]) => {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const page = await loadPage(nextHistory[nextHistory.length - 1], controller.signal);
      if (controller.signal.aborted) return;
      setItems(page.items);
      setNextCursor(page.next_cursor);
      setHistory(nextHistory);
    } catch (error) {
      if (!controller.signal.aborted) {
        setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка");
      }
    } finally {
      if (!controller.signal.aborted) setIsLoading(false);
    }
  }, [loadPage]);

  useEffect(() => {
    void load([null]);
    return () => activeRequest.current?.abort();
  }, [load]);

  return {
    items, isLoading, errorMessage,
    refresh: () => load(history),
    reset: () => load([null]),
    pagination: {
      page: history.length,
      hasNext: nextCursor !== null,
      onNext: () => {
        if (!isLoading && nextCursor !== null) void load([...history, nextCursor]);
      },
      onPrevious: () => {
        if (!isLoading && history.length > 1) void load(history.slice(0, -1));
      },
    },
  };
}
