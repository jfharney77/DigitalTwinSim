import type { Arithmetic } from "../types";
import { fmtW } from "../ports";
import { BudgetTable } from "./BudgetTable";

const n = (x: number) => x.toLocaleString("en-US");

// Under the trace: Dell's budget table with its arithmetic, what each feed's
// budget covers, the device estimates, and the price. Every number comes
// from the backend's arithmetic block.
export function BudgetCard({ arithmetic }: { arithmetic: Arithmetic }) {
  const a = arithmetic;
  return (
    <div className="an-card budget-card">
      <h2>The budget table and what it buys</h2>

      <BudgetTable rows={a.budgetTable} />
      <p className="mini">
        A 1,600 W supply gives {fmtW(a.psuLowW)} on a 100 to 120 V circuit and{" "}
        {fmtW(a.psuHighW)} on 200 to 240 V (Dell's Installation Guide, as
        quoted). The switch's own maximum is {fmtW(a.ownDrawW)} (Dell, read
        2026-12-18). Two supplies share with a factor: Dell's guide states{" "}
        {a.statedFactor}, which would give {fmtW(a.statedLowTwoW)} on the low
        line; Dell's row is reproduced by {a.reproducingFactor}, and that
        factor is this twin's reading. No row goes above {fmtW(a.portSumW)},
        the sum of the ports.
      </p>

      <h3>What each feed covers</h3>
      <div className="budget-scroll">
        <table className="buys-table">
          <thead>
            <tr>
              <th>Feed</th>
              <th>Budget</th>
              <th>60 W ports alone</th>
              <th>30 W ports alone</th>
              <th>Every port at full power</th>
              <th className="src">Dell's guide says it can power</th>
            </tr>
          </thead>
          <tbody>
            {a.buys.map((b) => (
              <tr key={`${b.internalSupplies}-${b.line}`}>
                <td>
                  {b.internalSupplies} {b.internalSupplies === 1 ? "supply" : "supplies"}, {b.lineRange}
                </td>
                <td>{fmtW(b.budgetW)}</td>
                <td>
                  {b.type3Alone} of {a.type3Ports}
                </td>
                <td>
                  {b.type2Alone} of {a.type2Ports}
                </td>
                <td>{b.bothHalvesFit ? "yes" : `no: ${fmtW(b.bothShortW)} short`}</td>
                <td className="src">{b.dellTurnOn || "not read"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The port counts are this twin's round sum: {a.type2W} W for a 30 W
        port and {a.type3W} W for a 60 W port. Dell's Getting Started Guide
        prints one fewer in each case it gives. Holding back more than{" "}
        {a.guardAboveW} W and at most {a.guardAtMostW} W of the budget would
        give all three of Dell's counts, but no Dell document read names
        such a reserve, so the trace uses the round sum.
      </p>

      <h3>Devices in the trace (estimates)</h3>
      <div className="budget-scroll">
        <table className="devices-table">
          <thead>
            <tr>
              <th>Device</th>
              <th>Port half</th>
              <th>Priority</th>
              <th>Reserved by class</th>
              <th>Asks for over LLDP</th>
              <th>Typical draw</th>
            </tr>
          </thead>
          <tbody>
            {a.devices.map((d) => (
              <tr key={d.id}>
                <td>{d.name}</td>
                <td>{d.portType === 2 ? `${a.type2W} W` : `${a.type3W} W`}</td>
                <td>{d.priority}</td>
                <td>{fmtW(d.classReserveW)}</td>
                <td>{fmtW(d.askW)}</td>
                <td>{fmtW(d.drawW)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The request and draw figures and the priorities are estimates and
        choices made for this example, not Dell's and not a device maker's.
        This run reserves {a.mode === "lldp" ? "what each device asks for" : "by class"}.
        Ports are offered power by priority and then lowest port number,
        and turned off in the reverse order. That order is the twin's
        assumption: Dell's OS6 guide was not read.
      </p>

      <h3>Maximum draw and price</h3>
      <dl className="budget-figures">
        <div>
          <dt>Maximum draw (Dell spec sheet)</dt>
          <dd>{fmtW(a.maxDrawW)}</dd>
        </div>
        <div>
          <dt>Total PoE budget + switch</dt>
          <dd>
            {n(a.totalPoeBudgetW)} + {a.ownDrawW} = {fmtW(a.maxDrawComputedW)}
          </dd>
        </div>
        <div>
          <dt>Price, quoted, not re-read</dt>
          <dd className="price">CAD ${a.priceCad.toLocaleString("en-CA", { minimumFractionDigits: 2 })}</dd>
        </div>
      </dl>
      <p className="mini price-note">{a.priceNote}</p>
    </div>
  );
}
