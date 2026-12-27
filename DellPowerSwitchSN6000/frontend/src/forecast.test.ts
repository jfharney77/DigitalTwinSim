import { describe, expect, it } from "vitest";
import {
  CHART_H,
  allGreen,
  berLabel,
  daysLabel,
  dbLabel,
  firstWatch,
  marginPoints,
  rateLabel,
  xDay,
  yMargin,
} from "./forecast";
import type { ForecastDay } from "./types";

// Rows as GET /api/linkforecast serves them (days 0, 6 and 20).
const day = (over: Partial<ForecastDay>): ForecastDay => ({
  day: 0, marginDb: 1.5, slopeDbPerDay: 0, daysToDrain: null, daysToGray: null,
  state: "healthy", correctedPerSec: 15800000, tailBin: 7,
  uncorrectablePerSec: 0, retransmitsPerSec: 0, ...over,
});
const DAYS = [
  day({}),
  day({ day: 6, marginDb: 1.198, slopeDbPerDay: -0.0488, daysToDrain: 24.5, daysToGray: 50.2, state: "watch" }),
  day({ day: 20, marginDb: 0.5, slopeDbPerDay: -0.05, daysToDrain: 10, daysToGray: 35, state: "watch", tailBin: 12 }),
];

describe("forecast helpers", () => {
  it("maps days and margins onto the chart", () => {
    expect(xDay(0, 20)).toBe(0);
    expect(xDay(20, 20)).toBe(220);
    expect(yMargin(2.0)).toBe(0);
    expect(yMargin(-1.5)).toBe(CHART_H);
    expect(yMargin(-9)).toBe(CHART_H);
    expect(marginPoints(DAYS).split(" ")).toHaveLength(3);
  });

  it("finds the first watch day and checks the counters stayed green", () => {
    expect(firstWatch(DAYS)?.day).toBe(6);
    expect(firstWatch([DAYS[0]])).toBeNull();
    expect(allGreen(DAYS)).toBe(true);
    expect(allGreen([day({ retransmitsPerSec: 3 })])).toBe(false);
  });

  it("labels numbers plainly", () => {
    expect(dbLabel(0.5)).toBe("+0.50 dB");
    expect(dbLabel(-1.25)).toBe("−1.25 dB");
    expect(daysLabel(null)).toBe("not falling");
    expect(daysLabel(10)).toBe("10.0 days");
    expect(daysLabel(475.2)).toBe("over a year");
    expect(rateLabel(95200000)).toBe("95.2 million/s");
    expect(rateLabel(149)).toBe("149/s");
    expect(berLabel(0.00485)).toBe("4.85e−3");
  });
});
