import { useEffect, useState } from "react";
import { fetchCreditLoop } from "../api";
import { useLevel } from "../level";
import type { CreditLoopResponse, CreditLoopRow } from "../types";

// How cable length sets the credits a link holds (DCI-250). Every number comes
// from backend/app/creditloop.py; the slider only picks a row.

const TABLE_LENGTHS = [2, 5, 30, 50, 100, 500, 2000];
const BASIS: Record<string, string> = {
  sourced: "published",
  physics: "physics, approximate",
  estimate: "estimate",
};

const metres = (m: number) => (m >= 1000 ? `${m / 1000} km` : `${m} m`);
const times = (share: number) =>
  share < 1 ? `${Math.round(share * 100)}%` : `${share.toFixed(1)} times`;

function LoopBars({ row, buffer }: { row: CreditLoopRow; buffer: number }) {
  // The buffer is a fixed width; need beyond the panel is cut and said so.
  const W = 600;
  const unit = 200;
  const need = row.heldShare * unit;
  const cut = need > W;
  const short = row.heldShare > 1;
  return (
    <svg
      className="cable-bars"
      viewBox={`0 0 ${W} 128`}
      role="img"
      aria-label={`A ${metres(row.lengthM)} link needs ${row.inFlightKib} KiB of credits in flight; the buffer holds ${buffer} KiB.`}
    >
      <text x={0} y={14}>Receive buffer, {buffer} KiB (estimate)</text>
      <rect className="cable-buffer" x={0} y={22} width={unit} height={26} />
      <text x={0} y={78}>
        Credits in flight at full load, {row.inFlightKib.toLocaleString()} KiB
        {cut ? " (bar cut short)" : ""}
      </text>
      <rect
        className={short ? "cable-need cable-need-short" : "cable-need"}
        x={0}
        y={86}
        width={Math.min(W, need)}
        height={26}
      />
    </svg>
  );
}

export function CableLengthPage() {
  const level = useLevel();
  const [data, setData] = useState<CreditLoopResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [metre, setMetre] = useState(30);

  useEffect(() => {
    let live = true;
    fetchCreditLoop()
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  const index = data ? data.rows.findIndex((r) => r.lengthM === metre) : -1;
  const row = data && index >= 0 ? data.rows[index] : null;
  const buffer =
    data?.constants.find((c) => c.label === "Receive buffer")?.value ?? 0;

  return (
    <>
      <div className="an-hero">
        <h2>A longer cable needs more credit</h2>
        {data && <p>{data.note}</p>}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {data && row && (
          <div className="an-card" data-cable-panel="">
            <label className="cable-slider">
              <span>
                Cable length: <strong data-cable-length="">{metres(row.lengthM)}</strong>
              </span>
              <input
                type="range"
                min={0}
                max={data.rows.length - 1}
                step={1}
                value={index}
                aria-valuetext={metres(row.lengthM)}
                onChange={(e) => setMetre(data.rows[Number(e.target.value)].lengthM)}
              />
            </label>
            <div className="btnrow">
              {[3, 30, 100, 2000].map((m) => (
                <button
                  key={m}
                  className={m === metre ? "primary" : ""}
                  aria-pressed={m === metre}
                  onClick={() => setMetre(m)}
                >
                  {metres(m)}
                </button>
              ))}
            </div>
            <LoopBars row={row} buffer={buffer} />
            <p data-cable-verdict="">
              {row.heldShare <= 1
                ? `The buffer covers the round trip, so a ${metres(row.lengthM)} link can run at its full rate.`
                : `The buffer is too small for this round trip. The sender waits for credits, and the link carries at most ${row.ceilingPercent}% of its rate. Nothing is lost.`}
            </p>
          </div>
        )}
        {data && (
          <div className="an-card uc-build">
            <h3>The same link at seven lengths</h3>
            <table>
              <thead>
                <tr>
                  <th>Cable</th>
                  <th>Round trip</th>
                  <th>Credits in flight</th>
                  <th>Of the buffer</th>
                  <th>Most it can carry</th>
                </tr>
              </thead>
              <tbody>
                {data.rows
                  .filter((r) => TABLE_LENGTHS.includes(r.lengthM))
                  .map((r) => (
                    <tr key={r.lengthM}>
                      <td>{metres(r.lengthM)}</td>
                      <td>{Math.round(r.roundTripNs).toLocaleString()} ns</td>
                      <td>{r.inFlightKib.toLocaleString()} KiB</td>
                      <td>{times(r.heldShare)}</td>
                      <td>{r.ceilingPercent}%</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <aside className="controls">
        {row && (
          <section className="an-panel">
            <h2>At {metres(row.lengthM)}</h2>
            <div className="stat">
              <span>Round trip</span>
              <span>{row.roundTripNs.toLocaleString()} ns</span>
            </div>
            <div className="stat">
              <span>Of that, processing</span>
              <span>{row.processingPercent}%</span>
            </div>
            <div className="stat">
              <span>Credits in flight</span>
              <span>{row.inFlightKib.toLocaleString()} KiB</span>
            </div>
            <div className="stat">
              <span>Of the buffer</span>
              <span>{times(row.heldShare)}</span>
            </div>
            <div className="stat">
              <span>Most it can carry</span>
              <span>{row.ceilingPercent}%</span>
            </div>
          </section>
        )}
        {data && (
          <section className="an-panel">
            <h2>What this assumes</h2>
            {data.constants.map((c) => (
              <div className="stat" key={c.label}>
                <span>
                  {c.label} ({BASIS[c.basis]})
                </span>
                <span>
                  {c.value} {c.unit}
                </span>
              </div>
            ))}
            <p className="mini">
              We found no published buffer size per port for this switch.
              The 96 KiB here is chosen so a 30 m link holds about half of it.
              The fabric map uses the same sum with estimated lengths: 30 m from
              spine to leaf and 3 m from leaf to rack.
            </p>
          </section>
        )}
      </aside>
    </>
  );
}
