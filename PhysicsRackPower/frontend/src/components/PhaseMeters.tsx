import type { Explain, Phase, SimState } from "../types";
import { PhasorRose } from "./PhasorRose";
import { PHASE_COLOR } from "./RackView";

// The three phase-balance bar meters with the 80% continuous-load line
// drawn — the panel an electrician would check before adding one more
// server to the convenient outlet.

function Meter({
  phase,
  watts,
  amps,
  pct,
  tripped,
}: {
  phase: Phase;
  watts: number;
  amps: number;
  pct: number;
  tripped: boolean;
}) {
  const fillPct = Math.min(100, pct);
  const color = tripped
    ? "#c8281e"
    : pct > 100
      ? "#c8281e"
      : pct > 80
        ? "#e8c33d"
        : PHASE_COLOR[phase];
  return (
    <div className="phase-meter">
      <div className="mini strip-title">
        <span className="tw-swatch" style={{ ["--tw-swatch" as string]: PHASE_COLOR[phase] }}>Phase {phase}</span>
        <span>
          {tripped
            ? "TRIPPED"
            : `${watts.toFixed(0)} W · ${amps.toFixed(1)} A · ${pct.toFixed(0)}%`}
        </span>
      </div>
      <div className="phase-bar">
        <div
          className="phase-fill"
          style={{ width: `${fillPct}%`, background: color }}
        />
        <div className="phase-80-line" title="80% continuous-load rule" />
      </div>
    </div>
  );
}

export function PhaseMeters({
  state,
  explains,
  explainOn,
  breakerAmps,
}: {
  state: SimState | null;
  explains: Explain[];
  explainOn: boolean;
  breakerAmps?: number; // from the scenario: the rose's outer ring
}) {
  const s = state;
  const tripped = new Set(s?.trippedPhases ?? []);
  const ex = (id: string) => explains.find((e) => e.id === id);
  // An older response carries no neutralAmps: bars as before, no rose.
  const neutral = s?.neutralAmps;

  const Info = ({ id, live }: { id: string; live: string }) => {
    const e = ex(id);
    if (!explainOn || !e || !s) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div className="explain-live">{live}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  return (
    <div className="an-panel">
      <h2>Phase balance</h2>
      <div className="phase-balance-row">
      <div className="phase-bars">
      <Meter
        phase="A" watts={s?.phaseAW ?? 0} amps={s?.phaseAAmps ?? 0}
        pct={s?.phaseAPct ?? 0} tripped={tripped.has("A")}
      />
      <Meter
        phase="B" watts={s?.phaseBW ?? 0} amps={s?.phaseBAmps ?? 0}
        pct={s?.phaseBPct ?? 0} tripped={tripped.has("B")}
      />
      <Meter
        phase="C" watts={s?.phaseCW ?? 0} amps={s?.phaseCAmps ?? 0}
        pct={s?.phaseCPct ?? 0} tripped={tripped.has("C")}
      />
      </div>
      {s && neutral !== undefined && (
        <PhasorRose
          amps={{ A: s.phaseAAmps, B: s.phaseBAmps, C: s.phaseCAmps }}
          neutralAmps={neutral}
          tripped={tripped}
          breakerAmps={breakerAmps}
        />
      )}
      </div>
      <div className="stat">
        <span>imbalance</span>
        <span>{s ? `${s.imbalancePct.toFixed(0)}%` : "—"}</span>
      </div>
      {s && neutral !== undefined && (
        <div className="stat neutral-stat">
          <span>neutral</span>
          <span>{neutral.toFixed(1)} A</span>
        </div>
      )}
      {s?.neutralRmsAmps !== undefined && (
        <div className="stat">
          <span>neutral with harmonics</span>
          <span>{`${s.neutralRmsAmps.toFixed(2)} A RMS · ${s.neutralTriplenAmps?.toFixed(2)} A triplen · THD ${s.thdPct?.toFixed(1)}%`}</span>
        </div>
      )}
      {s?.breakerTheta &&
        (["A", "B", "C"] as Phase[]).map((p) => {
          const eta = s.tripEtaS?.[p];
          return (
            <div className="stat" key={p}>
              <span>breaker {p}</span>
              <span>{`${(100 * s.breakerTheta![p]).toFixed(0)}% of trip · ${
                eta == null ? "holds" : `trips in ${eta.toFixed(0)} s`
              } · 60 s mean ${s.meanAmps60s?.[p].toFixed(1)} A, RMS ${s.rmsAmps60s?.[p].toFixed(1)} A`}</span>
            </div>
          );
        })}
      {s?.neutralRmsAmps !== undefined && (
        <Info
          id="harmonics"
          live={`fundamental ${neutral?.toFixed(2)} A → ${s.neutralRmsAmps.toFixed(2)} A RMS`}
        />
      )}
      {s?.breakerTheta && (
        <Info
          id="breaker-thermal"
          live={`phase A at ${(100 * s.breakerTheta.A).toFixed(0)}% of its trip line`}
        />
      )}
      <Info
        id="imbalance"
        live={
          s
            ? `max dev of ${[s.phaseAW, s.phaseBW, s.phaseCW]
                .map((w) => w.toFixed(0))
                .join(" / ")} W from avg → ${s.imbalancePct.toFixed(0)}%`
            : ""
        }
      />
      {neutral !== undefined && (
        <Info
          id="neutral-current"
          live={
            s
              ? `phases ${[s.phaseAAmps, s.phaseBAmps, s.phaseCAmps]
                  .map((i) => i.toFixed(1))
                  .join(" / ")} A, 120° apart → ${neutral.toFixed(1)} A in the neutral`
              : ""
          }
        />
      )}
      <Info
        id="phase-current"
        live={
          s
            ? `${s.phaseAAmps.toFixed(1)} A = ${s.phaseAW.toFixed(0)} W ÷ (230 V × 0.98)`
            : ""
        }
      />
      <Info
        id="breaker-trip"
        live={
          s
            ? `worst phase at ${Math.max(s.phaseAPct, s.phaseBPct, s.phaseCPct).toFixed(0)}% of rating`
            : ""
        }
      />
      {s && neutral !== undefined && (
        <div className="mini">
          The arrows are the three phase currents, 120° apart, laid tip to
          tail. The red arrow that closes the gap is the current in the
          shared neutral wire. The dashed triangle is the same total shared
          equally. No breaker watches the neutral in this model.
        </div>
      )}
      <div className="mini">
        The notch on every bar is the 80% continuous-load line. Yellow past
        the notch, red past the rating — and past the rating the breaker's
        thermal curve is already counting.
      </div>
    </div>
  );
}
