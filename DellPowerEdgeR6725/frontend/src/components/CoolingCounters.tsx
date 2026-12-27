import { useState } from "react";
import type { CoolingState, NearestResponse, Options, Order, OrderRequest, VerdictCell } from "../types";
import { NearestOrders } from "./NearestOrders";

const fmt = (n: number) => n.toLocaleString("en-US");

// The words for one cell of Dell's tables. Every value is read from the cell.
export function cellText(c: VerdictCell): string {
  switch (c.kind) {
    case "air":
      return `${c.fan} fan · ${c.maxInletC} °C`;
    case "air-restricted":
      return `${c.fan} fan · max ${c.maxInletC} °C`;
    case "dlc-required":
      return "Require DLC";
    case "not-supported":
      return "Not supported";
    case "not-listed":
      return "No matrix row";
  }
}

// What Dell's tables say for this order, and the heat ledger at the cursor.
export function CoolingCounters({
  order,
  state,
  stepIndex,
  stepCount,
  nearest,
  onOrder,
}: {
  order: Order | null;
  state: CoolingState | null;
  stepIndex: number;
  stepCount: number;
  // The nearest air orders for this order (GET /api/nearest); drawn only
  // where the list is not empty, and only with a way to load one.
  nearest?: NearestResponse | null;
  onOrder?: (o: OrderRequest) => void;
}) {
  return (
    <div className="an-panel">
      <h2>Verdict and heat</h2>
      {order && (
        <>
          <div className={`verdict verdict-${order.verdict.kind}`}>
            {cellText(order.verdict)}
            {order.refused ? " · order refused" : ""}
          </div>
          <p className="mini verdict-reason">{order.reason}</p>
          {order.conflict && (
            <p className="mini verdict-conflict">{order.conflict.note}</p>
          )}
          {onOrder && <NearestOrders nearest={nearest ?? null} onOrder={onOrder} />}
        </>
      )}
      <div className="stat">
        <span>step</span>
        <span>
          {stepCount > 0 ? stepIndex + 1 : 0} / {stepCount}
        </span>
      </div>
      <div className="stat">
        <span>processor heat</span>
        <span>{fmt(state?.cpuWatts ?? 0)} W</span>
      </div>
      <div className="stat">
        <span>system draw</span>
        <span>{fmt(state?.systemWatts ?? 0)} W</span>
      </div>
      <div className="stat">
        <span>heat to liquid</span>
        <span>{fmt(state?.heatToLiquidWatts ?? 0)} W</span>
      </div>
      <div className="stat">
        <span>heat to air</span>
        <span>{fmt(state?.heatToAirWatts ?? 0)} W</span>
      </div>
      <div className="stat">
        <span>DLC modules fitted</span>
        <span>{state?.coldPlates ?? 0}</span>
      </div>
      <div className="stat">
        <span>air needed (20 K rise)</span>
        <span>{state?.airflowM3H ?? 0} m³/h</span>
      </div>
      <div className="stat">
        <span>speed through the 1U face</span>
        <span>{state?.faceVelocityMs ?? 0} m/s</span>
      </div>
      <div className="stat">
        <span>through a face twice as tall</span>
        <span>{state?.faceVelocityTwoUMs ?? 0} m/s</span>
      </div>
      {order && (
        <>
          <div className="stat">
            <span>memory</span>
            <span>
              {order.dimmSlots} x {order.dimmGb} GB = {fmt(order.memoryGb)} GB
            </span>
          </div>
          {order.psuWatts > 0 && (
            <div className="stat">
              <span>power supplies</span>
              <span>
                2 x {fmt(order.psuWatts)} W, {order.psuMode}
              </span>
            </div>
          )}
        </>
      )}
      {order && order.conditions.length > 0 && (
        <>
          <h3 className="sub-h">What {order.ashrae} takes away</h3>
          <ul className="conditions">
            {order.conditions.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Verdicts are Dell&apos;s tables. Processor watts are Dell&apos;s TDP;
        the other watts, the 20 K air rise and the supply pick are
        illustrative. Heat to liquid plus heat to air equals the draw on every
        step.
      </div>
    </div>
  );
}

// The same processor in every chassis at every class: the 24 cells of
// Dell's tables the order could have landed on. A cell is a button that
// picks that chassis and class.
export function VerdictGrid({
  order,
  options,
  current,
  onOrder,
}: {
  order: Order;
  options: Options;
  current: OrderRequest;
  onOrder: (o: OrderRequest) => void;
}) {
  const classes = options.classes.map((c) => c.id);
  // The split cell under focus or the pointer; its two readings are written
  // out under the table.
  const [shown, setShown] = useState<string | null>(null);
  const split = order.alternatives.filter((a) => a.conflict);
  const shownNote = split.find((a) => a.chassisId === shown)?.conflict?.note;
  return (
    <section className="an-card verdict-grid-card">
      <h3 className="grid-title">
        The EPYC {order.cpuModel} ({order.cpuTdpWatts} W) in every chassis and room
      </h3>
      <p className="mini">
        Dell&apos;s Table 37 for A2, and the air tables for A3 and A4. The
        order&apos;s own cell has a border. Pick a cell to play that order.
        {split.length > 0 &&
          " A split corner marks a cell where Dell's two tables give different answers."}
      </p>
      <div className="verdict-grid-scroll">
        <table className="verdict-grid">
          <thead>
            <tr>
              <th scope="col">Drive chassis</th>
              {classes.map((k) => (
                <th scope="col" key={k}>
                  {k}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {options.chassis.map((ch) => (
              <tr key={ch.id}>
                <th scope="row">{ch.label}</th>
                {classes.map((k) => {
                  const c = order.alternatives.find(
                    (a) => a.chassisId === ch.id && a.ashrae === k,
                  );
                  if (!c) return <td key={k} />;
                  const mine = ch.id === current.chassis && k === current.ashrae;
                  return (
                    <td key={k}>
                      <button
                        className={`vcell verdict-${c.kind}${mine ? " vcell-mine" : ""}${c.conflict ? " vcell-split" : ""}`}
                        aria-pressed={mine}
                        aria-label={`${ch.label} at ${k}: ${cellText(c)}${c.conflict ? `. ${c.conflict.note}` : ""}`}
                        title={c.conflict?.note}
                        onFocus={() => setShown(c.conflict ? ch.id : null)}
                        onBlur={() => setShown(null)}
                        onMouseEnter={() => setShown(c.conflict ? ch.id : null)}
                        onMouseLeave={() => setShown(null)}
                        onClick={() => onOrder({ ...current, chassis: ch.id, ashrae: k })}
                      >
                        {cellText(c)}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {shownNote && (
        <p className="mini verdict-conflict" aria-hidden="true">
          {options.chassis.find((ch) => ch.id === shown)?.label} at A2. {shownNote}
        </p>
      )}
    </section>
  );
}
