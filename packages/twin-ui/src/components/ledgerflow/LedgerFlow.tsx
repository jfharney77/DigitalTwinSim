import { useEffect, useMemo, useRef, useState } from "react";
import "../charts/vizpalette.css";
import "./ledgerflow.css";
import {
  MIN_BAND_PX,
  bandPath,
  formatQuantity,
  layoutLedger,
  ledgerSentence,
  ledgerTotal,
  maxLedgerTotal,
  resolveLedger,
} from "./layout";
import type { DeclaredTotal, LedgerFlowSpec, LedgerLayout, LedgerRow } from "./layout";

const MAX_W = 680; // the figure is capped at this many px, so one unit is one px
const MIN_W = 300;
const BAR = 6;

/** The diagram's own coordinates, fitted to the room it has so text stays its size. */
type Geometry = { W: number; LABEL: number; X0: number; X1: number; stacked: boolean };

function geometry(available: number): Geometry {
  const W = Math.max(MIN_W, Math.min(MAX_W, Math.round(available || MAX_W)));
  // Narrow: the value goes under the name, and the labels take less room.
  const stacked = W < 520;
  const LABEL = stacked ? Math.round(W * 0.36) : 232;
  return { W, LABEL, X0: LABEL + BAR, X1: W - LABEL - BAR, stacked };
}

function useWidth(): [(el: HTMLElement | null) => void, number] {
  const [width, setWidth] = useState(0);
  const observer = useRef<ResizeObserver | null>(null);
  const attach = (el: HTMLElement | null) => {
    observer.current?.disconnect();
    if (!el) return;
    setWidth(el.clientWidth);
    if (typeof ResizeObserver === "undefined") return;
    observer.current = new ResizeObserver((entries) => setWidth(entries[0].contentRect.width));
    observer.current.observe(el);
  };
  // One stable callback, so React attaches it once.
  const stable = useRef(attach);
  return [stable.current, width];
}
const HEAD = 18;
const SCALE_PX = 150; // the largest total is drawn this tall
const SLOTS = 6;
const TWEEN_MS = 320;

function reducedMotion(): boolean {
  return typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

/** Ease the band values from where they are drawn to where the step puts them. */
function useTweened(rows: readonly LedgerRow[]): LedgerRow[] {
  const [shown, setShown] = useState<LedgerRow[]>(() => rows.map((r) => ({ ...r })));
  const current = useRef(shown);
  current.current = shown;
  const signature = rows.map((r) => `${r.from}>${r.to}=${r.value}`).join("|");
  useEffect(() => {
    const from = new Map(current.current.map((r) => [`${r.from}>${r.to}`, r.value]));
    if (reducedMotion() || typeof requestAnimationFrame === "undefined") {
      setShown(rows.map((r) => ({ ...r })));
      return;
    }
    const start = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / TWEEN_MS);
      const k = 1 - (1 - t) * (1 - t);
      setShown(
        rows.map((r) => {
          const a = from.get(`${r.from}>${r.to}`) ?? 0;
          return { ...r, value: t === 1 ? r.value : a + (r.value - a) * k };
        }),
      );
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
    // The signature is the rows' content; the array identity changes every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [signature]);
  return shown;
}

function Flow({
  layout,
  rows,
  top,
  heading,
  unit,
  slotOf,
  colourSide,
  geo,
}: {
  geo: Geometry;
  layout: LedgerLayout;
  /** The step's true rows: labels print these, not the tweened ones. */
  rows: readonly LedgerRow[];
  top: number;
  heading?: string;
  unit?: string;
  slotOf: (name: string) => number;
  colourSide: "from" | "to";
}) {
  const { LABEL, X0, X1, stacked } = geo;
  const dy = top + (heading ? HEAD : 0);
  const trueValue = (side: "source" | "sink", name: string) =>
    rows.filter((r) => (side === "source" ? r.from : r.to) === name).reduce((s, r) => s + Math.max(0, r.value), 0);
  return (
    <g className="tw-lf-flow">
      {heading && (
        <text className="tw-lf-heading" x={0} y={top + 11}>
          {heading}
        </text>
      )}
      {layout.bands.map((band) => (
        <path
          key={`${band.from}>${band.to}`}
          className={band.enlarged ? "tw-lf-band enlarged" : "tw-lf-band"}
          data-slot={slotOf(band[colourSide]) % SLOTS}
          data-from={band.from}
          data-to={band.to}
          data-width={band.width.toFixed(3)}
          d={bandPath(band, X0, X1, dy)}
        >
          <title>
            {`${band.from} → ${band.to}: ${formatQuantity(rows.find((r) => r.from === band.from && r.to === band.to)?.value ?? band.value, unit)}` +
              (band.enlarged ? ` (drawn at the ${MIN_BAND_PX} px minimum, wider than scale)` : "")}
          </title>
        </path>
      ))}
      {[...layout.sources, ...layout.sinks].map((node) => {
        const left = node.side === "source";
        const value = trueValue(node.side, node.name);
        const off = node.declared !== undefined && node.declared !== value;
        return (
          <g key={`${node.side}-${node.name}`} className="tw-lf-node" data-side={node.side} data-node={node.name}>
            <rect x={left ? LABEL : X1} y={node.y + dy} width={BAR} height={Math.max(node.height, 1)} />
            {Math.abs(node.labelY - (node.y + node.height / 2)) > 3 && (
              <path
                className="tw-lf-leader"
                d={`M${left ? LABEL : X1 + BAR},${node.y + node.height / 2 + dy} L${left ? LABEL - 5 : X1 + BAR + 5},${node.labelY + dy}`}
              />
            )}
            {node.enlarged && (
              <path
                className="tw-lf-marker"
                transform={`translate(${left ? LABEL - 12 : X1 + BAR + 12},${node.labelY + dy})`}
                d="M0,-4 L4,0 L0,4 L-4,0 Z"
              />
            )}
            <text
              className="tw-lf-label"
              x={left ? LABEL - (node.enlarged ? 20 : 8) : X1 + BAR + (node.enlarged ? 20 : 8)}
              y={node.labelY + dy}
              textAnchor={left ? "end" : "start"}
            >
              <tspan className="tw-lf-name" dy={stacked ? -6 : 0}>
                {node.name}
              </tspan>
              {stacked ? (
                <tspan
                  className="tw-lf-value"
                  x={left ? LABEL - (node.enlarged ? 20 : 8) : X1 + BAR + (node.enlarged ? 20 : 8)}
                  dy={12}
                >
                  {formatQuantity(node.declared ?? value, unit)}
                </tspan>
              ) : (
                <tspan className="tw-lf-value" dx={5}>
                  {formatQuantity(node.declared ?? value, unit)}
                </tspan>
              )}
              {off && <tspan className="tw-lf-off" dx={5}>{`bands sum to ${formatQuantity(value, unit)}`}</tspan>}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export type LedgerFlowProps = {
  title: string;
  /** `{from, to, value, unit}` rows: sources on the left, sinks on the right. */
  rows: readonly LedgerRow[];
  unit?: string;
  /** What the first flow is, when a counterfactual sits beneath it. */
  label?: string;
  /** The same ledger for the design the twin argues against, drawn beneath on the same scale. */
  counterfactual?: { label: string; rows: readonly LedgerRow[]; totals?: readonly DeclaredTotal[] };
  /** Each node's own total from the trace, printed beside it. */
  totals?: readonly DeclaredTotal[];
  /** The largest total the scale must hold (over a whole trace); defaults to this step's. */
  maxTotal?: number;
  note?: string;
};

/**
 * A ledger drawn as a two-column flow: band thickness is quantity, and a
 * band is as thick where it arrives as where it leaves.
 *
 * The scale is linear and shared with the counterfactual beneath. A band
 * that would be under 2 px is drawn at 2 px, marked with a diamond, and the
 * note under the diagram says it is wider than its true share. Values ease
 * between steps (not under reduced motion); the printed numbers are always
 * the step's true ones.
 */
export function LedgerFlow({ title, rows, unit, label, counterfactual, totals, maxTotal, note }: LedgerFlowProps) {
  const u = unit ?? rows[0]?.unit;
  const shown = useTweened(rows);
  const cfShown = useTweened(counterfactual?.rows ?? []);
  const domain = Math.max(maxTotal ?? 0, ledgerTotal(rows), ledgerTotal(counterfactual?.rows ?? []));
  const pxPerUnit = domain > 0 ? SCALE_PX / domain : 0;

  const [attach, width] = useWidth();
  const geo = useMemo(() => geometry(width), [width]);
  const labelGap = geo.stacked ? 27 : 15;
  const main = useMemo(
    () => layoutLedger(shown, pxPerUnit, { totals, labelGap }),
    [shown, pxPerUnit, totals, labelGap],
  );
  const cf = useMemo(
    () => (counterfactual ? layoutLedger(cfShown, pxPerUnit, { totals: counterfactual.totals, labelGap }) : null),
    [counterfactual, cfShown, pxPerUnit, labelGap],
  );

  // Colour follows the node's name, across both flows, on the side with more nodes.
  const names = (side: "from" | "to") => {
    const out: string[] = [];
    for (const r of [...rows, ...(counterfactual?.rows ?? [])]) if (!out.includes(r[side])) out.push(r[side]);
    return out;
  };
  const colourSide: "from" | "to" = names("from").length > names("to").length ? "from" : "to";
  const order = names(colourSide);
  const slotOf = (name: string) => Math.max(0, order.indexOf(name));

  const headed = !!counterfactual;
  const mainHeight = main.height + (headed ? HEAD : 0);
  const cfTop = mainHeight + 16;
  const height = Math.max(24, cf ? cfTop + cf.height + HEAD : mainHeight) + 4;
  const anyEnlarged = main.bands.some((b) => b.enlarged) || !!cf?.bands.some((b) => b.enlarged);

  const name =
    ledgerSentence(title, rows, u) +
    (counterfactual ? ` ${ledgerSentence(counterfactual.label, counterfactual.rows, u)}` : "");

  return (
    <figure ref={attach} className="tw-viz tw-ledgerflow" data-balanced={Math.abs(main.leftWidth - main.rightWidth) < 1e-6}>
      <figcaption className="tw-lf-title">{title}</figcaption>
      <svg viewBox={`0 0 ${geo.W} ${height}`} role="img" aria-label={name}>
        <Flow
          layout={main}
          rows={rows}
          top={0}
          heading={headed ? label ?? "This design" : undefined}
          unit={u}
          slotOf={slotOf}
          colourSide={colourSide}
          geo={geo}
        />
        {cf && counterfactual && (
          <Flow
            layout={cf}
            rows={counterfactual.rows}
            top={cfTop}
            heading={counterfactual.label}
            unit={u}
            slotOf={slotOf}
            colourSide={colourSide}
            geo={geo}
          />
        )}
      </svg>
      <div className="tw-lf-note">
        Band thickness is quantity, on one linear scale{counterfactual ? " for both flows" : ""}.
        {anyEnlarged && (
          <>
            {" "}
            <svg className="tw-lf-note-marker" viewBox="-5 -5 10 10" aria-hidden="true">
              <path className="tw-lf-marker" d="M0,-4 L4,0 L0,4 L-4,0 Z" />
            </svg>{" "}
            marks a band drawn at the {MIN_BAND_PX} px minimum, which is wider than its true share.
          </>
        )}
        {note ? ` ${note}` : ""}
      </div>
    </figure>
  );
}

/** A LedgerFlow read straight off a trace by the backend's declaration (`viz.ledgers[n]`). */
export function TraceLedgerFlow({
  spec,
  trace,
  cursor,
}: {
  spec: LedgerFlowSpec;
  trace: readonly object[];
  cursor: number;
}) {
  const maxTotal = useMemo(() => maxLedgerTotal(spec, trace), [spec, trace]);
  if (trace.length === 0) return null;
  const at = Math.max(0, Math.min(trace.length - 1, cursor));
  const step = resolveLedger(spec, trace, at);
  return (
    <LedgerFlow
      title={spec.title}
      label={spec.label || undefined}
      rows={step.rows}
      unit={spec.unit}
      totals={step.totals}
      maxTotal={maxTotal}
      note={spec.note}
      counterfactual={
        step.cfRows.length > 0
          ? { label: spec.counterfactualLabel ?? "Counterfactual", rows: step.cfRows, totals: step.cfTotals }
          : undefined
      }
    />
  );
}
