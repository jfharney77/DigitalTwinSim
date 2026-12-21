import { describe, groups, perWindow, restartStrip, verdict } from "../restartStrip";
import type { Restart } from "../types";

// DCI-300: what each phase breaker is asked to start in one instant when
// power returns, against its instant trip, and the order the outlets come
// back in. Inrush per supply is Dell's printed ceiling; the trip threshold,
// the margin, the gap and the boot draw are the twin's estimates.

const W = 300;
const ROW_H = 14;
const TOP = 14;

export function RestartStrip({ restart }: { restart: Restart }) {
  const r = restart;
  const g = restartStrip(r, W);
  const h = TOP + g.rows.length * (ROW_H + 14) + 4;
  const k = perWindow(r);
  return (
    <div className="restart-strip">
      <div className="mini strip-title">
        <span>Restart after an outage: inrush</span>
        <span>{r.plan === "staggered" ? "staggered" : "all together"}</span>
      </div>
      <svg className="restart-svg" viewBox={`0 0 ${W} ${h}`} role="img" aria-label={describe(r)}>
        {g.rows.map((row, i) => {
          const y = TOP + i * (ROW_H + 14);
          return (
            <g key={row.key} className={`restart-row${row.over ? " over" : ""}`} data-phase={row.key}>
              <text className="restart-name" x={0} y={y - 3}>{`${row.label} · ${row.note}`}</text>
              <rect className="restart-track" x={0} y={y} width={W} height={ROW_H} />
              <rect className="restart-bar" x={0} y={y} width={row.barW} height={ROW_H} />
              <line className="restart-plan-line" x1={g.planX} x2={g.planX} y1={y - 1} y2={y + ROW_H + 1} />
              <line className="restart-trip-line" x1={g.tripX} x2={g.tripX} y1={y - 1} y2={y + ROW_H + 1} />
            </g>
          );
        })}
      </svg>
      <div className="mini restart-key">
        <span><i className="restart-key-trip" />{`instant trip ${Math.round(r.magneticAmps)} A (estimate)`}</span>
        <span><i className="restart-key-plan" />{`planner's line ${Math.round(r.magneticAmps / r.margin)} A (trip ÷ ${r.margin})`}</span>
      </div>
      <div className="mini restart-verdict">{verdict(r)}</div>
      <div className="stat">
        <span>may start together</span>
        <span>{`${k} per phase`}</span>
      </div>
      <div className="stat">
        <span>last outlet on</span>
        <span>{r.restoreS > 0 ? `${r.restoreS} s after power returns` : "at once"}</span>
      </div>
      {r.bootTripMultiple != null && (
        <div className="stat">
          <span>boot surge trips at</span>
          <span>{`${r.bootTripMultiple.toFixed(2)} × rating (estimate)`}</span>
        </div>
      )}
      <ul className="restart-groups">
        {groups(r).map((grp) => (
          <li key={grp.delayS}>
            <span className="restart-delay">{`+${grp.delayS} s`}</span>
            <span>{grp.labels.join(", ")}</span>
          </li>
        ))}
      </ul>
      <div className="mini">
        Inrush is Dell's printed ceiling for one power supply, and the worst
        case is assumed: every supply in a group at its ceiling in the same
        half-cycle. The 5 × instant trip, the margin, the one-second gap and
        the boot draw are this twin's estimates. A restart within seconds of
        the outage, when a supply's inrush limiter has not reset, is not
        modelled.
      </div>
    </div>
  );
}
