import { useEffect, useState } from "react";
import { fetchPlan } from "../api";
import type { GroupPlan, Plan, PlanFleet, PlanRequest, PlanServer } from "../types";
import "./PlanPanel.css";

// The maintenance-window planner (DCI-150). The trace rolls its reboots in
// lock-step waves; this panel asks the backend's planner (app/windows.py) how
// the same reboots go if each group rolls on its own clock, how many servers
// each group may lose at once, and how many windows the baseline needs. It
// reads nothing from the trace cursor; every number comes from POST /api/plan.

const GROUPS = ["Web", "Database", "Virtualization"];
const WINDOW_CHOICES = [60, 90, 120, 180, 240];

function Strip({
  lanes,
  scale,
  label,
}: {
  lanes: PlanServer[][];
  scale: number;
  label: string;
}) {
  const laneH = 14;
  const gap = 3;
  const width = 560;
  const height = Math.max(1, lanes.length) * (laneH + gap);
  return (
    <svg
      className="plan-strip"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={label}
    >
      {lanes.map((lane, i) => {
        let x = 0;
        return lane.map((s) => {
          const w = (s.minutes / scale) * width;
          const r = (
            <g key={`${i}-${s.id}`}>
              <rect
                x={x + 0.5}
                y={i * (laneH + gap)}
                width={Math.max(1, w - 1)}
                height={laneH}
                className={`plan-bar plan-u${s.updates}`}
              >
                <title>{`${s.id}: ${s.minutes} min, ${s.updates} update${s.updates === 1 ? "" : "s"}`}</title>
              </rect>
              {w > 34 && (
                <text x={x + 4} y={i * (laneH + gap) + 10.5} className="plan-bar-label">
                  {s.minutes}
                </text>
              )}
            </g>
          );
          x += w;
          return r;
        });
      })}
    </svg>
  );
}

function GroupRow({ g, scale, windowMinutes }: { g: GroupPlan; scale: number; windowMinutes: number }) {
  if (g.blocked) {
    return (
      <div className="plan-group plan-blocked">
        <div className="plan-group-head">
          <strong>{g.group}</strong> <span>blocked</span>
        </div>
        <p>{g.blocked}</p>
      </div>
    );
  }
  if (g.lanes.length === 0) {
    return (
      <div className="plan-group">
        <div className="plan-group-head">
          <strong>{g.group}</strong> <span>nothing staged, no reboot needed</span>
        </div>
      </div>
    );
  }
  return (
    <div className="plan-group">
      <div className="plan-group-head">
        <strong>{g.group}</strong>{" "}
        <span>
          {g.servers} servers, up to {g.downAllowed} down at once · {g.makespan} min
          (lower bound {g.lowerBound}) · {g.windows.length} window
          {g.windows.length === 1 ? "" : "s"}
        </span>
      </div>
      <Strip lanes={g.lanes} scale={scale} label={`${g.group}: rolling schedule, ${g.makespan} minutes`} />
      <div className="plan-windows" aria-label={`${g.group}: reboots packed into ${windowMinutes}-minute windows`}>
        {g.windows.map((w, i) => (
          <div className="plan-window" key={i}>
            <div className="plan-window-label">window {i + 1}</div>
            <Strip lanes={w} scale={windowMinutes} label={`window ${i + 1}`} />
          </div>
        ))}
      </div>
    </div>
  );
}

export function PlanPanel() {
  const [fleet, setFleet] = useState<PlanFleet>("today");
  const [useLoads, setUseLoads] = useState(false);
  const [loads, setLoads] = useState<Record<string, number>>({
    Web: 0.6,
    Database: 0.5,
    Virtualization: 0.4,
  });
  const [ceiling, setCeiling] = useState(0.9);
  const [windowMinutes, setWindowMinutes] = useState(120);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const req: PlanRequest = {
      fleet,
      loads: useLoads ? GROUPS.map((group) => ({ group, utilization: loads[group] })) : [],
      ceiling,
      windowMinutes,
      maxDown: null,
    };
    let live = true;
    const t = window.setTimeout(() => {
      fetchPlan(req)
        .then((p) => {
          if (live) {
            setPlan(p);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 120);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [fleet, useLoads, loads, ceiling, windowMinutes]);

  const scale = plan
    ? Math.max(plan.lockstepMinutes, ...plan.groups.map((g) => g.makespan), 1)
    : 1;

  return (
    <section className="plan-panel" aria-labelledby="plan-title">
      <h3 id="plan-title">How many weekends does this baseline take?</h3>
      <p className="plan-lede">
        The trace reboots in lock-step waves: the next wave waits for the slowest
        server of the last one. Here each group rolls on its own clock, as many of
        its servers go down at once as its load allows, and the reboots are
        packed whole into maintenance windows.
      </p>
      <div className="plan-controls">
        <label>
          Fleet
          <select value={fleet} onChange={(e) => setFleet(e.target.value as PlanFleet)}>
            <option value="today">6 servers (this trace)</option>
            <option value="seeded48">48 servers (seeded example)</option>
          </select>
        </label>
        <label>
          Window
          <select value={windowMinutes} onChange={(e) => setWindowMinutes(Number(e.target.value))}>
            {WINDOW_CHOICES.map((w) => (
              <option key={w} value={w}>
                {w} minutes
              </option>
            ))}
          </select>
        </label>
        <label className="plan-check">
          <input type="checkbox" checked={useLoads} onChange={(e) => setUseLoads(e.target.checked)} />
          Let load decide how many go down (otherwise one per group)
        </label>
      </div>
      {useLoads && (
        <div className="plan-controls">
          {GROUPS.map((g) => (
            <label key={g}>
              {g} load {Math.round(loads[g] * 100)}%
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={loads[g]}
                onChange={(e) => setLoads({ ...loads, [g]: Number(e.target.value) })}
              />
            </label>
          ))}
          <label>
            Survivors may run at {Math.round(ceiling * 100)}% (estimate)
            <input
              type="range"
              min={0.5}
              max={1}
              step={0.05}
              value={ceiling}
              onChange={(e) => setCeiling(Number(e.target.value))}
            />
          </label>
        </div>
      )}
      {error && <div className="mini an-error">{error}</div>}
      {plan && (
        <>
          <div className="plan-totals">
            <div>
              <span>Lock-step waves</span>
              <strong>{plan.lockstepMinutes} min</strong>
              <small>sum of each wave's slowest reboot</small>
            </div>
            <div>
              <span>Groups on their own clocks</span>
              <strong className="plan-result">{plan.independentMinutes} min</strong>
              <small>longest group; lower bound {plan.independentLowerBound}</small>
            </div>
            <div>
              <span>{plan.windowMinutes}-minute windows</span>
              <strong>{plan.windowsNeeded ?? "none schedulable"}</strong>
              <small>no reboot crosses a window's end</small>
            </div>
          </div>
          {plan.groups.map((g) => (
            <GroupRow key={g.group} g={g} scale={scale} windowMinutes={plan.windowMinutes} />
          ))}
          <p className="mini plan-note">
            {plan.ruleNote} Reboot minutes are the twin's illustrative 8 + 9 per
            update; the lesson holds for any times. Groups are taken as
            independent: an order between them is not modelled.
          </p>
        </>
      )}
    </section>
  );
}
