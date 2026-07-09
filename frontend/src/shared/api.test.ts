import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchDashboardData, getDownloadUrl, uploadFile } from "./api";

describe("api helpers", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("loads files and alerts in one call", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [{ id: "file-1" }],
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => [{ id: 1 }],
      });

    vi.stubGlobal("fetch", fetchMock);

    await expect(fetchDashboardData()).resolves.toEqual({
      files: [{ id: "file-1" }],
      alerts: [{ id: 1 }],
    });
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/files", {
      cache: "no-store",
    });
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/alerts", {
      cache: "no-store",
    });
  });

  it("uploads a file with multipart form data", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: "file-1" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const file = new File(["content"], "report.txt", { type: "text/plain" });

    await expect(uploadFile("Report", file)).resolves.toEqual({ id: "file-1" });

    const [, init] = fetchMock.mock.calls[0];
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/files");
    expect(init.method).toBe("POST");
    expect(init.body).toBeInstanceOf(FormData);
  });

  it("builds download urls", () => {
    expect(getDownloadUrl("file-1")).toBe("http://localhost:8000/files/file-1/download");
  });
});
