import { describe, expect, it } from "vitest";

import { formatSize } from "./format";

describe("formatSize", () => {
  it("formats bytes", () => {
    expect(formatSize(512)).toBe("512 B");
  });

  it("formats kilobytes", () => {
    expect(formatSize(1536)).toBe("1.5 KB");
  });

  it("formats megabytes", () => {
    expect(formatSize(2 * 1024 * 1024)).toBe("2.0 MB");
  });
});
