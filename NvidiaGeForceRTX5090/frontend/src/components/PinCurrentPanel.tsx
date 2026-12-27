import type { SharingRow } from "../types";
import {
  BAR_SCALE_AMPS,
  barLabel,
  cardReading,
  heatLabel,
  panelSummary,
  pinBars,
  ratingFraction,
  totalWireHeat,
  wireLook,
  wireTint,
} from "../pinGlyphs";
import type { PanelMode } from "../pinGlyphs";

// The current on each of the six 12 V pins, drawn from the API's sharing
// rows (engine.py: sharing_table). Six bars against the pin rating, the wire
// under each tinted by its heating, and the card's one reading beside them:
// the toggle moves the bars and leaves the reading where it was.

const W = 470;
const H = 200;
const LEFT = 62;
const TOP = 28;
const BASE = 128; // y of 0 A
const BAR_W = 22;
const PITCH = 36;
const METER_X = 352;

const y = (fraction: number) => BASE - fraction * (BASE - TOP);

// Wire colour by heat: the muted token at the even share, towards the error
// token as the heat climbs. Tokens only, so both themes follow.
export function wireColour(hot: number): string {
  return `color-mix(in srgb, var(--dell-error) ${Math.round(hot * 100)}%, var(--dell-muted))`;
}

export function PinCurrentPanel({
  rows,
  contacts,
  onContacts,
  mode,
  stepAmps,
  evenAmps,
  withWire,
}: {
  rows: SharingRow[];
  contacts: string;
  onContacts: (id: string) => void;
  mode: PanelMode;
  // The connector's current at the trace's step, for the status line.
  stepAmps: number;
  evenAmps: number;
  // The same contacts with each wire's own resistance in the path, from the
  // twin's connector model (GET /api/connector). Absent until it arrives.
  withWire?: { goodAmps: number; poorAmps: number; wireMohm: number; limitMohm: number } | null;
}) {
  const row = rows.find((r) => r.id === contacts) ?? rows[0];
  if (!row) return null;
  const bars = pinBars(row);
  const tint = wireTint(row, evenAmps);
  const total = totalWireHeat(row, evenAmps);
  const rating = row.pinRatingAmps;
  const ry = y(ratingFraction(rating));
  const flowing = mode !== "empty";
  const reading = flowing ? cardReading(row) : 0;

  return (
    <section className={`pin-current pin-current-${mode}`} data-contacts={row.id}>
      <h3>Current on each 12 V pin</h3>
      <div className="pin-toggle" role="group" aria-label="Contact resistance">
        {rows.map((r) => (
          <button
            key={r.id}
            type="button"
            aria-pressed={r.id === row.id}
            className={r.id === row.id ? "active" : ""}
            onClick={() => onContacts(r.id)}
          >
            {r.id === "even" ? "Even contacts" : r.id === "uneven" ? "Uneven contacts" : r.name}
          </button>
        ))}
      </div>
      <p className="pin-status" aria-live="polite">
        {mode === "empty" &&
          "No current yet: the sense pins set the limit before any current flows."}
        {mode === "partial" &&
          `This step carries ${stepAmps.toFixed(2)} A. The outlined bars show full load, ${row.connectorWatts} W and ${cardReading(row).toFixed(2)} A, where the split matters.`}
        {mode === "full" &&
          `Full load: ${row.connectorWatts} W through the connector, ${cardReading(row).toFixed(2)} A in total.`}
      </p>
      <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label={panelSummary(row, evenAmps, mode)}>
        {[0, 10, 20].map((a) => (
          <text key={a} x={LEFT - 8} y={y(a / BAR_SCALE_AMPS) + 3} textAnchor="end">
            {a} A
          </text>
        ))}
        <path className="pin-axis" d={`M${LEFT} ${TOP}V${BASE}H${LEFT + 6 * PITCH + 4}`} />
        {bars.map((b, i) => {
          const x = LEFT + 10 + i * PITCH;
          const top = y(b.fraction);
          const look = wireLook(tint[i]);
          return (
            <g key={b.pin} role="img" aria-label={flowing ? barLabel(b, rating) : `pin ${b.pin}, no current`}>
              <rect className="pin-track" x={x} y={TOP} width={BAR_W} height={BASE - TOP} />
              {flowing && (
                <rect
                  className={`pin-bar${b.over ? " pin-bar-over" : ""}`}
                  x={x}
                  y={top}
                  width={BAR_W}
                  height={BASE - top}
                />
              )}
              {flowing && (
                <text className="pin-value" x={x + BAR_W / 2} y={TOP - 5} textAnchor="middle">
                  {b.amps.toFixed(2)}
                </text>
              )}
              <text x={x + BAR_W / 2} y={BASE + 13} textAnchor="middle">
                pin {b.pin}
              </text>
              <line
                className="pin-wire"
                x1={x + BAR_W / 2}
                x2={x + BAR_W / 2}
                y1={BASE + 20}
                y2={BASE + 46}
                style={
                  flowing
                    ? { stroke: wireColour(look.hot), opacity: look.strength }
                    : undefined
                }
              />
              {flowing && (
                <text x={x + BAR_W / 2} y={BASE + 60} textAnchor="middle">
                  {heatLabel(tint[i])}
                </text>
              )}
            </g>
          );
        })}
        <path className="pin-rating" d={`M${LEFT} ${ry}H${LEFT + 6 * PITCH + 4}`} />
        <text x={LEFT + 6 * PITCH + 8} y={ry + 3}>
          rating {rating} A
        </text>
        <text x={LEFT - 8} y={BASE + 36} textAnchor="end">
          wire heat
        </text>
        <g role="img" aria-label={`${mode === "partial" ? "At full load the card reads" : "The card reads"} ${reading.toFixed(2)} amps, one sum for six pins`}>
          <rect className="pin-meter" x={METER_X} y={TOP + 22} width={W - METER_X - 4} height={70} rx={2} />
          <text x={METER_X + 10} y={TOP + 40}>
            {mode === "partial" ? "At full load it reads" : "The card reads"}
          </text>
          <text className="pin-meter-value" x={METER_X + 10} y={TOP + 64}>
            {reading.toFixed(2)} A
          </text>
          <text x={METER_X + 10} y={TOP + 82}>
            one sum, six pins
          </text>
        </g>
      </svg>
      <p className="mini">
        {flowing
          ? row.id === "even"
            ? "Every pin carries the same current and stays under its rating. "
            : `${bars.filter((b) => b.over).length} of ${bars.length} pins are over the ${rating} A rating, and the six wires together make ${total.toFixed(1)} times the heat of an even share. `
          : ""}
        The card joins the six pins before it measures, so its reading is the
        same whichever way the contacts share: switch between the two and the
        bars move while the reading stays.
      </p>
      <p className="mini">
        {row.basis} The amps are this twin&apos;s arithmetic on those
        resistances, not a measurement of any card. Wire heat is each
        wire&apos;s current squared over the even share&apos;s, which assumes
        all six wires have the same resistance; the colour under each bar and
        on the map follows it. The {rating} A rating is Intel&apos;s ATX 3.1
        design guide.
        {row.id === "uneven" && withWire
          ? ` These bars count the contacts alone. With each wire's ${withWire.wireMohm} mΩ also in the path, this twin's connector model gives ${withWire.goodAmps} A on the two good pins and ${withWire.poorAmps} A on the others for the same contacts (Use cases has that model). An 11 mΩ contact is outside the guide's limit of under ${withWire.limitMohm} mΩ.`
          : ""}
      </p>
    </section>
  );
}
