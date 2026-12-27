import { useMemo, useState } from "react";
import {
  boundPpm,
  capacityPath,
  dwellFrames,
  lagFrames,
  lateRuns,
  meanRateBetween,
  parseRateHash,
  ratePath,
  runLadder,
  safeMargin,
  xOf,
  yOf,
} from "../ratecontrol";
import type { LadderBox } from "../ratecontrol";
import type { RateControlResponse } from "../types";

const BOX: LadderBox = { x0: 46, x1: 632, y0: 12, y1: 168, maxBps: 50_000_000 };
const LATE_Y = 178;
const LATE_H = 10;
const Y_TICKS = [0, 18_000_000, 24_000_000, 42_000_000];
// The four ways back up the panel offers, by the backend's policy ids.
const OFFERED = ["bound", "hold", "ratio-1.4", "jump-250ms"];

const mb = (bps: number) => (bps / 1e6).toFixed(1);
const ms = (us: number) => `${us / 1000} ms`;
const pct = (ppm: number) => (ppm / 10_000).toFixed(1);

function oneIn(perSecond: number): string {
  const s = 1 / perSecond;
  if (s < 1) return `${perSecond.toFixed(1)} a second`;
  if (s < 120) return `one in ${s.toFixed(1)} s`;
  if (s < 7200) return `one in ${(s / 60).toFixed(1)} min`;
  return `one in ${(s / 3600).toFixed(1)} h`;
}

// A rate controller for the stream on a path that changes (DCI-308). The
// tables are the backend's; the ladder is rerun here for the reader's
// settings by the same frame loop, with jitter off.
export function RateLadderPanel({ data }: { data: RateControlResponse }) {
  const c = data.controller;
  const fromHash = useMemo(() => parseRateHash(window.location.hash), []);
  const offered = data.policies.filter((p) => OFFERED.includes(p.id));
  const [policyId, setPolicyId] = useState(
    offered.some((p) => p.id === fromHash.policy) ? (fromHash.policy as string) : "bound",
  );
  const [thresholdUs, setThresholdUs] = useState(
    data.thresholdsUs.includes(fromHash.thresholdUs ?? -1) ? (fromHash.thresholdUs as number) : c.thresholdUs,
  );
  const [backoffPct, setBackoffPct] = useState(
    data.backoffsPct.includes(fromHash.backoffPct ?? -1) ? (fromHash.backoffPct as number) : c.backoffPct,
  );
  const [lagUs, setLagUs] = useState(
    data.lagsUs.includes(fromHash.lagUs ?? -1) ? (fromHash.lagUs as number) : c.feedbackLagUs,
  );
  const policy = offered.find((p) => p.id === policyId) ?? offered[0];
  const { ladder } = data;

  const run = useMemo(
    () =>
      runLadder(
        ladder.capacity,
        ladder.frames,
        ladder.startRateBps,
        {
          fps: data.fps,
          slackUs: data.slackUs,
          quietUs: c.quietUs,
          rateMaxBps: c.rateMaxBps,
          rateFloorBps: c.rateFloorBps,
          rateQuantumBps: c.rateQuantumBps,
        },
        policy,
        { thresholdUs, backoffPct, lagUs },
      ),
    [data, ladder, c, policy, thresholdUs, backoffPct, lagUs],
  );

  const lag = lagFrames(lagUs, data.fps);
  const bound = boundPpm(thresholdUs, lag, data.slackUs, data.fps);
  const step = Math.floor((c.marginPct * bound) / 100);
  const bounded = data.policies.find((p) => p.kind === "bound") ?? policy;
  const proved = safeMargin(
    thresholdUs,
    lag,
    dwellFrames(bounded, lag, data.fps),
    c.quietUs,
    data.slackUs,
    data.fps,
  );
  const covered = c.marginPct / 100 <= proved;
  const badFrom = ladder.capacity[1]?.frame ?? 0;
  const badTo = ladder.capacity[2]?.frame ?? ladder.frames;
  const meanBad = meanRateBetween(run.changes, badFrom, badTo);
  const seconds = ladder.frames / data.fps;
  const runs = lateRuns(run.lateFrames);
  const summary =
    `${run.late} late frames of ${ladder.frames}, mean ${mb(run.meanRateBps)} Mbit/s over ` +
    `${seconds} seconds and ${mb(meanBad)} Mbit/s while the path carries ` +
    `${mb(data.path.capacityBadBps)}.`;
  const climbAt = (id: string, lagAt: number) =>
    data.climb.find((r) => r.policy === id && r.feedbackLagUs === lagAt);
  const [sweepBound, sweepSpec] = data.sweeps;
  const chosen = data.frontier.find(
    (p) =>
      p.thresholdUs === c.thresholdUs &&
      p.backoffPct === c.backoffPct &&
      p.marginPct === c.marginPct &&
      p.dwellUs === c.dwellUs,
  );

  return (
    <section
      className="ratecontrol-panel"
      data-policy={policy.id}
      data-late={run.late}
      data-backoffs={run.backoffs}
      data-steps={run.steps}
      data-mean-kbps={Math.round(run.meanRateBps / 1000)}
      data-covered={covered}
    >
      <h2>Rate control when the path changes</h2>
      <p className="ratecontrol-note">{data.note}</p>
      <div className="ratecontrol-fields">
        <label className="field">
          Way back up
          <select className="ratecontrol-policy" value={policy.id} onChange={(e) => setPolicyId(e.target.value)}>
            {offered.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Read as a drop when a frame waits over
          <select
            className="ratecontrol-threshold"
            value={thresholdUs}
            onChange={(e) => setThresholdUs(Number(e.target.value))}
          >
            {data.thresholdsUs.map((t) => (
              <option key={t} value={t}>
                {ms(t)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Back off to
          <select
            className="ratecontrol-backoff"
            value={backoffPct}
            onChange={(e) => setBackoffPct(Number(e.target.value))}
          >
            {data.backoffsPct.map((b) => (
              <option key={b} value={b}>
                {b}% of the measured rate
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Feedback lag (estimate)
          <select className="ratecontrol-lag" value={lagUs} onChange={(e) => setLagUs(Number(e.target.value))}>
            {data.lagsUs.map((l) => (
              <option key={l} value={l}>
                {ms(l)}, {lagFrames(l, data.fps)} {lagFrames(l, data.fps) === 1 ? "frame" : "frames"}
              </option>
            ))}
          </select>
        </label>
      </div>

      <svg
        className="ladder"
        viewBox="0 0 640 208"
        role="img"
        aria-labelledby="ladder-title ladder-desc"
      >
        <title id="ladder-title">The stream’s bitrate against what the path carries</title>
        <desc id="ladder-desc">
          The path carries {mb(data.path.capacityGoodBps)} megabits a second for half a second,{" "}
          {mb(data.path.capacityBadBps)} for five seconds, then {mb(data.path.capacityGoodBps)} again.
          The stream starts at {mb(ladder.startRateBps)}, backs off {run.backoffs}{" "}
          {run.backoffs === 1 ? "time" : "times"} and steps up {run.steps}{" "}
          {run.steps === 1 ? "time" : "times"}. Late frames: {run.late} of {ladder.frames}. Mean
          bitrate {mb(run.meanRateBps)} megabits a second, {mb(meanBad)} while the path is narrow.
        </desc>
        <path className="ladder-capacity" d={capacityPath(ladder.capacity, ladder.frames, BOX)} />
        {Y_TICKS.map((t) => (
          <g key={t}>
            <line className="ladder-tick" x1={BOX.x0 - 4} x2={BOX.x0} y1={yOf(t, BOX)} y2={yOf(t, BOX)} />
            <text className="ladder-label" x={BOX.x0 - 7} y={yOf(t, BOX) + 3.5} textAnchor="end">
              {t / 1e6}
            </text>
          </g>
        ))}
        <text className="ladder-label" x={BOX.x0 - 40} y={BOX.y0 + 2} textAnchor="start">
          Mbit/s
        </text>
        <path className="ladder-rate" d={ratePath(run.changes, ladder.frames, BOX)} />
        <line className="ladder-axis" x1={BOX.x0} x2={BOX.x1} y1={BOX.y1} y2={BOX.y1} />
        {runs.map((r) => (
          <rect
            key={r.first}
            className="ladder-late"
            x={xOf(r.first, ladder.frames, BOX)}
            y={LATE_Y}
            width={Math.max(1.5, xOf(r.first + r.count, ladder.frames, BOX) - xOf(r.first, ladder.frames, BOX))}
            height={LATE_H}
          />
        ))}
        <text className="ladder-label" x={BOX.x0 - 7} y={LATE_Y + 8.5} textAnchor="end">
          late
        </text>
        {Array.from({ length: seconds + 1 }, (_, i) => (
          <text
            key={i}
            className="ladder-label"
            x={xOf(i * data.fps, ladder.frames, BOX)}
            y={203}
            textAnchor={i === 0 ? "start" : i === seconds ? "end" : "middle"}
          >
            {i} s
          </text>
        ))}
      </svg>
      <p className="ladder-key">
        Shaded: what the path carries ({mb(data.path.capacityGoodBps)} Mbit/s, then{" "}
        {mb(data.path.capacityBadBps)} for five seconds, then {mb(data.path.capacityGoodBps)} again;
        the scale stops at 50). Line: the stream’s bitrate. Marks under the axis: late frames.
        Jitter is off in this run.
      </p>
      <p className="ratecontrol-summary">
        <strong>{summary}</strong> The trace’s fixed reaction costs {data.twinToday.late} late
        frames on the same drop and stays at 18 Mbit/s; it is this controller with a feedback lag
        of {ms(data.twinToday.equivalentLagUs)}.
      </p>
      <p className="ratecontrol-bound">
        {bound > 0
          ? `A step may overshoot the path by up to ${pct(bound)}% with no late frame: the ` +
            `${ms(data.slackUs)} slack less the ${ms(thresholdUs)} threshold, over ${lag} + 2 frames. ` +
            `The bounded climb takes ${c.marginPct}% of that, ${pct(step)}% a step. ` +
            (covered
              ? `The share proved safe at these settings is ${Math.floor(proved * 100)}%, so every step is covered.`
              : `The share proved safe at these settings is only ${Math.floor(proved * 100)}%, so ` +
                `${c.marginPct}% is not covered and the climb can make late frames here.`)
          : `A threshold at the ${ms(data.slackUs)} slack leaves no room to climb: the bound is zero, ` +
            "and the bounded climb never steps."}
      </p>

      <h3>The drop from 42 onto 24 Mbit/s</h3>
      <table className="ratecontrol-table">
        <thead>
          <tr>
            <th>Detect over</th>
            <th>Back off to</th>
            <th>Late frames</th>
            <th>Longest wait</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td colSpan={2}>Trace today: react after {data.twinToday.reactionFrames} frames</td>
            <td>{data.twinToday.late}</td>
            <td>{ms(data.twinToday.peakUs)}</td>
          </tr>
          {data.onset.map((r) => (
            <tr key={`${r.thresholdUs}-${r.backoffPct}`}>
              <td>{ms(r.thresholdUs)}</td>
              <td>
                {r.backoffPct}%, {mb(r.newRateBps)} Mbit/s
              </td>
              <td>
                {r.late} ({r.lateRising} rising, {r.lateDraining} draining)
              </td>
              <td>{ms(r.peakUs)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Ten seconds on a path that stays at 24 Mbit/s</h3>
      <table className="ratecontrol-table">
        <thead>
          <tr>
            <th>Way back up</th>
            <th>Late frames at a lag of 20, 30, 40 ms</th>
            <th>Mean bitrate at 20 ms</th>
          </tr>
        </thead>
        <tbody>
          {data.policies.map((p) => (
            <tr key={p.id} data-policy={p.id}>
              <td>{p.name}</td>
              <td>
                {[20_000, 30_000, 40_000].map((l) => climbAt(p.id, l)?.late ?? "—").join(" / ")}
              </td>
              <td>{mb(climbAt(p.id, 20_000)?.meanRateBps ?? 0)} Mbit/s</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Checked from every start rate at lags of 10 to 40 ms and capacities of 18 to 100 Mbit/s
        ({sweepBound.cases} runs, jitter off): the bounded climb makes {sweepBound.late} late frames.
        With the bound taken as slack over lag, without the two frames, the same climb makes{" "}
        {sweepSpec.late}.
      </p>

      <h3>False alarms on an idle queue, by threshold</h3>
      <table className="ratecontrol-table">
        <thead>
          <tr>
            <th>Threshold</th>
            <th>Gaussian jitter, 2 ms</th>
            <th>Exponential tail, 2 ms mean</th>
            <th>Exponential, three reports in a row</th>
          </tr>
        </thead>
        <tbody>
          {data.falseAlarms.map((r) => (
            <tr key={r.thresholdUs}>
              <td>{ms(r.thresholdUs)}</td>
              <td>{oneIn(r.gaussianPerSecond)}</td>
              <td>{oneIn(r.exponentialPerSecond)}</td>
              <td>{oneIn(r.exponentialThreeInARowPerSecond)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Both jitter figures are estimates. The network-path picker above reads the same 2 ms as
        the mean of an exponential tail; on that reading one report over 8 ms is not evidence of
        a drop, and a controller would need several in a row, which adds their frames to the lag.
      </p>
      {chosen && (
        <p>
          On a seeded path that is good for {data.path.meanGoodS} s and bad for {data.path.meanBadS} s
          on average, with jitter on, the default settings give {chosen.latePerMinute} late frames
          a minute at {mb(chosen.meanRateBps)} Mbit/s over {data.path.seconds} s. Jumping back on a
          timer costs about {data.probe.costPerSpell.toFixed(0)} late-frame equivalents a bad spell
          at its best period of {data.probe.periodS.toFixed(2)} s, against about{" "}
          {data.probe.climbCostPerSpell.toFixed(0)} for the climb, if a second at 18 Mbit/s is
          counted as {data.probe.weight} late frames. That weight is a choice.
        </p>
      )}
      <p>{data.basis}</p>
      <p>
        {data.sources.map((s, i) => (
          <span key={s.url}>
            {i > 0 ? "; " : "Source: "}
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </span>
        ))}
      </p>
    </section>
  );
}
