import type { Explain, SimState, Summary } from "../types";
import { countdown, fastPct } from "../upsGlyph";
import { CountdownChart, PackGlyph } from "./UpsDrawings";

// The UPS panel — home of the hero instrument: predicted runtime (what
// the front panel believes) beside actual runtime (what the faded
// battery can deliver), with the gap badged whenever they disagree.

// The engine caps runtime at 9999 min when there is no load to divide by.
// An exhausted pack reads 0.0 min (never "infinite" on a dead battery); a
// charged pack with nothing drawing from it has no runtime to quote.
function fmtMin(m: number, s: SimState): string {
  if (!s.rackPowered || s.batteryWhRemaining <= 0) return "0.0 min";
  if (m >= 9999) return "— (no load)";
  return `${m.toFixed(1)} min`;
}

export function UpsPanel({
  state,
  summary,
  trace,
  cursor,
  nameplateWh,
  explains,
  explainOn,
  onUtilityFail,
  onUtilityRestore,
  onSelfTest,
}: {
  state: SimState | null;
  summary: Summary | null;
  trace: SimState[];
  cursor: number;
  nameplateWh: number; // from the scenario's config: the pack's outline
  explains: Explain[];
  explainOn: boolean;
  onUtilityFail: () => void;
  onUtilityRestore: () => void;
  onSelfTest: () => void;
}) {
  const s = state;
  const gapPct =
    s && s.predictedRuntimeMin > 0 && s.predictedRuntimeMin < 9999
      ? (1 - s.actualRuntimeMin / s.predictedRuntimeMin) * 100
      : 0;
  const ex = (id: string) => explains.find((e) => e.id === id);
  // DCI-095: the two drawings. The chart hides when there is no runtime to
  // draw (a pack with no load) and no outage in progress.
  const cd = trace.length > 0 ? countdown(trace, cursor) : null;
  const chartOn = !!cd && (cd.started || cd.ticks !== null);
  const fast = cd ? fastPct(cd.ratio) : null;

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
      <h2>UPS &amp; battery</h2>
      {s?.feeds && (
        <div className="mini">
          The UPS backs PDU A only. The runtimes below are for PDU A&apos;s load
          now; in an outage PDU B goes dead and its two-cord servers move here.
        </div>
      )}
      {s && !s.utilityOn && s.rackPowered && (
        <div className="mini rule-error">
          ■ ON BATTERY — utility is down
        </div>
      )}
      {s && !s.rackPowered && (
        <div className="mini rule-error">■ RACK DARK — battery exhausted</div>
      )}
      <div className="stat">
        <span>charge</span>
        <span>{s ? `${s.chargePct.toFixed(0)}% · ${s.batteryWhRemaining.toFixed(0)} Wh` : "—"}</span>
      </div>
      {s && summary && (
        <PackGlyph
          nameplateWh={nameplateWh}
          capacityFraction={summary.batteryCapacityFraction}
          chargePct={s.chargePct}
          whRemaining={s.batteryWhRemaining}
          selfTested={s.selfTested}
        />
      )}
      <div className="runtime-pair">
        <div className="runtime-box">
          <div className="mini">predicted (front panel)</div>
          <div className="runtime-num">
            {s ? fmtMin(s.predictedRuntimeMin, s) : "—"}
          </div>
          <div className="mini">
            {s?.selfTested ? "corrected by self-test" : "from nameplate Wh"}
          </div>
        </div>
        <div className="runtime-box">
          <div className="mini">actual (faded battery)</div>
          <div className="runtime-num">
            {s ? fmtMin(s.actualRuntimeMin, s) : "—"}
          </div>
          <div className="mini">
            {summary
              ? `pack at ${(summary.batteryCapacityFraction * 100).toFixed(0)}% of nameplate`
              : ""}
          </div>
        </div>
      </div>
      {chartOn && cd && (
        <>
          <CountdownChart c={cd} />
          <div className="mini ups-countdown-caption">
            {!cd.started
              ? "No outage yet. The two marks are the runtimes an outage would start from."
              : fast !== null && cd.ratio !== null
                ? `The panel's clock runs ${cd.ratio.toFixed(2)}× fast: it loses ${cd.ratio.toFixed(2)} minutes for each minute that passes, and both clocks reach zero together.`
                : s?.selfTested
                  ? "The two clocks agree: the self-test measured the pack."
                  : "The two clocks agree."}
          </div>
        </>
      )}
      {gapPct > 2 && (
        <div className="mini rule-warning">
          {chartOn && fast !== null
            ? `▲ The panel's clock runs ${fast}% fast. It has never measured this battery.`
            : `▲ The panel overpromises by ${gapPct.toFixed(0)}%. It has never measured this battery.`}
        </div>
      )}
      <Info
        id="runtime"
        live={
          s
            ? `${fmtMin(s.actualRuntimeMin, s)} = ${s.batteryWhRemaining.toFixed(0)} Wh × 0.93 ÷ ${s.pduInputW.toFixed(0)} W`
            : ""
        }
      />
      <Info
        id="fade"
        live={
          summary
            ? `capacity fraction = ${(summary.batteryCapacityFraction * 100).toFixed(0)}%`
            : ""
        }
      />
      {s?.cellVoltage !== undefined && (
        <div className="stat">
          <span>cell</span>
          <span>{`${s.cellVoltage.toFixed(2)} V · ${s.batteryCurrentA?.toFixed(1)} A · available ${s.availableChargePct?.toFixed(0)}% · bound ${s.boundChargePct?.toFixed(0)}% · max ${s.maxPowerW?.toFixed(0)} W`}</span>
        </div>
      )}
      {s?.generatorState && (
        <div className="stat">
          <span>generator</span>
          <span>{s.generatorState}{summary?.rideThroughMarginS !== undefined ? ` · margin ${summary.rideThroughMarginS.toFixed(0)} s` : ""}</span>
        </div>
      )}
      {s?.cellVoltage !== undefined && (
        <Info
          id="battery-kibam"
          live={summary?.runtimeKibamMin !== undefined
            ? `at the outage: linear ${summary.runtimeLinearMin?.toFixed(1)} min, this model ${summary.runtimeKibamMin.toFixed(1)} min`
            : `max power now ${s.maxPowerW?.toFixed(0)} W`}
        />
      )}
      <div className="stat">
        <span>wall (AC) input</span>
        <span>{s ? `${s.acInputW.toFixed(0)} W` : "—"}</span>
      </div>
      <Info
        id="wall-power"
        live={
          s && s.utilityOn
            ? `${s.acInputW.toFixed(0)} W = ${s.pduInputW.toFixed(0)} ÷ 0.98 + ${s.chargeDrawW.toFixed(0)} W charger`
            : s
              ? `battery ${s.batteryOutputW.toFixed(0)} W × 0.93 = ${s.pduInputW.toFixed(0)} W load`
              : ""
        }
      />
      <div className="stat">
        <span>battery output</span>
        <span>{s ? `${s.batteryOutputW.toFixed(0)} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>{s && !s.utilityOn ? "inverter loss" : "pass-through loss"}</span>
        <span>{s ? `${s.inverterLossW.toFixed(0)} W` : "—"}</span>
      </div>
      <div className="btnrow">
        <button onClick={onUtilityFail}>Utility fails now</button>
        <button onClick={onUtilityRestore}>Restore utility</button>
        <button onClick={onSelfTest}>Self-test now</button>
      </div>
    </div>
  );
}
