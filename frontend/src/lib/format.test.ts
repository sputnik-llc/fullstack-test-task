import { describe, expect, it } from "vitest";

import { formatDate, formatSize } from "./format";

describe("formatSize", () => {
  it("bytes below 1 KB", () => {
    expect(formatSize(512)).toBe("512 B");
  });

  it("kilobytes with one decimal", () => {
    expect(formatSize(1536)).toBe("1.5 KB");
  });

  it("boundary at 1024 is KB", () => {
    expect(formatSize(1024)).toBe("1.0 KB");
  });

  it("megabytes", () => {
    expect(formatSize(11 * 1024 * 1024)).toBe("11.0 MB");
  });
});

describe("formatDate", () => {
  it("renders the year for a valid ISO date", () => {
    expect(formatDate("2026-07-10T12:00:00Z")).toMatch(/2026/);
  });
});
