import type { PaceResponse } from "../types";
import { clampShare, fmtHours, fmtRate, rowFor, timesTheWindow } from "../pace";

/**
 * PacePanel (DCI-314): how fast the rebalance may copy under the service
 * floor. The slider is the copy's share of the prior array and stops at the
 * cap the floor allows. Every figure is the backend's estimate (pace.py), and
 * the constants behind it are listed under the answer.
 */
export function PacePanel({
  pace,
  share,
  onShare,
  playing,
  onPlay,
}: {
  pace: PaceResponse;
  share: number;
  onShare: (share: number) => void;
  // Whether the join page plays the paced-copy scenario, which replays the
  // trace with the copy at the slider's share.
  playing: boolean;
  onPlay: (on: boolean) => void;
}) {
  const row = rowFor(pace, share);
  if (!row) return null;
  const times = timesTheWindow(pace, row.reducedHours);
  return (
    <section className="pace-panel">
      <h2>{pace.title} (estimate)</h2>
      <p className="pace-intro">{pace.intro}</p>
      <label className="pace-slider">
        <span>
          Copy priority: {row.copySharePct}% of the prior array
          {row.copySharePct === pace.capPct ? " (the cap)" : ""}
        </span>
        <input
          type="range"
          min={pace.rows[0].copySharePct}
          max={pace.capPct}
          step={1}
          value={row.copySharePct}
          aria-label="Copy priority, percent of the prior array"
          onChange={(e) => onShare(clampShare(pace, Number(e.target.value)))}
        />
      </label>
      <label className="pace-play">
        <input
          type="checkbox"
          checked={playing}
          onChange={(e) => onPlay(e.target.checked)}
        />
        <span>
          Play the join at this pace: the copy is charged to the prior array and
          the clock runs for the hours it takes
        </span>
      </label>
      <div className="stat">
        <span>hosts on the prior array</span>
        <span className="pace-host">
          {row.hostIopsThousands}K IOPS ({row.hostSharePct}% of {pace.baseIopsThousands}K)
        </span>
      </div>
      <div className="stat">
        <span>copy rate</span>
        <span className="pace-rate">{fmtRate(row.copyRateMbPerS)}</span>
      </div>
      <div className="stat">
        <span>
          time to move {pace.reducedTb.toLocaleString("en-US")} TB (reduced {pace.reduction}:1)
        </span>
        <span className="pace-hours">{fmtHours(row.reducedHours)}</span>
      </div>
      <div className="stat">
        <span>time to move {pace.estateTb.toLocaleString("en-US")} TB (unreduced)</span>
        <span className="pace-hours-unreduced">{fmtHours(row.unreducedHours)}</span>
      </div>
      <div className="stat">
        <span>against the default trace's {pace.windowHours} h window</span>
        <span className="pace-times">
          {times.toLocaleString("en-US", { maximumFractionDigits: 1 })} times as long
        </span>
      </div>
      <p className="pace-verdict">{pace.verdict}</p>
      {!playing && <p className="mini">{pace.traceNote}</p>}
      <p className="mini">{pace.modelNote}</p>
      <ul className="mini pace-constants">
        {pace.constants.map((c) => (
          <li key={c.name}>
            {c.name}: {c.value}
            {c.estimated ? " (estimate). " : ". "}
            {c.url ? (
              <a href={c.url} target="_blank" rel="noreferrer">
                {c.source}
              </a>
            ) : (
              c.source
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
