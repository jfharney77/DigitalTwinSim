import { useState } from "react";
import { barSegments, percent, pxPerMs, tokenSplit } from "../decodeSplit";
import type { DecodeInputs } from "../decodeSplit";
import type { DecodeReport, ModeState } from "../types";

// Where one token's time goes, by the decode-time model (DCI-343). One bar
// per Super-table row, as long as the token takes, split into time reading
// memory and time on the GPU. The 25 W bar is two thirds of the 15 W bar
// and both of its parts are, because both clocks rose by one half. The
// fitted inputs arrive from the backend; decodeSplit.ts does the division.

const W = 560;
const LEFT = 96;
const TRACK = 300;
const TOP = 34;
const PITCH = 46;
const BAR_H = 16;
const MAX_CONTEXT = 8192;

const INK = "var(--dell-text)";
const DIM = "var(--dell-muted)";
const FILL = { memory: "var(--dell-blue)", gpu: "var(--dell-muted)", cpu: "var(--dell-border)" };
const PART = { memory: "memory", gpu: "GPU", cpu: "CPU" };

const ROW_NAME: Record<string, string> = {
  "super-15w": "15 W",
  "super-25w": "25 W",
  "super-maxn": "MAXN SUPER",
};
const ROW_OF_MODE: Record<string, string> = { "15W": "super-15w", "25W": "super-25w" };

export function DecodeSplit({ report, state }: { report: DecodeReport; state: ModeState | null }) {
  const [context, setContext] = useState(0);
  const inputs: DecodeInputs = {
    weightGb: report.model.weightGb.value,
    bytesScale: report.model.bytesScale.value,
    gSMhz: report.model.gSMhz.value,
    hSMhz: report.model.hSMhz.value,
    kvBytesPerCtxToken: report.model.kvBytesPerCtxToken.value,
  };
  const scale = pxPerMs(report.rows, inputs, MAX_CONTEXT, TRACK);
  const splits = report.rows.map((r) => tokenSplit(r, inputs, context));
  // The row in force while the kit is generating; none otherwise.
  const lit = state && state.tokensPerSecond > 0 ? ROW_OF_MODE[state.powerMode] : undefined;
  const H = TOP + PITCH * report.rows.length + 6;
  const [lowHigh] = report.splits;
  const summary = splits
    .map(
      (s) =>
        `${ROW_NAME[s.modeId] ?? s.modeId}: ${s.totalMs.toFixed(1)} milliseconds a token, ` +
        `${s.memoryMs.toFixed(1)} reading memory and ${s.gpuMs.toFixed(1)} on the GPU, ` +
        `${s.rate.toFixed(1)} tokens per second`,
    )
    .join("; ");

  return (
    <section className="decode-split" data-context={context}>
      <h3>{report.title}</h3>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Time to write one token with ${context.toLocaleString("en-US")} tokens of context, an estimate. ${summary}.`}
      >
        {(["memory", "gpu"] as const).map((part, i) => (
          <g key={part}>
            <rect x={LEFT + i * 230} y={6} width={10} height={10} fill={FILL[part]} />
            <text x={LEFT + i * 230 + 16} y={15} fontSize={11} fill={INK}>
              {part === "memory" ? "reading the weights from memory" : "work on the GPU"}
            </text>
          </g>
        ))}
        {splits.map((s, i) => {
          const row = report.rows[i];
          const y = TOP + i * PITCH;
          const dimmed = lit !== undefined && lit !== s.modeId;
          const line = context === 0 && row.gpuLineTokS != null && row.measuredTokS == null;
          return (
            <g
              key={s.modeId}
              className={`decode-bar${lit === s.modeId ? " decode-bar-lit" : ""}`}
              data-mode={s.modeId}
              data-rate={s.rate.toFixed(1)}
              data-total-ms={s.totalMs.toFixed(2)}
            >
              <text
                x={LEFT - 8}
                y={y + BAR_H - 3}
                textAnchor="end"
                fontSize={12}
                fontWeight={lit === s.modeId ? 600 : 400}
                fill={INK}
              >
                {ROW_NAME[s.modeId] ?? row.name}
              </text>
              {barSegments(s, LEFT, scale).map((seg) => (
                <rect
                  key={seg.part}
                  className={`decode-segment decode-segment-${seg.part}`}
                  data-ms={seg.ms.toFixed(2)}
                  x={seg.x}
                  y={y}
                  width={seg.width}
                  height={BAR_H}
                  fill={FILL[seg.part]}
                  // Only the bar dims; the text keeps its contrast.
                  opacity={dimmed ? 0.4 : 1}
                />
              ))}
              <text x={LEFT + s.totalMs * scale + 8} y={y + BAR_H - 3} fontSize={12} fill={INK}>
                {s.rate.toFixed(1)} tokens/s
              </text>
              <text x={LEFT} y={y + BAR_H + 14} fontSize={10.5} fill={DIM}>
                {barSegments(s, 0, 1)
                  .map((seg) => `${PART[seg.part]} ${seg.ms.toFixed(1)}`)
                  .join(" + ")}{" "}
                = {s.totalMs.toFixed(1)} ms
                {line ? ` · the session's line: ${row.gpuLineTokS!.toFixed(1)} tokens/s` : ""}
                {context === 0 && row.measuredTokS != null
                  ? ` · NVIDIA's figure: ${row.measuredTokS.toFixed(1)} tokens/s`
                  : ""}
              </text>
            </g>
          );
        })}
      </svg>
      <label className="decode-context">
        <span>
          Context length: {context.toLocaleString("en-US")} tokens,{" "}
          {tokenSplit(report.rows[0], inputs, context).bytesGb.toFixed(2)} GB read per token
        </span>
        <input
          type="range"
          min={0}
          max={MAX_CONTEXT}
          step={256}
          value={context}
          onChange={(e) => setContext(Number(e.target.value))}
        />
      </label>
      <p className="mini">
        An estimate, not a measurement: the model is fitted to NVIDIA&rsquo;s
        two published rates and NVIDIA publishes none for 25 W. Across the
        fits that hold both published rates within{" "}
        {percent(report.residualLimit)} ({report.envelopeLowGb.toFixed(2)} to{" "}
        {report.envelopeHighGb.toFixed(2)} GB read per token) the 25 W rate
        runs from {report.rows[1].rateLow.toFixed(1)} to{" "}
        {report.rows[1].rateHigh.toFixed(1)} tokens/s with no context. Of the
        15 W to 25 W gain, {percent(lowHigh.memoryShare)} is the memory clock
        and {percent(lowHigh.gpuShare)} the GPU clock. On the session&rsquo;s
        illustrative watts a token costs {percent(report.energyPremiumModel)}{" "}
        more energy at 25 W by this model and{" "}
        {percent(report.energyPremiumLine)} more by the session&rsquo;s line.
        A longer context adds the attention cache to the bytes read, so
        every row slows and the ratio between rows stays{" "}
        {report.ratioModel.toFixed(2)}.
      </p>
      <p className="decode-caption">{report.caption}</p>
      <p className="decode-caption decode-tension">{report.tension}</p>
      <p className="mini decode-sources">
        Sources:{" "}
        {report.sources.map((src, i) => (
          <span key={src.url}>
            {i > 0 && " · "}
            <a href={src.url} target="_blank" rel="noreferrer">
              {src.label}
            </a>
          </span>
        ))}
      </p>
    </section>
  );
}
