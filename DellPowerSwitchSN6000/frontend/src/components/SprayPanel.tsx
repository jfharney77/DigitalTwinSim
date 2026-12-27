import type { SprayResponse, SprayStep } from "../types";
import {
  T_MAX_US,
  T_MIN_US,
  curveKey,
  curvePoints,
  dominantLabel,
  percentLabel,
  pickCase,
  polyline,
  tailPoints,
  usLabel,
  xLog,
  yLogP,
} from "../spray";
import type { CurveKey, SprayChoice } from "../spray";

// The reorder wait (DCI-293): what this step's loads make the receiver's
// timeout, and what that timeout costs when a frame is really lost. The
// model is the backend's; every NIC value here is a choice the reader makes.

const W = 200;
const H = 72;

const TIMEOUT_LABEL: Record<SprayChoice["timeout"], string> = {
  none: "None (the trace's assumption)",
  auto: "Best for this step",
  fixed: "One setting, sized for the congestion step",
};

function linkName(id: string | null): string {
  if (!id) return "";
  const m = id.match(/leaf-l(\d+):spine-s(\d+)/);
  return m ? `spine ${m[2]}` : id;
}

function pauseLabel(us: number, maxUs: number): string {
  if (us === 0) return "No pause";
  return us === maxUs ? `${us.toFixed(1)} µs, the longest one frame can ask` : `${us} µs`;
}

const TICKS_US = [0.1, 1, 10];
const CURVES: { key: CurveKey; label: string }[] = [
  { key: "gbn", label: "go-back-N" },
  { key: "sr244", label: "selective, 244" },
  { key: "sr512", label: "selective, 512" },
  { key: "sr1024", label: "selective, 1,024" },
];

function Axis({ markUs }: { markUs: number }) {
  return (
    <>
      <line x1={0} y1={H} x2={W} y2={H} stroke="var(--dell-border)" strokeWidth={1} />
      {TICKS_US.map((t) => (
        <g key={t}>
          <line x1={xLog(t, W)} y1={H} x2={xLog(t, W)} y2={H + 3} stroke="var(--dell-border)" />
          <text x={xLog(t, W)} y={H + 12} textAnchor="middle" fontSize={10} fill="var(--dell-text)">
            {t}
          </text>
        </g>
      ))}
      {markUs >= T_MIN_US && markUs <= T_MAX_US && (
        <line
          className="spray-mark"
          x1={xLog(markUs, W)}
          y1={0}
          x2={xLog(markUs, W)}
          y2={H}
          stroke="var(--dell-blue)"
          strokeWidth={1.5}
        />
      )}
    </>
  );
}

function TailChart({ step, choice, markUs }: { step: SprayStep; choice: SprayChoice; markUs: number }) {
  const target = yLogP(1e-5, H);
  return (
    <svg
      className="spray-chart spray-tail"
      viewBox={`-2 -4 ${W + 4} ${H + 20}`}
      role="img"
      aria-label={`Share of frames later than a given wait, on a log scale. The 1 in 100,000 line is crossed at ${usLabel(
        step.skew.find((r) => r.pauseUs === choice.pauseUs)?.strictUs,
      )}; the wait in use is ${usLabel(markUs)}.`}
    >
      <line x1={0} y1={target} x2={W} y2={target} stroke="var(--dell-border)" strokeDasharray="4 3" />
      <polyline
        points={polyline(tailPoints(step, choice.pauseUs, W, H))}
        fill="none"
        stroke="var(--dell-text)"
        strokeWidth={1.5}
      />
      <Axis markUs={markUs} />
    </svg>
  );
}

function GoodputChart({ step, choice, markUs }: { step: SprayStep; choice: SprayChoice; markUs: number }) {
  const current = curveKey(choice);
  return (
    <svg
      className="spray-chart spray-goodput-chart"
      viewBox={`-2 -14 ${W + 4} ${H + 30}`}
      role="img"
      aria-label={`Share of the link kept against the reorder wait, for go-back-N and for selective repeat at three window caps. The chosen policy is drawn heavier; the wait in use is ${usLabel(markUs)}.`}
    >
      {[0.5, 1].map((g) => (
        <g key={g}>
          <line x1={0} y1={(1 - g) * H} x2={W} y2={(1 - g) * H} stroke="var(--dell-border)" strokeDasharray="4 3" />
          <text x={2} y={g === 1 ? -3 : (1 - g) * H + 11} fontSize={10} fill="var(--dell-text)">
            {g * 100}%
          </text>
        </g>
      ))}
      {CURVES.map((c) => (
        <polyline
          key={c.key}
          points={polyline(curvePoints(step, c.key, W, H))}
          fill="none"
          stroke={c.key === current ? "var(--dell-text)" : "var(--dell-muted)"}
          strokeWidth={c.key === current ? 2 : 0.8}
          strokeDasharray={c.key === "gbn" ? undefined : c.key === current ? undefined : "3 2"}
        />
      ))}
      <Axis markUs={markUs} />
    </svg>
  );
}

export function SprayPanel({
  data,
  stepIndex,
  choice,
  onChoice,
}: {
  data: SprayResponse;
  stepIndex: number;
  choice: SprayChoice;
  onChoice: (c: SprayChoice) => void;
}) {
  const step = data.steps[stepIndex];
  const picked = pickCase(step, choice);
  const skew = step?.skew.find((r) => r.pauseUs === choice.pauseUs) ?? step?.skew[0];
  const lossy = !!step && step.curve.length > 0;
  return (
    <section className="an-panel spray-panel">
      <h2>Reorder wait</h2>
      <p className="an-desc">{data.intro}</p>
      {!step || !step.sprayed || !picked || !skew ? (
        <p className="mini spray-idle">{step?.reason ?? "No step selected."}</p>
      ) : (
        <>
          <div className="stat">
            <span>paths into rack 2</span>
            <span>
              {step.slowLoadPercent}% via {linkName(step.slowLink)}, {step.fastLoadPercent}% via{" "}
              {linkName(step.fastLink)}
            </span>
          </div>
          <div className="stat">
            <span>wait that leaves 1 frame in 1,000 late</span>
            <span>{usLabel(skew.looseUs)}</span>
          </div>
          <div className="stat">
            <span>wait that leaves 1 in 100,000 late</span>
            <span className="spray-strict">{usLabel(skew.strictUs)}</span>
          </div>
          <TailChart step={step} choice={choice} markUs={picked.timeoutUs} />
          <p className="mini">
            Share of frames later than a wait, both on log scales (wait in µs). The dashed
            line is 1 frame in 100,000; the upright line is the wait in use.
          </p>

          <div className="spray-controls">
            <div className="spray-policy" role="group" aria-label="Loss recovery">
              <button
                className={choice.policy === "gbn" ? "primary" : undefined}
                aria-pressed={choice.policy === "gbn"}
                onClick={() => onChoice({ ...choice, policy: "gbn" })}
              >
                Go-back-N
              </button>
              <button
                className={choice.policy === "sr" ? "primary" : undefined}
                aria-pressed={choice.policy === "sr"}
                onClick={() => onChoice({ ...choice, policy: "sr" })}
              >
                Selective repeat
              </button>
            </div>
            <label>
              <span>Reorder wait</span>
              <select
                className="spray-timeout"
                value={choice.timeout}
                onChange={(e) =>
                  onChoice({ ...choice, timeout: e.target.value as SprayChoice["timeout"] })
                }
              >
                {(Object.keys(TIMEOUT_LABEL) as SprayChoice["timeout"][]).map((k) => (
                  <option key={k} value={k}>
                    {TIMEOUT_LABEL[k]}
                  </option>
                ))}
              </select>
            </label>
            {choice.policy === "sr" && (
              <label>
                <span>Window cap (estimate)</span>
                <select
                  value={choice.windowMax}
                  onChange={(e) => onChoice({ ...choice, windowMax: Number(e.target.value) })}
                >
                  {data.windowCaps.map((w) => (
                    <option key={w} value={w}>
                      {w.toLocaleString()} frames
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              <span>PFC pause length (estimate)</span>
              <select
                value={choice.pauseUs}
                onChange={(e) => onChoice({ ...choice, pauseUs: Number(e.target.value) })}
              >
                {data.pausesUs.map((p) => (
                  <option key={p} value={p}>
                    {pauseLabel(p, data.maxPauseUs)}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="stat">
            <span>reorder wait in use</span>
            <span className="spray-timeout-value">{usLabel(picked.timeoutUs)}</span>
          </div>
          <div className="stat">
            <span>late frames resent for nothing</span>
            <span>
              {picked.spuriousRetxPerSec === null
                ? "not counted with no wait"
                : `${picked.spuriousRetxPerSec.toLocaleString()} /s`}
            </span>
          </div>
          <div className="stat">
            <span>share of the link kept</span>
            <span className={`spray-goodput${picked.goodputAll < 0.9 ? " stat-bad" : ""}`}>
              {percentLabel(picked.goodputAll)}
            </span>
          </div>
          <div className="stat">
            <span>fabric throughput at this choice</span>
            <span>
              {picked.fabricTbps} Tb/s
              {picked.collectiveMs > 0 ? `, all-reduce ${picked.collectiveMs} ms` : ""}
            </span>
          </div>
          {picked.windowNeeded !== null && (
            <div className="stat">
              <span>window the wait needs</span>
              <span className={picked.windowNeeded > choice.windowMax ? "stat-bad" : undefined}>
                {picked.windowNeeded.toLocaleString()} frames, a {picked.bitmapBytes}-byte bitmap
              </span>
            </div>
          )}
          {lossy && (
            <>
              <div className="stat">
                <span>a {data.messageFrames}-frame message loses</span>
                <span>
                  {usLabel(picked.bandwidthUs)} resending, {usLabel(picked.recoveryUs)} waiting
                </span>
              </div>
              <div className="stat">
                <span>what the loss costs most</span>
                <span className="spray-dominant">{dominantLabel(picked)}</span>
              </div>
              <GoodputChart step={step} choice={choice} markUs={picked.timeoutUs} />
              <p className="mini">
                Share of the link kept against the wait (µs, log scale), late and lost frames both charged.
                Heavier line: the policy chosen. Dashed: selective repeat at the other window
                caps.
              </p>
            </>
          )}
        </>
      )}
      <p className="mini spray-note">{data.estimateNote}</p>
    </section>
  );
}
