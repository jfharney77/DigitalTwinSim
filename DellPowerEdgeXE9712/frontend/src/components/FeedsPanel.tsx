// TI-080: power shelves against a lost supply, shelf or feed. Every number is
// the backend's (app/feeds.py); this only picks a row and draws the two sides.
// The preview is the panel's own: the rack map and the trace are untouched.

import { useEffect, useState } from "react";
import { fetchFeeds } from "../api";
import { useLevel } from "../level";
import type { FeedFailure, FeedsResponse } from "../types";

const NAMES: Record<FeedFailure, string> = {
  none: "Nothing",
  supply: "One supply",
  shelf: "One shelf",
  feed: "A whole feed",
};

const kw = (watts: number) => `${(watts / 1000).toLocaleString("en-US")} kW`;
const pct = (share: number) => `${Math.round(share * 1000) / 10}%`;

export function FeedsPanel() {
  const level = useLevel();
  const [data, setData] = useState<FeedsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [shelves, setShelves] = useState<number | null>(null);
  const [splitA, setSplitA] = useState<number | null>(null);
  const [failure, setFailure] = useState<FeedFailure>("feed");

  useEffect(() => {
    let stale = false;
    fetchFeeds()
      .then((d) => !stale && setData(d))
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const n = shelves ?? data.shelves;
  const a = Math.min(splitA ?? data.splitA, n);
  const config = data.grid.find((c) => c.shelves === n && c.splitA === a);
  if (!config) return null;
  const chosen = config.results.find((r) => r.failure === failure)!;
  const counts = [...new Set(data.grid.map((c) => c.shelves))];

  return (
    <section className="an-card feeds-panel" aria-labelledby="feeds-title">
      <h3 id="feeds-title">Power shelves and feeds</h3>
      <p>{data.intro}</p>
      <div className="feeds-inputs">
        <label className="field">
          Power shelves
          <select
            className="feeds-count"
            value={n}
            onChange={(e) => {
              const next = Number(e.target.value);
              setShelves(next);
              setSplitA(Math.ceil(next / 2)); // back to an even split
            }}
          >
            {counts.map((c) => (
              <option key={c} value={c}>
                {c} of {kw(data.shelfWatts)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Split between the feeds
          <select
            className="feeds-split"
            value={a}
            onChange={(e) => setSplitA(Number(e.target.value))}
          >
            {Array.from({ length: n + 1 }, (_, i) => (
              <option key={i} value={i}>
                {i} on A, {n - i} on B
              </option>
            ))}
          </select>
        </label>
        <div className="btnrow" role="group" aria-label="What is lost">
          {(Object.keys(NAMES) as FeedFailure[]).map((f) => (
            <button
              key={f}
              className={f === failure ? "primary" : ""}
              aria-pressed={f === failure}
              onClick={() => setFailure(f)}
            >
              {NAMES[f]}
            </button>
          ))}
        </div>
      </div>

      <p className="feeds-verdict" role="status">
        {chosen.lostFeed && `Feed ${chosen.lostFeed} lost. `}
        {kw(chosen.usableWatts)} usable for a load of {kw(data.loadWatts)}.{" "}
        {chosen.shortfallWatts > 0
          ? `${kw(chosen.shortfallWatts)} short: ${pct(chosen.shedShare)} of the load must be shed.`
          : "Nothing to shed."}
      </p>

      <Preview
        shelves={n}
        splitA={a}
        failure={failure}
        lostFeed={chosen.lostFeed}
        supplies={data.suppliesPerShelf}
      />

      <table className="feeds-table">
        <thead>
          <tr>
            <th scope="col">Lost</th>
            <th scope="col">Usable</th>
            <th scope="col">Load to shed</th>
            <th scope="col">Fewest shelves, split evenly</th>
          </tr>
        </thead>
        <tbody>
          {config.results.map((r) => (
            <tr key={r.failure} className={r.failure === failure ? "chosen" : ""}>
              <th scope="row">
                {r.lostFeed ? `Feed ${r.lostFeed}` : NAMES[r.failure]}
              </th>
              <td>{kw(r.usableWatts)}</td>
              <td>
                {r.shortfallWatts > 0
                  ? `${kw(r.shortfallWatts)} (${pct(r.shedShare)})`
                  : "none"}
              </td>
              <td>{data.minimums.find((m) => m.failure === r.failure)?.shelves}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {data.assumptions.map((text) => (
        <p key={text} className="feeds-note">
          {text}
        </p>
      ))}
      <p className="feeds-note">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}

// Two columns, "A side" and "B side", one block a shelf. Lost blocks dim; a
// lost supply dims one slice of one shelf.
function Preview({
  shelves,
  splitA,
  failure,
  lostFeed,
  supplies,
}: {
  shelves: number;
  splitA: number;
  failure: FeedFailure;
  lostFeed: "A" | "B" | null;
  supplies: number;
}) {
  const sides = [
    { name: "A", count: splitA },
    { name: "B", count: shelves - splitA },
  ];
  // Where a lost shelf or supply is drawn: the last shelf of the fuller side.
  const hit = splitA >= shelves - splitA ? "A" : "B";
  const rows = Math.max(splitA, shelves - splitA);
  const W = 100;
  const H = 8 + rows * 5;
  const slice = 40 / supplies;
  const summary =
    failure === "feed"
      ? `all ${sides.find((s) => s.name === lostFeed)!.count} shelves on side ${lostFeed} are dimmed`
      : failure === "shelf"
        ? `one shelf on side ${hit} is dimmed`
        : failure === "supply"
          ? `one supply in one shelf on side ${hit} is dimmed`
          : "no shelf is dimmed";
  return (
    <svg
      className="feeds-preview"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`${splitA} shelves on the A side, ${shelves - splitA} on the B side; ${summary}`}
    >
      {sides.map((side, s) => {
        const x = s === 0 ? 2 : 58;
        return (
          <g key={side.name}>
            <text x={x + 20} y={4} textAnchor="middle" fontSize={3.6} fill="currentColor">
              {side.name} side
            </text>
            {Array.from({ length: side.count }, (_, i) => {
              const last = side.name === hit && i === side.count - 1;
              const lost =
                (failure === "feed" && side.name === lostFeed) ||
                (failure === "shelf" && last);
              const y = 7 + i * 5;
              return (
                <g key={i} className={lost ? "feeds-shelf lost" : "feeds-shelf"}>
                  <rect x={x} y={y} width={40} height={4} rx={0.6} />
                  {failure === "supply" && last && (
                    <rect
                      className="feeds-supply-lost"
                      x={x + 40 - slice}
                      y={y}
                      width={slice}
                      height={4}
                    />
                  )}
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}
