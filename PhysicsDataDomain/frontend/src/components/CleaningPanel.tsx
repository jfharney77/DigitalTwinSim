import type { CleanGuided, CleanPolicy, CleaningGuide } from "../types";

// The cleaner's schedule and Retention Lock (DCI-294), left column. Off by
// default: the app then runs the engine's own daily clean through
// /api/simulate, exactly as before.

const INTERVALS = [
  { days: 1, label: "Every day (the engine's default)" },
  { days: 7, label: "Every week (Dell's default)" },
  { days: 14, label: "Every 2 weeks" },
  { days: 28, label: "Every 4 weeks" },
];

export function CleaningPanel({
  guide,
  policy,
  active,
  retentionDays,
  day,
  onGuided,
  onPolicy,
}: {
  guide: CleaningGuide | null;
  policy: CleanPolicy | null;
  active: CleanGuided | null;
  retentionDays: number;
  day: number;
  onGuided: (g: CleanGuided) => void;
  /** null turns the schedule off and returns to the engine's daily clean. */
  onPolicy: (p: CleanPolicy | null) => void;
}) {
  if (!guide) return null;
  const leaking =
    policy !== null && policy.lockDays > retentionDays && policy.deleteRetry === "never";
  return (
    <div className="an-panel cleaning-panel">
      <h2>Cleaning schedule and Retention Lock</h2>
      <div className="mini">
        Deleting a backup does not free its space. The space comes back when
        the appliance's clean runs, and a locked backup cannot be deleted
        until its lock ends.
      </div>
      <div className="clean-list" style={{ marginTop: 8 }}>
        {guide.scenarios.map((g) => (
          <button
            key={g.id}
            className={active?.id === g.id ? "active" : ""}
            onClick={() => onGuided(g)}
          >
            {g.title}
          </button>
        ))}
      </div>
      {active && (
        <div className="mini scenario-narration clean-narration">
          {active.narration.map((p, i) => (
            <p key={i}>{p}</p>
          ))}
          <p className="scenario-question">? {active.question}</p>
        </div>
      )}
      {policy === null ? (
        <div className="btnrow" style={{ marginTop: 8 }}>
          <button className="clean-on" onClick={() => onPolicy(guide.weeklyPolicy)}>
            Put the clean on a weekly schedule
          </button>
        </div>
      ) : (
        <>
          <label className="field cfg-row cfg-row-stack" style={{ marginTop: 8 }}>
            <span className="cfg-label">The clean runs</span>
            <select
              className="clean-interval"
              value={policy.cleanEveryDays}
              onChange={(e) => onPolicy({ ...policy, cleanEveryDays: +e.target.value })}
            >
              {INTERVALS.map((o) => (
                <option key={o.days} value={o.days}>{o.label}</option>
              ))}
            </select>
          </label>
          <label className="field cfg-row">
            <span className="cfg-label">
              Retention Lock ({policy.lockDays === 0 ? "none" : `${policy.lockDays} days`})
            </span>
            <input
              className="lock-slider"
              type="range" min={0} max={120} step={5}
              value={policy.lockDays}
              onChange={(e) => onPolicy({ ...policy, lockDays: +e.target.value })}
            />
          </label>
          <label className="field cfg-row cfg-row-stack">
            <span className="cfg-label">A delete the lock refused is</span>
            <select
              className="clean-retry"
              value={policy.deleteRetry}
              onChange={(e) =>
                onPolicy({
                  ...policy,
                  deleteRetry: e.target.value as CleanPolicy["deleteRetry"],
                  retryFromDay: null,
                })
              }
            >
              <option value="never">never sent again</option>
              <option value="daily">sent again every day</option>
            </select>
          </label>
          <div className="mini">
            Retention is {retentionDays} days. A lock longer than that
            refuses every delete when it first arrives. Whether a backup
            application sends it again depends on the product and its
            policy; both cases here are this model's assumption.
          </div>
          {leaking && policy.retryFromDay !== null && (
            <div className="mini clean-retry-note">
              Refused deletes are sent again from day {policy.retryFromDay}.
            </div>
          )}
          <div className="btnrow" style={{ marginTop: 6 }}>
            {leaking && (
              <button
                className="clean-retry-now"
                onClick={() => onPolicy({ ...policy, retryFromDay: day })}
              >
                Send the refused deletes again from day {day}
              </button>
            )}
            <button className="clean-off" onClick={() => onPolicy(null)}>
              Back to the engine's daily clean
            </button>
          </div>
        </>
      )}
      <details className="mini clean-notes">
        <summary>What this model assumes, and its sources</summary>
        <ul>
          {guide.assumptions.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
        <ul>
          {guide.sources.map((s) => (
            <li key={s.url}>
              <a href={s.url} target="_blank" rel="noreferrer">{s.label}</a>. {s.howRead}
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}
