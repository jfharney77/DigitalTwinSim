import { kindStyles } from "@twinsim/twin-ui";
import type { TokenSegments, TokenStrip } from "../types";
import { layStrip, share, stripText } from "../turnStrip";

// DCI-266: one token drawn to scale. The boxes take turns, so the pair's row
// is unit 1, the cable, unit 2 and the cable again; the cable is a hairline
// at this scale, so a window of a few milliseconds around it is drawn larger.
const W = 640;
const X0 = 10;
const ROW_W = W - 2 * X0;
const BAR_H = 26;
const ZOOM_MS = 4;
const ZOOM_W = 150;
const KIND = kindStyles(["memory", "cable"] as const);
const INK = "var(--dell-text, #222)";
const MUTED = "var(--dell-muted, #555)";

function Row({ strip, y, scale, lit, title }: {
  strip: TokenStrip;
  y: number;
  scale: number;
  lit: boolean;
  title: string;
}) {
  let unit = 0;
  return (
    <g>
      <text x={X0} y={y - 7} fontSize="12" fill={lit ? INK : MUTED} fontWeight={lit ? 500 : 400}>
        {title}: {strip.tokenMs.toFixed(1)} ms a token, {strip.tokensPerSecond} tokens/s
      </text>
      {layStrip(strip, scale).map((s, i) => {
        const cable = s.who === "cable";
        const style = cable ? KIND.cable : KIND.memory;
        const gb = cable ? 0 : strip.readGbPerUnit[unit++];
        return (
          <g key={i}>
            <rect
              x={X0 + s.x}
              y={y}
              width={s.w}
              height={BAR_H}
              fill={cable ? style.stroke : style.fill}
              stroke={cable ? "none" : style.stroke}
              strokeWidth={0.8}
              opacity={lit ? 1 : 0.4}
            />
            {!cable && lit && (
              <text x={X0 + s.x + s.w / 2} y={y + 17} textAnchor="middle" fontSize="11" fill={style.text}>
                Unit {s.who === "a" ? 1 : 2} reads {gb} GB, {s.ms.toFixed(1)} ms
              </text>
            )}
          </g>
        );
      })}
    </g>
  );
}

export function TurnStrip({ turns, lit }: { turns: TokenSegments; lit: "single" | "pair" }) {
  const { single, pair } = turns;
  const scale = ROW_W / pair.tokenMs;
  const onPair = lit === "pair";
  const laid = layStrip(pair, scale);
  const tick = laid[1];
  const mid = X0 + tick.x + tick.w / 2;
  const zx = mid - ZOOM_W / 2;
  const zTick = (tick.ms / ZOOM_MS) * ZOOM_W;
  const zy = 134;
  const pct = (share(pair, "cable") * 100).toFixed(1);
  return (
    <figure className="turn-strip">
      <svg
        viewBox={`0 0 ${W} ${onPair ? 166 : 112}`}
        role="img"
        aria-label={`One token, to scale. One box with the ${single.modelGb} GB model: ${stripText(single)}. Two boxes with the ${pair.modelGb} GB model: ${stripText(pair)}.`}
      >
        <Row strip={single} y={22} scale={scale} lit={!onPair} title={`One box, the ${single.modelGb} GB model`} />
        <Row strip={pair} y={80} scale={scale} lit={onPair} title={`Two boxes, the ${pair.modelGb} GB model`} />
        {onPair && (
          <g>
            <path
              d={`M${mid - 1.5},106 L${zx},${zy} M${mid + 1.5},106 L${zx + ZOOM_W},${zy}`}
              stroke={MUTED}
              strokeWidth={0.8}
              fill="none"
            />
            <rect x={zx} y={zy} width={ZOOM_W} height={22} fill={KIND.memory.fill} stroke={KIND.memory.stroke} strokeWidth={0.8} />
            <rect x={mid - zTick / 2} y={zy} width={zTick} height={22} fill={KIND.cable.stroke} />
            <text x={zx + ZOOM_W + 10} y={zy + 15} fontSize="11" fill={INK}>
              Cable, enlarged: {tick.ms.toFixed(1)} ms each way
            </text>
            <text x={zx - 10} y={zy + 15} textAnchor="end" fontSize="11" fill={INK}>
              Both crossings: {pct}% of the token
            </text>
          </g>
        )}
      </svg>
      <figcaption className="mini">
        {onPair
          ? `The boxes take turns, so each one is idle for ${((1 - share(pair, "a")) * 100).toFixed(1)}% of every token. `
          : "One box reads its share and starts the next token at once. "}
        The pair&rsquo;s token takes about {Math.round(pair.tokenMs / single.tokenMs)} times as long
        because its model reads {pair.readGbPerUnit.reduce((a, b) => a + b, 0)} GB per token, against{" "}
        {single.readGbPerUnit[0]} GB, and the second box does not read in parallel. The bytes read, the
        share of memory bandwidth reached and the time per crossing are the twin&rsquo;s estimates.
      </figcaption>
    </figure>
  );
}
