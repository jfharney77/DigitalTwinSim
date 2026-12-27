import type { Figure, LineRow } from "../types";

const BASIS_LABEL: Record<Figure["basis"], string> = {
  dell: "Dell",
  derived: "Dell's figures divided",
  assumed: "the twin's estimate",
};

const ma = (x: number | null) => (x === null ? "not published" : `${x.toFixed(1)} mA`);
const hours = (x: number | null) => (x === null ? "not published" : `${x} h`);

// The line with Dell's hours and the current behind each, then every figure
// of the trace with whose it is.
export function LinePanel({
  line,
  lineNote,
  figures,
  figuresNote,
}: {
  line: LineRow[];
  lineNote: string;
  figures: Figure[];
  figuresNote: string;
}) {
  if (line.length === 0) return null;
  const modes = line[0].runTimes;
  return (
    <section className="an-card line-panel">
      <h2>The line, as currents</h2>
      <div className="line-scroll">
        <table className="host-table line-table">
          <thead>
            <tr>
              <th>Headset</th>
              <th>Pack</th>
              {modes.map((m) => (
                <th key={m.id}>{m.label}</th>
              ))}
              <th>Battery</th>
            </tr>
          </thead>
          <tbody>
            {line.map((row) => (
              <tr key={row.id} className={row.id === "wl527" ? "host-heard" : undefined}>
                <td>
                  {row.model}
                  <span className="host-terms">{row.status}</span>
                </td>
                <td>{row.capacityMah} mAh</td>
                {row.runTimes.map((t) => (
                  <td key={t.id}>
                    {hours(t.hours)}
                    <span className="host-terms">{ma(t.currentMa)}</span>
                  </td>
                ))}
                <td>
                  {row.replaceable ? "replaceable" : "no pack listed as a part"}
                  <span className="host-terms">
                    <a href={row.sourceUrl} target="_blank" rel="noreferrer">
                      {row.source}
                    </a>
                    , read {row.readOn}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">{lineNote}</p>
      {line
        .filter((row) => row.replaceableNote.includes(". "))
        .map((row) => (
          <p className="mini" key={row.id}>
            {row.model}: {row.replaceableNote.slice(row.replaceableNote.indexOf(". ") + 2)}
          </p>
        ))}
      <h2 className="line-second">Whose numbers these are</h2>
      <table className="host-table figures-table">
        <thead>
          <tr>
            <th>Figure</th>
            <th>Value</th>
            <th>Whose</th>
          </tr>
        </thead>
        <tbody>
          {figures.map((f) => (
            <tr key={f.id} className={`basis-${f.basis}`}>
              <td>
                {f.label}
                {f.note && <span className="host-terms">{f.note}</span>}
              </td>
              <td>{f.value}</td>
              <td>{BASIS_LABEL[f.basis]}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{figuresNote}</p>
    </section>
  );
}
