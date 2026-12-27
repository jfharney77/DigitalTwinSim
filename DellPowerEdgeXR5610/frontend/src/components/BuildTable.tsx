import type { BuildRow, PartLine, SupplyRow } from "../types";

const show = (v: number | null) => (v === null ? "no row" : `${v} °C`);

// The four pinned builds in both chassis, and every part's own line. All
// values come from the backend (app/rules.py); nothing is computed here.
export function BuildTable({
  builds,
  parts,
  altitudeCase,
  openQuestions,
  supplyRows = [],
}: {
  builds: BuildRow[];
  parts: PartLine[];
  altitudeCase: string[];
  openQuestions: string[];
  supplyRows?: SupplyRow[];
}) {
  if (builds.length === 0) return null;
  return (
    <div className="an-card uc-build xr-builds">
      {supplyRows.length > 0 && (
        <>
          <h3>Two supplies or one, {supplyRows[0].chassis} accessed</h3>
          <table className="xr-supplies">
            <thead>
              <tr>
                <th scope="col">Build</th>
                <th scope="col">Two supplies</th>
                <th scope="col">One supply</th>
              </tr>
            </thead>
            <tbody>
              {supplyRows.map((r) => (
                <tr key={r.buildId}>
                  <th scope="row" className="uc-part">{r.name}</th>
                  <td>{show(r.twoSuppliesC)}</td>
                  <td>{show(r.oneSupplyC)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <h3>{builds.length === 4 ? "Four" : "Five"} builds, two chassis</h3>
      <table>
        <thead>
          <tr>
            <th scope="col">Build</th>
            <th scope="col">Front accessed</th>
            <th scope="col">Rear accessed</th>
            <th scope="col">Orientation cost</th>
            <th scope="col">What binds</th>
          </tr>
        </thead>
        <tbody>
          {builds.map((b) => (
            <tr key={b.id}>
              <th scope="row" className="uc-part">{b.name}</th>
              <td>{show(b.frontC)}</td>
              <td>{show(b.rearC)}</td>
              <td>{b.orientationCostC === null ? "n/a" : `${b.orientationCostC} °C`}</td>
              <td className="uc-why">{b.why}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>At altitude</h3>
      <ul className="mini">
        {altitudeCase.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <h3>Every part&apos;s line</h3>
      <table className="xr-parts">
        <thead>
          <tr>
            <th scope="col">Part</th>
            <th scope="col">Front accessed</th>
            <th scope="col">Rear accessed</th>
            <th scope="col">Tables</th>
          </tr>
        </thead>
        <tbody>
          {parts.map((p) => (
            <tr key={p.partId} className={p.inBuild ? "xr-in-build" : ""}>
              <th scope="row" className="uc-part">
                {p.name}
                {p.inBuild ? " (in this build)" : ""}
              </th>
              <td>{show(p.frontC)}</td>
              <td>{show(p.rearC)}</td>
              <td className="uc-why">
                {p.frontTable}; {p.rearTable}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Open questions</h3>
      <ul className="mini xr-open">
        {openQuestions.map((q) => (
          <li key={q}>{q}</li>
        ))}
      </ul>
    </div>
  );
}
