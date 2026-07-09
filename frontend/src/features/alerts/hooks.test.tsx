import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useAlerts } from "./hooks";
import type { AlertItem } from "./types";

function ok(body: unknown) {
  return { ok: true, status: 200, json: async () => body };
}

function makeAlert(over: Partial<AlertItem> = {}): AlertItem {
  return {
    id: 1,
    file_id: "f1",
    level: "info",
    message: "ok",
    created_at: "2026-07-09T10:00:00Z",
    ...over,
  };
}

describe("useAlerts", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("loads alerts on mount", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(ok([makeAlert({ level: "warning" })])));
    const { result } = renderHook(() => useAlerts());

    await waitFor(() => expect(result.current.alerts).toHaveLength(1));
    expect(result.current.alerts[0].level).toBe("warning");
    expect(result.current.isLoading).toBe(false);
  });

  it("exposes the API error message on failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
        json: async () => ({ detail: "nope" }),
      }),
    );
    const { result } = renderHook(() => useAlerts());

    await waitFor(() => expect(result.current.error).toBe("nope"));
  });
});
