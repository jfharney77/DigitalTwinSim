import type { CpuRow, RuleState } from "../types";

const CAGES: { id: string; short: string }[] = [
  { id: "e3s-8", short: "8 E3.S" },
  { id: "e3s-16", short: "16 E3.S" },
  { id: "sff-8", short: "8 x 2.5\"" },
  { id: "sff-10", short: "10 x 2.5\"" },
  { id: "lff-4", short: "4 x 3.5\"" },
];

// Dell's Table 3 as the twin transcribed it: the fan each processor needs
// behind each front cage, at 35 °C. The step's processor and cage are marked.
export function CpuTable({ state, cpus }: { state: RuleState | null; cpus: CpuRow[] }) {
  if (!cpus.length) return null;
  const sorted = [...cpus].sort((a, b) => b.tdpW - a.tdpW || a.model.localeCompare(b.model));
  return (
    <section className="an-card rule-table">
      <h2>Which fan each processor needs, by front cage (Dell&apos;s Table 3, 35 °C)</h2>
      <table className="an-table">
        <thead>
          <tr>
            <th>Processor</th>
            <th>TDP</th>
            {CAGES.map((c) => (
              <th key={c.id} className={state?.cage === c.id ? "rule-col-current" : ""}>
                {c.short}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((r) => (
            <tr key={r.model} className={state?.cpu === r.model ? "rule-row-current" : ""}>
              <td>
                {r.model} ({r.cores} {r.kind})
              </td>
              <td>{r.tdpW} W</td>
              {CAGES.map((c) => (
                <td
                  key={c.id}
                  className={`${state?.cage === c.id ? "rule-col-current" : ""} ${r.fans[c.id] === "HPR SLVR" ? "rule-hpr" : ""}`}
                >
                  {r.inTable ? r.fans[c.id] : "no row"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Above 250 W Table 2 also asks for the remote heat sink. The marked row
        and column are this step&apos;s processor and front cage.
      </p>
    </section>
  );
}
