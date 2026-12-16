import type { EncryptedKnobs, ScenarioInfo, TraceState } from "../types";

const PHASE_LABEL: Record<string, string> = {
  attack: "data encrypted, schedule on",
  night: "nightly backup",
  full: "appliance full",
  held: "policy paused",
};

// The what-if knobs for the encrypted-backups scenario. The backend computes
// every trace; these only choose which one.
export function EncryptedControls({
  knobs,
  onChange,
}: {
  knobs: EncryptedKnobs;
  onChange: (next: EncryptedKnobs) => void;
}) {
  const sharePct = Math.round(knobs.encryptedShare * 100);
  return (
    <div className="an-panel">
      <h2>What if</h2>
      <label className="field">
        Estate encrypted: {sharePct}%
        <input
          type="range"
          aria-label="Estate encrypted, percent"
          min={5}
          max={100}
          step={5}
          value={sharePct}
          onChange={(e) =>
            onChange({ ...knobs, encryptedShare: Number(e.target.value) / 100 })
          }
        />
      </label>
      <label className="field" style={{ marginTop: 10 }}>
        Usable capacity (illustrative): {knobs.usableTb} TB
        <input
          type="range"
          aria-label="Usable capacity, terabytes"
          min={30}
          max={200}
          step={5}
          value={knobs.usableTb}
          onChange={(e) => onChange({ ...knobs, usableTb: Number(e.target.value) })}
        />
      </label>
      <label className="field" style={{ marginTop: 10 }}>
        Nights before the pause: {knobs.nights}
        <input
          type="range"
          aria-label="Nights before the pause"
          min={1}
          max={14}
          value={knobs.nights}
          onChange={(e) => onChange({ ...knobs, nights: Number(e.target.value) })}
        />
      </label>
      <label className="check-row">
        <input
          type="checkbox"
          checked={knobs.reEncrypt}
          onChange={(e) => onChange({ ...knobs, reEncrypt: e.target.checked })}
        />
        Encrypted again every night
      </label>
    </div>
  );
}

export function EncryptedCounters({
  state,
  stepIndex,
  stepCount,
  scenario,
}: {
  state: TraceState | null;
  stepIndex: number;
  stepCount: number;
  scenario: ScenarioInfo | null;
}) {
  // The trace from the previous scenario is on screen until this one arrives.
  const s = state?.fillsOnNight !== undefined ? state : null;
  const alert = (s?.alerts ?? []).length > 0;
  const rows: [string, string, string?][] = [
    ["phase", s ? PHASE_LABEL[s.phase] ?? s.phase : "—"],
    ["step", stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"],
    ["protected (logical)", s ? `${s.logicalTb} TB` : "—"],
    [
      "stored (physical)",
      s ? `${s.storedTb}/${s.capacityTb} TB` : "—",
      alert ? "stat-failed" : undefined,
    ],
    ["free", s ? `${s.freeTb} TB` : "—"],
    ["dedupe ratio", s ? `${s.ratio}:1` : "—"],
    ["ciphertext written", s ? `${s.encryptedTb} TB` : "—"],
    ["under Retention Lock", s ? `${s.lockedTb} TB` : "—"],
    ["full, if never paused", s ? `night ${s.fillsOnNight}` : "—"],
    ["affected policy", s ? (s.policyPaused ? "paused" : "running") : "—"],
    ["elapsed (illustrative)", s ? `t+${s.elapsedHours}h` : "—"],
  ];
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      {rows.map(([label, value, cls]) => (
        <div key={label} className="stat">
          <span>{label}</span>
          <span className={cls}>{value}</span>
        </div>
      ))}
      {(s?.alerts ?? []).map((a) => (
        <div key={a} className="mini an-alert" role="status">
          {a}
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
