import { useEffect, useState } from "react";
import { fetchPdnLadders, fetchPdnView } from "../api";
import type { PdnInfo, PdnLadder, PdnView } from "../types";

// DCI-118: what if every lane woke at once. The die voltage after the
// full-die edge on this profile's power-delivery ladder, as a step (faint)
// and as a ramp the reader sets; the nominal rail and the minimum it may
// reach; the guardband-versus-ramp table; and the two clock stretchers.
// Every number is from POST /api/pdn (app/pdn.py). Time runs on a log axis
// because the three droops live at nanoseconds, hundreds of nanoseconds and
// microseconds.

const W = 360;
const H = 160;
const PAD = { l: 40, r: 8, t: 10, b: 22 };
const T_MIN = 0.1; // ns
const T_MAX = 100_000; // ns

let laddersCache: Promise<PdnLadder[]> | null = null;

const BEATS = [
  { id: "step", label: "The step", ramp: () => 0 },
  { id: "ramp", label: "The ramp", ramp: (v: PdnView | null) => Math.ceil(v?.minSafeRampNs ?? 184) },
  { id: "bill", label: "The guardband bill", ramp: () => 30 },
] as const;

function caption(beat: string, v: PdnView): string {
  const step = v.table[0];
  const pct = (step.guardbandMv / 1000 / v.vddV) * 100;
  if (beat === "step")
    return `All ${Math.round(v.edgeAmps)} A at once: the die stage rings and the voltage falls ${step.beyondLoadlineMv.toFixed(0)} mV past the load line, against a budget of ${v.budgetMv.toFixed(1)} mV. Covering that with a higher rail would take ${pct.toFixed(0)}% of the rail.`;
  if (beat === "ramp")
    return `Wake the lanes over ${v.minSafeRampNs?.toFixed(0) ?? "—"} ns instead: the overshoot of a ramp through an inductance L is at most 2·L·ΔI/t_r, so a slow enough ramp stays inside the budget whatever the capacitance.`;
  return "A short ramp plus a guardband: the rail is held higher all the time, and dynamic power goes with V², so a few millivolts cost percent of the power forever while the ramp costs a few nanoseconds per edge.";
}

export function DroopStrip({
  profileName,
  traceOn,
  tracePdn,
  onTracePdn,
}: {
  profileName: string;
  traceOn: boolean;
  tracePdn: PdnInfo | null | undefined;
  onTracePdn: (on: boolean) => void;
}) {
  const [ladders, setLadders] = useState<PdnLadder[] | null>(null);
  const [ramp, setRamp] = useState(184);
  const [view, setView] = useState<PdnView | null>(null);
  const [beat, setBeat] = useState<string>("ramp");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    laddersCache ??= fetchPdnLadders();
    laddersCache.then(setLadders).catch(() => setLadders([]));
  }, []);

  const has = ladders?.some((l) => l.profile === profileName) ?? false;

  useEffect(() => {
    if (!has) return;
    let live = true;
    const id = setTimeout(() => {
      fetchPdnView(profileName, ramp)
        .then((v) => live && (setView(v), setError(null)))
        .catch((e) => live && setError(String(e)));
    }, 150);
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [has, profileName, ramp]);

  if (!has) return null;
  if (error) return <div className="an-panel droop-panel"><h2>Voltage droop</h2><p className="mini">{error}</p></div>;
  if (!view || view.profile !== profileName)
    return <div className="an-panel droop-panel"><h2>Voltage droop</h2><p className="mini">Computing the ladder…</p></div>;

  const top = view.vddV + 0.01;
  const bottom = Math.min(view.vMin - 0.02, ...view.stepWave.map((p) => p.v)) - 0.01;
  const plotH = H - PAD.t - PAD.b;
  const lx = (t: number) => Math.log10(Math.max(T_MIN, t));
  const x = (t: number) =>
    PAD.l + ((W - PAD.l - PAD.r) * (lx(t) - lx(T_MIN))) / (lx(T_MAX) - lx(T_MIN));
  const y = (v: number) => PAD.t + (plotH * (top - v)) / (top - bottom);
  const path = (w: { tNs: number; v: number }[]) =>
    w.map((p, i) => `${i ? "L" : "M"}${x(p.tNs).toFixed(1)},${y(p.v).toFixed(1)}`).join(" ");
  const row = view.table.find((r) => Math.abs(r.rampNs - ramp) < 0.01) ?? view.table[0];
  const minV = Math.min(...view.wave.map((p) => p.v));
  const [naive, hyst] = view.stretch;
  return (
    <div className="an-panel droop-panel" data-beyond={row.beyondLoadlineMv} data-min-ramp={view.minSafeRampNs ?? ""}>
      <h2>Voltage droop</h2>
      <div className="droop-beats" role="group" aria-label="Three beats">
        {BEATS.map((b) => (
          <button
            key={b.id}
            className={`droop-beat${beat === b.id ? " active" : ""}`}
            aria-pressed={beat === b.id}
            onClick={() => {
              setBeat(b.id);
              setRamp(b.ramp(view));
            }}
          >
            {b.label}
          </button>
        ))}
      </div>
      <p className="mini droop-caption">{caption(beat, view)}</p>
      <label className="droop-ramp">
        Lanes wake over {ramp} ns
        <input
          type="range"
          min={0}
          max={1000}
          step={1}
          value={ramp}
          aria-label="Wake ramp in nanoseconds"
          onChange={(e) => setRamp(Number(e.target.value))}
        />
      </label>
      <svg
        className="thermal-strip droop-strip"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Die voltage after a ${Math.round(view.edgeAmps)} A edge woken over ${ramp} ns: lowest ${minV.toFixed(3)} V against a ${view.vMin.toFixed(3)} V minimum`}
      >
        <rect className="th-bg" x={0} y={0} width={W} height={H} rx={3} />
        <line className="th-sink" x1={PAD.l} x2={W - PAD.r} y1={y(view.vddV)} y2={y(view.vddV)} />
        <text className="th-label" x={PAD.l - 4} y={y(view.vddV) + 4} textAnchor="end">
          {view.vddV.toFixed(2)}
        </text>
        <line className="th-limit" x1={PAD.l} x2={W - PAD.r} y1={y(view.vMin)} y2={y(view.vMin)} />
        <text className="th-label" x={PAD.l - 4} y={y(view.vMin) + 4} textAnchor="end">
          {view.vMin.toFixed(2)}
        </text>
        <text className="th-label" x={W - PAD.r} y={y(view.vMin) - 3} textAnchor="end">
          minimum
        </text>
        <path className="th-clock" d={path(view.stepWave)} />
        <path className="th-die" d={path(view.wave)} />
        {[1, 100, 10_000].map((t) => (
          <text key={t} className="th-label" x={x(t)} y={H - 6} textAnchor="middle">
            {t >= 1000 ? `${t / 1000} µs` : `${t} ns`}
          </text>
        ))}
        <text className="th-key th-key-die" x={PAD.l + 6} y={PAD.t + 12}>ramp</text>
        <text className="th-key" x={PAD.l + 44} y={PAD.t + 12}>step</text>
      </svg>
      <div className="stat droop-beyond">
        <span>sag past the load line</span>
        <span>{row.beyondLoadlineMv.toFixed(1)} mV of {view.budgetMv.toFixed(1)}</span>
      </div>
      <div className="stat droop-safe">
        <span>shortest ramp inside the budget</span>
        <span>{view.minSafeRampNs == null ? "none" : `${view.minSafeRampNs.toFixed(0)} ns`}</span>
      </div>
      <div className="stat">
        <span>guardband needed at this ramp</span>
        <span>
          {row.guardbandMv.toFixed(1)} mV, +{(row.guardbandPowerCost * 100).toFixed(1)}% dynamic power
        </span>
      </div>
      <div className="stat">
        <span>work lost at {view.edgesPerSecond.toLocaleString()} full-die edges a second</span>
        <span>{(row.rampWorkCost * 100).toFixed(3)}%</span>
      </div>
      <table className="droop-table">
        <thead>
          <tr>
            <th>ramp</th>
            <th>past load line</th>
            <th>guardband</th>
            <th>power</th>
            <th>work</th>
          </tr>
        </thead>
        <tbody>
          {view.table.map((r) => (
            <tr key={r.rampNs}>
              <td>{r.rampNs === 0 ? "step" : `${r.rampNs.toFixed(0)} ns`}</td>
              <td>{r.beyondLoadlineMv.toFixed(1)} mV</td>
              <td>{r.guardbandMv.toFixed(1)} mV</td>
              <td>+{(r.guardbandPowerCost * 100).toFixed(1)}%</td>
              <td>{(r.rampWorkCost * 100).toFixed(3)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini droop-stretch">
        A droop detector that halves the clock cuts the step's sag to{" "}
        {naive.worstBeyondLoadlineMv.toFixed(0)} mV past the load line. Restored at
        once, it {naive.settledNs == null
          ? `never settles: each restore is a new half-size edge, and it trips again (${naive.trips.toLocaleString()} trips in ${naive.spanNs / 1000} µs, the clock averaging ${(naive.meanClockLastUs * 100).toFixed(0)}%)`
          : `settles after ${naive.settledNs.toFixed(0)} ns`}
        . With hysteresis and the clock brought back over {hyst.releaseNs.toFixed(0)} ns it
        trips {hyst.trips} time{hyst.trips === 1 ? "" : "s"} and{" "}
        {hyst.settledNs == null ? "does not settle" : `settles after ${hyst.settledNs.toFixed(0)} ns`},
        losing {hyst.lostNs.toFixed(0)} ns of work.
      </p>
      <label className="droop-trace">
        <input
          type="checkbox"
          checked={traceOn}
          onChange={(e) => onTracePdn(e.target.checked)}
        />{" "}
        Price this trace's own edges
      </label>
      {traceOn && tracePdn && (
        <div className="stat droop-trace-worst">
          <span>this trace's worst edge, as a step</span>
          <span>
            {Math.round(tracePdn.worstEdgeAmps)} A, {tracePdn.worstBeyondLoadlineMv.toFixed(1)} mV
            {tracePdn.minSafeRampNs ? `; ${tracePdn.minSafeRampNs.toFixed(0)} ns ramp fixes it` : ""}
          </span>
        </div>
      )}
      <p className="mini">
        A what-if: the trace never wakes the whole die at once. The ladder
        ({view.stages.map((s) => `${s.name} at ${s.fHz >= 1e6 ? `${(s.fHz / 1e6).toFixed(1)} MHz` : `${(s.fHz / 1e3).toFixed(0)} kHz`}`).join(", ")})
        and the {view.vddV.toFixed(2)} V rail are illustrative, not vendor
        figures; the comparisons are the twin's reasoning (README, spec_32).
      </p>
    </div>
  );
}
