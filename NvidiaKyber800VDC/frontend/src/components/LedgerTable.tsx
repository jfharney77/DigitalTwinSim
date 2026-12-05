import type { Arithmetic, LedgerRow } from "../types";

// Both ledgers at the rated megawatt, stage by stage. Every row is
// in = out + loss in whole watts and each row's output is the next row's
// input, so the totals close exactly (backend/tests/test_engine.py).

const nf = new Intl.NumberFormat("en-US");

const KIND_TEXT: Record<LedgerRow["kind"], string> = {
  transform: "transformer",
  acdc: "AC to DC",
  dcac: "DC to AC",
  dcdc: "DC to DC",
  conductor: "conductor",
};

function Ledger({
  title,
  rows,
  active,
}: {
  title: string;
  rows: LedgerRow[];
  active: Set<string>;
}) {
  const loss = rows.reduce((sum, r) => sum + r.lossWatts, 0);
  const first = rows[0];
  const last = rows[rows.length - 1];
  return (
    <div className="ledger-col">
      <h3>{title}</h3>
      <table>
        <thead>
          <tr>
            <th>Stage</th>
            <th>Where</th>
            <th>In, W</th>
            <th>Loss, W</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr
              key={r.id}
              className={r.regionId && active.has(r.regionId) ? "ledger-live" : ""}
            >
              <td>
                <span className="uc-part">{r.label}</span>
                <div className="uc-why">
                  {r.fromLabel === r.toLabel
                    ? r.fromLabel
                    : `${r.fromLabel} to ${r.toLabel}`}{" "}
                  · {KIND_TEXT[r.kind]}
                </div>
              </td>
              <td>{r.zone}</td>
              <td className="num">{nf.format(r.inWatts)}</td>
              <td className="num">{nf.format(r.lossWatts)}</td>
            </tr>
          ))}
          <tr>
            <td>
              <span className="uc-part">Delivered to silicon</span>
              <div className="uc-why">
                grid {nf.format(first.inWatts)} = delivered{" "}
                {nf.format(last.outWatts)} + loss {nf.format(loss)}
              </div>
            </td>
            <td />
            <td className="num">{nf.format(last.outWatts)}</td>
            <td className="num">{nf.format(loss)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

export function LedgerTable({
  ledger,
  cfLedger,
  arithmetic,
  active,
  labRun = false,
}: {
  ledger: LedgerRow[];
  cfLedger: LedgerRow[];
  arithmetic: Arithmetic | null;
  active: Set<string>;
  // True while the ledger is a reader's lab scenario.
  labRun?: boolean;
}) {
  if (ledger.length === 0 || cfLedger.length === 0) return null;
  return (
    <div className="an-card uc-build ledger">
      <h3>{labRun ? "Your path's ledger, beside the 54 V design" : "The megawatt's ledger, both ways"}</h3>
      <p className="mini">
        {labRun ? "The power you set" : "One megawatt"} entering the rack busbar, followed back to the grid and
        forward to the silicon. Every row is in = out + loss in whole watts,
        and each row's output is the next row's input.
        {arithmetic &&
          ` End to end: ${arithmetic.endToEndPercent}% at ${arithmetic.busVolts} V DC against ${arithmetic.cfEndToEndPercent}% at 54 V.`}{" "}
        {labRun
          ? "Stage efficiencies are illustrative, and the ones on your path are the ones you set."
          : "Stage efficiencies are illustrative and were chosen to sit inside NVIDIA's claim of up to 5% better end-to-end efficiency; they do not test it."}
      </p>
      <div className="ledger-pair">
        <Ledger
          title={`${arithmetic?.busVolts ?? 800} V DC path${labRun ? " (yours)" : ""}`}
          rows={ledger}
          active={active}
        />
        <Ledger
          title="54 V path (today's design, the counterfactual)"
          rows={cfLedger}
          active={new Set()}
        />
      </div>
    </div>
  );
}
