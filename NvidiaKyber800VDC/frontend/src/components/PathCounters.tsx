import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { PowerPathPhase, PowerPathState } from "../types";

const PHASE_LABEL: Record<PowerPathPhase, string> = {
  off: "off — de-energised",
  grid: "grid AC present",
  rectify: "rectifying to 800 V DC",
  protect: "insulation check and precharge",
  busway: "busway live",
  rack: "rack feed live",
  stepdown: "stepping down at the load",
  load: "one megawatt",
  steady: "steady full load",
};

// A lab run's voltage and load are the reader's, so its phase names carry
// neither.
const RUN_PHASE_LABEL: Record<string, string> = {
  rectify: "rectifying to DC",
  load: "your full load",
};

const nf = new Intl.NumberFormat("en-US");

function fmtWatts(w: number): string {
  return w >= 10_000 ? `${nf.format(Math.round(w / 100) / 10)} kW` : `${w} W`;
}

function fmtAmps(a: number): string {
  return `${nf.format(Math.round(a))} A`;
}

export function PathCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  labRun = false,
}: {
  state: PowerPathState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  // True while the trace is a reader's lab scenario, not the fixed one.
  labRun?: boolean;
}) {
  const s = state;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>{s
            ? ((labRun ? RUN_PHASE_LABEL[s.phase] : undefined) ??
              (PHASE_LABEL as Record<string, string>)[s.phase] ??
              // A failure scenario's phases are its own; show the id.
              String(s.phase).replace(/-/g, " "))
            : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>bus voltage</span>
        <span>{s ? `${s.busVolts} V DC` : "0 V DC"}</span>
      </div>
      <div className="stat">
        <span>insulation verified</span>
        <span>{s?.insulationVerified ? "yes" : "no"}</span>
      </div>
      <div className="stat">
        <span>power into the rack busbar</span>
        <span>{s ? fmtWatts(s.busbarWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>delivered to silicon</span>
        <span>{s ? fmtWatts(s.deliveredWatts) : "0 W"}</span>
      </div>

      <table className="cmp">
        <thead>
          <tr>
            <th>same busbar power</th>
            <th>{labRun ? "your path" : "800 V DC"}</th>
            <th>54 V today</th>
          </tr>
        </thead>
        <tbody>
          <tr className="hero-zero">
            <td>AC-to-DC conversions in the rack</td>
            <td>{s ? s.inRackAcDcConversions : 0}</td>
            <td>{s ? s.cfInRackAcDcConversions : 1}</td>
          </tr>
          <tr>
            <td>busbar current</td>
            <td>{s ? fmtAmps(s.busbarAmps) : "0 A"}</td>
            <td>{s ? fmtAmps(s.cfBusbarAmps) : "0 A"}</td>
          </tr>
          <tr>
            <td>conversions, grid to silicon</td>
            <td>{s ? s.conversionStages : "—"}</td>
            <td>{s ? s.cfConversionStages : "—"}</td>
          </tr>
          <tr>
            <td>drawn from the grid</td>
            <td>{s ? fmtWatts(s.gridWatts) : "0 W"}</td>
            <td>{s ? fmtWatts(s.cfGridWatts) : "0 W"}</td>
          </tr>
          <tr>
            <td>lost on the way</td>
            <td>{s ? fmtWatts(s.lossWatts) : "0 W"}</td>
            <td>{s ? fmtWatts(s.cfLossWatts) : "0 W"}</td>
          </tr>
          <tr>
            <td>busbar conductor, sized for 1 MW</td>
            <td>{s ? `${nf.format(Math.round(s.conductorMm2))} mm²` : "—"}</td>
            <td>{s ? `${nf.format(Math.round(s.cfConductorMm2))} mm²` : "—"}</td>
          </tr>
          <tr>
            <td>busbar copper</td>
            <td>{s ? `${Math.round(s.busbarCopperKg)} kg` : "—"}</td>
            <td>{s ? `${Math.round(s.cfBusbarCopperKg)} kg` : "—"}</td>
          </tr>
        </tbody>
      </table>

      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{s ? `t+${s.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Busbar current is power divided by voltage. The conversion counts are
        counted from each design's list of stages, so they hold before
        anything is switched on. Conductor size and copper are design values
        for one megawatt at an illustrative 3 A/mm² over two metres. Stage
        efficiencies are illustrative. This architecture is announced, not in
        volume service.
      </div>
    </div>
  );
}
