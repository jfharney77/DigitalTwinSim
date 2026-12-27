import {
  adapterBar,
  adapterLine,
  allowanceCell,
  chargeLine,
  supplyLine,
  tempScale,
  POSTURE_LABEL,
  POSTURE_ORDER,
  clockLine,
  factOrigin,
  factValue,
  minutesLabel,
  postureLine,
  renderLead,
  windowBar,
} from "../deviceRows";
import type { AdapterRiseRow, DeviceConfig, DeviceSheet, Posture, SimState } from "../types";

// One added product's sheet (DCI-317, DCI-292, DCI-287): what its vendor
// publishes, what it does not, and the product's own readout. The numbers are
// the backend's (GET /api/devices and the trace); the wording and the
// charging-window geometry are deviceRows.ts.

const CHARGERS_W = [20, 30, 45, 65, 100];

function WindowBar({ chargerW, minW, maxW, systemW }: {
  chargerW: number; minW: number; maxW: number; systemW: number;
}) {
  const W = 320;
  const b = windowBar(chargerW, minW, maxW, systemW, W);
  const tick = (w: number) => (w / b.scaleW) * W;
  return (
    <>
      <svg
        className="window-bar" viewBox={`0 0 ${W} 46`} role="img"
        aria-label={`Charging window ${minW} to ${maxW} watts. Charger ${chargerW} watts: ${b.note}. System draw ${systemW.toFixed(0)} watts.`}
      >
        <rect className="window-track" x={0} y={14} width={W} height={12} rx={2} />
        <rect className="window-charger" x={0} y={14} width={b.charger.w} height={12} rx={2} />
        <rect className="window-taken" x={0} y={14} width={b.taken.w} height={12} rx={2} />
        <rect className="window-band" x={b.band.x} y={8} width={b.band.w} height={24} rx={2} />
        <line className="window-system" x1={b.systemX} x2={b.systemX} y1={6} y2={34} />
        <text className="window-label" x={Math.min(b.systemX + 3, W - 60)} y={8}>system {systemW.toFixed(0)} W</text>
        <text className="window-label" x={tick(minW)} y={44} textAnchor="middle">{minW} W</text>
        <text className="window-label" x={tick(maxW)} y={44} textAnchor="middle">{maxW} W</text>
        {chargerW > maxW * 1.15 && (
          <text className="window-label" x={tick(chargerW)} y={44} textAnchor="end">charger {chargerW} W</text>
        )}
      </svg>
      <div className="mini window-note">{b.note}.</div>
    </>
  );
}

// DCI-282: the adapter's wall draw as what it passes on plus what it loses,
// and its surface temperature against the room and the steady figure.
function AdapterBars({ state, ratedW, lossAtRatedW, roomC, rise, ghost, ghostName }: {
  state: SimState; ratedW: number; lossAtRatedW: number; roomC: number; rise: AdapterRiseRow | undefined;
  ghost: SimState | null; ghostName: string | null;
}) {
  const W = 320;
  const loss = state.adapterLossW ?? 0;
  const out = Math.max(0, (state.adapterWallW ?? 0) - loss);
  const b = adapterBar(out, loss, ratedW, W);
  const surface = state.adapterSurfaceC ?? roomC;
  // The steady rise scales with the loss: the table's 100 W row gives K per W.
  const full = rise?.rises.find((r) => r.outW === ratedW);
  const steady = roomC + (full && lossAtRatedW > 0 ? (full.riseK / lossAtRatedW) * loss : 0);
  const ghostC = ghost?.adapterSurfaceC;
  const t = tempScale(Math.max(surface, ghostC ?? surface), roomC, steady, W);
  const at = (c: number) => ((Math.min(t.hiC, Math.max(t.loC, c)) - t.loC) / (t.hiC - t.loC)) * W;
  return (
    <>
      <svg
        className="adapter-bar" viewBox={`0 0 ${W} 40`} role="img"
        aria-label={`Adapter: ${out.toFixed(0)} watts delivered and ${loss.toFixed(1)} watts lost as heat, of a ${ratedW} watt rating.`}
      >
        <rect className="window-track" x={0} y={12} width={W} height={12} rx={2} />
        <rect className="adapter-out" x={0} y={12} width={b.out} height={12} rx={2} />
        <rect className="adapter-loss" x={b.out} y={12} width={Math.max(b.loss, 1)} height={12} />
        <line className="adapter-rated" x1={b.ratedX} x2={b.ratedX} y1={6} y2={30} />
        <text className="window-label" x={2} y={8}>delivered {out.toFixed(0)} W</text>
        <text className="window-label" x={Math.min(b.out + b.loss + 4, W - 70)} y={36}>lost {loss.toFixed(1)} W</text>
        <text className="window-label" x={b.ratedX - 3} y={8} textAnchor="end">rated {ratedW} W</text>
      </svg>
      <svg
        className="adapter-temp" viewBox={`0 0 ${W} 40`} role="img"
        aria-label={`Adapter surface ${surface.toFixed(1)} degrees Celsius in a ${roomC.toFixed(0)} degree room; steady at this load about ${steady.toFixed(0)} degrees.`}
      >
        <rect className="window-track" x={0} y={14} width={W} height={8} rx={2} />
        <rect className="adapter-warm" x={t.roomX} y={14} width={Math.max(0, t.x - t.roomX)} height={8} rx={2} />
        <line className="adapter-steady" x1={t.steadyX} x2={t.steadyX} y1={8} y2={28} />
        <line className="adapter-tick" x1={at(surface)} x2={at(surface)} y1={8} y2={28} />
        {ghostC != null && <line className="adapter-ghost" x1={at(ghostC)} x2={at(ghostC)} y1={10} y2={26} />}
        <text className="window-label" x={t.roomX} y={36} textAnchor="start">room {roomC.toFixed(0)} °C</text>
        <text className="window-label" x={Math.min(Math.max(at(surface), 60), W - 4)} y={8} textAnchor="end">surface {surface.toFixed(1)} °C</text>
        <text className="window-label" x={Math.min(t.steadyX + 3, W - 78)} y={36}>steady at this load {steady.toFixed(0)} °C</text>
      </svg>
      {ghostC != null && ghostName && (
        <div className="mini">{ghostName} beside it: surface {ghostC.toFixed(1)} °C (the dashed mark).</div>
      )}
    </>
  );
}

export function DevicePanel({
  sheet,
  config,
  state,
  ghost,
  ghostName,
  chargerNowW,
  roomC,
  onPosture,
  onCharger,
}: {
  sheet: DeviceSheet;
  config: DeviceConfig;
  state: SimState | null;
  ghost: SimState | null;
  ghostName: string | null;
  chargerNowW: number;
  roomC: number;
  onPosture: (p: Posture) => void;
  onCharger: (w: number) => void;
}) {
  const t = sheet.tables;
  const posture = postureLine(state);
  const clock = clockLine(state, config.gpuCores);
  const lead = renderLead(state, ghost);
  const facts = Object.entries(sheet.facts);
  const charging = chargeLine(state, config.batteryWh, config.batteryHealthPct);
  const brick = adapterLine(state, roomC);
  const supply = t.allowance ? supplyLine(state, config.psuCapacityW) : null;
  const c = t.supplyCompare;
  return (
    <div className="an-panel device-panel" data-device={sheet.id}>
      <h2>{sheet.name} ({sheet.model})</h2>
      <p className="device-lesson">{sheet.lesson}</p>

      {t.postures && config.convertible && (
        <div className="device-block" data-block="postures">
          <div className="btnrow posture-chips" role="group" aria-label="Posture">
            {POSTURE_ORDER.map((p) => (
              <button
                key={p}
                className={state?.posture === p ? "active" : ""}
                aria-pressed={state?.posture === p}
                onClick={() => onPosture(p)}
              >
                {POSTURE_LABEL[p]}
              </button>
            ))}
          </div>
          {posture && <div className="device-live posture-live">{posture}.</div>}
          <table className="device-table">
            <thead>
              <tr><th>Posture</th><th>Intake</th><th>Share of desk budget</th><th>Budget</th><th>Above Intel's 8 W</th></tr>
            </thead>
            <tbody>
              {t.postures.map((r) => (
                <tr key={r.posture} className={state?.posture === r.posture ? "device-row-live" : ""}>
                  <td>{r.label}</td>
                  <td>{r.intakeOpen ? "open" : "covered"}</td>
                  <td>{r.factor.toFixed(2)}</td>
                  <td>{r.budgetW.toFixed(2)} W</td>
                  <td>{r.aboveMinAssuredW.toFixed(2)} W</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Every share is this model's estimate. Below a share of {t.floorFactor?.toFixed(2)} the
            budget would ask the processor for less than the 8 W Intel assures.
          </div>
          {t.firstTouch && (
            <div className="mini">
              A first touch reads {t.skinCapC} °C when the surface is at{" "}
              {t.firstTouch.map((m) => `${m.surfaceAtCapC} °C on ${m.material === "abs" ? "ABS plastic" : m.material}`).join(" or ")}{" "}
              (skin at 33 °C, estimates): metal passes its heat to the hand almost at once.
            </div>
          )}
        </div>
      )}

      {t.cappedLead != null && (
        <div className="device-block" data-block="clock">
          {clock && <div className="device-live clock-live">{clock}.</div>}
          {lead && ghostName && (
            <div className="device-live lead-live">
              {ghostName} beside it renders {lead} as fast on its own watts.
            </div>
          )}
          <table className="device-table">
            <thead>
              <tr><th>Power exponent</th><th>3,328 against 2,560 cores, equal watts</th></tr>
            </thead>
            <tbody>
              {(t.leadBand ?? []).map((r) => (
                <tr key={r.alpha} className={r.lead === t.cappedLead ? "device-row-live" : ""}>
                  <td>{r.alpha.toFixed(1)}{r.lead === t.cappedLead ? " (this model's estimate)" : ""}</td>
                  <td>{((r.lead - 1) * 100).toFixed(0)}% faster</td>
                </tr>
              ))}
              <tr>
                <td>Neither held down by power</td>
                <td>{(((t.uncappedLead ?? 1) - 1) * 100).toFixed(0)}% faster</td>
              </tr>
            </tbody>
          </table>
          <div className="mini">
            The upgrade is ${t.upgradeUsd?.toFixed(0)} on dell.com. Dell publishes no GPU power for
            this chassis; both cards run at the same estimated watts here. This shell's footprint
            is {((t.ceilingRatio ?? 1) * 100).toFixed(1)}% of the Pro Max 14's, and so is the heat
            it can hold at the skin cap.
          </div>
        </div>
      )}

      {t.windowW && config.sinkMaxW != null && (
        <div className="device-block" data-block="window">
          <WindowBar
            chargerW={chargerNowW}
            minW={t.windowW[0]}
            maxW={t.windowW[1]}
            systemW={state?.systemPowerW ?? 0}
          />
          <div className="btnrow charger-chips" role="group" aria-label="Swap the charger now">
            {CHARGERS_W.map((w) => (
              <button
                key={w}
                className={chargerNowW === w ? "active" : ""}
                aria-pressed={chargerNowW === w}
                onClick={() => onCharger(w)}
              >
                {w} W
              </button>
            ))}
          </div>
          <table className="device-table">
            <thead>
              <tr><th>Charger</th><th>Laptop takes</th><th>10 to 80%, idle (6 W)</th><th>office (9 W)</th><th>working (20 W)</th></tr>
            </thead>
            <tbody>
              {(t.chargeTo80 ?? []).map((r) => (
                <tr key={r.chargerW} className={chargerNowW === r.chargerW ? "device-row-live" : ""}>
                  <td>{r.chargerW} W</td>
                  <td>{r.takenW} W</td>
                  <td>{minutesLabel(r.idleMin)}</td>
                  <td>{minutesLabel(r.officeMin)}</td>
                  <td>{minutesLabel(r.sustainedMin)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Times are arithmetic on the three loads, which are estimates. What the laptop does
            with a charger under {t.windowW[0]} W is not published; this model takes nothing from it.
          </div>
        </div>
      )}

      {t.chargePacks && (
        <div className="device-block" data-block="charge-curve">
          {charging && <div className="device-live charge-live">{charging}.</div>}
          {!charging && (
            <div className="mini">This build charges on the older rule: a fixed 90 W into any pack, tapering above 80%.</div>
          )}
          {ghost && ghostName && state && (
            <div className="device-live">
              {ghostName} beside it: pack at {ghost.batteryPct.toFixed(0)}% taking {ghost.chargeW.toFixed(1)} W,
              against {state.batteryPct.toFixed(0)}% here.
            </div>
          )}
          <table className="device-table">
            <thead>
              <tr><th>Pack</th><th>Fixed 90 W is</th><th>to 80%</th><th>Express curve</th><th>to 80%</th><th>Boost to 35%</th></tr>
            </thead>
            <tbody>
              {t.chargePacks.map((r) => (
                <tr key={r.wh} className={config.batteryWh === r.wh ? "device-row-live" : ""}>
                  <td>{r.wh} Wh</td>
                  <td>{r.fixedCRate.toFixed(2)} C</td>
                  <td>{r.fixedTo80Min.toFixed(1)} min</td>
                  <td>{r.expressW.toFixed(1)} W</td>
                  <td>{r.expressTo80Min.toFixed(0)} min</td>
                  <td>{r.boostTo35Min.toFixed(0)} min</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Times are from empty with an ample adapter and the machine off. The express and boost
            rates are fitted to two times Dell states; they are quoted from the DellAlienware twin
            and were not re-read. Above 80% the curve tapers with a {t.chargeTaperTauMin} minute
            time constant and ends.
          </div>
        </div>
      )}

      {t.adapterLoss && (
        <div className="device-block" data-block="adapter">
          {state && state.adapterLossW != null && (
            <AdapterBars
              state={state}
              ratedW={t.adapterRatedW ?? 100}
              lossAtRatedW={t.adapterLoss.find((r) => r.outW === (t.adapterRatedW ?? 100))?.lossW ?? 0}
              roomC={roomC}
              rise={t.adapterRise?.find((r) => r.placement === (config.adapterPlacement ?? "desk"))}
              ghost={ghost}
              ghostName={ghostName}
            />
          )}
          {brick && <div className="device-live adapter-live">{brick}.</div>}
          <table className="device-table">
            <thead>
              <tr><th>Where it lies</th><th>Surface in air</th><th>Rise at 45 W</th><th>Rise at 100 W</th><th>Time constant</th></tr>
            </thead>
            <tbody>
              {(t.adapterRise ?? []).map((r) => (
                <tr key={r.placement} className={(config.adapterPlacement ?? "desk") === r.placement ? "device-row-live" : ""}>
                  <td>{r.label[0].toUpperCase() + r.label.slice(1)}</td>
                  <td>{r.areaCm2.toFixed(0)} cm²</td>
                  {r.rises.map((x) => <td key={x.outW}>{x.riseK.toFixed(1)} K</td>)}
                  <td>{r.tauMin.toFixed(0)} min</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Loss by output: {t.adapterLoss.map((r) => `${r.outW} W out, ${r.lossW.toFixed(2)} W lost (${r.efficiencyPct.toFixed(1)}%)`).join("; ")}.
            The curve, the surface figures and the time constants are this model's estimates; Dell
            publishes no efficiency curve and its product page could not be read. The temperature
            is an energy balance, not a safety rating: the model has no over-temperature
            protection, and a real adapter's threshold is not published. Dell rates the adapter
            to a {t.adapterRatedRoomMaxC} °C room (quoted, not re-read).
          </div>
        </div>
      )}

      {t.allowance && (
        <div className="device-block" data-block="allowance">
          {supply && <div className="device-live supply-live">{supply}.</div>}
          <table className="device-table">
            <thead>
              <tr>
                <th>Supply</th><th>Card</th>
                {(t.allowanceRestsW ?? []).map((w) => <th key={w}>Left for the processor, rest {w} W</th>)}
              </tr>
            </thead>
            <tbody>
              {t.allowance.map((r) => (
                <tr
                  key={r.supply + r.card}
                  className={r.ratingW === config.psuCapacityW && r.gpuW === config.gpuTgpW ? "device-row-live" : ""}
                >
                  <td>{r.supply}</td>
                  <td>{r.card}{r.gpuW ? `, ${r.gpuW} W` : ""}</td>
                  <td>{allowanceCell(r.rest90)}</td>
                  <td>{allowanceCell(r.rest50)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Rating less card less the rest of the machine, against a {t.cpuTurboW} W turbo and a{" "}
            {t.cpuBaseW} W base. Both rest-of-machine figures are estimates, and this is a ledger,
            not a clock: how Dell's firmware limits the turbo is not published. The supplies and
            the {t.cpuTurboW} W are quoted, not re-read.
          </div>
          {c && (
            <div className="mini">
              At {c.dcW} W of DC load the 360 W Platinum supply runs at {c.platinumLoadPct}% load
              and draws {c.platinumWallW} W at the wall ({c.platinumEfficiencyPct}%); the 260 W
              Bronze runs at {c.bronzeLoadPct}% and draws {c.bronzeWallW} W ({c.bronzeEfficiencyPct}%).
              That is {c.differenceW} W, or about {c.kwhPerYear} kWh over {c.hoursPerYear.toLocaleString("en-US")} hours.
              These are the 80 PLUS programme's minimums, not Dell's measurements.
            </div>
          )}
        </div>
      )}

      <details className="device-facts">
        <summary>Figures and where each came from</summary>
        <table className="device-table">
          <thead><tr><th>Figure</th><th>Value</th><th>From</th></tr></thead>
          <tbody>
            {facts.map(([k, f]) => (
              <tr key={k} title={f.source}>
                <td>{f.label}</td>
                <td>{factValue(f.value, f.unit)}</td>
                <td>{factOrigin(f.source, f.estimated)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini device-list-title">Not published</div>
        <ul className="mini device-list">
          {sheet.notPublished.map((n) => <li key={n}>{n}</li>)}
        </ul>
        <div className="mini device-list-title">About this model</div>
        <ul className="mini device-list">
          {sheet.notes.map((n) => <li key={n}>{n}</li>)}
        </ul>
      </details>
    </div>
  );
}
