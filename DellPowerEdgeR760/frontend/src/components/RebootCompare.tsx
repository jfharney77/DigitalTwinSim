import { useState } from "react";
import type { RebootComparison } from "../types";

// One colour per stage, the same in every bar and in the key.
const STAGE_FILL: Record<string, string> = {
  shutdown: "#8a8f98",
  off: "#4a4e57",
  management: "#8e6fc1",
  power: "#c77d2e",
  training: "#0076ce",
  post: "#2f9e8f",
  boot: "#5c9e3a",
  os: "#b85c7a",
};

function duration(seconds: number): string {
  if (seconds < 120) return `${seconds} s`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 120) return `${minutes} min`;
  return `${(minutes / 60).toFixed(1)} h`;
}

/**
 * The cold boot and the restarts as time-scaled bars on one scale. Every
 * width is seconds over the longest path, so the numbers come from the
 * backend's trace stamps and nothing is drawn by eye.
 */
export function RebootCompare({
  comparison,
  current,
  onSelect,
}: {
  comparison: RebootComparison;
  current: string;
  onSelect: (id: string) => void;
}) {
  const [hosts, setHosts] = useState("20");
  const count = Math.min(10000, Math.max(1, Math.floor(Number(hosts)) || 1));
  const longest = Math.max(
    ...comparison.paths.map((p) => p.outOfServiceSeconds),
  );
  const cold = comparison.paths[0]?.outOfServiceSeconds ?? longest;
  const key = new Map<string, string>();
  comparison.paths.forEach((p) =>
    p.stages.forEach((s) => key.set(s.id, s.label)),
  );

  return (
    <section className="reboot-compare" aria-label="Time out of service">
      <h3>Time out of service</h3>
      <p>{comparison.note}</p>
      {comparison.paths.map((p) => (
        <div className="reboot-row" key={p.id}>
          <div className="reboot-head">
            <button
              type="button"
              className={p.id === current ? "active" : ""}
              aria-pressed={p.id === current}
              onClick={() => onSelect(p.id)}
            >
              {p.name}
            </button>
            <span>
              {Math.round((100 * p.outOfServiceSeconds) / cold)}% of cold boot ·
              about {p.outOfServiceSeconds} s (estimate)
            </span>
          </div>
          <div
            className="reboot-bar"
            style={{ width: `${(100 * p.outOfServiceSeconds) / longest}%` }}
          >
            {p.stages.map((s) => (
              <span
                key={s.id}
                data-stage={s.id}
                style={{
                  flexGrow: s.seconds,
                  background: STAGE_FILL[s.id],
                }}
                title={`${s.label}: ${s.seconds} s, ${Math.round(100 * s.share)}%`}
              />
            ))}
          </div>
          <ul className="reboot-stages">
            {p.stages.map((s) => (
              <li key={s.id}>
                <i style={{ background: STAGE_FILL[s.id] }} />
                {key.get(s.id)} {Math.round(100 * s.share)}% ({s.seconds} s)
              </li>
            ))}
          </ul>
        </div>
      ))}
      <div className="reboot-fleet">
        <label>
          Hosts, one at a time{" "}
          <input
            type="number"
            min={1}
            max={10000}
            value={hosts}
            onChange={(e) => setHosts(e.target.value)}
          />
        </label>
        <ul>
          {comparison.paths.map((p) => (
            <li key={p.id}>
              {p.name}:{" "}
              <strong>{duration(count * p.outOfServiceSeconds)}</strong> for{" "}
              {count} {count === 1 ? "host" : "hosts"}
            </li>
          ))}
        </ul>
        <span className="mini">
          Estimated machine time only, with no health check between hosts and no
          hands-on work.
        </span>
      </div>
    </section>
  );
}
