/**
 * LedgerFlow's geometry, with no React in it, so it runs under `node --test`
 * (packages/twin-ui/test/ledgerflow.test.ts).
 *
 * A ledger is rows of `{from, to, value}`. Each row is one band with one
 * width, the same at both ends, so the widths arriving on the right are the
 * widths leaving the left: the identity is drawn, not asserted. A node may
 * also carry a declared total (an independent field of the trace); the
 * layout reports both, and they agree when the backend's identity holds.
 */

export type LedgerRow = { from: string; to: string; value: number; unit?: string };

/** The backend's declaration (twinkit.viz.LedgerFlowSpec), as the wire carries it. */
export type LedgerRowSpec = { from: string; to: string; field?: string | null; values?: number[] | null };
export type LedgerTotalSpec = {
  node: string;
  side: "source" | "sink";
  field?: string | null;
  values?: number[] | null;
};
export type LedgerFlowSpec = {
  id: string;
  title: string;
  unit: string;
  /** What the first flow is called when a counterfactual sits beneath it. */
  label?: string;
  rows: LedgerRowSpec[];
  totals?: LedgerTotalSpec[];
  counterfactualLabel?: string;
  counterfactualRows?: LedgerRowSpec[];
  counterfactualTotals?: LedgerTotalSpec[];
  note?: string;
};

export type DeclaredTotal = { node: string; side: "source" | "sink"; value: number };

/** No band with a value above zero is drawn thinner than this, in px. */
export const MIN_BAND_PX = 2;

export type LedgerBand = {
  from: string;
  to: string;
  value: number;
  /** Drawn thickness in px: the same at the source end and the sink end. */
  width: number;
  /** What the thickness would be at true scale. */
  scaled: number;
  /** True when the band is drawn at the minimum, wider than its true share. */
  enlarged: boolean;
  /** Top edge at the source end and at the sink end. */
  y0: number;
  y1: number;
};

export type LedgerNode = {
  name: string;
  side: "source" | "sink";
  y: number;
  /** Sum of the drawn widths of the bands that meet this node. */
  height: number;
  /** Sum of the values of those bands. */
  value: number;
  /** The node's own total from the trace, when one is declared. */
  declared?: number;
  /** Every band that meets it is drawn wider than scale. */
  enlarged: boolean;
  /** Where its label sits, after labels are pushed apart. */
  labelY: number;
};

export type LedgerLayout = {
  bands: LedgerBand[];
  sources: LedgerNode[];
  sinks: LedgerNode[];
  /** Sum of band widths leaving the left and arriving on the right. */
  leftWidth: number;
  rightWidth: number;
  height: number;
  pxPerUnit: number;
};

type Step = Readonly<Record<string, unknown>>;

function fieldValue(step: Step | undefined, key: string): number {
  const v = step?.[key];
  return typeof v === "number" && Number.isFinite(v) ? v : 0;
}

function seriesAt(item: { field?: string | null; values?: number[] | null }, trace: readonly Step[], step: number): number {
  if (item.values) return item.values[step] ?? 0;
  return item.field ? fieldValue(trace[step], item.field) : 0;
}

/** One step's rows and declared totals, read off the trace by the declaration. */
export function resolveLedger(
  spec: LedgerFlowSpec,
  trace: readonly object[],
  step: number,
): { rows: LedgerRow[]; totals: DeclaredTotal[]; cfRows: LedgerRow[]; cfTotals: DeclaredTotal[] } {
  const steps = trace as readonly Step[];
  const rows = (list: LedgerRowSpec[] | undefined): LedgerRow[] =>
    (list ?? []).map((r) => ({ from: r.from, to: r.to, value: seriesAt(r, steps, step), unit: spec.unit }));
  const totals = (list: LedgerTotalSpec[] | undefined): DeclaredTotal[] =>
    (list ?? []).map((t) => ({ node: t.node, side: t.side, value: seriesAt(t, steps, step) }));
  return {
    rows: rows(spec.rows),
    totals: totals(spec.totals),
    cfRows: rows(spec.counterfactualRows),
    cfTotals: totals(spec.counterfactualTotals),
  };
}

export function ledgerTotal(rows: readonly LedgerRow[]): number {
  return rows.reduce((sum, r) => sum + Math.max(0, r.value), 0);
}

/** The largest total either ledger reaches on any step: the domain of the shared scale. */
export function maxLedgerTotal(spec: LedgerFlowSpec, trace: readonly object[]): number {
  let max = 0;
  for (let i = 0; i < trace.length; i++) {
    const r = resolveLedger(spec, trace, i);
    max = Math.max(max, ledgerTotal(r.rows), ledgerTotal(r.cfRows));
  }
  return max;
}

/** Keep labels at least `gap` apart, in order, by pushing later ones down. */
export function spreadLabels(centres: readonly number[], gap: number): number[] {
  const out: number[] = [];
  centres.forEach((c, i) => out.push(i === 0 ? c : Math.max(c, out[i - 1] + gap)));
  return out;
}

function unique(names: readonly string[]): string[] {
  const out: string[] = [];
  for (const n of names) if (!out.includes(n)) out.push(n);
  return out;
}

/**
 * Lay a ledger out as two columns of nodes joined by bands.
 *
 * `pxPerUnit` is given, not derived, so two ledgers (the design and its
 * counterfactual) and every step of a trace share one scale.
 */
export function layoutLedger(
  rows: readonly LedgerRow[],
  pxPerUnit: number,
  options: { totals?: readonly DeclaredTotal[]; nodeGap?: number; labelGap?: number; minBand?: number } = {},
): LedgerLayout {
  const nodeGap = options.nodeGap ?? 8;
  const labelGap = options.labelGap ?? 15;
  const minBand = options.minBand ?? MIN_BAND_PX;
  const live = rows.filter((r) => r.value > 0);

  const bands: LedgerBand[] = live.map((r) => {
    const scaled = r.value * pxPerUnit;
    const enlarged = scaled < minBand;
    return { from: r.from, to: r.to, value: r.value, scaled, enlarged, width: enlarged ? minBand : scaled, y0: 0, y1: 0 };
  });

  const column = (side: "source" | "sink"): LedgerNode[] => {
    const key = side === "source" ? "from" : "to";
    let y = 0;
    const nodes = unique(live.map((r) => r[key])).map((name) => {
      const mine = bands.filter((b) => b[key] === name);
      let edge = y;
      for (const band of mine) {
        if (side === "source") band.y0 = edge;
        else band.y1 = edge;
        edge += band.width;
      }
      const node: LedgerNode = {
        name,
        side,
        y,
        height: edge - y,
        value: mine.reduce((sum, b) => sum + b.value, 0),
        declared: options.totals?.find((t) => t.side === side && t.node === name)?.value,
        enlarged: mine.length > 0 && mine.every((b) => b.enlarged),
        labelY: 0,
      };
      y = edge + nodeGap;
      return node;
    });
    const labels = spreadLabels(nodes.map((n) => n.y + n.height / 2), labelGap);
    nodes.forEach((n, i) => (n.labelY = labels[i]));
    return nodes;
  };

  const sources = column("source");
  const sinks = column("sink");
  const bottom = (nodes: LedgerNode[]) =>
    nodes.length === 0 ? 0 : Math.max(nodes[nodes.length - 1].y + nodes[nodes.length - 1].height, nodes[nodes.length - 1].labelY + 6);

  return {
    bands,
    sources,
    sinks,
    leftWidth: sources.reduce((sum, n) => sum + n.height, 0),
    rightWidth: sinks.reduce((sum, n) => sum + n.height, 0),
    height: Math.max(bottom(sources), bottom(sinks)),
    pxPerUnit,
  };
}

/** A band as a filled ribbon from x0 to x1, the same thickness at both ends. */
export function bandPath(band: LedgerBand, x0: number, x1: number, dy = 0): string {
  const mid = (x0 + x1) / 2;
  const a = band.y0 + dy;
  const b = band.y1 + dy;
  const f = (n: number) => n.toFixed(2);
  return (
    `M${f(x0)},${f(a)} C${f(mid)},${f(a)} ${f(mid)},${f(b)} ${f(x1)},${f(b)} ` +
    `L${f(x1)},${f(b + band.width)} C${f(mid)},${f(b + band.width)} ${f(mid)},${f(a + band.width)} ${f(x0)},${f(a + band.width)} Z`
  );
}

export function formatQuantity(value: number, unit?: string): string {
  const text = value.toLocaleString("en-US", { maximumFractionDigits: 2 });
  return unit ? `${text} ${unit}` : text;
}

/** The whole ledger as one sentence, for the diagram's accessible name. */
export function ledgerSentence(title: string, rows: readonly LedgerRow[], unit?: string): string {
  const parts = rows.filter((r) => r.value > 0).map((r) => `${r.from} to ${r.to} ${formatQuantity(r.value, unit)}`);
  return `${title}: ${parts.join("; ")}.`;
}
