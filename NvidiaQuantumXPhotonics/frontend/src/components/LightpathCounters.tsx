import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { Arithmetic, LightPhase, LightState, RingSide } from "../types";

const PHASE_LABEL: Record<LightPhase, string> = {
  dark: "dark — racked and cabled",
  power: "coolant and power up",
  light: "lasers on",
  serdes: "electrical hop",
  modulate: "bit onto light",
  faceplate: "out through the faceplate",
  link: "links up",
  ledger: "the ledger",
  laserswap: "laser module fault",
  enginefault: "optical sub-assembly fault",
  steady: "steady",
  resiliency: "the ten-times claim",
  laserfault: "laser module dark",
  located: "fault located",
  servicecall: "waiting for service",
  extract: "module pulled",
  inspect: "connector inspected",
  seat: "replacement seated",
  relit: "links retrained",
  restored: "restored",
  porterror: "one port dark",
  clean: "clean and reseat",
  movefibre: "fibre traded",
  loopback: "loopback test",
  moduleswap: "laser module out",
  verdict: "verdict",
  fulltraffic: "full traffic",
  trafficstop: "traffic stops",
  coldsoak: "idle, settled",
  burst: "traffic returns",
  hotsoak: "full load, settled",
  ringledger: "what liquid buys",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number, minutes = false): string {
  // The failure scenario's clock is counted in minutes, like its ledger.
  if (minutes) return `t+${n(Math.round(s / 60))} min`;
  if (s < 3600) return `t+${s}s`;
  if (s < 86_400) return `t+${Math.round(s / 360) / 10}h`;
  return `t+${Math.round(s / 86_400)} days`;
}

export function LightpathCounters({
  state,
  arithmetic,
  stepIndex,
  viz,
  trace,
  stepCount,
  failing = false,
  hunt,
  note = "",
}: {
  // True on a failure scenario: the panel adds that scenario's own rows.
  failing?: boolean;
  // TI-067, the one-port-dark scenario: the chosen cause's verdict, shown
  // only once the procedure reaches it. Undefined elsewhere.
  hunt?: { verdict: string };
  // The scenario's leveled note under the rows (backend/app/scenarios.py).
  note?: string;
  state: LightState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
}) {
  const s = state;
  const driven = !!s && s.electricalLossDb > 0;
  const lit = !!s && s.lasersLit > 0;
  const fault = !!s && s.portsDown > 0;
  // In the hunt, what the technician cannot yet know is not printed.
  const unknown = !!hunt && s?.phase !== "verdict";
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>{s ? PHASE_LABEL[s.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>ports up</span>
        <span>{s ? `${n(s.portsUp)} / ${arithmetic ? n(arithmetic.ports) : "144"}` : "0"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>same 144 ports</th>
            <th>co-packaged</th>
            <th>pluggable</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>pluggable transceivers</td>
            <td className="cmp-ours">{s ? n(s.pluggableTransceivers) : "—"}</td>
            <td>{s ? n(s.cfPluggableTransceivers) : "—"}</td>
          </tr>
          <tr>
            <td>lasers lit</td>
            <td className="cmp-ours">{unknown ? "not reported" : lit ? n(s!.lasersLit) : "—"}</td>
            <td>{unknown ? "not reported" : lit ? n(s!.cfLasersLit) : "—"}</td>
          </tr>
          <tr>
            <td>electrical loss</td>
            <td className="cmp-ours">{driven ? `${s!.electricalLossDb} dB` : "—"}</td>
            <td>{driven ? `${s!.cfElectricalLossDb} dB` : "—"}</td>
          </tr>
          <tr>
            <td>optics power</td>
            <td className="cmp-ours">{lit ? `${n(s!.opticsWatts)} W` : "—"}</td>
            <td>{lit ? `${n(s!.cfOpticsWatts)} W` : "—"}</td>
          </tr>
          <tr>
            <td>{hunt ? "ports down now" : "ports lost to this fault"}</td>
            <td className="cmp-ours">{fault ? n(s!.portsDown) : "—"}</td>
            <td>{fault ? n(s!.cfPortsDown) : "—"}</td>
          </tr>
          <tr>
            <td>repaired at the faceplate</td>
            <td className="cmp-ours">
              {unknown || !(fault || hunt) ? "—" : s!.repairAtFaceplate ? "yes" : "no"}
            </td>
            <td>{unknown || !(fault || hunt) ? "—" : "yes"}</td>
          </tr>
        </tbody>
      </table>
      {hunt && s && (
        <>
          <div className="stat">
            <span>port-minutes lost</span>
            <span>{n(s.portMinutesLost)}</span>
          </div>
          <div className="stat">
            <span>cause</span>
            <span className="hunt-cause">{unknown ? "not yet known" : hunt.verdict}</span>
          </div>
        </>
      )}
      {s?.thermal && <RingRows liquid={s.thermal.liquid} air={s.thermal.air} />}
      {failing && !hunt && s && !s.thermal && (
        <>
          <div className="stat">
            <span>failed laser module</span>
            <span className={s.failedEls !== null ? "stat-bad" : undefined}>
              {s.failedEls !== null
                ? `${s.failedEls} of ${arithmetic?.elsModules ?? "—"}`
                : "none"}
            </span>
          </div>
          <div className="stat">
            <span>ports down</span>
            <span className={s.portsDown > 0 ? "stat-bad" : undefined}>
              {n(s.portsDown)}
            </span>
          </div>
          <div className="stat">
            <span>port-minutes lost</span>
            <span>{n(s.portMinutesLost)}</span>
          </div>
          <div className="stat">
            <span>slot empty</span>
            <span>{s.slotEmptyMinutes} min</span>
          </div>
          <div className="stat">
            <span>chassis opened</span>
            <span>{s.repairAtFaceplate ? "no" : "yes"}</span>
          </div>
        </>
      )}
      {s?.resiliency && (
        <>
          <div className="stat">
            <span>port-hours lost a year (estimated rates)</span>
            <span className="resiliency-step-hours">
              {s.resiliency.portHoursPerYear.toFixed(2)} against{" "}
              {s.resiliency.cfPortHoursPerYear.toFixed(2)} pluggable
            </span>
          </div>
          <div className="stat">
            <span>ratio, engines never failing</span>
            <span>{s.resiliency.resiliencyRatio.toFixed(2)}×</span>
          </div>
          <div className="stat">
            <span>builds level at</span>
            <span>
              {s.resiliency.engineFitForParity === null
                ? "never"
                : `${s.resiliency.engineFitForParity.toFixed(1)} FIT per engine`}
            </span>
          </div>
          <div className="stat">
            <span>ten times reached at</span>
            <span>
              {s.resiliency.engineFitForTenX === null
                ? "no engine rate"
                : `${s.resiliency.engineFitForTenX.toFixed(1)} FIT per engine`}
            </span>
          </div>
          <div className="btnrow" style={{ marginTop: 8 }}>
            <button onClick={() => (window.location.hash = "usecases")}>
              Change the rates
            </button>
          </div>
        </>
      )}
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{s ? fmtElapsed(s.elapsedSeconds, failing) : "t+0s"}</span>
      </div>
      {failing && note && (
        <div className="mini scenario-note" style={{ marginTop: 8 }}>
          {note}
        </div>
      )}
      {arithmetic && (
        <div className="mini formula">
          {arithmetic.asicPackages} packages × 6 sub-assemblies × 3 engines ={" "}
          {arithmetic.opticalEngines} engines × 8 lanes = {n(arithmetic.lanes)}{" "}
          lanes = {arithmetic.ports} ports × 4. {arithmetic.elsModules} laser
          modules × 8 = {arithmetic.lasers} lasers, one per four lanes.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Whose numbers these are. Counts of engines, lanes and lasers are
        NVIDIA's. The loss figures (about {arithmetic?.electricalLossDb ?? 4}{" "}
        dB against up to {arithmetic?.cfElectricalLossDb ?? 22} dB) and the
        watts per interface ({arithmetic?.wattsPerInterface ?? 9} W against{" "}
        {arithmetic?.cfWattsPerInterface ?? 30} W) are NVIDIA's; multiplying
        by 72 interfaces is this twin's arithmetic. The pluggable laser count
        assumes one laser per lane. Lambda reports the whole switch at{" "}
        {arithmetic ? n(arithmetic.switchWatts) : "3,950"} W against{" "}
        {arithmetic ? n(arithmetic.cfSwitchWatts) : "7,000"} W; the optics
        ledger explains {arithmetic ? n(arithmetic.opticsWattsSaved) : "1,512"}{" "}
        W of that difference and no source itemises the other{" "}
        {arithmetic ? n(arithmetic.switchWattsNotItemised) : "1,538"} W. Eight
        ports per laser module follows NVIDIA's hardware manual; six per
        sub-assembly is this twin's arithmetic. Timings are illustrative.
      </div>
    </div>
  );
}

// DCI-238: the 576 rings in both builds, on the thermal scenario only.
function RingRows({ liquid, air }: { liquid: RingSide; air: RingSide }) {
  const rows: [string, (r: RingSide) => string][] = [
    ["ASIC power (estimate)", (r) => `${n(r.asicWatts)} W`],
    ["rings against set-up", (r) => `${r.kelvin > 0 ? "+" : ""}${r.kelvin.toFixed(1)} K`],
    ["lock lag", (r) => (r.rampKPerS ? `${r.lagK.toFixed(3)} K` : "—")],
    ["all 576 heaters", (r) => `${r.heaterWatts.toFixed(2)} W`],
    ["heaters at an end", (r) => n(r.lanesOutOfRange)],
    ["worst loss", (r) => (r.worstPenaltyDb === null ? "inverted" : `${r.worstPenaltyDb.toFixed(2)} dB`)],
    ["lanes inverted", (r) => n(r.lanesFlipped)],
    ["lock margin, cooling", (r) => `${r.ringLockMarginK.toFixed(1)} K`],
  ];
  return (
    <table className="cmp-table ring-rows">
      <thead>
        <tr>
          <th>the rings, modelled</th>
          <th>liquid</th>
          <th>air</th>
        </tr>
      </thead>
      <tbody>
        {rows.map(([label, f]) => (
          <tr key={label}>
            <td>{label}</td>
            <td className="cmp-ours">{f(liquid)}</td>
            <td>{f(air)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
