import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { DataPathPanel } from "./components/DataPathPanel";
import {
  barSegments, barSummary, coresText, defaultChoice, hostCoresCell, keyText, millionsText, percentText, pick,
} from "./dataPathText";
// Saved from the backend, kept current by backend/tests/test_frontend_fixture.py.
import dataJson from "./fixtures/dataPath.json";
import type { DataPathData } from "./types";

const data = dataJson as unknown as DataPathData;
const at = (mixId: string, loadPct: number, rateId = "estimate") =>
  pick(data, { mixId, loadPct, rateId });
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);

describe("picking a position", () => {
  it("starts on the mix at half of line rate with the estimated rate", () => {
    const d = pick(data, defaultChoice(data));
    expect([d.mix.id, d.rate.id, d.point.loadPct]).toEqual(["imix", "estimate", 50]);
    expect(d.rate.kind).toBe("estimate");
    expect(coresText(d.point.hostCoresNeeded)).toBe("31.7");
  });
  it("falls back to the default for an id the data does not hold", () => {
    const d = pick(data, { mixId: "nope", loadPct: 50, rateId: "nope" });
    expect([d.mix.id, d.rate.id]).toEqual(["imix", "estimate"]);
  });
  it("takes the nearest stop for a load between two", () => {
    expect(at("imix", 47).point.loadPct).toBe(50);
    expect(at("imix", 0).point.loadPct).toBe(10);
    expect(at("imix", 400).point.loadPct).toBe(100);
  });
  it("reads the worked numbers from the backend", () => {
    expect(millionsText(at("large", 100).point.packetsPerS)).toBe("32.5 million");
    expect(millionsText(at("imix", 100).point.packetsPerS)).toBe("130.9 million");
    expect(millionsText(at("small", 100).point.packetsPerS)).toBe("595.2 million");
    expect(coresText(at("large", 100).point.dataPathCores)).toBe("16.2");
    expect(coresText(at("imix", 100).point.dataPathCores)).toBe("53.4");
  });
});

describe("the bar of host cores", () => {
  it("is the real split while the host keeps up", () => {
    const p = at("imix", 50).point;
    const segs = barSegments(p, data.hostCores);
    expect(segs.map((s) => s.id)).toEqual(["control", "switching", "encryption", "tenant"]);
    expect(segs.map((s) => coresText(s.cores))).toEqual(["5.0", "21.8", "4.9", "32.3"]);
    expect(sum(segs.map((s) => s.share))).toBeCloseTo(1, 9);
    expect(sum(segs.map((s) => s.cores))).toBeCloseTo(data.hostCores, 9);
  });
  it("fills every stop of every case exactly, short or not", () => {
    for (const mix of data.mixes) {
      for (const c of mix.cases) {
        for (const p of c.points) {
          const segs = barSegments(p, data.hostCores);
          expect(sum(segs.map((s) => s.share))).toBeCloseTo(1, 9);
          expect(segs.every((s) => s.share >= 0)).toBe(true);
        }
      }
    }
  });
  it("gives the tenant nothing and keeps the control cores when the host is short", () => {
    const p = at("small", 100).point;
    const segs = barSegments(p, data.hostCores);
    expect(p.shortfallCores).toBeGreaterThan(0);
    expect(segs[0].cores).toBeCloseTo(data.nicModeHostCores, 9);
    expect(segs[3].cores).toBe(0);
    expect(segs[1].cores + segs[2].cores).toBeCloseTo(data.hostCores - data.nicModeHostCores, 9);
    expect(segs.map(keyText)).toEqual([
      "Control software: 5.0",
      "Switching and firewall: 53.0 of 198.4 needed",
      "Encryption: 6.0 of 22.3 needed",
      "Left for the tenant: 0.0",
    ]);
    // the squeeze keeps the two tasks in the proportion they need
    expect(segs[1].cores / segs[2].cores).toBeCloseTo(p.switchingCores / p.encryptionCores, 9);
  });
});

describe("the words", () => {
  it("says how short the host is", () => {
    const p = at("small", 100).point;
    expect(hostCoresCell(p, data.hostCores)).toBe("all 64, 161.7 short");
    expect(barSummary(p, data.hostCores)).toBe("225.7 cores needed, 64 in the host: 161.7 short");
    expect(percentText(p.carriedShare)).toBe("27%");
  });
  it("says what is left when it keeps up", () => {
    const p = at("imix", 50).point;
    expect(hostCoresCell(p, data.hostCores)).toBe("31.7");
    expect(barSummary(p, data.hostCores)).toBe(
      "31.7 of 64 host cores spent on infrastructure, 32.3 left for the tenant",
    );
  });
  it("keeps one decimal and groups thousands", () => {
    expect(coresText(5)).toBe("5.0");
    expect(coresText(1234.56)).toBe("1,234.6");
  });
});

describe("the panel", () => {
  const html = (mixId: string, loadPct: number, rateId = "estimate") =>
    renderToStaticMarkup(
      createElement(DataPathPanel, { data, choice: { mixId, loadPct, rateId }, onChoice: () => {} }),
    );
  it("shows the assumed rates next to the result and labels the estimate", () => {
    const out = html("imix", 50);
    expect(out).toContain("31.7 of the host&#x27;s 64 cores go to infrastructure");
    expect(out).toContain("3 million per core (the twin&#x27;s estimate)");
    expect(out).toContain("39.02 Gb/s per core (Intel&#x27;s measurement, encryption alone)");
    expect(out).toContain("up to 300 CPU cores");
    expect(out).toContain("not what NIC mode means");
  });
  it("labels a measured rate as measured", () => {
    expect(html("imix", 50, "measured-conntrack")).toContain("1.8 million per core (measured)");
  });
  it("shows a shortfall and a drop rate at 64-byte packets, not a tenant count", () => {
    const out = html("small", 100);
    expect(out).toContain("The host is 161.7 cores short");
    expect(out).toContain("carries 27% of this traffic and drops 436.1 million packets a second");
    expect(out).not.toContain("are left for the tenant.");
    expect(out).toContain('class="datapath-bar short"');
    expect(out).toContain("Cores the host does not have: 161.7");
    expect(html("imix", 50)).not.toContain("Cores the host does not have");
  });
});
