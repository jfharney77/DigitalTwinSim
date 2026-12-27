import { describe, expect, it } from "vitest";
import {
  DEFAULT_MONITOR,
  DEFAULT_MOUSE_RATE_HZ,
  MOUSE_RATES_HZ,
  changeText,
  isDefault,
  ledgerQuery,
  rateLabel,
  scanoutCaption,
} from "./ledgerQuery";
import staticCfg from "../static.json";

describe("ledgerQuery", () => {
  it("sends nothing for the defaults", () => {
    expect(ledgerQuery(DEFAULT_MONITOR, DEFAULT_MOUSE_RATE_HZ)).toBe("");
    expect(isDefault(DEFAULT_MONITOR, DEFAULT_MOUSE_RATE_HZ)).toBe(true);
  });

  it("names only what was chosen", () => {
    expect(ledgerQuery("aw2525hm-dp", 1000)).toBe("&monitor=aw2525hm-dp");
    expect(ledgerQuery("constant", 4000)).toBe("&mouseRateHz=4000");
    expect(ledgerQuery("144", 8000)).toBe("&monitor=144&mouseRateHz=8000");
    expect(isDefault("144", 1000)).toBe(false);
  });

  it("offers only mouse rates the hosted build has a snapshot for", () => {
    const baked = new Set(staticCfg.params.mouseRateHz.map(Number));
    for (const hz of MOUSE_RATES_HZ) {
      expect(hz === DEFAULT_MOUSE_RATE_HZ || baked.has(hz)).toBe(true);
    }
  });
});

describe("changeText", () => {
  it("says sooner, later or no change", () => {
    expect(changeText(-0.668)).toBe("0.668 ms sooner");
    expect(changeText(1.241)).toBe("1.241 ms later");
    expect(changeText(0)).toBe("no change");
  });
});

describe("labels", () => {
  it("formats a rate", () => {
    expect(rateLabel(4000)).toBe("4,000 Hz");
  });

  it("captions the scanout box only for a chosen monitor", () => {
    expect(scanoutCaption(null)).toBeNull();
    expect(scanoutCaption({ id: "constant", scanoutMs: 2 })).toBeNull();
    expect(scanoutCaption({ id: "aw2525hm-dp", scanoutMs: 1.332 })).toEqual(["1.332 ms", "this monitor"]);
  });
});
