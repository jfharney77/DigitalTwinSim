import type { HealResponse, HealStep } from "../types";

/** "Can this pool lose a node?": the heal line explained, the current step's
 *  verdict, the pool-size table and Dell's own sentences. Every number is
 *  read from /api/heal. */
export function HealCard({ heal, step }: { heal: HealResponse; step: HealStep | null }) {
  return (
    <section className="heal-card" aria-label={heal.title}>
      <h3>{heal.title}</h3>
      {step && <p className="heal-reading">{step.reading}</p>}
      <p className="mini">{heal.explanation}</p>
      <table className="pool-table heal-share-table">
        <caption className="mini">
          How full a pool at {heal.protection} may be and still re-protect a
          lost node, as a share of its usable space (twin's estimate)
        </caption>
        <thead>
          <tr>
            <th scope="col">Nodes in the pool</th>
            <th scope="col">Left after a loss</th>
            <th scope="col">Heal line</th>
          </tr>
        </thead>
        <tbody>
          {heal.table.map((r) => (
            <tr key={r.nodes}>
              <th scope="row">{r.nodes}</th>
              <td>
                {r.survivors}
                {r.survivorsBelowPoolMinimum ? ", under the pool minimum" : ""}
              </td>
              <td>
                {r.healSharePercent}%
                {r.cappedSharePercent !== r.healSharePercent
                  ? ` (${r.cappedSharePercent}% if the stripe stops at 16+2)`
                  : ""}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {step && (
        <ul className="mini heal-guides">
          {step.pools
            .filter((p) => p.provisioned)
            .map((p) => (
              <li key={p.poolId}>
                {p.model} pool, {p.usedTb} TB in use: heal line {p.healLineTb} TB.
                {p.dellFreeBandLowTb !== null && p.dellFreeBandHighTb !== null && (
                  <>
                    {" "}Dell's 15 to 20% free for small clusters is{" "}
                    {p.dellFreeBandLowTb} to {p.dellFreeBandHighTb} TB here.
                  </>
                )}{" "}
                Dell's default hot-spare reserve of one drive ({p.vhsReserveTb} TB raw)
                denies new writes past about {p.writesDeniedAboveTb} TB.
              </li>
            ))}
        </ul>
      )}
      <p className="mini">{heal.derivation}</p>
      <ul className="mini heal-sources">
        {heal.sources.map((s) => (
          <li key={s.quote}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
            : "{s.quote}" {s.settles}
          </li>
        ))}
      </ul>
    </section>
  );
}
