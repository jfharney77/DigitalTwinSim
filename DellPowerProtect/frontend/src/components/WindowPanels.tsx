import type { ScenarioInfo, TraceState, WindowKnobs } from "../types";
import { fmtOpen, fmtTb } from "../windowText";

const PHASE_LABEL: Record<string, string> = {
  ready: "vault empty",
  seed: "gap open: first copy",
  sealed: "gap closed, copy locked",
  daily: "gap open: daily sync",
  steady: "gap closed",
  normal: "gap open: daily sync",
  change: "large change in production",
  sync: "gap open: the large sync",
  catchup: "gap open: catching up",
  settled: "gap closed",
  behind: "gap closed, vault behind",
};

// Dell's reference architecture recommends 10 Gb/s and supports up to 25.
const LINKS = [10, 25];

// The what-if knobs for the replication-window scenarios. The backend
// computes every trace; these only choose which one.
export function WindowControls({
  knobs,
  showOverrun,
  onChange,
}: {
  knobs: WindowKnobs;
  showOverrun: boolean;
  onChange: (next: WindowKnobs) => void;
}) {
  return (
    <div className="an-panel">
      <h2>What if</h2>
      <label className="field">
        Replication link
        <select
          aria-label="Replication link"
          value={knobs.linkGbps}
          onChange={(e) => onChange({ ...knobs, linkGbps: Number(e.target.value) })}
        >
          {LINKS.map((g) => (
            <option key={g} value={g}>
              {g} Gb/s
            </option>
          ))}
        </select>
      </label>
      <div className="mini" style={{ marginTop: 6 }}>
        Dell recommends 10 Gb/s for this link and supports up to 25 Gb/s.
      </div>
      {showOverrun && (
        <label className="field" style={{ marginTop: 10 }}>
          A sync that does not fit the window
          <select
            aria-label="A sync that does not fit the window"
            value={knobs.onOverrun}
            onChange={(e) =>
              onChange({ ...knobs, onOverrun: e.target.value === "stop" ? "stop" : "extend" })
            }
          >
            <option value="extend">Runs to the end</option>
            <option value="stop">Is stopped when the window ends</option>
          </select>
        </label>
      )}
    </div>
  );
}

export function WindowCounters({
  state,
  trace,
  stepIndex,
  stepCount,
  scenario,
}: {
  state: TraceState | null;
  trace: TraceState[];
  stepIndex: number;
  stepCount: number;
  scenario: ScenarioInfo | null;
}) {
  // The trace from the previous scenario is on screen until this one arrives.
  const s = state?.gapOpenHours !== undefined ? state : null;
  const gapOpen = s !== null && s.activeRegions.includes("gap");
  const synced = s !== null && (s.uniqueTbSent ?? 0) > 0;
  const seed = trace.find((t) => t.phase === "seed");
  const daily = trace.find((t) => t.phase === "daily");
  const rows: [string, string, string?][] = [
    ["phase", s ? PHASE_LABEL[s.phase] ?? s.phase : "—"],
    ["step", stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"],
    ["air gap", s ? (gapOpen ? "OPEN" : "closed") : "—"],
    [
      "gap open, latest sync",
      synced ? fmtOpen(s!.gapOpenHours!) + (s!.syncStopped ? " (stopped at the window)" : "") : "—",
    ],
    ["share of that day", synced ? `${s!.exposurePct}%` : "—"],
    ["crossed in it", synced ? fmtTb(s!.uniqueTbSent!) : "—"],
    ["held in the vault", s ? fmtTb(s.vaultTb!) : "—"],
    [
      "waiting to cross",
      s ? fmtTb(s.waitingTb!) : "—",
      s?.syncStopped && gapOpen ? "stat-failed" : undefined,
    ],
    ["stored on production", s ? `${s.storedTb} TB` : "—"],
    ["elapsed (illustrative)", s ? `t+${s.elapsedHours}h` : "—"],
  ];
  const inputs: [string, string][] = s
    ? [
        ["link", `${s.linkGbps} Gb/s`],
        ["carrying data (estimate)", `${Math.round(s.eta! * 100)}%`],
        ["setup (estimate)", `${s.setupMin} min`],
        ["window (estimate)", fmtOpen(s.windowH!)],
        ["one window carries", fmtTb(s.windowCarriesTb!)],
      ]
    : [];
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      {seed && daily && (
        <p className="an-desc window-headline">
          Gap open {fmtOpen(seed.gapOpenHours!)} for the first copy, then{" "}
          {fmtOpen(daily.gapOpenHours!)} a day.
        </p>
      )}
      {rows.map(([label, value, cls]) => (
        <div key={label} className="stat">
          <span>{label}</span>
          <span className={cls}>{value}</span>
        </div>
      ))}
      {inputs.length > 0 && <h2 style={{ marginTop: 14 }}>Inputs</h2>}
      {inputs.map(([label, value]) => (
        <div key={label} className="stat">
          <span>{label}</span>
          <span>{value}</span>
        </div>
      ))}
      <div className="mini" style={{ marginTop: 8 }}>
        {scenario?.countersNote}
      </div>
      {scenario && scenario.sources.length > 0 && (
        <div className="an-sources" style={{ marginTop: 8 }}>
          {scenario.sources.map((src) => (
            <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
              {src.label}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
