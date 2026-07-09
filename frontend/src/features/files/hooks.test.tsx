import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useFiles } from "./hooks";
import type { FileItem } from "./types";

function ok(body: unknown) {
  return { ok: true, status: 200, json: async () => body };
}

function makeFile(over: Partial<FileItem> = {}): FileItem {
  return {
    id: "1",
    title: "note",
    original_name: "note.txt",
    mime_type: "text/plain",
    size: 12,
    processing_status: "processed",
    scan_status: "clean",
    scan_details: null,
    metadata_json: null,
    requires_attention: false,
    created_at: "2026-07-09T10:00:00Z",
    updated_at: "2026-07-09T10:00:00Z",
    ...over,
  };
}

describe("useFiles", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it("loads files on mount", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(ok([makeFile({ title: "a" })])));
    const { result } = renderHook(() => useFiles(60000));

    await waitFor(() => expect(result.current.files).toHaveLength(1));
    expect(result.current.files[0].title).toBe("a");
    expect(result.current.isLoading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it("exposes the API error message on failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
        json: async () => ({ detail: "boom" }),
      }),
    );
    const { result } = renderHook(() => useFiles(60000));

    await waitFor(() => expect(result.current.error).toBe("boom"));
    expect(result.current.files).toEqual([]);
  });

  it("polls while a file is still processing", async () => {
    vi.useFakeTimers();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(ok([makeFile({ processing_status: "processing" })]))
      .mockResolvedValueOnce(ok([makeFile({ processing_status: "processed" })]))
      .mockResolvedValue(ok([makeFile({ processing_status: "processed" })]));
    vi.stubGlobal("fetch", fetchMock);

    const { result } = renderHook(() => useFiles(1000));

    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(result.current.files[0]?.processing_status).toBe("processing");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1000);
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(result.current.files[0]?.processing_status).toBe("processed");
  });
});
