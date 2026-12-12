import type { BuildFact, BuildShiftResponse, ColdShiftResponse } from "../types";

function clock(s: number): string {
  return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}`;
}

function Facts({ facts }: { facts: BuildFact[] }) {
  return (
    <details className="setup-facts">
      <summary>Where the figures come from</summary>
      <ul>
        {facts.map((f) => (
          <li key={f.label}>
            {f.label}: {f.value} ({f.url ? <a href={f.url} target="_blank" rel="noreferrer">{f.provenance}</a> : f.provenance}
            {f.read ? `, read ${f.read}` : ""})
          </li>
        ))}
      </ul>
    </details>
  );
}

/** What the chosen build or the cold changes, under the map. */
export function SetupNotes({ build, cold }: { build: BuildShiftResponse | null; cold: ColdShiftResponse | null }) {
  if (cold) {
    return (
      <div className="setup-notes">
        <p>
          The line across each thermometer is {cold.bootThresholdC.toFixed(1)} °C. A full pack colder than that cannot
          give the {cold.bootWatts} W a boot needs.
        </p>
        <table>
          <thead>
            <tr>
              <th>Where the laptop's heat goes</th>
              <th>Interruptions</th>
              <th>Power first lost</th>
              <th>Delivered</th>
              <th>Not served</th>
            </tr>
          </thead>
          <tbody>
            {cold.cases.map((c) => (
              <tr key={c.id} className={c.id === "supplying" ? "played" : undefined}>
                <td>{c.label}{c.id === "supplying" ? " (played above)" : ""}</td>
                <td>{c.powerInterruptions}</td>
                <td>{c.powerLostAtSeconds === null ? "never" : `+${clock(c.powerLostAtSeconds)}`}</td>
                <td>{c.deliveredWh.toFixed(1)} Wh</td>
                <td>{c.unservedWh.toFixed(1)} Wh</td>
              </tr>
            ))}
          </tbody>
        </table>
        {cold.caveats.map((c) => (
          <p key={c}>{c}</p>
        ))}
        <Facts facts={cold.provenance} />
      </div>
    );
  }
  if (!build) return null;
  return (
    <div className="setup-notes">
      <Facts facts={build.facts} />
    </div>
  );
}
