import { SIGNS, TONES } from "./layout";
import type { IdeaColours, IdeaState, Tone } from "./types";

/** A tone as the map draws it: its colour on the diagram's dark tile, with its sign. */
export function ToneSwatch({ tone }: { tone: Tone | "rest" }) {
  const empty = tone === "off" || tone === "rest";
  const c = TONES[tone === "rest" ? "off" : tone];
  const sign = empty ? null : SIGNS[tone];
  return (
    <svg className="idea-tone" viewBox="0 0 14 14" width={14} height={14} aria-hidden="true">
      <rect x={0.75} y={0.75} width={12.5} height={12.5} rx={2} fill={empty ? "none" : "#0d1420"} stroke={c.stroke} strokeWidth={1.5} strokeDasharray={empty ? "2.4 1.6" : undefined} />
      {tone === "off" && <rect x={4} y={4} width={6} height={6} fill={c.stroke} />}
      {sign && (
        <path d={sign.glyph} transform="translate(2.5 2.5) scale(0.9)" fill={sign.filled ? c.stroke : "none"} fillRule="evenodd"
              stroke={sign.filled ? "none" : c.stroke} strokeWidth={1.9} />
      )}
    </svg>
  );
}

const ORDER: Tone[] = ["on", "second", "good", "warn", "off"];

/** The tones this step puts on the map: blocks, the cells inside them, and lines. */
export function tonesOf(state: Pick<IdeaState, "looks" | "lines" | "bars">): Tone[] {
  const used = new Set<Tone>();
  for (const k of state.looks) {
    used.add(k.tone);
    for (const c of k.cells) if (c.count > 0) used.add(c.tone);
  }
  for (const n of state.lines) used.add(n.tone);
  for (const b of state.bars ?? []) for (const p of b.parts) used.add(p.tone);
  return ORDER.filter((t) => used.has(t));
}

/** What the colours on this step stand for, in the twin's own words. */
export function ToneKey({ state, colours, heading = "h2" }: { state: IdeaState; colours: IdeaColours; heading?: "h2" | "h3" }) {
  const tones = tonesOf(state).filter((t) => colours.meanings[t]);
  const Heading = heading;
  if (tones.length === 0) return null;
  return (
    <section className="idea-tones" aria-label="What the colours mean on this step">
      <Heading>Colours on this step</Heading>
      <ul>
        {tones.map((t) => (
          <li key={t}>
            <ToneSwatch tone={t} />
            {colours.meanings[t]}
          </li>
        ))}
      </ul>
    </section>
  );
}
