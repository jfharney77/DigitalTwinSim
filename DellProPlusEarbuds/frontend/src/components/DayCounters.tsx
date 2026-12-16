import type { ArbitrationRow, DayPhase, EarbudState, HostStatus } from "../types";

const PHASE_LABEL: Record<DayPhase, string> = {
  "case-closed": "case closed",
  paired: "paired, no link yet",
  connected: "links up, nothing playing",
  media: "media heard",
  switch: "a call takes the audio",
  call: "in a call",
  resume: "media resumes",
  docked: "back in the case",
};

const STATUS_LABEL: Record<HostStatus, string> = {
  paired: "paired, no link",
  connected: "connected, silent",
  playing: "playing, heard",
  paused: "paused by the switch",
  ringing: "ringing",
  "in-call": "in call, heard",
};

const PATH_LABEL = { receiver: "USB-C receiver", bluetooth: "Bluetooth" } as const;
const MODE_LABEL = { anc: "noise cancellation", transparency: "transparency" } as const;
const STREAM_LABEL = { none: "nothing", media: "media", call: "a call" } as const;

export function DayCounters({
  state,
  stepIndex,
  stepCount,
  pairingLimit,
  arbitration,
  arbitrationNote,
}: {
  state: EarbudState | null;
  stepIndex: number;
  stepCount: number;
  pairingLimit: number | null;
  arbitration: ArbitrationRow[];
  arbitrationNote: string;
}) {
  const heard = state?.hosts.find((h) => h.heard) ?? null;
  const paused = state?.hosts.find((h) => h.id === state.pausedHost) ?? null;
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>phase</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>hosts heard</span>
          <span className="hero">{state ? state.hostsHeard : "—"}</span>
        </div>
        <div className="stat">
          <span>hosts connected</span>
          <span>{state ? state.hostsConnected : "—"}</span>
        </div>
        <div className="stat">
          <span>hosts paired</span>
          <span>
            {state ? state.hostsPaired : "—"}
            {state && pairingLimit !== null ? ` of ${pairingLimit}` : ""}
          </span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Pairing list: {state.hostsHeard} heard + {state.hostsWaiting} connected and
            waiting + {state.hostsNotLinked} not linked = {state.hostsPaired} paired
          </div>
        )}
        <div className="stat">
          <span>hosts that want the ears</span>
          <span>{state ? state.hostsWanting : "—"}</span>
        </div>
        <div className="stat">
          <span>heard now</span>
          <span>{heard ? heard.label : "nobody"}</span>
        </div>
        <div className="stat">
          <span>over</span>
          <span>{state?.activePath ? PATH_LABEL[state.activePath] : "—"}</span>
        </div>
        <div className="stat">
          <span>carrying</span>
          <span>{state ? STREAM_LABEL[state.stream] : "—"}</span>
        </div>
        <div className="stat">
          <span>paused host</span>
          <span>{paused ? paused.label : "none"}</span>
        </div>
        <div className="stat">
          <span>listening mode</span>
          <span>{state?.listeningMode ? MODE_LABEL[state.listeningMode] : "not in the ears"}</span>
        </div>
        <div className="stat">
          <span>microphone path</span>
          <span>{state?.micOpen ? "open, through the noise model" : "closed"}</span>
        </div>
        <div className="stat">
          <span>receiver</span>
          <span>{state ? (state.receiverInCase ? "in the case" : "in the laptop") : "—"}</span>
        </div>
        {state && (
          <table className="host-table">
            <thead>
              <tr>
                <th>Host</th>
                <th>Path</th>
                <th>State</th>
              </tr>
            </thead>
            <tbody>
              {state.hosts.map((h) => (
                <tr key={h.id} className={h.heard ? "host-heard" : undefined}>
                  <td>{h.label}</td>
                  <td>{PATH_LABEL[h.path]}</td>
                  <td>{STATUS_LABEL[h.status]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          Hosts heard is 1 whenever anything plays and is never 2. Paired means
          a host is in the earbuds' list; connected means it has a live link;
          heard means its audio is the audio in the ears.
          {pairingLimit !== null
            ? ` The limit of ${pairingLimit} paired devices is Dell's figure.`
            : ""}{" "}
          Which host wins is this twin's own rule, because Dell does not
          publish one. Times are illustrative, and the trace models no battery.
        </div>
      </div>
      {arbitration.length > 0 && (
        <div className="an-panel">
          <h2>Who gets the ears</h2>
          <table className="host-table">
            <thead>
              <tr>
                <th>Heard now</th>
                <th>Then</th>
                <th>Heard after</th>
              </tr>
            </thead>
            <tbody>
              {arbitration.map((row) => (
                <tr key={row.id} title={row.basis}>
                  <td>{row.incumbent}</td>
                  <td>{row.challenger}</td>
                  <td>
                    {row.outcome}
                    <span className="host-terms">{row.loser}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            {arbitrationNote}
          </div>
        </div>
      )}
    </>
  );
}
