import type { IntentState, LinkState } from "../types";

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
