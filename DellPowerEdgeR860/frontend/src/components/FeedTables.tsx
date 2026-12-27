import { flipText, verdictAt, verdictText, watts } from "../feedBars";
import type { FeedResponse, FeedState, Line } from "../types";

// The tables behind the trace: which supply leaves which build redundant, at
// which voltage, and what every figure rests on.

const LINES: Line[] = ["high", "low"];
const COLUMN: Record<Line, string> = { high: "at 200 to 240 V", low: "at 100 to 120 V" };

export function FeedTables({ feed, state }: { feed: FeedResponse; state: FeedState | null }) {
  return (
    <div className="an-card feed-tables">
      <h3 className="feed-h">Does one supply carry the build?</h3>
      <div className="uc-build feed-table">
        <table>
          <thead>
            <tr>
              <th>Supply</th>
              {feed.builds.flatMap((b) =>
                LINES.map((l) => (
                  <th key={`${b.id}-${l}`}>
                    {b.label}, {watts(b.watts)}, {COLUMN[l]}
                  </th>
                )),
              )}
            </tr>
          </thead>
          <tbody>
            {feed.supplies.map((s) => (
              <tr key={s.id} className={s.id === state?.supplyId ? "feed-now" : ""}>
                <td>{s.label}</td>
                {feed.builds.flatMap((b) =>
                  LINES.map((l) => {
                    const v = verdictAt(feed.matrix, b.id, s.id, l);
                    return (
                      <td key={`${b.id}-${l}`} title={v?.reason}>
                        {v ? verdictText(v) : ""}
                        {v && <span className="feed-sub">{flipText(v)}</span>}
                      </td>
                    );
                  }),
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The second line in each cell is how far the estimated parts, taken together, could move before the answer
        changes. Above 1 they could grow that much; below 1 they would have to shrink to that share.
      </p>

      <h3 className="feed-h">What Dell rates each supply for</h3>
      <div className="uc-build feed-table">
        <table>
          <thead>
            <tr>
              <th>Supply</th>
              <th>Input</th>
              <th>Output at 200 to 240 V</th>
              <th>Output at 100 to 120 V</th>
              <th>Peak, high and low</th>
              <th>Cord</th>
            </tr>
          </thead>
          <tbody>
            {feed.supplies.map((s) => (
              <tr key={s.id}>
                <td title={s.voltageSource}>{s.label}</td>
                <td>{s.voltageRange}</td>
                <td title={s.highLineSource}>{watts(s.highLineWatts)}</td>
                <td title={s.lowLineSource}>{s.lowLineWatts === null ? "not rated" : watts(s.lowLineWatts)}</td>
                <td>
                  {watts(s.peakHighWatts)}, {s.peakLowWatts === null ? "not rated" : watts(s.peakLowWatts)}
                </td>
                <td title={s.cordSource}>{s.cord}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        All from Dell&apos;s R860 Technical Guide. The guide gives no duration for a peak, so no verdict uses one.
      </p>

      {feed.builds.map((b) => (
        <div key={b.id}>
          <h3 className="feed-h">
            {b.label}: {watts(b.watts)}
          </h3>
          <p className="mini">{b.summary}</p>
          <div className="uc-build feed-table">
            <table>
              <thead>
                <tr>
                  <th>Part</th>
                  <th>Count</th>
                  <th>Each</th>
                  <th>Together</th>
                  <th>Basis</th>
                </tr>
              </thead>
              <tbody>
                {b.parts.map((p) => (
                  <tr key={p.id}>
                    <td>{p.label}</td>
                    <td>{p.qty}</td>
                    <td className="feed-watts">{watts(p.wattsEach)}</td>
                    <td className="feed-watts">{watts(p.watts)}</td>
                    <td className="uc-why">{p.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}

      <h3 className="feed-h">Which processors leave room at 100 to 120 V</h3>
      <div className="uc-build feed-table">
        <table>
          <thead>
            <tr>
              <th>Processor</th>
              <th>Cores</th>
              <th>Four of them</th>
              <th>Left on one supply</th>
              <th>Light build&apos;s parts keep 1+1</th>
              <th>Highest inlet air</th>
            </tr>
          </thead>
          <tbody>
            {feed.processors.map((p) => (
              <tr key={p.id}>
                <td>{p.id}</td>
                <td>{p.cores}</td>
                <td>{watts(p.fourWatts)}</td>
                <td>{watts(p.leftAtLowLineWatts)}</td>
                <td>{p.lightPartsRedundantLow ? "yes" : "no"}</td>
                <td title={p.inletNote}>{p.inletLimitC} °C</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Processors and inlet limits are Dell&apos;s. The yes or no adds the light build&apos;s other parts, which are
        estimates.
      </p>

      <h3 className="feed-h">What the twin assumes</h3>
      <ul className="feed-notes">
        {feed.notes.map((n) => (
          <li key={n}>{n}</li>
        ))}
      </ul>
    </div>
  );
}
