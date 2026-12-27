import type { FatigueLedger, SimState, SolderSet } from "../types";

// The solder-wear card (MODEL.md section 2, DCI-028). Every number is read
// from the response: the ledger for the whole run and the prefix counter on
// the current tick. Comparative only, so the card never shows a lifetime.

const SETS: { id: SolderSet; label: string }[] = [
  { id: "sac305", label: "SAC lead-free (Pan et al. 2005)" },
  { id: "snpb", label: "Tin-lead (Norris and Landzberg 1969)" },
];

function fmt(v: number): string {
  if (v === 0) return "0";
  if (v >= 100) return v.toFixed(0);
  if (v >= 10) return v.toFixed(1);
  if (v >= 0.01) return v.toFixed(2);
  return v.toExponential(1);
}

export function SolderWear({
  state,
  ledger,
  ghostLedger,
  ghostName,
  solder,
  onSolder,
}: {
  state: SimState | null;
  ledger: FatigueLedger | null;
  ghostLedger: FatigueLedger | null;
  ghostName: string;
  solder: SolderSet;
  onSolder: (s: SolderSet) => void;
}) {
  const a = ledger?.wearRefCyclesPerDay ?? 0;
  const b = ghostLedger?.wearRefCyclesPerDay ?? 0;
  const top = Math.max(a, b, 1e-9);
  // A rack's trays are fed in parallel, so while every tray sees the same
  // water the hottest and coolest GPU wear alike; say why they match.
  const inlets = state?.seatInletC ?? [];
  const evenRack = inlets.length > 1
    && inlets.every((v) => v === inlets[0])
    && state?.gpuTempHotC === state?.gpuTempCoolC;
  const setName = SETS.find((x) => x.id === (ledger?.parameterSet ?? solder))?.label ?? solder;
  const ratio = ghostLedger && b > 0 && a > 0
    ? a >= b ? `${(a / b).toFixed(1)}× the wear of ${ghostName}` : `${(b / a).toFixed(1)}× less wear than ${ghostName}`
    : null;

  return (
    <div className="an-panel solder-wear">
      <h2>Solder wear</h2>
      <div className="stat">
        <span title="Damage per day of this run, in reference cycles: one 45 K swing to an 85 °C peak, once a day">
          wear per day
        </span>
        <span className="solder-wear-value">{ledger ? `${fmt(a)} reference cycles` : "—"}</span>
      </div>
      <div className="stat">
        <span title="Full cycles plus half the half cycles, counted on the hottest GPU after the cold-start warm-up">
          swings counted
        </span>
        <span>{ledger ? ledger.fullCycles.toFixed(1) : "—"}</span>
      </div>
      <div className="stat">
        <span>largest swing</span>
        <span>{ledger ? `${ledger.maxRangeK.toFixed(1)} K` : "—"}</span>
      </div>
      <div className="stat">
        <span title="Damage of the cycles closed so far, then of the swing still open">so far, closed + open</span>
        <span>
          {state && ledger
            ? `${fmt(state.fatigueClosedRef)} + ${fmt(state.fatigueOpenRef)}`
            : "—"}
        </span>
      </div>
      {ghostLedger && (
        <div className="solder-bars" role="img"
          aria-label={`Wear per day: this run ${fmt(a)}, ${ghostName} ${fmt(b)} reference cycles.`}>
          <div className="solder-bar-row">
            <span className="solder-bar-label">A · this run</span>
            <span className="solder-bar-track">
              <span className="solder-bar solder-bar-a" style={{ width: `${(100 * a) / top}%` }} />
            </span>
            <span className="solder-bar-num">{fmt(a)}</span>
          </div>
          <div className="solder-bar-row">
            <span className="solder-bar-label">B · {ghostName}</span>
            <span className="solder-bar-track">
              <span className="solder-bar solder-bar-b" style={{ width: `${(100 * b) / top}%` }} />
            </span>
            <span className="solder-bar-num">{fmt(b)}</span>
          </div>
          {ratio && <div className="mini">{ratio}</div>}
        </div>
      )}
      {evenRack && (
        <div className="mini solder-even">
          Every tray is fed the same supply water, so the hottest and coolest
          GPU see the same swings.
        </div>
      )}
      <label className="field">
        Solder parameters
        <select
          className="solder-set"
          value={solder}
          onChange={(e) => onSolder(e.target.value as SolderSet)}
        >
          {SETS.map((x) => (
            <option key={x.id} value={x.id}>{x.label}</option>
          ))}
        </select>
      </label>
      <div className="mini" style={{ marginTop: 6 }}>
        Using {setName}. Solder-joint wear only, and comparative: it ranks runs
        against each other and is not a lifetime. It counts the junction
        temperature, which swings more than the joint does.
      </div>
    </div>
  );
}
