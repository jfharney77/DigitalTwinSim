import { useEffect, useState } from "react";
import { fetchPolicy } from "../api";
import type { PolicyBet, ReadCurve } from "../types";

// The two thresholds of the file pool policy, priced against two read curves
// (DCI-235). Every number comes from GET /api/policy; this file only draws.

// Listed in static.json too, so the hosted build has every pair.
const YOUNG = [30, 45, 90];
const COLD = [30, 90, 180];

const W = 760;
const H = 330;
const L = 56;
const R = 12;
const T = 46;
const B = 44;
const DAYS = 450;
const LOG_MIN = -2;
const LOG_MAX = 3;

const x = (day: number) => L + (day / DAYS) * (W - L - R);
const y = (reads: number) => {
  const v = Math.min(LOG_MAX, Math.max(LOG_MIN, Math.log10(Math.max(reads, 1e-9))));
  return T + ((LOG_MAX - v) / (LOG_MAX - LOG_MIN)) * (H - T - B);
};
const FLOOR = H - B;

const hours = (h: number) => (h < 0.05 ? "under 0.1" : h.toFixed(1));
const reads = (v: number) =>
  v < 0.01 ? "under 0.01" : v.toLocaleString("en-US", { maximumFractionDigits: 2 });

function path(c: ReadCurve, from = 0): string {
  const pts = c.points.filter((p) => p.day >= from && p.readsPerDay >= 10 ** LOG_MIN);
  return pts.map((p, i) => `${i ? "L" : "M"}${x(p.day).toFixed(1)},${y(p.readsPerDay).toFixed(1)}`).join("");
}

function area(c: ReadCurve, from: number): string {
  const pts = c.points.filter((p) => p.day >= from && p.readsPerDay >= 10 ** LOG_MIN);
  if (pts.length < 2) return "";
  return `${path(c, from)}L${x(pts[pts.length - 1].day)},${FLOOR}L${x(pts[0].day)},${FLOOR}Z`;
}

function Chart({ bet }: { bet: PolicyBet }) {
  const [exp, tail] = bet.curves;
  const summary =
    `Reads per day against file age, on a log scale. Both curves pass through 400 on day 0 and 12 on day 30. ` +
    bet.curves
      .map((c) => `${c.name}: ${hours(c.waitHours)} hours of extra waiting over three years`)
      .join(". ") + ".";
  return (
    <svg className="bet-chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
      {[1000, 100, 10, 1, 0.1, 0.01].map((v) => (
        <g key={v}>
          <line className="bet-grid" x1={L} x2={W - R} y1={y(v)} y2={y(v)} />
          <text x={L - 8} y={y(v) + 4} textAnchor="end">
            {v.toLocaleString("en-US")}
          </text>
        </g>
      ))}
      {[0, 100, 200, 300, 400].map((d) => (
        <text key={d} x={x(d)} y={FLOOR + 18} textAnchor="middle">
          {d}
        </text>
      ))}
      <text x={L} y={14}>Reads per day</text>
      <text x={W - R} y={H - 6} textAnchor="end">File age in days</text>

      <path className="bet-area bet-tail" d={area(tail, bet.youngDays)} />
      <path className="bet-area bet-exp" d={area(exp, bet.youngDays)} />
      <path className="bet-line bet-tail" d={path(tail)} />
      <path className="bet-line bet-exp" d={path(exp)} />

      <line className="bet-move" x1={x(bet.youngDays)} x2={x(bet.youngDays)} y1={T - 18} y2={FLOOR} />
      <text x={x(bet.youngDays) + 6} y={T - 9}>
        Day {bet.youngDays}: to the H710 pool
      </text>
      {exp.archiveDay !== null && exp.archiveDay <= DAYS && (
        <>
          <line className="bet-move" x1={x(exp.archiveDay)} x2={x(exp.archiveDay)} y1={T + 10} y2={FLOOR} />
          <text x={x(exp.archiveDay) + 6} y={T + 19}>
            About day {exp.archiveDay}: to the A310 pool, exponential only
          </text>
        </>
      )}

      {bet.tracePoints
        .filter((p) => p.readsPerDay > 0)
        .map((p) => (
          <circle
            key={p.day}
            className={p.fitted ? "bet-fit" : "bet-trace"}
            cx={x(p.day)}
            cy={y(p.readsPerDay)}
            r={4.5}
          />
        ))}

      <text className="bet-strong" x={x(262)} y={y(1.6) - 8}>
        Long tail: {hours(tail.waitHours)} h of extra waiting
      </text>
      <text className="bet-strong" x={x(262)} y={y(0.03)}>
        Exponential: {hours(exp.waitHours)} h
      </text>
    </svg>
  );
}

function Picker({
  label,
  values,
  value,
  onPick,
}: {
  label: string;
  values: number[];
  value: number;
  onPick: (v: number) => void;
}) {
  return (
    <div className="sweep-buttons" role="group" aria-label={label}>
      <span className="mini">{label}</span>
      {values.map((v) => (
        <button
          key={v}
          type="button"
          aria-pressed={v === value}
          className={v === value ? "active" : ""}
          onClick={() => onPick(v)}
        >
          {v} days
        </button>
      ))}
    </div>
  );
}

export function PolicyBetPanel({ level }: { level: number }) {
  const [young, setYoung] = useState(30);
  const [cold, setCold] = useState(180);
  const [bet, setBet] = useState<PolicyBet | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchPolicy(young, cold)
      .then((b) => {
        if (stale) return;
        setBet(b);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [young, cold]);

  const [exp, tail] = bet?.curves ?? [];
  return (
    <section className="sweep policy-bet" aria-label="The policy as a bet on the read curve">
      <h3>The policy is a bet on the read curve</h3>
      <p className="mini">
        {level <= 2
          ? "The rules move the file after a set number of days. Whether that is a good idea depends on how often people still open it afterwards. Here are two made-up patterns. Both match this page's file on day 0 (400 reads) and day 30 (12 reads). In one, interest dies out. In the other, a few reads a day carry on for years, and each one is slower once the file has left the flash pool."
          : "Two curves pass through the trace's first two figures, 400 reads a day on day 0 and 12 on day 30. One dies out and one has a long tail. Every read after a move costs the extra seconds of a slower pool, so the curve decides what the thresholds cost."}
      </p>
      <Picker label="Leaves flash at" values={YOUNG} value={young} onPick={setYoung} />
      <Picker label="Archived after no reads for" values={COLD} value={cold} onPick={setCold} />
      {error && <div className="mini an-error">{error}</div>}
      {bet && exp && tail && (
        <>
          <div className="bet-scroll">
            <Chart bet={bet} />
          </div>
          <p className="mini">
            Shading marks reads after the file leaves flash. The axis is
            logarithmic, so compare the hours, not the shaded areas. Filled
            dots are the two figures both curves fit. Open dots are the
            trace's later reads. Neither curve predicts its burst on day 400.
          </p>
          <div className="bet-scroll">
            <table className="sweep-out bet-out">
              <thead>
                <tr>
                  <th scope="col">If it left flash on</th>
                  <th scope="col">Curve</th>
                  <th scope="col">Reads a day then</th>
                  <th scope="col">Reads left, to year 3</th>
                  <th scope="col">Extra wait on H710</th>
                  <th scope="col">Extra wait on A310</th>
                </tr>
              </thead>
              <tbody>
                {exp.moves.flatMap((_, i) =>
                  [exp, tail].map((c) => {
                    const m = c.moves[i];
                    return (
                      <tr key={`${m.day}-${c.kind}`}>
                        <th scope="row">day {m.day}</th>
                        <td>{c.name}</td>
                        <td>{reads(m.readsPerDay)}</td>
                        <td>{m.readsLeft < 1 ? "under 1" : Math.round(m.readsLeft).toLocaleString("en-US")}</td>
                        <td>{hours(m.waitH710Hours)} h</td>
                        <td>{hours(m.waitA310Hours)} h</td>
                      </tr>
                    );
                  }),
                )}
              </tbody>
            </table>
          </div>
          <p className="mini bet-verdict">
            {exp.archiveDay !== null &&
              `On the exponential the archive rule fires about day ${exp.archiveDay}, with almost nobody left to slow down. `}
            {tail.archiveDay === null
              ? `On the long tail the file is never likely to go ${cold} days unread within three years, so the rule does not fire.`
              : `On the long tail it fires about day ${tail.archiveDay}.`}{" "}
            The trace's own file was last read on day {bet.lastReadDay} and then
            left alone for 180 days. Neither curve makes that likely.
          </p>
          <p className="mini">
            Both curves are illustrations fitted to this twin's invented
            timeline, not measurements. A wait is for a whole-file read at the
            pool's illustrative ceiling: {bet.readSeconds.flash} s on flash,{" "}
            {bet.readSeconds.h710} s on H710 and {bet.readSeconds.a310} s on
            A310. Partial reads and caching are left out. An access-age rule
            needs access time tracking, which OneFS ships switched off.
          </p>
        </>
      )}
    </section>
  );
}
