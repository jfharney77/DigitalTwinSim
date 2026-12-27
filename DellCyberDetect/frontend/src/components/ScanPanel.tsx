import { useState } from "react";
import type { DetectState, IntermittentPanelData, ScanRow } from "../types";

// Intermittent encryption against three ways of scanning (DCI-223). Every
// number is computed by the backend (intermittent.py); the two pickers only
// select a served row. The attack and the scan policies are modelled.

const SCORED = new Set(["classify", "verdict", "recover", "restored"]);

function pct(p: number): string {
  if (p >= 0.9995) return "certain";
  if (p < 0.0005) return "under 0.1%";
  if (p < 0.1) return `${(p * 100).toFixed(1)}%`;
  return `${(p * 100).toFixed(0)}%`;
}

function files(n: number | null): string {
  return n === null ? "never" : n.toLocaleString("en-US");
}

function Bar({ p }: { p: number }) {
  return (
    <span role="cell" className="rp-bar-cell">
      <span className="rp-bar">
        <span className="rp-bar-fill" style={{ width: `${p * 100}%` }} />
      </span>
      <span className="sp-p">{pct(p)}</span>
    </span>
  );
}

export function ScanPanel({
  data,
  state,
}: {
  data: IntermittentPanelData;
  state: DetectState | null;
}) {
  const [pattern, setPattern] = useState(data.defaultPattern);
  const [policy, setPolicy] = useState(data.defaultPolicy);
  const scored = !!state && SCORED.has(state.phase);
  const attack = data.patterns.find((p) => p.id === pattern);
  const scan = data.policies.find((p) => p.id === policy);
  const rowFor = (q: string): ScanRow | undefined =>
    data.rows.find((r) => r.pattern === pattern && r.policy === q);
  const row = rowFor(policy);

  return (
    <section className="scan-panel" aria-label="Scan policy">
      <h3>How much to read</h3>
      {!scored && (
        <p className="mini">
          The comparison appears once content inspection has scored the copies.
        </p>
      )}
      {scored && attack && scan && row && (
        <>
          <div className="sp-pickers">
            <label className="rp-control">
              <span>The attacker encrypts</span>
              <select value={pattern} onChange={(e) => setPattern(e.target.value)}>
                {data.patterns.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="rp-control">
              <span>The scanner reads</span>
              <select value={policy} onChange={(e) => setPolicy(e.target.value)}>
                {data.policies.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <p className="mini sp-summary">
            {row.filesToAlarm === null
              ? "This block test never raises the alarm on this attack."
              : `A 99% chance of an alarm needs ${files(row.filesToAlarm)} ruined files.`}{" "}
            It reads {scan.reads.toLocaleString("en-US")} blocks a snapshot. The
            attacker does {pct(attack.work)} of the work of encrypting whole
            files, and an attacked file reads {attack.entropyBits.toFixed(2)}{" "}
            bits per byte of entropy (clean: 5.00).
          </p>
          <div className="sp-grid" role="table" aria-label="Alarm by snapshot">
            <div className="sp-row sp-head" role="row">
              <span role="columnheader">snapshot</span>
              <span role="columnheader">ruined files</span>
              <span role="columnheader">chance of alarm</span>
              <span role="columnheader">dirty, from these flags</span>
            </div>
            {data.snapshots.map((s, i) => (
              <div
                key={s}
                role="row"
                className={
                  "sp-row" +
                  (row.firstAlarm === s ? " sp-first" : "") +
                  (row.thresholdPick === s ? " sp-pick" : "")
                }
              >
                <span role="cell">
                  {s}
                  {row.firstAlarm === s ? " · first alarm" : ""}
                  {row.thresholdPick === s ? " · newest quiet copy" : ""}
                </span>
                <span role="cell">{data.ruinedBySnapshot[i].toLocaleString("en-US")}</span>
                <Bar p={row.pAlarm[i]} />
                <Bar p={row.pDirty[i]} />
              </div>
            ))}
          </div>
          <div className="sp-grid sp-compare" role="table" aria-label="Scan policies compared">
            <div className="sp-row sp-head" role="row">
              <span role="columnheader">scan policy</span>
              <span role="columnheader">blocks read</span>
              <span role="columnheader">files before alarm</span>
              <span role="columnheader">newest quiet copy</span>
            </div>
            {data.policies.map((q) => {
              const r = rowFor(q.id);
              if (!r) return null;
              return (
                <div key={q.id} role="row" className={"sp-row" + (q.id === policy ? " sp-first" : "")}>
                  <span role="cell">{q.label}</span>
                  <span role="cell">{q.reads.toLocaleString("en-US")}</span>
                  <span role="cell">{files(r.filesToAlarm)}</span>
                  <span role="cell">{r.thresholdPick || "none"}</span>
                </div>
              );
            })}
          </div>
          <p className="mini">
            The newest quiet copy is the newest whose expected count stays
            under the alarm line, which is what trusting the alarm alone would
            restore. The dirty column feeds this scan's detection rate into the
            restore-point model.
          </p>
          <p className="mini">
            A changed-block scan counts one snapshot's changes at a time. New
            ruined files between snapshots, and its chance of an alarm (one
            block a file):{" "}
            {data.drip.map((d) => `${d.newFiles}: ${pct(d.pAlarm)}`).join(", ")}.
          </p>
          <p className="mini">
            Files needed as clean blocks are wrongly flagged more often (8
            random blocks / every block / changed blocks):{" "}
            {data.sweep
              .map((w) => `1 in ${Math.round(1 / w.fb).toLocaleString("en-US")}: ${files(w.sample)} / ${files(w.full)} / ${files(w.changed)}`)
              .join("; ")}
            .
          </p>
        </>
      )}
      <p className="mini">{data.note}</p>
    </section>
  );
}
