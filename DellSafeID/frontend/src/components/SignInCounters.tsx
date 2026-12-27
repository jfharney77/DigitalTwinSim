import type { DesignRow, HoldingClass, SignInPhase, SignInState } from "../types";

const PHASE_LABEL: Record<SignInPhase, string> = {
  idle: "nothing enrolled",
  enrol: "enrolment",
  store: "stored in the chip",
  capture: "sign-in: capture",
  match: "match inside the chip",
  assert: "answer and sign-in",
  compromise: "host compromised",
  limits: "limits: ReVault",
  aftermath: "aftermath",
};

const CLASS_LABEL: Record<HoldingClass, string> = {
  credential: "credential",
  reference: "reference",
  session: "session",
};

function bytes(n: number): string {
  return `${n.toLocaleString("en-US")} B`;
}

export function SignInCounters({
  state,
  stepIndex,
  stepCount,
  regionLabel,
  designs,
}: {
  state: SignInState | null;
  stepIndex: number;
  stepCount: number;
  regionLabel: (id: string) => string;
  designs: DesignRow[];
}) {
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
          <span>credential bytes on the host</span>
          <span className="hero">{state ? state.credentialBytesOnHost : 0}</span>
        </div>
        <div className="stat">
          <span>credential bytes sent to the host, total</span>
          <span className="hero">{state ? state.credentialBytesCrossedToHost : 0}</span>
        </div>
        <div className="stat">
          <span>credential bytes in ControlVault</span>
          <span>{state ? bytes(state.credentialBytesInVault) : "—"}</span>
        </div>
        <div className="stat">
          <span>credential bytes in the TPM</span>
          <span>{state ? bytes(state.credentialBytesInTpm) : "—"}</span>
        </div>
        <div className="stat">
          <span>references on the host</span>
          <span>{state ? bytes(state.referenceBytesOnHost) : "—"}</span>
        </div>
        <div className="stat">
          <span>session token on the host</span>
          <span>{state ? bytes(state.sessionBytesOnHost) : "—"}</span>
        </div>
        <div className="stat">
          <span>templates enrolled</span>
          <span>{state ? state.templatesEnrolled : 0}</span>
        </div>
        <div className="stat">
          <span>match result</span>
          <span>{state && state.matchResult === "match" ? "match" : "none yet"}</span>
        </div>
        <div className="stat">
          <span>user</span>
          <span>{state?.signedIn ? "signed in" : "signed out"}</span>
        </div>
        <div className="stat">
          <span>host</span>
          <span>
            {state?.hostCompromised
              ? `compromised · ${state.malwareReadGb} GB read`
              : "not compromised"}
          </span>
        </div>
        {state?.hostCompromised && (
          <div className="mini ledger-sum">
            Found by the malware: {bytes(state.credentialBytesFound)} of
            credentials, {bytes(state.referenceBytesOnHost)} of references,{" "}
            {bytes(state.sessionBytesOnHost)} of session token
          </div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          Credential bytes on the host is computed at every step from the
          ledger below and from which side of the link each block is drawn
          on. It counts where the secret is. It does not count the session
          token, which is on the host by design, and it cannot see inside
          the chip, which is the subject of the ReVault step. All byte
          counts and the host's 32 GB and 512 GB are illustrative.
        </div>
      </div>

      {state && (
        <div className="an-panel">
          <h2>What is where</h2>
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Data</th>
                <th>Sits in</th>
                <th>Size</th>
              </tr>
            </thead>
            <tbody>
              {state.holdings.map((h) => (
                <tr key={h.id} className={`ledger-${h.klass}`}>
                  <td>
                    {h.label}
                    <span className="ledger-class">{CLASS_LABEL[h.klass]}</span>
                  </td>
                  <td>{regionLabel(h.regionId)}</td>
                  <td>{bytes(h.sizeBytes)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h2 style={{ marginTop: 14 }}>Across the link at this step</h2>
          {state.crossings.length === 0 ? (
            <div className="mini">Nothing crosses the link at this step.</div>
          ) : (
            <table className="ledger-table">
              <tbody>
                {state.crossings.map((c) => (
                  <tr key={c.label}>
                    <td>{c.direction === "to-host" ? "to the host" : "to the chip"}</td>
                    <td>
                      {c.label}
                      <span className="ledger-class">{c.klass}</span>
                    </td>
                    <td>{bytes(c.sizeBytes)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {designs.length > 0 && (
        <div className="an-panel">
          <h2>Same finger, other designs</h2>
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Design</th>
                <th>Template kept in</th>
                <th>Credential bytes on the host</th>
              </tr>
            </thead>
            <tbody>
              {designs.map((d) => (
                <tr key={d.id} title={d.basis}>
                  <td>{d.label}</td>
                  <td>{regionLabel(d.templateRegion)}</td>
                  <td>{bytes(d.credentialBytesOnHost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            One enrolled finger, counted by the same function under each
            design. The middle row is the Windows default Microsoft
            documents, an encrypted template file on the system drive, plus
            the working copy the operating system needs in memory to match.
            The last row has the same count as the first: unpatched firmware
            is a failure inside the chip, which this counter does not
            measure. Hover a row for its basis.
          </div>
        </div>
      )}
    </>
  );
}
