import { kindStyles } from "@twinsim/twin-ui";
import {
  describeStripes,
  gbpsText,
  metadataTag,
  pipes,
  questionToken,
  type Pipe,
  type Point,
} from "../stripeGlyphs";
import type { DataState, PlatformAnatomy } from "../types";

// DCI-356: the one question and the four pipes, drawn over PlatformView
// through its `overlay` slot. All the numbers are in ../stripeGlyphs; this
// file only draws them. Without a `state` it draws nothing, so the anatomy
// page and the tour's frames are as they were.

const PIPE = kindStyles(["fabric"] as const).fabric.stroke;
const TEXT = "#dbe5f2";
const PLATE = "#0d1420";

function d(points: Point[], offset: number): string {
  return points.map(([x, y], i) => `${i ? "L" : "M"}${x + offset} ${y + offset}`).join(" ");
}

// The band stops short of its sink, and an arrowhead finishes it there.
function PipeMark({ pipe, offset }: { pipe: Pipe; offset: number }) {
  const head = Math.max(1.2, pipe.width * 0.9);
  const half = Math.max(0.45, pipe.width * 0.6);
  const pts = pipe.points;
  const [bx, by] = pts[pts.length - 1];
  const [ax, ay] = pts[pts.length - 2];
  const len = Math.hypot(bx - ax, by - ay) || 1;
  const ux = (bx - ax) / len;
  const uy = (by - ay) / len;
  const base: Point = [bx - ux * head, by - uy * head];
  const band = [...pts.slice(0, -1), base];
  const deg = (Math.atan2(uy, ux) * 180) / Math.PI;
  return (
    <g
      className="stripe-pipe"
      data-stripe-pipe={pipe.server}
      data-direction={pipe.direction}
      data-gbps={pipe.widthGbps}
    >
      <path
        d={d(band, offset)}
        fill="none"
        stroke={PIPE}
        strokeOpacity={pipe.width < 1 ? 0.8 : 0.5}
        strokeWidth={pipe.width}
        strokeLinejoin="round"
      />
      <polygon
        className="stripe-head"
        points={`0,${-half} ${head},0 0,${half}`}
        transform={`translate(${base[0] + offset} ${base[1] + offset}) rotate(${deg})`}
        fill={PIPE}
        fillOpacity={0.9}
      />
      <text
        className="stripe-share"
        x={pipe.labelAt[0] + offset}
        y={pipe.labelAt[1] + offset}
        textAnchor="middle"
        fill={TEXT}
        fontSize={1.5}
        stroke={PLATE}
        strokeWidth={0.4}
        paintOrder="stroke"
      >
        {gbpsText(pipe.widthGbps)}
      </text>
    </g>
  );
}

export function StripeLayer({
  anatomy,
  state,
  offset = 0,
}: {
  anatomy: PlatformAnatomy;
  state: DataState | null;
  offset?: number;
}) {
  if (!state) return null;
  const drawn = pipes(state, anatomy);
  const token = questionToken(state, anatomy);
  const tag = metadataTag(state);
  const metadata = anatomy.regions.find((r) => r.id === "metadata");
  const words = describeStripes(state, anatomy);
  if (!words) return null;
  const rest = token?.restAt;
  return (
    <g className="stripe-layer" role="img" aria-label={words} pointerEvents="none">
      {drawn.map((pipe) => (
        <PipeMark key={pipe.server} pipe={pipe} offset={offset} />
      ))}
      {tag && metadata && (
        <text
          className="stripe-mds-tag"
          x={metadata.x + metadata.w / 2 + offset}
          y={metadata.y + metadata.h * 0.78 + offset}
          textAnchor="middle"
          fill={TEXT}
          fontSize={1.6}
        >
          {tag}
        </text>
      )}
      {token?.travelling && (
        <g className="stripe-question">
          <path
            d={d(token.path, offset)}
            fill="none"
            stroke="var(--accent)"
            strokeOpacity={0.55}
            strokeWidth={0.3}
            strokeDasharray="0.9 0.7"
            strokeLinejoin="round"
          />
          <text x={offset + 1.5} y={offset + 3.4} fill={TEXT} fontSize={1.5}>
            One question, asked once:
          </text>
          <text x={offset + 1.5} y={offset + 5.8} fill={TEXT} fontSize={1.5}>
            where do the stripes live?
          </text>
        </g>
      )}
      {token?.badge && rest && (
        <g className="stripe-badge" data-layout-held="true">
          <rect
            x={rest[0] + offset - 1.4}
            y={rest[1] + offset - 1.6}
            width={12.4}
            height={3.2}
            rx={1.6}
            fill={PLATE}
            stroke="var(--accent)"
            strokeWidth={0.25}
          />
          <text x={rest[0] + offset + 1.4} y={rest[1] + offset + 0.55} fill={TEXT} fontSize={1.5}>
            layout held
          </text>
        </g>
      )}
      {token && (token.travelling || token.badge) && rest && (
        // One token. On the layout step it goes to the metadata server and
        // back, once (styles.css, stripe-ask); after that it rests in the badge.
        <circle
          key={state.step}
          className={token.travelling ? "stripe-token stripe-token-asking" : "stripe-token"}
          r={0.75}
          fill="var(--accent)"
          style={
            Object.fromEntries(
              token.path.flatMap(([x, y], i) => [
                [`--qx${i}`, `${x + offset}px`],
                [`--qy${i}`, `${y + offset}px`],
              ]),
            ) as React.CSSProperties
          }
        />
      )}
    </g>
  );
}
