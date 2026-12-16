import type { SiteArithmetic } from "../types";

// DCI-239: what one radio asks of a 25 GbE port, by stream count and
// compression width. Every figure is computed in backend/app/fronthaul.py.
export function FronthaulPanel({ arithmetic: a }: { arithmetic: SiteArithmetic }) {
  const widths = a.fronthaulRows[0]?.cells.map((c) => c.bfpBits) ?? [];
  return (
    <section className="an-panel fronthaul-panel">
      <h2>What one radio link carries</h2>
      <p className="mini">
        Estimated Gb/s for one radio on a {a.carrierMhz} MHz carrier, and the{" "}
        {a.portGbps} GbE ports it needs. This site uses {a.streamsPerRadio}{" "}
        streams at {a.bfpBits} bits: {a.radioPeakGbps.toFixed(2)} Gb/s, so the
        sled runs out of ports before bandwidth.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">Radio</th>
            {widths.map((w) => (
              <th scope="col" key={w}>
                {w} bits
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {a.fronthaulRows.map((r) => (
            <tr key={r.streams}>
              <th scope="row">{r.label}</th>
              {r.cells.map((c) => (
                <td
                  key={c.bfpBits}
                  className={
                    r.streams === a.streamsPerRadio && c.bfpBits === a.bfpBits
                      ? "current"
                      : ""
                  }
                >
                  {c.gbps.toFixed(2)}
                  <br />
                  {c.ports === 1 ? "1 port" : `${c.ports} ports`}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{a.fronthaulNote}</p>
      <p className="mini">
        {a.fronthaulSources.map((s) => (
          <span key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
            <br />
          </span>
        ))}
      </p>
    </section>
  );
}
