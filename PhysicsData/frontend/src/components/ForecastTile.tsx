import { forecastReadout } from "../forecastRange";
import type { SimState } from "../types";

// DCI-085: the forecast tile. The headline stays the 168 h fit; the bar shows
// where the 24 h check fit puts the same question, and the words say whether
// the console trusts its own number. Everything drawn comes from the pure
// helper in forecastRange.ts.

const W = 200;
const PAD = 6;
const TRACK_Y = 15;
const TRACK_H = 6;
const SPAN = W - 2 * PAD;

export function ForecastTile({ state }: { state: SimState | null }) {
  if (!state) {
    return (
      <div className="forecast-tile">
        <div className="stat"><span>days to full (forecast)</span><span>—</span></div>
      </div>
    );
  }
  const r = forecastReadout(state);
  const x = (f: number) => PAD + f * SPAN;
  const clampLabel = (v: number) => Math.max(26, Math.min(W - 26, v));
  const apart = Math.abs(r.headFrac - r.checkFrac) * SPAN > 1;
  return (
    <div className="forecast-tile" data-status={r.status}>
      <div className="stat">
        <span>days to full (forecast)</span>
        <span className="forecast-headline">{r.headline}</span>
      </div>
      <svg
        className="forecast-bar"
        viewBox={`0 0 ${W} 34`}
        role="img"
        aria-label={
          r.finite
            ? `Days to full on a bar from 0 to ${r.axisMax} days: the 168 hour fit reads ${r.headlineDays.toFixed(1)}, the 24 hour fit ${r.checkDays.toFixed(1)}. ${r.words}.`
            : "No forecast: the fill is not rising in the window."
        }
      >
        <rect className="fb-track" x={PAD} y={TRACK_Y} width={SPAN} height={TRACK_H} rx={TRACK_H / 2} />
        {r.hasRange && (
          <rect
            className="fb-range"
            x={x(r.lowFrac)} y={TRACK_Y}
            width={Math.max(2, x(r.highFrac) - x(r.lowFrac))} height={TRACK_H}
          />
        )}
        {r.finite && apart && (
          <>
            <circle className="fb-check" cx={x(r.checkFrac)} cy={TRACK_Y + TRACK_H / 2} r={4} />
            <text className="fb-label" x={clampLabel(x(r.checkFrac))} y={8} textAnchor="middle">
              24 h fit {r.checkDays.toFixed(1)}
            </text>
          </>
        )}
        {r.finite && (
          <>
            <rect className="fb-head" x={x(r.headFrac) - 1.5} y={TRACK_Y - 4} width={3} height={TRACK_H + 8} />
            <text className="fb-label" x={clampLabel(x(r.headFrac))} y={32} textAnchor="middle">
              {apart ? `168 h fit ${r.headlineDays.toFixed(1)}` : `both fits ${r.headlineDays.toFixed(1)}`}
            </text>
          </>
        )}
      </svg>
      <div className="mini forecast-axis">
        {r.finite ? `bar: 0 to ${r.axisMax} days` : "no bar: nothing to extrapolate"}
      </div>
      <div className="forecast-status">{r.words}</div>
      {r.note && <div className="forecast-note">{r.note}</div>}
      <div className="stat">
        <span>24 h check fit</span>
        <span>{r.checkDays < 999 ? `${r.checkDays.toFixed(1)} days` : "not filling"}</span>
      </div>
      <div className="stat">
        <span>rate change noticed after</span>
        <span className="forecast-detect">{r.detectH !== null ? `${r.detectH.toFixed(0)} h` : "—"}</span>
      </div>
    </div>
  );
}
