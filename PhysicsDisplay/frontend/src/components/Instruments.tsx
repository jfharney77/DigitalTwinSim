import type { Explain, SimState, Summary } from "../types";

// The readout panel: wall power, the component split, heat vs delivery,
// and the lifetime-carbon bar. Explain mode substitutes live values into
// each equation, the R760Thermal pattern.

const fmtRatio = (n: number) => Math.round(n).toLocaleString("en-US");

function Row({ label, value, unit, accent }: {
  label: string; value: string; unit: string; accent?: boolean;
}) {
  return (
    <div className="instr-row">
      <span className="instr-label">{label}</span>
      <span className={`instr-value${accent ? " instr-accent" : ""}`}>
        {value}<span className="instr-unit"> {unit}</span>
      </span>
    </div>
  );
}

export function Instruments({ state, summary, explains, explainOn, nativeContrast }: {
  // The class's native contrast as Dell lists it (GET /api/contrast).
  nativeContrast?: number;
  state: SimState | null;
  summary: Summary | null;
  explains: Explain[];
  explainOn: boolean;
}) {
  const c = summary?.carbon ?? null;
  // Round once and derive the other share, so the two labels always sum
  // to 100 like the ledger they describe (76% + 25% read as a broken ledger).
  const embodiedLabel = c ? Math.round(c.embodiedPct) : 0;
  return (
    <div className="an-panel">
      <h2>Instruments</h2>
      {state && (
        <>
          <Row label="Wall power" value={state.acPowerW.toFixed(1)} unit="W" accent />
          <Row label="Backlight" value={state.backlightW.toFixed(1)} unit="W" />
          {state.peakNits != null && (
            <Row label="HDR peak (backlight limited)"
                 value={state.peakNits.toFixed(0)} unit="nits" />
          )}
          <Row label="Electronics" value={state.electronicsW.toFixed(1)} unit="W" />
          <Row label="Hub → laptop" value={state.hubOutW.toFixed(0)} unit="W" />
          {state.downstreamW != null && (
            <Row label="Downstream ports" value={state.downstreamW.toFixed(0)} unit="W" />
          )}
          <Row label="Hub loss" value={state.hubLossW.toFixed(1)} unit="W" />
          <Row label="Heat into the room" value={state.heatW.toFixed(1)} unit="W" />
          {state.ambientLux != null && (
            <>
              <Row label="Room light" value={state.ambientLux.toFixed(0)} unit="lux" />
              <Row label="Brightness"
                   value={state.autoBrightnessPct != null
                     ? `auto ${state.autoBrightnessPct.toFixed(1)}`
                     : `${state.brightnessPct}`}
                   unit="%" />
              {state.autoBrightnessPct != null && (
                <div className="mini badge-estimate">
                  estimate: the sensor law and its lag are the simulator's own
                </div>
              )}
            </>
          )}
          {state.contrastSeen != null && state.blackNits != null
            && state.whiteNits != null && state.reflectedNits != null && (
            <div className="contrast-readout">
              <Row label="Contrast you see"
                   value={`${fmtRatio(state.contrastSeen)}:1`} unit="" accent />
              <div className="mini">
                Dell lists {fmtRatio(nativeContrast ?? 2000)}:1, measured in the dark.
                {state.on
                  ? ` Here: (${state.whiteNits.toFixed(1)} + ${state.reflectedNits.toFixed(3)}) ÷ (${(state.blackNits - state.reflectedNits).toFixed(3)} + ${state.reflectedNits.toFixed(3)}) nits.`
                  : " Asleep, the screen shows only the room's reflection."}
              </div>
              <Row label="Black you see" value={state.blackNits.toFixed(3)} unit="nits" />
              <Row label="Of that, room light" value={state.reflectedNits.toFixed(3)} unit="nits" />
              {state.contrastOrdinaryIps != null && (
                <Row label="Ordinary IPS, same room"
                     value={`${fmtRatio(state.contrastOrdinaryIps)}:1`} unit="" />
              )}
              <div className="mini badge-estimate">
                estimate: the room-light term assumes the screen scatters 1% of
                the light on it (reflected nits = 0.01 × lux ÷ π). Dell lists
                no reflectance. At 2% and 0.5% the contrast
                is {fmtRatio(state.contrastSeenLow ?? 0)}:1
                and {fmtRatio(state.contrastSeenHigh ?? 0)}:1. The ordinary
                IPS panel's 1,000:1 is also an estimate.
              </div>
            </div>
          )}
          {state.seatCm != null && state.edgeAngleDeg != null
            && state.edgeContrast != null && state.flatEdgeAngleDeg != null
            && state.flatEdgeContrast != null && (
            <div className="viewing-instr">
              <Row label="Seat" value={state.seatCm.toFixed(0)} unit="cm" />
              <Row label="Edge, off its normal"
                   value={state.edgeAngleDeg.toFixed(1)} unit="°" />
              <Row label="Contrast at the edge"
                   value={`${fmtRatio(state.edgeContrast)}:1`} unit="" accent />
              <Row label="Flat panel, same seat"
                   value={`${state.flatEdgeAngleDeg.toFixed(1)}° · ${fmtRatio(state.flatEdgeContrast)}:1`}
                   unit="" />
              <div className="mini badge-estimate">
                estimate: the angles are exact geometry, but the contrast at
                an angle is the simulator's own law. Dell lists no such curve.
                Dark-room figures.
              </div>
            </div>
          )}
          <Row label="Lit fraction"
               value={(state.litFraction * 100).toFixed(0)} unit="%" />
          <Row label="This run" value={state.cumulativeWh.toFixed(2)} unit="Wh" />
          <div className="mini">
            Acoustics: 0 dBA by construction — nothing in this product
            moves. That sentence is the entire fan model.
          </div>
        </>
      )}

      {c && (
        <>
          <h2 style={{ marginTop: "1rem" }}>Lifetime carbon</h2>
          <div className="carbon-bar" title="embodied vs use-phase">
            <div className="carbon-embodied" style={{ width: `${c.embodiedPct}%` }}>
              {embodiedLabel}%
            </div>
            <div className="carbon-use" style={{ width: `${c.usePct}%` }}>
              {100 - embodiedLabel}%
            </div>
          </div>
          <div className="mini carbon-legend">
            <span><i className="swatch swatch-embodied" /> embodied {c.embodiedKg.toFixed(0)} kg</span>
            <span><i className="swatch swatch-use" /> use {c.useKg.toFixed(0)} kg</span>
            <span>lifetime {c.lifetimeKg.toFixed(0)} kgCO2e</span>
          </div>
          <Row label="Average on-power" value={c.avgOnPowerW.toFixed(1)} unit="W" />
          <Row label="Annual energy" value={c.annualKwh.toFixed(0)} unit="kWh" />
          <div className="mini">
            Embodied figures from Dell PCF datasheets (27″ and 32″ class
            proxies); use-phase computed from this scenario's duty cycle at
            the grid intensity you set — badge: intensity is an estimate.
          </div>
        </>
      )}

      {explainOn && state && (
        <div className="explain-list">
          {explains.map((e) => (
            <div key={e.id} className="explain-card">
              <strong>{e.title}</strong>
              <div className="explain-eq">{e.equation}</div>
              <div className="explain-live">
                {e.id === "backlight-power" &&
                  `= ${state.backlightW.toFixed(1)} W at ${state.brightnessPct}% brightness, lit ${(state.litFraction * 100).toFixed(0)}%`}
                {e.id === "hdr-window" &&
                  (state.content !== "hdr" ? "no HDR content in this frame"
                    : state.limited ? `= held at ${state.peakNits?.toFixed(0)} nits`
                    : "= the class's full HDR peak")}
                {e.id === "wall-power" &&
                  `= ${state.acPowerW.toFixed(1)} W from ${state.dcPowerW.toFixed(1)} W DC`}
                {e.id === "heat" &&
                  `= ${state.dcPowerW.toFixed(1)} − ${state.hubOutW.toFixed(0)}${state.downstreamW ? ` − ${state.downstreamW.toFixed(0)}` : ""} = ${state.heatW.toFixed(1)} W`}
                {e.id === "auto-brightness" && state.ambientLux != null &&
                  `= ${state.autoBrightnessPct != null ? state.autoBrightnessPct.toFixed(1) + "%" : "off"} at ${state.ambientLux.toFixed(0)} lux (estimate)`}
                {e.id === "ambient-contrast" &&
                  (state.contrastSeen != null && state.ambientLux != null
                    ? `= ${fmtRatio(state.contrastSeen)}:1 at ${state.ambientLux.toFixed(0)} lux (reflectance is an estimate)`
                    : "this class has no listed contrast in the simulator")}
                {e.id === "use-carbon" && c &&
                  `= ${c.annualKwh.toFixed(0)} kWh/yr → ${c.useKg.toFixed(0)} kg over the service life`}
              </div>
              <div className="explain-chain">{e.inputs.join(" → ")}</div>
              <p className="mini">{e.explanation}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
