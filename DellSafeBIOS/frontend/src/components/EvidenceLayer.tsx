import {
  blockStrips,
  describe,
  diffMask,
  digestBox,
  digestCells,
  nibbleOpacity,
} from "../digestGlyphs";
import type { Rect } from "../digestGlyphs";
import type { StepEvidence } from "../types";

// DCI-336: the hash, drawn. Byte ticks in the BIOS image (altered bytes in
// the warning colour), the measured digest in the agent and the reference
// digest in Dell's store as 128 shaded cells each, differing cells outlined,
// and a line between the two while they are being compared. Drawn over the
// regions and transparent to the pointer, so the map works as before.

const CHANGED = "#ff8a5c"; // the map's existing warning colour (attacker reach)

export interface Tone {
  // The region's box in SVG coordinates, and the colours its label uses now.
  box: Rect;
  ink: string;
  text: string;
}

// The part of a region under its label line.
function inner(box: Rect, top: number): Rect {
  return { x: box.x + 0.9, y: box.y + top, w: box.w - 1.8, h: box.h - top - 0.8 };
}

function Digest({
  full,
  other,
  tone,
  which,
}: {
  full: string;
  other: string;
  tone: Tone;
  which: "measured" | "reference";
}) {
  const rect = inner(tone.box, 4.3);
  const differs = new Set(diffMask(full, other));
  return (
    <g className={`digest-strip digest-${which}`}>
      {digestCells(full, rect).map((c) => (
        <rect
          key={c.index}
          className={differs.has(c.index) ? "digest-cell digest-diff" : "digest-cell"}
          x={c.x + 0.06}
          y={c.y + 0.06}
          width={c.w - 0.12}
          height={c.h - 0.12}
          fill={tone.ink}
          fillOpacity={nibbleOpacity(c.value)}
          stroke={differs.has(c.index) ? CHANGED : "none"}
          strokeWidth={0.14}
        />
      ))}
    </g>
  );
}

export function EvidenceLayer({
  evidence,
  image,
  measured,
  reference,
  elbowX,
}: {
  evidence: StepEvidence;
  image: Tone | null;
  measured: Tone | null;
  reference: Tone | null;
  // Where the connector turns: an x in the gap left of the device's edge.
  elbowX: number;
}) {
  const comparing = evidence.phase === "compare" || evidence.phase === "mismatch";
  const from = measured && digestBox(evidence.measuredDigestFull.length, inner(measured.box, 4.3));
  const to = reference && digestBox(evidence.referenceDigestFull.length, inner(reference.box, 4.3));
  return (
    <g
      className="evidence-layer"
      role="img"
      aria-label={describe(evidence)}
      pointerEvents="none"
    >
      {image &&
        blockStrips(evidence.blockChanges, inner(image.box, 4.4)).map((s) => (
          <g key={s.name} className="block-strip" data-block={s.name}>
            <text x={s.labelX} y={s.labelY} fill={image.text} fontSize={s.labelSize}>
              {s.name} · {s.size} B
              {s.changedCount > 0 ? ` · ${s.changedCount} changed` : ""}
            </text>
            {s.ticks.map((t) => (
              <rect
                key={t.offset}
                className={t.changed ? "byte-tick byte-changed" : "byte-tick"}
                x={t.x}
                y={t.y}
                width={t.w * 0.82}
                height={t.h}
                fill={t.changed ? CHANGED : image.ink}
                fillOpacity={t.changed ? 1 : 0.45}
              />
            ))}
          </g>
        ))}
      {measured && evidence.measuredDigestFull !== "" && (
        <Digest
          full={evidence.measuredDigestFull}
          other={evidence.referenceDigestFull}
          tone={measured}
          which="measured"
        />
      )}
      {reference && (
        <Digest
          full={evidence.referenceDigestFull}
          other={evidence.measuredDigestFull}
          tone={reference}
          which="reference"
        />
      )}
      {comparing && from && to && evidence.measuredDigestFull !== "" && (
        <polyline
          className="digest-connector"
          // Out of the agent under the row's labels, up the gap before the
          // device's edge, and across to the reference.
          points={[
            [from.x + from.w + 0.3, from.y + from.h / 2],
            [elbowX, from.y + from.h / 2],
            [elbowX, to.y + to.h / 2],
            [to.x - 0.3, to.y + to.h / 2],
          ]
            .map((p) => p.join(","))
            .join(" ")}
          fill="none"
          stroke={evidence.digestCellsDiffering > 0 ? CHANGED : "#8494aa"}
          strokeWidth={0.22}
          strokeDasharray="0.9 0.6"
        />
      )}
    </g>
  );
}
