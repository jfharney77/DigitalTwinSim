import type { OpenedBy, Outcome } from "../types";

// The same fleet and power arrangement on each processor choice. Every cell
// is the engine's (PackResponse.comparison): the table computes nothing.

const BINDING: Record<OpenedBy, string> = {
  first: "nothing",
  cores: "cores",
  memory: "memory",
  accelerators: "accelerator positions",
  power: "power budget",
  spare: "nothing",
};

const fmt = (n: number) => n.toLocaleString("en-US");

export function ComparisonTable({
  rows,
  current,
  onChoose,
}: {
  rows: Outcome[];
  current: string | null;
  onChoose: (scenarioId: string) => void;
}) {
  if (rows.length === 0) return null;
  return (
    <div className="pack-compare">
      <h3>The same fleet on each processor</h3>
      <div className="pack-compare-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Processor</th>
              <th scope="col">Memory ceiling</th>
              <th scope="col">Servers</th>
              <th scope="col">Runs out of</th>
              <th scope="col">Cores stranded</th>
              <th scope="col">Memory stranded</th>
              <th scope="col">To survive one</th>
              <th scope="col">Homeless if the worst one fails</th>
              <th scope="col">Trace</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const shown = r.scenarioId === current;
              return (
                <tr key={r.scenarioId} className={shown ? "pack-compare-shown" : undefined}>
                  <th scope="row">{r.processorName}</th>
                  <td>{fmt(r.memoryCeilingGb)} GB</td>
                  <td>{r.serverCount}</td>
                  <td>{r.binding ? BINDING[r.binding] : "nothing: one server holds it"}</td>
                  <td>{fmt(r.strandedCores)}</td>
                  <td>{fmt(r.strandedMemoryGb)} GB</td>
                  <td>{r.serversForNPlusOne} servers</td>
                  <td>{r.homelessOnWorstLoss}</td>
                  <td>
                    {shown ? (
                      "shown above"
                    ) : (
                      <button onClick={() => onChoose(r.scenarioId)}>Play</button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Computed by the same engine with only the processor changed. The
        memory ceiling follows the core type, as Dell&apos;s manual lists it.
        The engine counts one vCPU per physical core and takes no account of
        how fast a core is. &quot;To survive one&quot; is the fewest servers,
        by this method, at which the workloads of any one failed server find
        room on the others: a capacity check, not a downtime figure.
      </p>
    </div>
  );
}
