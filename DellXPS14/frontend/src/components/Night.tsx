import type { NightLine, NightSummary } from "../types";

// The hot-bag night (backend/app/night.py): the control that turns it on, and
// the chart of the pack through the eight hours. Every number is the
// backend's; this file only draws them.

export const DEEP_SHARES = [100, 90, 50, 0] as const;

export function NightPanel({
  night,
  hotBag,
  share,
  onChoose,
}: {
  night: NightSummary | null;
  hotBag: boolean;
  share: number;
  onChoose: (on: boolean, share: number) => void;
}) {
  return (
    <div className="an-panel">
      <h2>The night</h2>
      <div className="machine-switch" role="group" aria-label="Which night">
        <button
          className={hotBag ? "" : "active"}
          aria-pressed={!hotBag}
          onClick={() => onChoose(false, share)}
        >
          Ordinary
        </button>
        <button
          className={hotBag ? "active" : ""}
          aria-pressed={hotBag}
          onClick={() => onChoose(true, share)}
        >
          Hot bag
        </button>
      </div>
      {hotBag && (
        <>
          <div className="mini">Share of the night spent in deep idle</div>
          <div className="machine-switch night-shares" role="group" aria-label="Deep-idle share">
            {DEEP_SHARES.map((d) => (
              <button
                key={d}
                className={share === d ? "active" : ""}
                aria-pressed={share === d}
                onClick={() => onChoose(true, d)}
              >
                {d}%
              </button>
            ))}
          </div>
        </>
      )}
      {night && (
        <>
          <div className="stat">
            <span>left when the lid closes</span>
            <span>{night.whAtLidClose.toFixed(1)} Wh</span>
          </div>
          <div className="stat">
            <span>left in the morning</span>
            <span className="hero night-left">{night.thisNight.whLeft.toFixed(1)} Wh</span>
          </div>
          {night.thisNight.stoppedBecause === "flat" && (
            <div className="mini">
              Flat {clock(night.thisNight.stoppedAfterSeconds ?? 0)} after the lid closed.
            </div>
          )}
          <div className="mini night-breakeven">
            {night.breakevenAwakeSharePct === null
              ? "This pack outlasts the night even if the laptop never sleeps."
              : `The pack is exactly empty by morning if the laptop is awake ${night.breakevenAwakeSharePct.toFixed(1)}% of the night.`}
          </div>
        </>
      )}
    </div>
  );
}

function clock(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.round((seconds % 3600) / 60);
  return h ? `${h} h ${m} min` : `${m} min`;
}

const W = 640;
const H = 240;
const LEFT = 44;
const BOTTOM = 34;
const TOP = 10;
const RIGHT = 12;

function dash(line: NightLine): string | undefined {
  if (line.id === "hibernate") return "8 4";
  if (line.id === "mains") return "2 4";
  return undefined;
}

export function NightChart({ night }: { night: NightSummary }) {
  const lines = [...night.lines, ...night.counterfactuals];
  const hours = night.nightSeconds / 3600;
  const top = Math.ceil(night.whAtLidClose / 10) * 10;
  const x = (t: number) => LEFT + (t / hours) * (W - LEFT - RIGHT);
  const y = (wh: number) => TOP + (1 - wh / top) * (H - TOP - BOTTOM);
  const path = (l: NightLine) =>
    l.points.map((p, i) => `${i ? "L" : "M"}${x(p.tHours)} ${y(p.wh)}`).join(" ");
  const tone = (l: NightLine) =>
    l.id === night.thisNight.id ? "this" : l.id.startsWith("deep") ? `other ${l.id}` : "guard";
  return (
    <section className="night-chart">
      <h2>{night.title}</h2>
      <p>{night.summary}</p>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Watt-hours left through the night. ${lines
          .map((l) => `${l.label}: ${l.whLeft.toFixed(1)} Wh in the morning`)
          .join(". ")}`}
      >
        {[0, top / 2, top].map((wh) => (
          <text key={wh} x={LEFT - 6} y={y(wh) + 4} textAnchor="end">
            {wh} Wh
          </text>
        ))}
        {[0, 2, 4, 6, 8].map((t) => (
          <text key={t} x={x(t)} y={H - BOTTOM + 16} textAnchor="middle">
            {t} h
          </text>
        ))}
        <path className="axis" d={`M${LEFT} ${TOP}V${y(0)}H${W - RIGHT}`} />
        <text x={(LEFT + W) / 2} y={H - 4} textAnchor="middle">
          hours since the lid closed
        </text>
        {lines.map((l) => (
          <path key={l.id} className={`night-line ${tone(l)}`} strokeDasharray={dash(l)} d={path(l)} />
        ))}
      </svg>
      <table>
        <thead>
          <tr>
            <th>Line</th>
            <th>Night</th>
            <th>Wh left</th>
            <th>Stops</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((l) => (
            <tr key={l.id} className={l.id === night.thisNight.id ? "this" : ""}>
              <td>
                <svg className="swatch" viewBox="0 0 28 8" aria-hidden="true">
                  <path className={`night-line ${tone(l)}`} strokeDasharray={dash(l)} d="M0 4H28" />
                </svg>
              </td>
              <td>{l.label}</td>
              <td>{l.whLeft.toFixed(1)}</td>
              <td>
                {l.stoppedBecause
                  ? `${l.stoppedBecause === "flat" ? "flat" : "hibernates"} after ${clock(l.stoppedAfterSeconds ?? 0)}`
                  : "runs all night"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {night.counterfactuals.map((c) => (
        <p key={c.id}>
          <strong>{c.label}.</strong> {c.note}
        </p>
      ))}
      {night.assumptions.map((a) => (
        <p key={a} className="mini">
          {a}
        </p>
      ))}
      <ul className="mini">
        {night.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
