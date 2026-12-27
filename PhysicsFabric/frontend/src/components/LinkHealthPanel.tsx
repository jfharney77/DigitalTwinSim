import { useEffect, useState } from "react";
import { ACTION_LABEL, CAUSE_LABEL, db, firstToRead, percent, sparkDescription, sparkPath } from "../laneHealth";
import type { DrainAdvice, Explain, LaneHealthReport, LinkHealthReport, LinkHealthState } from "../types";

// The FEC cliff and the sick link's counters (DCI-033). Every number drawn
// here comes from GET /api/linkhealth or from the trace's linkHealth field.

const W = 260;
const H = 96;
const PAD_L = 30;
const PAD_B = 14;
const LOG_MIN = -15;

function sci(v: number): string {
  if (v === 0) return "0";
  if (v >= 0.01 && v < 1000) return v.toPrecision(3);
  return v.toExponential(1).replace("e+", "e");
}

function perSecond(v: number): string {
  if (v >= 1e9) return `${(v / 1e9).toFixed(2)} billion/s`;
  if (v >= 1e6) return `${(v / 1e6).toFixed(1)} million/s`;
  if (v >= 1e3) return `${(v / 1e3).toFixed(1)} thousand/s`;
  if (v >= 1) return `${v.toFixed(1)}/s`;
  if (v >= 1 / 3600) return `${(v * 3600).toFixed(1)} per hour`;
  return v > 0 ? "less than one per hour" : "0";
}

function pct(v: number): string {
  const p = 100 * v;
  if (p === 0) return "0%";
  if (p < 0.001) return `${sci(p)}%`;
  return `${p < 1 ? p.toPrecision(2) : p.toFixed(1)}%`;
}

const STATE_LABEL: Record<LinkHealthState["state"], string> = {
  healthy: "healthy",
  watch: "watch",
  drain: "drain it",
};

const ADVICE_LABEL: Record<DrainAdvice["advice"], string> = {
  keep: "keep it",
  drain: "drain it now",
  "drain-later": "drain it later",
};

function adviceReason(a: DrainAdvice): string {
  const others = a.spines - 1;
  if (a.advice === "drain") {
    return `Draining costs less than keeping: the ${others} other uplink${others === 1 ? " has" : "s have"} room for this leaf's traffic.`;
  }
  if (a.advice === "drain-later") {
    return a.survivorsOverloaded
      ? `The ${others} other uplink${others === 1 ? "" : "s"} could not carry this leaf's traffic at all. Wait for lighter traffic, or turn on adaptive routing first.`
      : `Draining now would put the other uplinks past the 90% queue onset, which costs more than the link does. Wait for lighter traffic, or turn on adaptive routing first.`;
  }
  if (a.drainCost === null) return "This leaf has no other live uplink to drain onto.";
  return "At this margin and load, keeping the link costs no more than draining it.";
}

const SPARK_W = 96;
const SPARK_H = 22;

// DCI-348: the transmit side. Seven synthetic lanes, one per cause, each read
// from its laser bias, both ends' optical power and the far end's margin.
function LaneTable({ lanes }: { lanes: LaneHealthReport }) {
  const [openId, setOpenId] = useState<string | null>(() => firstToRead(lanes.lanes));
  useEffect(() => {
    if (!lanes.lanes.some((l) => l.id === openId)) setOpenId(firstToRead(lanes.lanes));
  }, [lanes, openId]);
  const open = lanes.lanes.find((l) => l.id === openId) ?? null;
  const rule = lanes.detector.find((d) => d.isDefault && d.sigmaPct === 0.5);
  return (
    <div className="lane-health">
      <h3>Which optic, read from its laser</h3>
      <div className="mini">
        A module holds its light steady by raising the laser's current, so wear shows in the
        bias long before it shows in the margin. Seven example lanes, {lanes.recordDays} days
        each, bias corrected to {lanes.referenceTempC.toFixed(0)} °C. They are made-up records,
        not links of this run.
      </div>
      <ul className="lane-list">
        {lanes.lanes.map((l) => (
          <li key={l.id}>
            <button
              type="button"
              className={`lane-row${l.id === openId ? " open" : ""}`}
              data-cause={l.verdict.cause}
              data-action={l.verdict.action}
              aria-expanded={l.id === openId}
              onClick={() => setOpenId(l.id)}
            >
              <span className="lane-name">{l.label}</span>
              <svg className="lane-spark" viewBox={`0 0 ${SPARK_W} ${SPARK_H}`} role="img" aria-label={sparkDescription(l)}>
                <path d={sparkPath(l.biasTracePct, SPARK_W, SPARK_H)} fill="none" stroke="currentColor" strokeWidth={1.2} />
              </svg>
              <span className="lane-verdict">{CAUSE_LABEL[l.verdict.cause]}</span>
              <span className="lane-action">{ACTION_LABEL[l.verdict.action]}</span>
            </button>
          </li>
        ))}
      </ul>
      {open && (
        <div className="lane-detail" aria-live="polite">
          <div className="stat"><span>{open.label}</span><span>{CAUSE_LABEL[open.verdict.cause]}</span></div>
          <div className="stat"><span>what to do</span><span>{ACTION_LABEL[open.verdict.action]}</span></div>
          <div className="stat">
            <span>corrected bias over the record</span>
            <span>{open.trends.biasRisePct >= 0 ? "+" : ""}{open.trends.biasRisePct.toFixed(1)}% · {open.trends.bias}</span>
          </div>
          <div className="stat">
            <span>headroom used (estimated ceiling +{(100 * lanes.headroom).toFixed(0)}%)</span>
            <span>{(100 * open.fit.headroomUsed).toFixed(0)}%</span>
          </div>
          <div className="stat">
            <span>change in transmit, far receive, far margin (dB)</span>
            <span>
              {db(open.trends.txChangeDb)} · {db(open.trends.rxChangeDb)} · {db(open.trends.marginChangeDb)}
            </span>
          </div>
          <div className="stat">
            <span>curvature statistic, 28 days</span>
            <span>{open.fit.curvatureZ.toFixed(1)}</span>
          </div>
          {open.verdict.pFailBeforeFollowing !== null && (
            <>
              <div className="stat">
                <span>fails or reaches the drain line before the next window</span>
                <span>{percent(open.verdict.pFailBeforeWindow)}</span>
              </div>
              <div className="stat">
                <span>before the window after it</span>
                <span>{percent(open.verdict.pFailBeforeFollowing)}</span>
              </div>
            </>
          )}
          <div className="mini lane-explanation">{open.verdict.explanation}</div>
          <div className="mini">
            Port at {open.portTempC.toFixed(0)} °C, {(open.ageDays / 365.25).toFixed(1)} years in service.
            Thermal coefficient fitted from its first 14 days: {open.fit.t0EffK.toFixed(0)} K.
            Corrected reading steady to {(100 * open.fit.sigmaCorr).toFixed(2)}%.
          </div>
        </div>
      )}
      <div className="mini">{lanes.forecastNote}</div>
      <div className="mini">{lanes.detectorNote}</div>
      <div className="mini lane-sudden">{lanes.suddenNote}</div>
      <div className="mini">
        Swap rule, all figures illustrative: a planned swap is cheaper when the chance of
        failing before the next chance to swap is above {(100 * lanes.swap.pThreshold).toFixed(0)}%
        (a {lanes.swap.jobGpus.toLocaleString("en-US")}-GPU job losing {lanes.swap.jobMinutesLost.toFixed(0)} minutes,
        ${lanes.swap.jobCostUsd.toLocaleString("en-US", { maximumFractionDigits: 0 })}, against
        ${lanes.swap.labourUsd.toFixed(0)} of labour and {(100 * lanes.swap.lifeShare).toFixed(0)}% of a
        ${lanes.swap.moduleUsd.toLocaleString("en-US")} module), with a window every {lanes.swap.windowDays.toFixed(0)} days.
        {rule ? ` The curvature rule is ${rule.windowDays} days, z above ${rule.z}, ${rule.k} days in a row.` : ""}
      </div>
      <div className="mini">
        Estimates throughout. {lanes.moduleType} {lanes.assumptions.slice(2).join(" ")}
      </div>
    </div>
  );
}

export function LinkHealthPanel({
  report,
  lanes = null,
  health,
  advice = null,
  grayLink = null,
  margin,
  onMargin,
  explains = [],
  explainOn = false,
}: {
  report: LinkHealthReport | null;
  lanes?: LaneHealthReport | null;
  health: LinkHealthState | null;
  advice?: DrainAdvice | null;
  grayLink?: string | null;
  margin: number;
  onMargin: (m: number) => void;
  explains?: Explain[];
  explainOn?: boolean;
}) {
  if (!report) return null;
  const pts = report.cliff;
  const m0 = pts[0].marginDb;
  const m1 = pts[pts.length - 1].marginDb;
  const x = (m: number) => PAD_L + ((m - m0) / (m1 - m0)) * (W - PAD_L - 4);
  const y = (flr: number) => {
    const lg = Math.max(LOG_MIN, Math.log10(Math.max(flr, 1e-300)));
    return 4 + (-lg / -LOG_MIN) * (H - PAD_B - 4);
  };
  const d = pts
    .map((p, i) => `${i === 0 ? "M" : "L"}${x(p.marginDb).toFixed(1)},${y(p.frameLossRatio).toFixed(1)}`)
    .join(" ");
  const shown = health ? health.marginDb : margin;
  const clamped = Math.max(m0, Math.min(m1, shown));
  const hist = health?.codewordHistogramPerS ?? null;
  const HH = 54;
  const histMax = hist ? Math.log10(Math.max(...hist, 1)) : 1;
  const f = report.forecast;
  const Info = ({ id }: { id: string }) => {
    const e = explains.find((x) => x.id === id);
    if (!explainOn || !e) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  return (
    <div className="an-panel link-health">
      <h2>Link health</h2>
      <label className="field">
        Gray-link margin {margin >= 0 ? "+" : ""}{margin.toFixed(2)} dB
        <input
          type="range" min={-2} max={2} step={0.05} value={margin}
          aria-label="Gray-link margin in decibels"
          onChange={(e) => onMargin(+e.target.value)}
        />
      </label>
      <div className="mini">
        Sets the margin the next gray failure starts at. The default,{" "}
        {report.defaultMarginDb.toFixed(2)} dB, is where this model loses 0.1% of frames.
      </div>
      <svg
        className="cliff-chart" viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={`Frame loss ratio against margin. It falls from one in a thousand at ${report.crossings[3].marginDb} dB to one in a trillion at ${report.crossings[0].marginDb} dB, ${report.cliffWidthDb} dB apart.`}
      >
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        {[0, -3, -6, -9, -12, -15].map((lg) => (
          <g key={lg}>
            <line x1={PAD_L} x2={W - 4} y1={y(10 ** lg)} y2={y(10 ** lg)} stroke="#1f2935" strokeWidth={0.5} />
            <text x={PAD_L - 3} y={y(10 ** lg) + 2.5} textAnchor="end" fill="#8a95a5" fontSize={6.5} fontFamily="monospace">
              {lg === 0 ? "1" : `1e${lg}`}
            </text>
          </g>
        ))}
        {[-2, -1, 0, 1, 2].map((m) => (
          <text key={m} x={x(m)} y={H - 3} textAnchor="middle" fill="#8a95a5" fontSize={6.5} fontFamily="monospace">
            {m > 0 ? `+${m}` : m} dB
          </text>
        ))}
        <line x1={x(report.drainDb)} x2={x(report.drainDb)} y1={4} y2={H - PAD_B} stroke="#e8c33d" strokeWidth={0.7} strokeDasharray="3 2" />
        <text x={x(report.drainDb) + 3} y={11} fill="#e8c33d" fontSize={6.5} fontFamily="monospace">drain line</text>
        <path d={d} fill="none" stroke="#2596be" strokeWidth={1.4} />
        <line x1={x(clamped)} x2={x(clamped)} y1={4} y2={H - PAD_B} stroke={health ? "#e07b28" : "#8fa3bd"} strokeWidth={1} />
        <text x={x(clamped) + (clamped > 1 ? -3 : 3)} y={H - PAD_B - 3} textAnchor={clamped > 1 ? "end" : "start"} fill={health ? "#e07b28" : "#8fa3bd"} fontSize={6.5} fontFamily="monospace">
          {health ? "sick link" : "next failure"}
        </text>
      </svg>
      <div className="mini">
        Frame loss ratio against margin. One in a trillion at +{report.crossings[0].marginDb} dB,
        one in a thousand at {report.crossings[3].marginDb} dB: {report.cliffWidthDb} dB apart.
      </div>
      <Info id="link-margin" />
      <Info id="fec-cliff" />
      {!health && (
        <div className="mini">No gray link in this run yet. Start a gray failure to read its counters.</div>
      )}
      {health && (
        <>
          <div className="stat"><span>margin</span><span>{health.marginDb >= 0 ? "+" : ""}{health.marginDb.toFixed(2)} dB · {STATE_LABEL[health.state]}</span></div>
          <div className="stat"><span>pre-FEC bit error ratio</span><span>{sci(health.preFecBer)}</span></div>
          <div className="stat"><span>symbols corrected ({health.lanes} lanes)</span><span>{perSecond(health.correctedSymbolsPerS)}</span></div>
          <div className="stat"><span>uncorrectable codewords</span><span>{perSecond(health.uncorrectableCodewordsPerS)}</span></div>
          <div className="stat"><span>frames lost</span><span>{pct(health.frameLossRatio)}</span></div>
          <div className="stat">
            <span>goodput kept, go-back-N (window {health.windowFrames.toFixed(0)})</span>
            <span>{(100 * health.goodputGoBackN).toFixed(1)}%</span>
          </div>
          <div className="stat"><span>goodput kept, selective repeat</span><span>{(100 * health.goodputSelective).toFixed(1)}%</span></div>
          {hist && (
            <svg
              className="fec-histogram" viewBox={`0 0 ${W} ${HH + 12}`} role="img"
              aria-label={`FEC histogram: codewords per second by symbols corrected. ${perSecond(hist[16])} could not be corrected.`}
            >
              <rect x={0} y={0} width={W} height={HH + 12} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
              {hist.map((v, k) => {
                const lg = v >= 1 ? Math.log10(v) : 0;
                const bh = (lg / histMax) * (HH - 6);
                const bw = (W - 10) / 17;
                return (
                  <g key={k}>
                    <rect x={5 + k * bw + 1} y={HH - bh} width={bw - 2} height={bh} fill={k === 16 ? "#c8281e" : k >= 8 ? "#e8c33d" : "#2596be"} />
                    <text x={5 + k * bw + bw / 2} y={HH + 8} textAnchor="middle" fill="#8a95a5" fontSize={6} fontFamily="monospace">
                      {k === 16 ? "x" : k}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}
          <div className="mini">
            Codewords per second by symbols corrected, log scale. Bar x is the codewords FEC could not repair.
            This transport uses {health.retransmit === "selective" ? "selective repeat" : "go-back-N"}.
          </div>
          <Info id="fec-histogram" />
        </>
      )}
      {health && advice && (
        <div className="drain-advice" data-advice={advice.advice}>
          <div className="stat">
            <span>drain or keep{grayLink ? ` ${grayLink}` : ""}, by cost today</span>
            <span>{ADVICE_LABEL[advice.advice]}{advice.drained ? " · drained" : ""}</span>
          </div>
          <div className="stat">
            <span>keep it: {advice.rule === "slowest-flow" ? "the slowest flow" : "the average flow"}</span>
            <span>×{advice.keepCost.toFixed(2)}</span>
          </div>
          <div className="stat">
            <span>drain it: every flow on the leaf</span>
            <span>{advice.drainCost === null ? "not possible" : `×${advice.drainCost.toFixed(2)}`}</span>
          </div>
          {advice.survivorLoadPct !== null && (
            <div className="stat">
              <span>worst uplink on the leaf, {advice.spines} uplinks then {advice.spines - 1}</span>
              <span>{advice.leafLoadPct.toFixed(1)}% then {advice.survivorLoadPct.toFixed(1)}%</span>
            </div>
          )}
          <div className="stat">
            <span>drain line at this load</span>
            <span>{advice.drainMarginDb === null ? "none" : `${advice.drainMarginDb >= 0 ? "+" : ""}${advice.drainMarginDb.toFixed(2)} dB`}</span>
          </div>
          <div className="mini">
            {advice.drained ? "The link is drained now. " : ""}{adviceReason(advice)}
            {advice.rule === "slowest-flow"
              ? " This traffic waits for its slowest flow, so keeping is priced by the flows on the sick link."
              : " This traffic is priced by its average flow."}
            {health.state === "drain" && advice.advice === "keep"
              ? " The margin policy above says drain because it looks ahead to a falling margin; this comparison prices today's traffic only."
              : ""}
          </div>
          <div className="mini">
            Costs are completion-time factors from this model's queue rule, with the leaf's traffic spread
            evenly over the other uplinks. Illustrative.
          </div>
          <Info id="drain-or-keep" />
        </div>
      )}
      <div className="mini link-forecast">
        Worked forecast: a link read hourly for {f.observedDays} days from +{f.startMarginDb.toFixed(1)} dB
        is falling {Math.abs(f.slopeDbPerDay).toFixed(2)} dB a day and now sits at +{f.marginNowDb.toFixed(2)} dB.
        {f.daysToDrain !== null && ` It reaches the drain line in ${f.daysToDrain.toFixed(0)} days`}
        {f.daysToGray !== null && ` and the 0.1% loss band in ${f.daysToGray.toFixed(0)}.`}
      </div>
      <div className="mini">
        Illustrative model. {report.assumptions.join(" ")}
      </div>
      {lanes && <LaneTable lanes={lanes} />}
    </div>
  );
}
