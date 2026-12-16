import { useEffect, useState } from "react";
import { fetchWaves } from "../api";
import type { HostStrip, WaveInputs, WaveResponse } from "../types";

const pct = (x: number) => `${Math.round(x * 100)}%`;
const BASIS = { twin: "from this twin", estimate: "estimate", dell: "Dell's Tech Book" };

function Slider({ label, value, min, max, step, show, onChange }: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  show: string;
  onChange: (v: number) => void;
}) {
  return (
    <label className="fy-slider">
      <span>{label}: <strong>{show}</strong></span>
      <input type="range" min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}

export function WavePanel({ level, onStrip }: {
  level: number;
  onStrip: (strip: HostStrip | null) => void;
}) {
  const [plan, setPlan] = useState<WaveResponse | null>(null);
  // null until the reader moves a slider: the default plan is a plain GET.
  const [inputs, setInputs] = useState<WaveInputs | null>(null);
  const [shown, setShown] = useState(1);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchWaves(inputs ?? undefined)
        .then((p) => {
          if (!live) return;
          setPlan(p);
          setError(null);
        })
        .catch((e) => live && setError(String(e)));
    }, inputs ? 120 : 0);
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [inputs, level]);

  // 0 is the estate before the move; a shorter new plan clamps the choice.
  const at = plan ? Math.min(shown, plan.waves.length) : 0;
  useEffect(() => {
    if (!plan) return;
    const w = plan.waves[at - 1];
    if (!w) {
      onStrip({ old: plan.hosts, moved: 0, fresh: 0 });
      return;
    }
    const fresh = w.bought + w.reinstalled;
    onStrip({ old: w.oldHosts, moved: w.newHosts - fresh, fresh });
  }, [plan, at, onStrip]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!plan) return null;

  const current = inputs ?? plan.inputs;
  const set = (patch: Partial<WaveInputs>) => setInputs({ ...current, ...patch });

  return (
    <div className="an-card fy wv">
      <h3>Which hosts move, and when</h3>
      <p className="wv-explain">{plan.explanation}</p>
      <div className="fy-sliders">
        <Slider label="Utilisation today" value={Math.round(current.utilisation * 100)}
          min={30} max={95} step={1} show={pct(current.utilisation)}
          onChange={(v) => set({ utilisation: v / 100 })} />
        <Slider label="Highest utilisation allowed" value={Math.round(current.ceiling * 100)}
          min={50} max={95} step={1} show={pct(current.ceiling)}
          onChange={(v) => set({ ceiling: v / 100 })} />
        <Slider label="Share of the load moving" value={Math.round(current.shareMoving * 100)}
          min={0} max={100} step={5} show={pct(current.shareMoving)}
          onChange={(v) => set({ shareMoving: v / 100 })} />
        <Slider label="Days per wave" value={current.daysPerWave} min={1} max={30} step={1}
          show={`${current.daysPerWave}`} onChange={(daysPerWave) => set({ daysPerWave })} />
      </div>
      <p className="fy-verdict">{plan.verdict}</p>
      {plan.waves.length > 0 && (
        <>
          <div className="fy-sliders">
            <Slider label="Hosts on the map after wave" value={at} min={0}
              max={plan.waves.length} step={1} show={at === 0 ? "none yet" : `${at}`}
              onChange={setShown} />
          </div>
          <p className="mini">
            On the map, V is a server on VMware and N a server on Nutanix. The
            palest cells joined in the wave shown.
          </p>
          <table className="wv-table">
            <thead>
              <tr>
                <th>Wave</th><th>Bought</th><th>Reinstalled</th><th>VMware</th>
                <th>Nutanix</th><th>VMware load while out</th><th>Done by day</th>
              </tr>
            </thead>
            <tbody>
              {plan.waves.map((w) => (
                <tr key={w.wave} className={w.wave === at ? "wv-shown" : ""}>
                  <td>{w.wave}</td>
                  <td>{w.bought}</td>
                  <td>{w.reinstalled}</td>
                  <td>{w.oldHosts}</td>
                  <td>{w.newHosts}</td>
                  <td>{w.drainUtilisation === null ? "none" : pct(w.drainUtilisation)}</td>
                  <td>{w.endDay}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <p className="mini">
        Storage: up to {plan.extraCopyTb} TB of converted disks sit beside the
        originals until those are deleted. The {plan.poolTb} TB pool has{" "}
        {plan.poolFreeTb} TB free before the move.
      </p>
      <ul className="mini">
        {plan.assumptions.map((a) => (
          <li key={a.label}>{a.label}: {a.value} ({BASIS[a.basis]})</li>
        ))}
      </ul>
      {plan.notes.map((n) => (
        <p className="mini" key={n}>{n}</p>
      ))}
    </div>
  );
}
