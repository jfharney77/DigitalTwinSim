import { useEffect, useRef, useState } from "react";
import { runLeak } from "../api";
import type { LeakRequest, LeakRun } from "../types";

// The leak bench (DCI-123): the expansion tank's pressure as a coolant
// inventory, watched by four detectors over days of seeded load. Not a
// graded lab: the lesson is the order in which the corrections pay off.

const DEFAULT: LeakRequest = { leakMlMin: 0.2, leakStartH: 80, days: 16, seed: 1, realistic: false };
const COLORS = ["#c8281e", "#e0b04a", "#7fb36a", "#4aa3df"];

function StatChart({ run }: { run: LeakRun }) {
  const W = 100;
  const H = 42;
  const tMax = run.series[run.series.length - 1]?.tH ?? 1;
  const hMax = Math.max(...run.detectors.map((d) => d.thresholdMl)) * 1.6;
  const x = (t: number) => 4 + (t / tMax) * (W - 6);
  // A symmetric log-ish scale so a 5 mL and a 500 mL threshold both show.
  const s = (v: number) => Math.sign(v) * Math.log10(1 + Math.abs(v));
  const top = s(hMax);
  const y = (v: number) => H / 2 - (s(v) / top) * (H / 2 - 3);
  return (
    <svg className="leak-chart" viewBox={`0 0 ${W} ${H}`} role="img"
         aria-label="Each detector's statistic against its threshold">
      <line x1={4} y1={y(0)} x2={W - 2} y2={y(0)} stroke="#8494aa" strokeWidth={0.15} />
      <line x1={x(run.request.leakStartH)} y1={2} x2={x(run.request.leakStartH)} y2={H - 2}
            stroke="#8494aa" strokeWidth={0.2} strokeDasharray="1 1" />
      {run.detectors.map((d, k) => {
        let path = "";
        run.series.forEach((p) => {
          const v = p.statMl[k];
          if (v === null) return;
          path += `${path ? " L" : "M"} ${x(p.tH).toFixed(2)} ${y(Math.max(Math.min(v, hMax), -hMax)).toFixed(2)}`;
        });
        return (
          <g key={d.id}>
            <path d={path} fill="none" stroke={COLORS[k]} strokeWidth={0.3} />
            <line x1={4} y1={y(d.thresholdMl)} x2={W - 2} y2={y(d.thresholdMl)}
                  stroke={COLORS[k]} strokeWidth={0.15} strokeDasharray="0.8 0.6" />
          </g>
        );
      })}
      <text x={4} y={H - 0.5} fontSize={2} fill="currentColor">0 h</text>
      <text x={W - 2} y={H - 0.5} fontSize={2} fill="currentColor" textAnchor="end">{tMax.toFixed(0)} h</text>
      <text x={x(run.request.leakStartH) + 0.6} y={4} fontSize={2} fill="currentColor">leak starts</text>
    </svg>
  );
}

function Gauge({ run, at }: { run: LeakRun; at: number }) {
  const p = run.series[Math.min(at, run.series.length - 1)];
  if (!p) return null;
  const alarm = run.alarmLiquidL;
  const full = 6;
  const h = (l: number) => 30 - (Math.max(Math.min(l, full), 0) / full) * 28;
  return (
    <svg className="leak-gauge" viewBox="0 0 40 32" role="img"
         aria-label="Coolant in the expansion tank against the alarm lines">
      <rect x={4} y={2} width={10} height={28} fill="none" stroke="#8494aa" strokeWidth={0.3} />
      <rect x={4} y={h(p.tankLiquidL)} width={10} height={30 - h(p.tankLiquidL)} fill="#4aa3df" />
      <line x1={2} y1={h(alarm)} x2={16} y2={h(alarm)} stroke="#c8281e" strokeWidth={0.4} />
      <text x={17} y={h(alarm) + 0.8} fontSize={2} fill="currentColor">alarm {alarm.toFixed(2)} L</text>
      <text x={17} y={8} fontSize={2} fill="currentColor">tank {p.tankLiquidL.toFixed(2)} L</text>
      <text x={17} y={12} fontSize={2} fill="currentColor">to alarm now {p.marginNowL.toFixed(2)} L</text>
      <text x={17} y={16} fontSize={2} fill="currentColor">at full load {p.marginFullL.toFixed(2)} L</text>
      <text x={17} y={20} fontSize={2} fill="currentColor" fontWeight={700}>cold restart {p.marginColdL.toFixed(2)} L</text>
      <text x={17} y={24} fontSize={2} fill="currentColor">lost {(1000 * p.leakedL).toFixed(0)} mL</text>
    </svg>
  );
}

export function LeakBench({ level, onClose }: { level: number; onClose: () => void }) {
  const [req, setReq] = useState<LeakRequest>(DEFAULT);
  const [run, setRun] = useState<LeakRun | null>(null);
  const [at, setAt] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | null>(null);
  useEffect(() => {
    if (timer.current !== null) clearTimeout(timer.current);
    const isDefault = JSON.stringify(req) === JSON.stringify(DEFAULT);
    timer.current = window.setTimeout(() => {
      runLeak(isDefault ? null : req)
        .then((r) => {
          setRun(r);
          setAt(r.series.length - 1);
          setError(null);
        })
        .catch((e) => setError(String(e)));
    }, 300);
    return () => {
      if (timer.current !== null) clearTimeout(timer.current);
    };
  }, [req]);
  const set = (patch: Partial<LeakRequest>) => setReq({ ...req, ...patch });
  return (
    <div className="an-panel leak-bench">
      <div className="btnrow">
        <h2>Leak bench: the tank is a ledger</h2>
        <button onClick={onClose}>Close</button>
      </div>
      <p className="mini">
        {level <= 2
          ? "A sealed loop's expansion tank holds a cushion of gas. Lose coolant and the pressure falls a little. But warm coolant grows and a warm room warms the gas, and both move the pressure as much as a leak does. Four detectors watch the same days: the more they correct for, the smaller the leak they can see."
          : "Tank pressure answers to lost coolant, coolant temperature (≈0.10 L per K of the 200 L loop) and gas temperature (≈27 mL per K at full load). D(t) is the last hour's estimated loss minus a 24-hour baseline ending an hour earlier; each detector's threshold is the median of eight seeded leak-free years' maxima."}
      </p>
      {error && <div className="mini an-error">{error}</div>}
      <div className="leak-controls">
        <label className="field">
          Leak {req.leakMlMin} mL/min at 2 bar(g)
          <select value={req.leakMlMin} onChange={(e) => set({ leakMlMin: +e.target.value })}>
            {[0, 0.2, 1.4, 5.6, 22.5].map((v) => <option key={v} value={v}>{v}</option>)}
          </select>
        </label>
        <label className="field">
          Starts at hour {req.leakStartH}
          <input type="range" min={30} max={120} step={1} value={req.leakStartH}
                 onChange={(e) => set({ leakStartH: +e.target.value })} />
        </label>
        <label className="field">
          Seed
          <input type="number" min={0} max={100000} value={req.seed}
                 onChange={(e) => set({ seed: Math.max(0, +e.target.value || 0) })} />
        </label>
        <label className="field ups-check">
          <input type="checkbox" checked={req.realistic}
                 onChange={(e) => set({ realistic: e.target.checked })} />
          Add compliance, transit lag, sensor drift and degassing to the truth
        </label>
      </div>
      {run && (
        <>
          <StatChart run={run} />
          <input type="range" min={0} max={run.series.length - 1} value={at}
                 aria-label="Time in the run" style={{ width: "100%" }}
                 onChange={(e) => setAt(+e.target.value)} />
          <div className="leak-row">
            <Gauge run={run} at={at} />
            <table className="mini leak-table">
              <thead>
                <tr><th>Detector</th><th>Threshold</th><th>Slowest leak seen</th><th>Flagged</th></tr>
              </thead>
              <tbody>
                {run.detectors.map((d, k) => (
                  <tr key={d.id}>
                    <td>
                      <span className="leak-swatch" style={{ background: COLORS[k] }} aria-hidden="true" />
                      {d.id}: {d.label}
                    </td>
                    <td>{d.thresholdMl.toFixed(1)} mL</td>
                    <td>{d.minRateMlMin.toFixed(3)} mL/min</td>
                    <td className="leak-alarm">
                      {d.alarmH === null ? "not flagged" : `${d.alarmH.toFixed(1)} h after it began`}
                      {d.falseAlarmH !== null ? ` (false alarm at hour ${d.falseAlarmH.toFixed(0)})` : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mini leak-margins">
            Truth: the cold-restart margin reaches zero{" "}
            {run.coldZeroH === null ? "after this run" : `${run.coldZeroH.toFixed(0)} h`} after the
            leak began; the full-load margin{" "}
            {run.fullZeroH === null ? "after this run" : `${run.fullZeroH.toFixed(0)} h`}. Shutting
            down contracts the coolant, so a leak trips the low-pressure alarm first on a cold
            restart. Learned split f̂ = {run.fHat.toFixed(3)} (truth 0.55).
          </div>
          <span className="mini">
            Every tank, alarm and sensor figure is an estimate: Dell publishes none for the C7000
            or the IRC. The density is Dow's 30 % propylene-glycol table. Detector D's numbers are a
            lower bound on the ideal bench, where the truth uses the detector's own model.
          </span>
        </>
      )}
    </div>
  );
}
