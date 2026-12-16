import type { Change, RoomState, RoomVerdict } from "../types";

// The room-limit thermometer: 10 to 45 °C, the ASHRAE class tops marked,
// the limit as a filled bar. A refused build draws no bar.
function Thermometer({ limitC }: { limitC: number | null }) {
  const lo = 10;
  const hi = 45;
  const pct = (c: number) => ((c - lo) / (hi - lo)) * 100;
  return (
    <div className="thermo" role="img" aria-label={limitC === null ? "not allowed" : `room limit ${limitC} °C`}>
      <div className="thermo-track">
        {limitC !== null && <div className="thermo-fill" style={{ width: `${pct(limitC)}%` }} />}
        {[35, 40, 45].map((c, i) => (
          <span key={c} className="thermo-mark" style={{ left: `${pct(c)}%` }}>
            {["A2", "A3", "A4"][i]}
          </span>
        ))}
      </div>
    </div>
  );
}

function limitText(v: RoomVerdict): string {
  return v.limitC === null ? "not allowed" : `${v.limitC} °C (${v.ashraeClass})`;
}

function bestChangeText(v: RoomVerdict): string {
  if (v.bestChange) {
    const cost = v.bestChangeCost ? ` Cost: ${v.bestChangeCost}.` : "";
    return `Best single change (the twin's ranking): ${v.bestChange}, ${v.bestChangeC} °C.${cost}`;
  }
  if (v.drivesOnlyFixC !== null) {
    return `No single change that keeps a drive bay raises the limit. Removing the backplane would reach ${v.drivesOnlyFixC} °C, but gives up every drive.`;
  }
  return "No single change raises the limit.";
}

function baysText(c: Change): string {
  if (!c.cageSwap) return String(c.baysBefore);
  const swap = `${c.baysBefore} to ${c.baysAfter}`;
  if (c.baysBefore > 0 && c.baysAfter === 0) return `${swap}, gives up every drive`;
  return c.losesThreeFive ? `${swap}, loses 3.5-inch` : swap;
}

// Every single change the twin tried, in its order: least given up first.
function Changes({ changes }: { changes: Change[] }) {
  return (
    <table className="cells changes">
      <thead>
        <tr>
          <th scope="col">Single change</th>
          <th scope="col">Room</th>
          <th scope="col">Bays</th>
        </tr>
      </thead>
      <tbody>
        {changes.map((c) => (
          <tr key={c.label}>
            <td>{c.label}</td>
            <td>{c.limitC === null ? "not allowed" : `${c.limitC} °C`}</td>
            <td>{baysText(c)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// One verdict, as Dell's tables give it: each part's cell, the limit, the fans.
export function VerdictBody({ verdict: v }: { verdict: RoomVerdict }) {
  return (
    <>
      <p className={v.limitC === null ? "verdict refused" : "verdict ok"}>
        <strong className="room-limit">{limitText(v)}</strong>
        {v.limitC === null
          ? ` · ${v.refusedBy} is Not supported in this cage`
          : v.everyPartTies
            ? " · every part ties: nothing in particular sets it"
            : ` · set by ${v.limiting.join(" and ")}`}
      </p>
      <Thermometer limitC={v.limitC} />
      <table className="cells">
        <tbody>
          {v.cells.map((c) => (
            <tr key={c.id} className={c.limiting ? "limiting" : ""}>
              <td>{c.label}</td>
              <td>{c.power}</td>
              <td>{c.maxC === null ? "Not supported" : `${c.maxC} °C`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {v.exclusions.length > 0 && <p className="mini">No A3/A4: {v.exclusions.join("; ")}.</p>}
      <p className="mini">
        Fans: zone 1 {v.fanZone1}, fans 2-6 {v.fans26}, capped at {v.fanCapPct} %. Heat sink: {v.heatSink}.
      </p>
      <p className="mini best-change">{bestChangeText(v)}</p>
    </>
  );
}

export function RoomCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: RoomState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      {state ? <VerdictBody verdict={state.verdict} /> : "—"}
      <div className="mini">Every cell is Dell&apos;s Table 3; the limit is the lowest one.</div>
    </div>
  );
}

export function VerdictPanel({ verdict }: { verdict: RoomVerdict }) {
  return (
    <section className="an-panel verdict-panel">
      <h2>Your build, by Dell&apos;s tables</h2>
      <VerdictBody verdict={verdict} />
      <Changes changes={verdict.changes} />
    </section>
  );
}
