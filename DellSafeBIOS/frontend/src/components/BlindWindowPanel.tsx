import { useEffect, useState } from "react";
import { fetchWindow } from "../api";
import type { WindowAnswer } from "../types";

// The blind window (DCI-155): how long an alteration goes unseen, as a
// distribution, for a chosen check interval, boot rate and offline share.
// The numbers come from backend/app/window.py; nothing is computed here
// beyond placing them on a bar.

const INTERVALS = [24, 12, 8, 4, 2, 1];
const BOOTS: { label: string; perDay: number }[] = [
  { label: "no boot check", perDay: 0 },
  { label: "weekly", perDay: 1 / 7 },
  { label: "daily", perDay: 1 },
  { label: "three a day", perDay: 3 },
];

function h(x: number): string {
  if (x < 1) return `${(x * 60).toFixed(0)} min`;
  return `${x.toFixed(1)} h`;
}

export function BlindWindowPanel({
  traceUndetectedH,
}: {
  traceUndetectedH: number | null;
}) {
  const [intervalH, setIntervalH] = useState(24);
  const [bootsPerDay, setBootsPerDay] = useState(0);
  const [offlineShare, setOfflineShare] = useState(0);
  const [answer, setAnswer] = useState<WindowAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchWindow({ intervalH, bootsPerDay, offlineShare })
      .then((a) => live && (setAnswer(a), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [intervalH, bootsPerDay, offlineShare]);

  const s = answer?.summary;
  const scale = Math.max(
    s?.p99H ?? 24,
    answer?.traceWorstCaseH ?? 24,
    traceUndetectedH ?? 0,
  );
  const at = (x: number) => `${Math.min(100, (x / scale) * 100)}%`;

  return (
    <section className="an-panel blind-window">
      <h2>Blind window</h2>
      <p className="mini">
        How long an alteration goes unseen, over every moment it could have
        been made, not only the trace&apos;s.
      </p>
      <label className="bw-row">
        <span>check every</span>
        <select
          value={intervalH}
          onChange={(e) => setIntervalH(Number(e.target.value))}
        >
          {INTERVALS.map((v) => (
            <option key={v} value={v}>
              {v} h{v === 24 ? " (Dell's default)" : ""}
            </option>
          ))}
        </select>
      </label>
      <label className="bw-row">
        <span>boots</span>
        <select
          value={bootsPerDay}
          onChange={(e) => setBootsPerDay(Number(e.target.value))}
        >
          {BOOTS.map((b) => (
            <option key={b.label} value={b.perDay}>
              {b.label}
            </option>
          ))}
        </select>
      </label>
      <label className="bw-row">
        <span>checks offline: {Math.round(offlineShare * 100)}%</span>
        <input
          type="range"
          min={0}
          max={0.8}
          step={0.1}
          value={offlineShare}
          onChange={(e) => setOfflineShare(Number(e.target.value))}
          aria-label="share of checks made while offline"
        />
      </label>
      {error && <div className="mini an-error">{error}</div>}
      {s && answer && (
        <>
          <div className="stat">
            <span>mean</span>
            <span>{h(s.meanH)}</span>
          </div>
          <div className="stat">
            <span>95 in 100 seen within</span>
            <span>{h(s.p95H)}</span>
          </div>
          <div className="stat">
            <span>99 in 100 seen within</span>
            <span>{h(s.p99H)}</span>
          </div>
          <div className="stat">
            <span>checks per device per day</span>
            <span>{s.checksPerDevicePerDay.toFixed(1)}</span>
          </div>
          <div
            className="bw-bar"
            role="img"
            aria-label={`mean ${h(s.meanH)}, 95th percentile ${h(s.p95H)}, the trace's worst case ${h(answer.traceWorstCaseH)}`}
          >
            <div className="bw-span" style={{ width: at(s.p95H) }} />
            <div className="bw-mark bw-mean" style={{ left: at(s.meanH) }} />
            <div
              className="bw-mark bw-worst"
              style={{ left: at(answer.traceWorstCaseH) }}
            />
            {traceUndetectedH !== null && (
              <div
                className="bw-mark bw-trace"
                style={{ left: at(traceUndetectedH) }}
              />
            )}
          </div>
          <div className="mini bw-legend">
            Bar: up to the 95th percentile. Marks: mean (solid),
            the 24 h schedule the trace treats as its worst case (dashed)
            {traceUndetectedH !== null
              ? `, this trace's own ${h(traceUndetectedH)} (dotted)`
              : ""}
            . Scale 0 to {h(scale)}.
          </div>
          <ul className="mini bw-documented">
            <li>
              <strong>Interval.</strong> {answer.documented.interval}
            </li>
            <li>
              <strong>Boot check.</strong> {answer.documented.boot_check}
            </li>
            <li>
              <strong>Offline.</strong> {answer.documented.offline}
            </li>
            <li>
              <strong>Retry.</strong> {answer.documented.retry}
            </li>
          </ul>
          <p className="mini">{answer.note}</p>
        </>
      )}
    </section>
  );
}
