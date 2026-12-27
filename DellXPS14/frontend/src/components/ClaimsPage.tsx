import { useEffect, useState } from "react";
import { fetchClaims, fetchMachines } from "../api";
import { useLevel } from "../level";
import type { ClaimsResponse, MachineInfo, Sourced } from "../types";

// Two Dell streaming claims as two average draws, and the difference between
// them split into what can be accounted for and what cannot.

const BASIS = {
  arithmetic: "Dell's figures",
  estimate: "the twin's estimate",
  unexplained: "unexplained",
} as const;

function signed(w: number): string {
  return `${w > 0 ? "+" : ""}${w.toFixed(3)} W`;
}

function Source({ s }: { s: Sourced }) {
  return (
    <a className="claim-source" href={s.url} target="_blank" rel="noreferrer">
      {s.label}
    </a>
  );
}

export function ClaimsPage() {
  const [claims, setClaims] = useState<ClaimsResponse | null>(null);
  const [machines, setMachines] = useState<MachineInfo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchClaims(), fetchMachines()])
      .then(([c, m]) => {
        setClaims(c);
        setMachines(m);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const scale = claims ? Math.max(...claims.rows.map((r) => Math.abs(r.watts)), 0.01) : 1;

  return (
    <div className="claims-page">
      <div className="an-hero">
        <h2>What the claims say</h2>
        <p>
          A battery-life claim is an average draw: watt-hours divided by hours.
          Dell claims 17 hours for the XPS 13 and 27 for the XPS 14, and the
          bigger battery accounts for only part of that difference.
        </p>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {claims && (
        <>
          <div className="claim-cards">
            {claims.machines.map((m) => (
              <section key={m.id} className="an-card">
                <h3>{m.name}</h3>
                <div className="claim-draw">{m.drawWatts.toFixed(3)} W</div>
                <p>
                  {m.batteryWh} Wh &divide; {m.claimHours} h, Dell's claim.
                </p>
                <p className="mini">{m.conditions}</p>
                <Source s={m.source} />
              </section>
            ))}
          </div>
          <p>
            The XPS 13 draws {claims.drawRatio.toFixed(2)} times as much. At the
            XPS 14's draw its pack would last {claims.xps13HoursAtXps14Draw} h;
            at the XPS 13's draw the XPS 14's would last{" "}
            {claims.xps14HoursAtXps13Draw} h.
          </p>
          <section className="an-card claim-ledger">
            <h3>Where the {claims.gapWatts.toFixed(3)} W comes from</h3>
            {claims.rows.map((r) => (
              <div key={r.id} className={`claim-row ${r.basis}`}>
                <div className="claim-head">
                  <span>{r.label}</span>
                  <span>
                    {signed(r.watts)} ({BASIS[r.basis]})
                  </span>
                </div>
                <div className="claim-track">
                  <div
                    className={r.watts < 0 ? "claim-bar minus" : "claim-bar"}
                    style={{ width: `${(Math.abs(r.watts) / scale) * 100}%` }}
                  />
                </div>
                <p className="mini">{r.note}</p>
              </div>
            ))}
            <p className="claim-total">
              The rows sum to {claims.gapWatts.toFixed(3)} W, the difference
              between the two draws.
            </p>
            <p className="mini">{claims.panelCoefficientNote}</p>
          </section>
          <section className="an-card">
            <h3>Where the documents differ</h3>
            {claims.conflicts.map((c) => (
              <p key={c}>{c}</p>
            ))}
          </section>
          <section className="an-card">
            <h3>Ports by processor</h3>
            {machines.map((m) =>
              m.ports.map((p) => (
                <p key={`${m.id}-${p.processor}`}>
                  <strong>
                    {m.name}, {p.processor}.
                  </strong>{" "}
                  {p.ports}. <Source s={p.source} />
                </p>
              )),
            )}
          </section>
          <section className="an-card">
            <h3>The two chips the claims were tested on</h3>
            {claims.processors.map((p) => (
              <p key={p.name}>
                <strong>{p.name}.</strong> {p.cores}; {p.power}; {p.other}.{" "}
                <Source s={p.source} />
              </p>
            ))}
          </section>
          {machines.map((m) => (
            <section key={m.id} className="an-card">
              <h3>{m.name}: what was read</h3>
              {m.facts.map((f) => (
                <p key={f.label}>
                  <strong>{f.label}.</strong> {f.value}. <Source s={f.source} />
                </p>
              ))}
            </section>
          ))}
        </>
      )}
    </div>
  );
}
