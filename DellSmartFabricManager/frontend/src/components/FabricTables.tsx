import type {
  DriftLine,
  DriftState,
  IntentState,
  LinkState,
  RecablingPlan,
} from "../types";

// The fabric as two tables: one row per leaf-to-spine link and one per
// switch. The counters in the telemetry panel are all derived from these
// by the backend engine.

const short = (id: string) => id.replace("-", " ");

function LinkRow({ l }: { l: LinkState }) {
  const read = l.observedSpine !== null;
  const moved =
    read && (l.observedSpine !== l.cabledSpine || l.observedPort !== l.cabledPort);
  const cls =
    l.status === "mismatch" ? "fabric-drift" : l.status === "match" ? "fabric-ok" : "";
  return (
    <tr>
      <th scope="row">
        {short(l.leaf)} {l.leafPort}
      </th>
      <td>
        {short(l.blueprintSpine)} {l.blueprintPort}
      </td>
      <td className={cls}>
        <div>{read ? `${short(l.observedSpine!)} ${l.observedPort}` : "not read"}</div>
        {moved && (
          <div className="fabric-note">
            cable now on: {short(l.cabledSpine)} {l.cabledPort}
          </div>
        )}
      </td>
      <td className={cls}>{l.status}</td>
      <td>{l.carrying ? "carrying" : l.configured ? "configured" : "—"}</td>
    </tr>
  );
}

const ACTION: Record<string, string> = {
  unplug: "unplug and hold",
  plug: "plug in",
  remove: "take out",
};

const leaves = (ids: string[]) => (ids.length ? ids.map(short).join(", ") : "none");

// DCI-159: the mismatch table turned into an order of work. Every misplaced
// end moves once; the start of each cycle is chosen so no leaf loses its last
// uplink while a cable end is in a technician's hand.
function RecablePlanTable({ plan }: { plan: RecablingPlan }) {
  return (
    <table className="fabric-table recable-plan" style={{ marginTop: 18 }}>
      <caption>
        Recabling plan, from the manager's last reading: {plan.misplacedEnds} misplaced
        end{plan.misplacedEnds === 1 ? "" : "s"} in {plan.cycles.length} cycle
        {plan.cycles.length === 1 ? "" : "s"}
        {plan.chains.length ? ` and ${plan.chains.length} chain${plan.chains.length === 1 ? "" : "s"}` : ""},{" "}
        {plan.cableMoves} cable move{plan.cableMoves === 1 ? "" : "s"}, {plan.swaps} swap
        {plan.swaps === 1 ? "" : "s"}.{" "}
        {plan.starts.map((s) => (
          <span key={s.start}>
            Start at {s.start}:{" "}
            {s.avoidsDarkLeaf
              ? s.startsThatDarkenALeaf.length
                ? `starting at ${s.startsThatDarkenALeaf.join(" or ")} would leave a leaf with no uplink.`
                : "every start keeps each leaf on at least one uplink; the tie goes to blueprint order."
              : "every start leaves a leaf with no uplink for a moment; this one does least harm."}{" "}
          </span>
        ))}
        {plan.procedure}
      </caption>
      <thead>
        <tr>
          <th scope="col">action</th>
          <th scope="col">leaf port</th>
          <th scope="col">cable to</th>
          <th scope="col">ends in hand</th>
          <th scope="col">leaves with no uplink</th>
          <th scope="col">leaves on one spine</th>
        </tr>
      </thead>
      <tbody>
        {plan.moves.map((m, i) => (
          <tr key={i}>
            <td>
              {ACTION[m.action]}
              {m.note && <div className="fabric-note">{m.note}</div>}
            </td>
            <th scope="row">{m.port}</th>
            <td>{m.cable}</td>
            <td>{m.endsOut}</td>
            <td className={m.leavesWithNoUplink.length ? "fabric-drift" : ""}>
              {leaves(m.leavesWithNoUplink)}
            </td>
            <td>{leaves(m.leavesOneSpineFromIsolation)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const ORIGIN: Record<DriftLine["origin"], string> = {
  typed: "typed on the switch",
  adopted: "adopted into the intent",
  waiting: "new intent, not yet pushed",
  held: "held back by the flag",
  removed: "removed by the push",
};

const yes = (b: boolean) => (b ? "yes" : "no");

// TI-053: the lines that differ between the intent, the switches and the
// manager's last reading, and a row per switch with leaf 2 picked out.
export function DriftTables({ state }: { state: DriftState }) {
  return (
    <div className="fabric-wrap">
      <table className="fabric-table drift-table">
        <caption>
          Lines that are not the same in the intent, on the switch and in the
          manager's last reading of it.
          {state.lines.length === 0 ? " At this step there are none." : ""}
        </caption>
        {state.lines.length > 0 && (
          <>
            <thead>
              <tr>
                <th scope="col">switch</th>
                <th scope="col">line</th>
                <th scope="col">in intent</th>
                <th scope="col">on switch</th>
                <th scope="col">last read</th>
                <th scope="col">where it stands</th>
              </tr>
            </thead>
            <tbody>
              {state.lines.map((l) => (
                <tr key={`${l.switch}-${l.line}`}>
                  <th scope="row">{short(l.switch)}</th>
                  <td>{l.line}</td>
                  <td>{yes(l.inIntent)}</td>
                  <td>{yes(l.onSwitch)}</td>
                  <td>{yes(l.inLastReading)}</td>
                  <td className={l.origin === "typed" || l.origin === "held" ? "fabric-drift" : ""}>
                    {ORIGIN[l.origin]}
                    {l.owner && (
                      <div className="fabric-note">
                        {l.owner}: {l.reason}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </>
        )}
      </table>
      <table className="fabric-table" style={{ marginTop: 18 }}>
        <caption>
          The six switches. Lines on a switch are those the manager sent plus
          those typed there.
        </caption>
        <thead>
          <tr>
            <th scope="col">switch</th>
            <th scope="col">lines on switch</th>
            <th scope="col">sent by manager</th>
            <th scope="col">typed</th>
            <th scope="col">intent revision</th>
            <th scope="col">pushes</th>
          </tr>
        </thead>
        <tbody>
          {state.switches.map((s) => (
            <tr key={s.id} className={s.linesTyped || s.pushHeld ? "drift-row" : ""}>
              <th scope="row">{s.name}</th>
              <td>{s.linesOnSwitch}</td>
              <td>{s.linesPushed}</td>
              <td className={s.linesTyped ? "fabric-drift" : ""}>{s.linesTyped}</td>
              <td>{s.intentRevision}</td>
              <td className={s.pushHeld ? "fabric-drift" : ""}>{s.pushHeld ? "held" : "open"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function FabricTables({ state }: { state: IntentState }) {
  return (
    <div className="fabric-wrap">
      <table className="fabric-table">
        <caption>
          The eight leaf-to-spine links at this step. The manager's columns
          show its last reading; a note appears when a cable has moved since.
        </caption>
        <thead>
          <tr>
            <th scope="col">leaf port</th>
            <th scope="col">blueprint says</th>
            <th scope="col">manager last read</th>
            <th scope="col">verdict</th>
            <th scope="col">state</th>
          </tr>
        </thead>
        <tbody>
          {state.links.map((l) => (
            <LinkRow key={l.id} l={l} />
          ))}
        </tbody>
      </table>
      {state.recablingPlan && <RecablePlanTable plan={state.recablingPlan} />}
      <table className="fabric-table" style={{ marginTop: 18 }}>
        <caption>
          The six switches at this step. Lines typed by hand are lines on a
          switch that the manager did not derive.
        </caption>
        <thead>
          <tr>
            <th scope="col">switch</th>
            <th scope="col">role</th>
            <th scope="col">discovered</th>
            <th scope="col">lines derived</th>
            <th scope="col">lines pushed</th>
            <th scope="col">lines typed by hand</th>
          </tr>
        </thead>
        <tbody>
          {state.switches.map((s) => (
            <tr key={s.id}>
              <th scope="row">{s.name}</th>
              <td>{s.role}</td>
              <td>{s.discovered ? "yes" : "no"}</td>
              <td>{s.linesDerived}</td>
              <td className={s.configured ? "fabric-ok" : ""}>{s.linesPushed}</td>
              <td>{s.linesTyped}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
