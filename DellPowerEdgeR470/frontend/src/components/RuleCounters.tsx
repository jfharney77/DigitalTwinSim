import type { RulePhase, RuleState } from "../types";

const PHASE_LABEL: Record<RulePhase, string> = {
  default: "Dell's default",
  "two-cages": "two front cages",
  "350w": "350 W",
  ambient: "a warmer room",
  gaps: "where the tables stop",
};

const STATUS: Record<string, string> = {
  supported: "supported",
  not_supported: "not supported",
  unknown: "unknown",
};

const FAN: Record<string, string> = { std: "standard", "hpr-silver": "high-performance silver" };

// Every number here is a field of the trace step (backend/app/engine.py).
export function RuleCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: RuleState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const v = state?.verdict;
  return (
    <div className="an-panel">
      <h2>The build</h2>
      <div className="stat">
        <span>stage</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>processor</span>
        <span className="rule-cpu">{state ? `${state.cpu}, ${state.cores} ${state.cpuKind}-cores, ${state.tdpW} W` : ""}</span>
      </div>
      <div className="stat">
        <span>front cage</span>
        <span>{state?.cageLabel ?? ""}</span>
      </div>
      <div className="stat">
        <span>fans</span>
        <span>{state ? FAN[state.fan] : ""}</span>
      </div>
      <div className="stat">
        <span>heat sink</span>
        <span>{state?.heatsink ?? ""}</span>
      </div>
      <div className="stat">
        <span>room</span>
        <span>{state ? `${state.ambient} (${{ A2: 35, A3: 40, A4: 45 }[state.ambient]} °C)` : ""}</span>
      </div>
      <h2 style={{ marginTop: 12 }}>Dell&apos;s answer</h2>
      <div className="stat">
        <span>verdict</span>
        <span className={`rule-verdict rule-${v?.status ?? "none"}`}>{v ? STATUS[v.status] : ""}</span>
      </div>
      <div className="stat">
        <span>deciding rule</span>
        <span className="rule-rule">{v?.rule ?? ""}</span>
      </div>
      <div className="stat">
        <span>limit</span>
        <span>{v && v.limitW ? `${v.limitW} W` : "none read"}</span>
      </div>
      <div className="stat">
        <span>to spare</span>
        <span className="rule-headroom">
          {v && v.limitW ? (v.headroomW >= 0 ? `${v.headroomW} W` : `${-v.headroomW} W over`) : "n/a"}
        </span>
      </div>
      {v && (
        <div className="mini" style={{ marginTop: 6 }}>
          {v.reason} <em>({v.table})</em>
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every verdict is read from Dell&apos;s R470 manual: Table 2, Table 3,
        the notes under them, and the warm-room page, which was read through a
        summary. Where two of Dell&apos;s tables disagree, or a processor has no
        row, the answer is unknown.
      </div>
    </div>
  );
}
