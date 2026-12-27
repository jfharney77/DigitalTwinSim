// The same attack run slowly enough that nothing fires (DCI-228). Every
// number is served: the thresholds, what each detector leaves unseen, and the
// trace of the paced attack. The owner's activity is an estimate the reader
// can change.
import { useEffect, useState } from "react";
import { fetchSlowIncident, postSlow } from "../api";
import { useLevel } from "../level";
import type {
  DetectorId,
  IncidentResponse,
  OwnerProfile,
  PlatformAnatomy,
  SlowReport,
} from "../types";
import { ClusterView } from "./ClusterView";

const n = (x: number) => x.toLocaleString("en-US");

const WINDOW_NAMES: Record<number, string> = {
  10: "10 seconds",
  60: "1 minute",
  600: "10 minutes",
  3600: "1 hour",
};

const FIELDS: { key: keyof OwnerProfile; label: string; min: number; max: number; step: number }[] = [
  { key: "singlesPerHDay", label: "files changed one at a time, per working hour", min: 1, max: 600, step: 10 },
  { key: "burstsPerHDay", label: "big copies per working hour", min: 0.1, max: 4, step: 0.1 },
  { key: "burstMean", label: "files in a big copy, on average", min: 10, max: 500, step: 10 },
  { key: "singlesPerHNight", label: "background writes per night hour", min: 0, max: 30, step: 1 },
  { key: "dayHours", label: "working hours in a day", min: 4, max: 12, step: 1 },
];

export function SlowPage({ anatomy }: { anatomy: PlatformAnatomy }) {
  const level = useLevel();
  const [detector, setDetector] = useState<DetectorId>("daily-total");
  const [data, setData] = useState<IncidentResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [windowIndex, setWindowIndex] = useState(3);
  const [draft, setDraft] = useState<OwnerProfile | null>(null);
  const [edited, setEdited] = useState<OwnerProfile | null>(null);
  const [custom, setCustom] = useState<SlowReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchSlowIncident(detector)
      .then((d) => {
        if (!live) return;
        setData(d);
        setDraft((old) => old ?? d.slow!.profile);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [detector, level]);

  useEffect(() => {
    if (!edited) return setCustom(null);
    let live = true;
    postSlow(edited)
      .then((r) => {
        if (!live) return;
        setCustom(r);
        setError(null);
      })
      .catch((e) => live && setError(String(e instanceof Error ? e.message : e)));
    return () => {
      live = false;
    };
  }, [edited, level]);

  const report = custom ?? data?.slow ?? null;
  const state = data?.trace[cursor] ?? null;
  const row = report?.windows[windowIndex] ?? null;

  return (
    <div className="slow-page">
      {error && <div className="mini an-error">{error}</div>}
      {report && (
        <>
          <h2>How slow an attack must go to stay unseen</h2>
          <p>
            A count threshold has to sit above the account owner's own rare big
            copies, or the owner is locked out. Whatever fits under it is free
            to the attacker. The owner's activity below is an estimate.
          </p>

          <h3>Window</h3>
          <label className="field slow-window">
            count over {row ? WINDOW_NAMES[row.windowS] : ""}
            <input
              type="range"
              min={0}
              max={report.windows.length - 1}
              value={windowIndex}
              onChange={(e) => setWindowIndex(Number(e.target.value))}
            />
          </label>
          {row && (
            <p className="slow-row">
              Lock above <strong>{n(row.threshold)}</strong> events in{" "}
              {WINDOW_NAMES[row.windowS]}. Unseen by this one threshold:{" "}
              <strong>{n(row.nightFiles)}</strong> files a night and{" "}
              <strong>{n(row.dayFiles)}</strong> more in a working day.
              {report.calibrated &&
                ` Counted over windows that do not overlap the threshold would be ${n(row.oneWindowThreshold)}, too low for a sliding window.`}
            </p>
          )}

          <h3>Detector</h3>
          <div className="btnrow">
            {report.detectors.map((d) => (
              <button
                key={d.id}
                className={d.id === detector ? "primary" : ""}
                onClick={() => {
                  setDetector(d.id);
                  setCursor(0);
                }}
              >
                {d.name}
              </button>
            ))}
          </div>
          <p>{report.detectors.find((d) => d.id === detector)?.summary}</p>
          <table className="cmp-table slow-table">
            <thead>
              <tr>
                <th>detector</th>
                <th>files a night</th>
                <th>files a working day</th>
                <th>days to {n(report.reachFiles)}</th>
                <th>false lockouts a year, up to</th>
              </tr>
            </thead>
            <tbody>
              {report.detectors.map((d) => (
                <tr key={d.id} className={d.id === detector ? "slow-chosen" : ""}>
                  <td>{d.name}</td>
                  <td>{n(d.nightFiles)}</td>
                  <td>{n(d.dayFiles)}</td>
                  <td>{d.daysToReach === null ? "never" : n(d.daysToReach)}</td>
                  <td>{d.falseLockoutsPerYearBudget}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="slow-implied">
            The fast incident signals after {report.traceImplied.windowS} seconds,
            which means a threshold of {n(report.traceImplied.threshold)} events.
            This owner would cross it on about{" "}
            {Math.round(report.traceImplied.falseDayShare * 100)}% of working
            days, about {n(report.traceImplied.falseLockoutsPerYear)} times in{" "}
            {report.traceImplied.workingDays}.
          </p>
        </>
      )}

      {draft && (
        <>
          <h3>The owner (estimates, editable)</h3>
          <form
            className="slow-owner"
            onSubmit={(e) => {
              e.preventDefault();
              setEdited(draft);
            }}
          >
            {FIELDS.map((f) => (
              <label key={f.key} className="field">
                {f.label}
                <input
                  type="number"
                  min={f.min}
                  max={f.max}
                  step="any"
                  value={draft[f.key]}
                  onChange={(e) => setDraft({ ...draft, [f.key]: Number(e.target.value) })}
                />
              </label>
            ))}
            <div className="btnrow">
              <button type="submit">Recalculate</button>
              <button
                type="button"
                onClick={() => {
                  setEdited(null);
                  setError(null);
                  if (data?.slow) setDraft(data.slow.profile);
                }}
              >
                Reset
              </button>
            </div>
          </form>
          <p className="mini">
            {report && !report.calibrated
              ? "Edited owner: thresholds are computed for windows that do not overlap. A sliding window fires more often, so read them as low."
              : report
                ? `Default owner: thresholds checked against a sliding window over ${n(report.days)} simulated days (seed ${report.seed}).`
                : ""}{" "}
            The playback below always uses the default owner.
          </p>
        </>
      )}

      {data && state && (
        <>
          <h3>The paced attack, step by step</h3>
          <ClusterView
            anatomy={anatomy}
            active={new Set(state.activeRegions)}
            access={data.access}
            denied={new Set(state.deniedUsers)}
            suspect={null}
          />
          <div className="btnrow">
            <button disabled={cursor === 0} onClick={() => setCursor(cursor - 1)}>
              Back
            </button>
            <button
              disabled={cursor >= data.trace.length - 1}
              onClick={() => setCursor(cursor + 1)}
            >
              Step
            </button>
          </div>
          <div className="poweron-desc">
            <strong className="phase">{state.label}.</strong> {state.description}
          </div>
          <p className="slow-counters">
            Files encrypted {n(state.filesEncrypted)}. Events opened: none.
            Other users interrupted {state.unaffectedUsersInterrupted}. Vault
            link {state.vaultLinkOpen ? "open (syncing)" : "closed"}.
          </p>
        </>
      )}

      {report && report.notes.map((note) => (
        <p key={note} className="mini">
          {note}
        </p>
      ))}
    </div>
  );
}
