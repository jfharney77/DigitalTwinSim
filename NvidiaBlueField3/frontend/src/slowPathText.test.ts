import { describe, expect, it } from "vitest";
import { coresText, flowsText, packetsText } from "./slowPathText";

describe("slow-path number formats", () => {
  it("keeps a long flow's fraction of a core visible", () => {
    expect(coresText(0.000650195)).toBe("0.00065");
  });
  it("rounds large core counts", () => {
    expect(coresText(10.84)).toBe("10.8");
    expect(coresText(650.195)).toBe("650");
  });
  it("names millions of flows and groups the rest", () => {
    expect(flowsText(32_509_753)).toBe("32.5 million");
    expect(flowsText(32.5)).toBe("33");
    expect(packetsText(1_000_000)).toBe("1,000,000");
  });
});
