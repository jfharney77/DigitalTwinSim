// The honest cost, drawn on the map (DCI-226): a strip of files that fills
// while the detector is deciding, the lag bracket under it, and at the restore
// the two snapshots the files come back from. Coordinates are the SVG's, in
// the band ClusterView opens above the map.
import { bracket, cells, FILES_PER_CELL, split } from "../lossStrip";
import type { IncidentState, PlatformRegion, Timing } from "../types";

export interface Incident {
  state: IncidentState;
  timing: Timing;
  // Files encrypted by the time the lock lands: the strip's full length.
  totalFiles: number;
  compromised: string;
}

/** Height of the band above the map, in the anatomy's units. */
export const STRIP_BAND = 15;

const n = (x: number) => x.toLocaleString("en-US");
const TEXT = "#c3cfdf";
const EMPTY = "#2b3950";

export function LossStrip({
  incident,
  user,
  snapshots,
  margin,
  lossColor,
  cleanFill,
  cleanStroke,
}: {
  incident: Incident;
  user: PlatformRegion;
  snapshots: PlatformRegion | undefined;
  margin: number;
  lossColor: string;
  cleanFill: string;
  cleanStroke: string;
}) {
  const { state, timing, totalFiles } = incident;
  const total = cells(totalFiles);
  if (total === 0) return null;
  const x0 = margin + 4;
  const width = 67.2;
  const cw = width / total;
  const y = -9.6;
  const h = 2.6;
  const parts = split(state);
  const restored = parts.scheduled + parts.event > 0;
  const filled = parts.scheduled + parts.event + parts.awaiting;
  const b = bracket(state.elapsedSeconds, timing);
  const lag = timing.t.lockout - timing.firstEncrypted;
  const atSecond = (s: number) => x0 + (s / lag) * width;
  const boundary = x0 + parts.scheduled * cw;

  // Leaders run down the free channel left of the identities to the snapshots.
  const snapY = snapshots ? snapshots.y + margin + snapshots.h / 2 : 0;
  const snapX = snapshots ? snapshots.x + margin : 0;

  const look = (i: number) => {
    if (i >= filled) return { fill: "none", stroke: EMPTY, part: "empty" };
    if (i < parts.scheduled) return { fill: "url(#loss-hatch)", stroke: lossColor, part: "scheduled" };
    if (i < parts.scheduled + parts.event) return { fill: cleanFill, stroke: cleanStroke, part: "event" };
    return { fill: lossColor, stroke: lossColor, part: "lost" };
  };

  return (
    <g className="loss-strip">
      <title>
        {`Each cell is ${FILES_PER_CELL} files. The rate of ${timing.encryptFilesPerSecond} files a second and the ${timing.scheduledSnapshotAgeHours}-hour-old scheduled snapshot are this twin's illustrative figures, not measurements.`}
      </title>
      <defs>
        <pattern id="loss-hatch" width={0.55} height={0.55} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1={0.12} y1={0} x2={0.12} y2={0.55} stroke={lossColor} strokeWidth={0.24} />
        </pattern>
      </defs>

      <text x={x0} y={-12.4} fill={TEXT} fontSize={1.5}>
        {`${user.label}: ${n(state.filesEncrypted)} files encrypted${
          restored ? ", all back from snapshots" : ""
        } (${FILES_PER_CELL} a cell, illustrative)`}
      </text>

      {Array.from({ length: total }, (_, i) => {
        const c = look(i);
        return (
          <rect
            key={i}
            className={`loss-cell loss-${c.part}`}
            x={x0 + i * cw + 0.08}
            y={y}
            width={cw - 0.16}
            height={h}
            fill={c.fill}
            stroke={c.stroke}
            strokeWidth={0.12}
          />
        );
      })}

      {b && (
        <g className="loss-bracket">
          <path
            d={`M ${x0} -6.4 V -5.4 H ${atSecond(b.end)}${b.closed ? " V -6.4" : ""}`}
            fill="none"
            stroke={TEXT}
            strokeWidth={0.2}
          />
          {b.ticks.map((t) => (
            <g key={t.kind} className="loss-tick">
              <line x1={atSecond(t.at)} y1={-6.4} x2={atSecond(t.at)} y2={-4.8} stroke={TEXT} strokeWidth={0.2} />
              <text x={atSecond(t.at)} y={-3.4} textAnchor="middle" fill={TEXT} fontSize={1.2}>
                {`+${t.at} s ${t.kind === "signal" ? "signal (warning)" : "snapshot (major)"}`}
              </text>
            </g>
          ))}
          <text className="loss-lag" x={x0 + width + 1.2} y={-5} fill={TEXT} fontSize={1.6}>
            {b.closed ? `${b.end} s to the lock` : `${b.end} s so far`}
          </text>
        </g>
      )}

      {restored && (
        <g className="loss-restore">
          <text x={(x0 + boundary) / 2} y={-1} textAnchor="middle" fill={lossColor} fontSize={1.3}>
            {`${n(state.filesRestoredFromScheduledSnapshot)} files from the scheduled snapshot, ${timing.scheduledSnapshotAgeHours} h old`}
          </text>
          <text x={(boundary + x0 + width) / 2} y={-1} textAnchor="middle" fill={cleanStroke} fontSize={1.3}>
            {`${n(state.filesRestoredFromEventSnapshot)} clean, seconds old`}
          </text>
          {snapshots && (
            <g fill="none" strokeWidth={0.3}>
              <path
                className="loss-leader"
                d={`M ${x0} ${y + h / 2} H 3.8 V ${snapY + 1.2} H ${snapX}`}
                stroke={lossColor}
                strokeDasharray="0.8 0.5"
              />
              <path
                className="loss-leader"
                d={`M ${boundary + (parts.event * cw) / 2} ${y} V -10.9 H 1.9 V ${snapY - 1.2} H ${snapX}`}
                stroke={cleanStroke}
              />
            </g>
          )}
        </g>
      )}

      {/* Whose files these are: a short stub up from that identity. */}
      <line
        x1={user.x + margin + user.w / 2}
        y1={0.6}
        x2={user.x + margin + user.w / 2}
        y2={user.y + margin}
        stroke={lossColor}
        strokeWidth={0.3}
        strokeDasharray="0.6 0.5"
      />
    </g>
  );
}
