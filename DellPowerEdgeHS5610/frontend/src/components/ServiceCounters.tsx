import type { BuildState, ServicePhase, ServiceState } from "../types";

const PHASE_LABEL: Record<ServicePhase, string> = {
  install: "install day",
  running: "in service",
  service: "the DIMM repair",
  restored: "back in service",
};

const WHERE: Record<BuildState["techLocation"], string> = {
  cold: "cold aisle",
  hot: "HOT AISLE",
  away: "away from the rack",
};

function air(b: BuildState): string {
  if (b.techLocation === "away") return "not at the rack";
  return `${b.techAirC.toFixed(1)} °C${b.techLocation === "hot" ? " or more" : ""}`;
}

export function Column({ title, b, downtime }: { title: string; b: BuildState; downtime?: number }) {
  return (
    <div className={`svc-build svc-${b.build}`}>
      <h3>{title}</h3>
      <p className="svc-action">
        {b.action}
        {b.dellDocumented ? " (Dell's procedure)" : ""}
      </p>
      <div className="stat">
        <span>technician is in</span>
        <span className="svc-where">{WHERE[b.techLocation]}</span>
      </div>
      <div className="stat">
        <span>air they stand in</span>
        <span>{air(b)}</span>
      </div>
      <div className="stat">
        <span>hot-aisle entries so far</span>
        <span className="svc-entries">{b.hotAisleEntries}</span>
      </div>
      <div className="stat">
        <span>hot-aisle minutes so far</span>
        <span>{b.hotAisleMinutes.toFixed(0)}</span>
      </div>
      <div className="stat">
        <span>power-cord actions so far</span>
        <span>{b.powerCordsTouched}</span>
      </div>
      <div className="stat">
        <span>server</span>
        <span>
          {b.serverPowered ? "powered" : "off"}, {b.serverPosition === "racked" ? "in the rack" : "out on the bench"}
        </span>
      </div>
      {downtime !== undefined && (
        <div className="stat">
          <span>downtime minutes so far</span>
          <span className="svc-downtime">{downtime.toFixed(0)}</span>
        </div>
      )}
      <div className="stat">
        <span>this server's exhaust</span>
        <span>{b.exhaustC.toFixed(1)} °C</span>
      </div>
    </div>
  );
}

// Every number here is a field of the trace step (backend/app/engine.py).
export function ServiceCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: ServiceState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>stage</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "0 / 0"}</span>
      </div>
      {state && <Column title="Rear-I/O build" b={state.rear} />}
      {state && <Column title="Cold-aisle-service build" b={state.cold} />}
      <div className="mini" style={{ marginTop: 8 }}>
        The rail behaviour, the cold-aisle build&apos;s steps and its one
        hot-aisle trip (Dell&apos;s install step 3) are from Dell&apos;s
        InfoHub article. The rear-I/O procedure, the minutes, and the 800 W,
        80 CFM and 24 °C behind the temperatures are this twin&apos;s
        illustrative inputs. The hot aisle is at least one running
        server&apos;s exhaust; neighbours add heat. Network cables are not
        modelled in either build.
      </div>
    </div>
  );
}
