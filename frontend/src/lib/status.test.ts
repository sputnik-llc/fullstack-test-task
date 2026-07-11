import { describe, expect, it } from "vitest";

import { getLevelVariant, getProcessingVariant } from "./status";

describe("getLevelVariant", () => {
  it("critical → danger", () => expect(getLevelVariant("critical")).toBe("danger"));
  it("warning → warning", () => expect(getLevelVariant("warning")).toBe("warning"));
  it("info → success (default)", () => expect(getLevelVariant("info")).toBe("success"));
});

describe("getProcessingVariant", () => {
  it("failed → danger", () => expect(getProcessingVariant("failed")).toBe("danger"));
  it("processing → warning", () => expect(getProcessingVariant("processing")).toBe("warning"));
  it("processed → success", () => expect(getProcessingVariant("processed")).toBe("success"));
  it("uploaded → secondary (default)", () => expect(getProcessingVariant("uploaded")).toBe("secondary"));
});
