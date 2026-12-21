// DCI-368. The wait for a part, by the hour of the week the fault lands in.
// Geometry is in ../waitWeek.ts; colours come from the stylesheet's tokens.
import { axisTop, levelY, sawtooth, toPath } from "../waitWeek";
import type { OddsWeekHour } from "../types";

const W = 168; // one unit an hour
const H = 60;
const LEFT = 12;
const TOP = 4;
const BOTTOM = 9;

export function WaitWeek({
  week,
  scriptedHours,
  longHours,
}: {
  week: OddsWeekHour[];
  scriptedHours: number;
  longHours: number;
}) {
  const nbd = week.map((h) => h.nbdWaitHours);
  const onSite = week.map((h) => h.onSiteWaitHours);
  const top = axisTop(nbd);
  const days = week.filter((h) => h.hourOfDay === 0);
  const ticks = Array.from({ length: top / 24 + 1 }, (_, i) => i * 24);
  const longest = Math.max(...nbd);
  return (
    <svg
      className="wait-week"
      viewBox={`0 0 ${LEFT + W + 2} ${TOP + H + BOTTOM}`}
      role="img"
      aria-label={
        `Hours of waiting by the hour of the week a fault lands in. ` +
        `A next-business-day part: ${Math.min(...nbd)} hours at best on a weekday afternoon, ` +
        `rising to ${longest} hours for a fault on Thursday or Friday evening. ` +
        `Waiting for somebody in the office: zero in office hours, ` +
        `up to ${Math.max(...onSite)} hours from Friday evening. ` +
        `The scripted year's ${scriptedHours} hours is marked.`
      }
    >
      <g transform={`translate(${LEFT} ${TOP})`}>
        {ticks.map((t) => (
          <g key={t}>
            <line className="ww-grid" x1={0} x2={W} y1={levelY(t, H, top)} y2={levelY(t, H, top)} />
            <text className="ww-label" x={-1.5} y={levelY(t, H, top) + 1.2} textAnchor="end">
              {t} h
            </text>
          </g>
        ))}
        {days.map((d) => (
          <g key={d.hour}>
            <line className="ww-grid" x1={d.hour} x2={d.hour} y1={0} y2={H} />
            <text className="ww-label" x={d.hour + 12} y={H + 5.5} textAnchor="middle">
              {d.day}
            </text>
          </g>
        ))}
        <line
          className="ww-scripted"
          data-wait-line="scripted"
          x1={0}
          x2={W}
          y1={levelY(scriptedHours, H, top)}
          y2={levelY(scriptedHours, H, top)}
        />
        <line
          className="ww-long"
          data-wait-line="long"
          x1={0}
          x2={W}
          y1={levelY(longHours, H, top)}
          y2={levelY(longHours, H, top)}
        />
        <path className="ww-onsite" data-wait-line="on-site" d={toPath(sawtooth(onSite, W, H, top))} />
        <path className="ww-nbd" data-wait-line="nbd" d={toPath(sawtooth(nbd, W, H, top))} />
      </g>
    </svg>
  );
}
