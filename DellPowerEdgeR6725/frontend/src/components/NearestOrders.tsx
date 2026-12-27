import type { Move, NearestResponse, OrderRequest } from "../types";
import { cellText } from "./CoolingCounters";
import { moveCost, moveHeading, moveKey, moveOrder, moveRequest } from "../nearestText";

// The nearest orders Dell's tables allow on air, under a refusal or a capped
// cell. Each line is a button that loads that order. The list is a search of
// the same tables the verdict was read from; it says what the table allows
// and nothing about speed or price.
function MoveList({
  moves,
  classMaxC,
  onOrder,
}: {
  moves: Move[];
  classMaxC: number;
  onOrder: (o: OrderRequest) => void;
}) {
  return (
    <ul className="nearest-list">
      {moves.map((m) => (
        <li key={moveKey(m)}>
          <button
            className={`nearest-move verdict-${m.cell.kind}`}
            title={m.note}
            aria-label={`${moveHeading(m)}: ${moveOrder(m)}. ${cellText(m.cell)}. ${moveCost(m, classMaxC).join(", ")}.${m.cell.conflict ? " Dell's two tables disagree on this cell." : ""} Play this order.`}
            onClick={() => onOrder(moveRequest(m))}
          >
            <span className="nearest-what">{moveHeading(m)}</span>
            <span className="nearest-order">{moveOrder(m)}</span>
            <span className="nearest-cell">{cellText(m.cell)}</span>
            <span className="nearest-cost">
              {moveCost(m, classMaxC).join(" · ")}
              {m.cell.conflict ? " · Dell's two tables disagree here" : ""}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}

export function NearestOrders({
  nearest,
  onOrder,
}: {
  nearest: NearestResponse | null;
  onOrder: (o: OrderRequest) => void;
}) {
  if (!nearest || (nearest.moves.length === 0 && nearest.fullClass.length === 0)) return null;
  const top = nearest.classMaxInletC;
  // A full-class move already in the list above is not repeated.
  const listed = new Set(nearest.moves.map(moveKey));
  const fullOnly = nearest.fullClass.filter((m) => !listed.has(moveKey(m)));
  return (
    <div className="nearest">
      {nearest.moves.length > 0 && (
        <>
          <h3 className="sub-h">Nearest air orders</h3>
          <MoveList moves={nearest.moves} classMaxC={top} onOrder={onOrder} />
        </>
      )}
      {fullOnly.length > 0 && (
        <>
          <h3 className="sub-h">
            On air for the full {top} °C of {nearest.ashrae}
          </h3>
          <MoveList moves={fullOnly} classMaxC={top} onOrder={onOrder} />
        </>
      )}
      <p className="mini nearest-ranking">
        Read from Dell&apos;s Table 37 and Tables 38 to 44, with the room
        class kept. {nearest.ranking} A different drive type is marked, not
        ranked.
      </p>
      <details className="nearest-explain">
        <summary>{nearest.explainTitle}</summary>
        <p className="mini">{nearest.explain}</p>
      </details>
    </div>
  );
}
