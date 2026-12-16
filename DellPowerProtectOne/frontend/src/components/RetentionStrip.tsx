import { useEffect, useState } from "react";
import { fetchHistory } from "../api";
import type { HistoryResponse } from "../types";

// TI-087: one tile per daily copy on the trace's change step. Every number is
// the backend's /api/history answer; the slider only picks a day from it.
// The two rules differ by hatching direction, not by colour.

const SLOT = 12;
const LEFT = 4;
const TOP = 20;
const TILE_H = 34;

export function RetentionStrip({ level }: { level: number }) {
  const [data, setData] = useState<HistoryResponse | null>(null);
  const [planId, setPlanId] = useState("edit");
  const [day, setDay] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchHistory()
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const plan = data.plans.find((p) => p.id === planId) ?? data.plans[0];
  const now = plan.days[day];
  const slots = Math.max(plan.oldDays, plan.newDays, data.requiredDays);
  const width = LEFT * 2 + slots * SLOT;
  const needX = LEFT + data.requiredDays * SLOT;
  const tiles = now.bands.flatMap((b) =>
    Array.from({ length: b.toAge - b.fromAge + 1 }, (_, i) => ({ ...b, age: b.fromAge + i })),
  );
  const held = new Set(tiles.map((t) => t.age));
  const reading = `Day ${now.day} after the edit: ${now.count} copies, the oldest ${now.oldestAge} days old.`;
  const verdict =
    plan.metDay === null
      ? ""
      : now.oldestAge >= data.requiredDays
        ? ` The auditor's ${data.requiredDays} days are met.`
        : ` The auditor's ${data.requiredDays} days are not met until day ${plan.metDay}.`;

  return (
    <section className="rs-panel">
      <p>{data.stepSentence}</p>
      <h3>History on the shelf after the retention edit</h3>
      <div className="rs-plans">
        {data.plans.map((p) => (
          <button key={p.id} aria-pressed={p.id === plan.id} onClick={() => setPlanId(p.id)}>
            {p.label}
          </button>
        ))}
      </div>
      <label className="rs-day">
        Days since the edit{" "}
        <input
          type="range"
          min={0}
          max={data.horizon}
          value={day}
          onChange={(e) => setDay(Number(e.target.value))}
        />{" "}
        {day}
      </label>
      <p className="rs-reading">
        {reading}
        {verdict}
      </p>
      <svg
        className="rs-strip"
        viewBox={`0 0 ${width} ${TOP + TILE_H + 38}`}
        role="img"
        aria-label={reading + verdict}
      >
        <defs>
          <pattern id="rs-old" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line className="rs-ink" x1="0" y1="0" x2="0" y2="5" />
          </pattern>
          <pattern id="rs-new" width="5" height="5" patternUnits="userSpaceOnUse">
            <line className="rs-ink" x1="0" y1="2" x2="5" y2="2" />
          </pattern>
        </defs>
        {Array.from({ length: slots }, (_, i) =>
          held.has(i + 1) ? null : (
            <rect key={i} className="rs-empty" x={LEFT + i * SLOT + 1.5} y={TOP} width={SLOT - 3} height={TILE_H} />
          ),
        )}
        {tiles.map((t) => (
          <g key={t.age}>
            <rect
              className="rs-tile"
              x={LEFT + (t.age - 1) * SLOT + 1}
              y={TOP}
              width={SLOT - 2}
              height={TILE_H}
              style={{ fill: `url(#rs-${t.rule})` }}
            >
              <title>{`${t.age} days old, written under the ${t.writtenDays}-day rule, kept ${t.keptDays} days`}</title>
            </rect>
            {t.keptDays > t.writtenDays && (
              <rect className="rs-bar" x={LEFT + (t.age - 1) * SLOT + 1} y={TOP + TILE_H + 2} width={SLOT - 2} height={4} />
            )}
          </g>
        ))}
        <line className="rs-need" x1={needX} y1={TOP - 6} x2={needX} y2={TOP + TILE_H + 8} />
        <text x={needX} y={12} textAnchor="end">
          Auditor: {data.requiredDays} days
        </text>
        <text x={LEFT} y={TOP + TILE_H + 22}>
          1 day old
        </text>
        <text x={LEFT + 30 * SLOT} y={TOP + TILE_H + 22} textAnchor="middle">
          30
        </text>
        <text x={needX} y={TOP + TILE_H + 22} textAnchor="end">
          60 days old
        </text>
      </svg>
      <svg className="rs-strip" viewBox="0 0 732 18" role="img" aria-label="Key to the hatching">
        <rect className="rs-tile" x="4" y="2" width="14" height="14" style={{ fill: "url(#rs-old)" }} />
        <text x="24" y="13">
          Slanted: written before the edit ({plan.oldDays}-day rule)
        </text>
        <rect className="rs-tile" x="330" y="2" width="14" height="14" style={{ fill: "url(#rs-new)" }} />
        <text x="350" y="13">
          Level: written after it ({plan.newDays}-day rule)
        </text>
        {plan.extendExisting && (
          <>
            <rect className="rs-bar" x="610" y="7" width="14" height="4" />
            <text x="630" y="13">
              Extended by hand
            </text>
          </>
        )}
      </svg>
      <p>{plan.caption}</p>
      <p className="mini">{data.note}</p>
      {data.sources.map((s) => (
        <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
          {s.label}
        </a>
      ))}
    </section>
  );
}
