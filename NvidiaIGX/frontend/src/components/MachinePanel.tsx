import { useEffect, useState } from "react";
import { fetchMachines } from "../api";
import { useLevel } from "../level";
import type { MachinesResponse } from "../types";
import { speedPath } from "./SpeedCurve";

// What the machine does after torque is removed (backend/app/motion.py). The
// backend computes every number; the panel picks a machine and draws its
// speed. The choice also sets the stopping time the heartbeat panel counts.
export function MachinePanel({
  selected,
  onSelect,
}: {
  selected: string | null;
  onSelect: (id: string, stoppingMs: number) => void;
}) {
  const [data, setData] = useState<MachinesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchMachines()
      .then((d) => {
        if (!stale) setData(d);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level]);

  const m = data?.machines.find((x) => x.machine.id === (selected ?? data.defaultId));
  const c = m ? speedPath(m, 4, 8, 232, 62) : null;
  return (
    <section className="an-panel machine-panel">
      <h2>Machine after the stop</h2>
      {error && <div className="mini an-error">{error}</div>}
      {data && m && c && (
        <>
          <label className="field">
            Machine (estimates)
            <select
              className="machine-preset"
              value={m.machine.id}
              onChange={(e) => {
                const next = data.machines.find((x) => x.machine.id === e.target.value);
                if (next) onSelect(next.machine.id, next.stoppingMs);
              }}
            >
              {data.machines.map((x) => (
                <option key={x.machine.id} value={x.machine.id}>
                  {x.machine.name}
                </option>
              ))}
            </select>
          </label>
          <svg
            viewBox="0 0 240 86"
            width="100%"
            role="img"
            aria-label={`Speed against time: torque removed at ${m.torqueRemovedMs} ms, at rest at ${m.standstillMs} ms`}
          >
            <line x1={4} x2={236} y1={70} y2={70} stroke="currentColor" strokeOpacity={0.35} />
            <line
              x1={c.px(m.torqueRemovedMs)}
              x2={c.px(m.torqueRemovedMs)}
              y1={6}
              y2={70}
              stroke="currentColor"
              strokeDasharray="3 3"
            />
            <polyline points={c.points} fill="none" stroke="currentColor" strokeWidth={2} />
            <text x={4} y={82} fontSize={11} fill="currentColor">
              speed over time
            </text>
            <text x={236} y={82} fontSize={11} fill="currentColor" textAnchor="end">
              at rest {m.standstillMs} ms
            </text>
          </svg>
          <div className="stat">
            <span>speed before the fault</span>
            <span>{m.machine.speedMmS} mm/s</span>
          </div>
          <div className="stat">
            <span>torque removed</span>
            <span>{m.torqueRemovedMs} ms</span>
          </div>
          <div className="stat">
            <span>standstill</span>
            <span className="machine-standstill">{m.standstillMs} ms</span>
          </div>
          <div className="stat">
            <span>travel after the drive acts</span>
            <span>{m.coastMm} mm</span>
          </div>
          <p className="mini">{data.note}</p>
          <div className="an-sources">
            {data.sources.map((s) => (
              <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                {s.label} ↗
              </a>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
