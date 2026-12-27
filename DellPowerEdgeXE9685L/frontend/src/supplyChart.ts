// Geometry and wording for the supply-water chart (DCI-383). Pure: no React,
// no DOM, so `node --test` can run it. Every number drawn comes from
// GET /api/supply; nothing is computed here but pixels and sentences.

export interface CurvePointLike {
  supplyC: number;
  clock: number;
  firstClock: number;
}

export interface PlateLike {
  inletC: number;
  clock: number;
  dieC: number | null;
  gpuWatts: number | null;
  amplification: number | null;
  blindDieC: number;
  state: string;
  limitedBy: string;
}

export const W = 720;
export const H = 300;
export const PAD = { left: 52, right: 20, top: 44, bottom: 58 };
export const IW = W - PAD.left - PAD.right;
export const IH = H - PAD.top - PAD.bottom;
export const X_MIN = 20;
export const X_MAX = 65;
export const Y_MIN = 0.5;
export const Y_MAX = 1;

export const x = (supplyC: number) => PAD.left + ((supplyC - X_MIN) / (X_MAX - X_MIN)) * IW;
export const y = (clock: number) => PAD.top + IH - ((clock - Y_MIN) / (Y_MAX - Y_MIN)) * IH;
export const inRange = (supplyC: number) => supplyC >= X_MIN && supplyC <= X_MAX;

const px = (n: number) => Math.round(n * 10) / 10;
// Roughly how wide a 12 px label is, to decide which way it opens.
const textWidth = (text: string) => text.length * 6.6;

export function linePath(points: CurvePointLike[], pick: (p: CurvePointLike) => number): string {
  return points.map((p, i) => `${i ? "L" : "M"} ${px(x(p.supplyC))} ${px(y(pick(p)))}`).join(" ");
}

export const one = (n: number) => n.toFixed(1);
export const watts = (n: number) => Math.round(n).toLocaleString("en-US");
// A clock of 1 reads "full"; anything less reads as a percentage of full.
export const clockText = (clock: number) => (clock >= 1 ? "full clock" : `${one(clock * 100)} % clock`);

// Row 0 is the upper row; `kind` says which line the label belongs to.
export interface LineLabel {
  kind: "limit" | "runaway";
  x: number;
  textX: number;
  anchor: "start" | "end";
  row: 0 | 1;
  text: string;
}


// The two vertical lines get their labels above the plot, one row each, so
// the two texts cannot collide however close the temperatures are. Only the
// upper row's line passes through the lower row, so a lower-row text must
// not lie across the upper row's line. The arrangements are tried in a fixed
// order of preference and the first that keeps every text on the chart and
// off the other line is used.
export function lineLabels(fullClockLimitC: number, runawaySupplyC: number): LineLabel[] {
  const texts = [
    `full clocks up to ${one(fullClockLimitC)} °C`,
    `no steady state at full clock above ${one(runawaySupplyC)} °C`,
  ];
  const at = [fullClockLimitC, runawaySupplyC];
  const make = (i: number, row: 0 | 1, anchor: "start" | "end"): LineLabel => ({
    kind: i === 0 ? "limit" : "runaway",
    x: px(x(at[i])),
    textX: px(x(at[i]) + (anchor === "end" ? -5 : 5)),
    anchor,
    row,
    text: texts[i],
  });
  const span = (l: LineLabel) =>
    l.anchor === "end" ? [l.textX - textWidth(l.text), l.textX] : [l.textX, l.textX + textWidth(l.text)];
  const onChart = (l: LineLabel) => span(l)[0] >= 0 && span(l)[1] <= W;
  const shown = [0, 1].filter((i) => inRange(at[i]));
  if (shown.length === 0) return [];
  if (shown.length === 1) {
    const i = shown[0];
    const left = make(i, 1, "end");
    return [onChart(left) ? left : make(i, 1, "start")];
  }
  const anchors = ["end", "start"] as const;
  let fallback: LineLabel[] | null = null;
  for (const limitRow of [1, 0] as const) {
    for (const limitAnchor of anchors) {
      for (const runawayAnchor of anchors) {
        const pair = [make(0, limitRow, limitAnchor), make(1, limitRow === 1 ? 0 : 1, runawayAnchor)];
        const upper = pair.find((l) => l.row === 0)!;
        const [from, to] = span(pair.find((l) => l.row === 1)!);
        const clear = upper.x <= from || upper.x >= to;
        if (clear && pair.every(onChart)) return pair;
        if (clear && !fallback) fallback = pair;
      }
    }
  }
  return fallback ?? [make(0, 1, "end"), make(1, 0, "end")];
}

// Which side of the plot a limit that is off the chart lies on.
export function offChart(label: string, t: number): string | null {
  if (inRange(t)) return null;
  return `${label} is ${one(t)} °C, ${t < X_MIN ? "below" : "above"} the range drawn.`;
}

export function plateSentence(p: PlateLike, which: string): string {
  if (p.dieC === null || p.gpuWatts === null) {
    return `${which}: at ${one(p.inletC)} °C at its plate there is no steady temperature even at the lowest clock.`;
  }
  const head = `${which}: ${one(p.inletC)} °C at its plate, die ${one(p.dieC)} °C, ${watts(p.gpuWatts)} W, ${clockText(p.clock)}`;
  if (p.state === "over-limit") return `${head}. That is over the die limit at the lowest clock; a real GPU would shut down.`;
  if (p.limitedBy === "power cap") return `${head}, held by the 1,000 W cap.`;
  if (p.limitedBy === "temperature") return `${head}, held by the die limit.`;
  return `${head}. A model with no leakage would read ${one(p.blindDieC)} °C.`;
}

export function describe(
  supplyC: number,
  plates: PlateLike[],
  fullClockLimitC: number,
  runawaySupplyC: number,
): string {
  const last = plates[plates.length - 1];
  const now =
    last.dieC === null
      ? `At ${one(supplyC)} °C supply there is no steady die temperature.`
      : `At ${one(supplyC)} °C supply the GPU runs at ${clockText(last.clock)} with its die at ${one(last.dieC)} °C.`;
  return (
    `Clock against coolant supply temperature from ${X_MIN} to ${X_MAX} °C, estimates. ` +
    `Full clocks hold up to ${one(fullClockLimitC)} °C. ` +
    `Above ${one(runawaySupplyC)} °C there is no steady temperature at full clock. ${now}`
  );
}

// Only what differs from the endpoint's defaults goes on the URL, so the
// default view is the one request a static build has a snapshot of.
export function supplyQuery(supplyC: number, foul: number, layout: string, cap: boolean): string {
  const q: string[] = [];
  if (supplyC !== 40) q.push(`supply_c=${supplyC}`);
  if (foul !== 1) q.push(`foul=${foul}`);
  if (layout !== "parallel") q.push(`layout=${encodeURIComponent(layout)}`);
  if (cap) q.push("cap=1");
  return q.map((s) => `&${s}`).join("");
}
