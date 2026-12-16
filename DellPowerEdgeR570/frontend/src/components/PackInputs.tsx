import type { Scenario, ScenarioInfo } from "../types";

// The three inputs the engine takes, as selects built from GET
// /api/scenarios, and the limits and fleet the chosen trace was run with,
// printed from the response.

interface Choice {
  id: string;
  name: string;
}

function distinct(infos: ScenarioInfo[], id: (s: ScenarioInfo) => string, name: (s: ScenarioInfo) => string): Choice[] {
  const seen = new Map<string, string>();
  for (const s of infos) if (!seen.has(id(s))) seen.set(id(s), name(s));
  return [...seen].map(([i, n]) => ({ id: i, name: n }));
}

const fmt = (n: number) => n.toLocaleString("en-US");

export function PackInputs({
  scenario,
  scenarios,
  onChoose,
}: {
  scenario: Scenario | null;
  scenarios: ScenarioInfo[];
  onChoose: (id: string) => void;
}) {
  if (!scenario) return null;
  const spare = scenario.sparePolicy ?? "none";
  const pick = (fleetId: string, processorId: string, powerId: string, sparePolicy = spare) => {
    const hit = scenarios.find(
      (s) =>
        s.fleetId === fleetId &&
        s.processorId === processorId &&
        s.powerId === powerId &&
        (s.sparePolicy ?? "none") === sparePolicy,
    );
    if (hit) onChoose(hit.id);
  };
  const fleets = distinct(scenarios, (s) => s.fleetId, (s) => s.fleetName);
  const processors = distinct(scenarios, (s) => s.processorId, (s) => s.processorName);
  const powers = distinct(scenarios, (s) => s.powerId, (s) => s.powerName);
  const f = scenario.fleet.id;
  const p = scenario.processor.id;
  const w = scenario.power.id;
  const hasCards = scenario.fleet.groups.some((g) => g.accelerators > 0);

  return (
    <div className="an-panel pack-inputs">
      <h2>Inputs</h2>
      <label className="field">
        Fleet
        <select value={f} onChange={(e) => pick(e.target.value, p, w)}>
          {fleets.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Processor
        <select value={p} onChange={(e) => pick(f, e.target.value, w)}>
          {processors.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Power supplies
        <select value={w} onChange={(e) => pick(f, p, e.target.value)}>
          {powers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Spare capacity
        <select value={spare} onChange={(e) => pick(f, p, w, e.target.value as "none" | "n+1")}>
          <option value="none">None</option>
          <option value="n+1">Survive the loss of one server (N+1)</option>
        </select>
      </label>

      <h3>What one server offers</h3>
      <div className="stat">
        <span>cores</span>
        <span>{scenario.processor.cores}</span>
      </div>
      <div className="stat">
        <span>memory ceiling</span>
        <span>
          {fmt(scenario.processor.memoryCeilingGb)} GB (16 × {scenario.processor.largestDimmGb} GB)
        </span>
      </div>
      <div className="stat">
        <span>double-wide positions</span>
        <span>{scenario.acceleratorSlots}</span>
      </div>
      <div className="stat">
        <span>power budget, one supply</span>
        <span>{fmt(scenario.power.ratedWatts)} W</span>
      </div>
      <div className="stat">
        <span>supplies fitted</span>
        <span>
          {scenario.power.supplies} ({scenario.power.arrangement})
        </span>
      </div>
      <div className="stat">
        <span>vCPUs per core</span>
        <span>{scenario.overcommitPercent / 100}</span>
      </div>
      <div className="stat">
        <span>empty-server draw (illustrative)</span>
        <span>{scenario.baseWatts} W</span>
      </div>

      <h3>The fleet (illustrative)</h3>
      <p className="mini">{scenario.fleet.summary}</p>
      <table className="pack-fleet">
        <thead>
          <tr>
            <th scope="col">Workload</th>
            <th scope="col">Count</th>
            <th scope="col">vCPU</th>
            <th scope="col">GB</th>
            {hasCards && <th scope="col">Cards</th>}
            <th scope="col">W</th>
          </tr>
        </thead>
        <tbody>
          {scenario.fleet.groups.map((g) => (
            <tr key={g.kind}>
              <th scope="row">{g.label}</th>
              <td>{g.count}</td>
              <td>{g.vcpus}</td>
              <td>{g.memoryGb}</td>
              {hasCards && <td>{g.accelerators}</td>}
              <td>{g.watts}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
