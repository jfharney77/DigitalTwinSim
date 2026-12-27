// The Pro Precision 7 T1 (GET /api/t1, DCI-297): the 15-litre sibling's
// supply ledger. Every number is the backend's; the checkbox is the opt-in
// turbo clamp, which refetches with ?enforce=true.
import { useEffect, useState } from "react";
import { fetchT1 } from "../api";
import { t1CellText, t1PresetText } from "../t1Ledger";
import type { T1Response } from "../types";

export function T1Panel({ level }: { level: number }) {
  const [enforce, setEnforce] = useState(false);
  const [data, setData] = useState<T1Response | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let stale = false;
    fetchT1(enforce)
      .then((d) => {
        if (!stale) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, enforce]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const c = data.comparison;
  return (
    <section className="spike-panel t1-panel">
      <h3>{data.title}</h3>
      <p className="spike-intro">{data.intro}</p>
      <label className="t1-enforce">
        <input type="checkbox" checked={enforce} onChange={(e) => setEnforce(e.target.checked)} />{" "}
        Hold the turbo to what the supply leaves (this twin&apos;s rule)
      </label>
      <p className="mini t1-rule">{data.rule}</p>
      <div className="spike-scroll">
        <table className="fit-table spike-table t1-table">
          <caption className="mini">
            {data.cpuName}, {data.cpuBaseWatts} W base and {data.cpuTurboWatts} W turbo. Each cell:
            what the supply leaves the processor, then the processor and the watts over the rating,
            with the rest of the machine at the estimate in the column head.
          </caption>
          <thead>
            <tr>
              <th scope="col">Supply</th>
              <th scope="col">Card</th>
              {data.restsWatts.map((r) => (
                <th scope="col" key={r}>
                  Rest {r} W (estimate)
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row) => (
              <tr key={`${row.supplyId}|${row.cardId}`}>
                <th scope="row">{row.supplyName}</th>
                <td>
                  {row.cardName}
                  {row.cardWatts ? `, ${row.cardWatts} W` : ""}
                  {row.comingSoon ? " (listed as coming soon)" : ""}
                </td>
                {row.cells.map((cell) => (
                  <td key={cell.restWatts}>
                    {t1CellText(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="mini t1-facts">
        {data.presets.map((p) => (
          <li key={p.id}>
            {p.name}, rest at {data.restsWatts[0]} W: {t1PresetText(p)}.
          </li>
        ))}
        <li>
          The same {c.cpuName} and {c.cardName} in this tower on its {c.supplyName} supply:{" "}
          {t1CellText(c.cell)}.
        </li>
      </ul>
      <p className="spike-finding">{data.notes}</p>
      <ul className="mini t1-facts">
        {data.facts.map((f) => (
          <li key={f.label}>
            {f.label}: {f.value}. Source:{" "}
            {f.url ? (
              <a href={f.url} target="_blank" rel="noreferrer">
                {f.source}
              </a>
            ) : (
              f.source
            )}
          </li>
        ))}
      </ul>
      <p className="mini">Not published: {data.notPublished.join(" ")}</p>
    </section>
  );
}
