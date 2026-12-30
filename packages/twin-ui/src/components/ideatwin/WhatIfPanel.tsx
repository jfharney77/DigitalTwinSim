import { useState } from "react";
import { LedgerBook } from "./LedgerBook";
import type { IdeaWhatIf } from "./types";

/**
 * The same arithmetic with the reader's numbers. Every answer was worked out by
 * the engine and came with the page, so choosing one asks nobody anything.
 */
export function WhatIfPanel({ whatIf }: { whatIf: IdeaWhatIf }) {
  const [picks, setPicks] = useState(() => whatIf.knobs.map((k) => k.default));
  const cell = whatIf.cells.find((c) => c.key === picks.join("-"));
  return (
    <section className="an-card idea-whatif" aria-label={whatIf.title}>
      <h3>{whatIf.title}</h3>
      <p className="idea-whatif-intro">{whatIf.intro}</p>
      <div className="idea-knobs">
        {whatIf.knobs.map((k, i) => (
          <label className="field" key={k.id}>
            {k.label}
            <select
              value={picks[i]}
              onChange={(e) => setPicks(picks.map((p, j) => (j === i ? Number(e.target.value) : p)))}
            >
              {k.options.map((o, j) => (
                <option key={o} value={j}>
                  {o}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      {cell && (
        <>
          <p className={`idea-answer idea-answer-${cell.tone}`} role="status">
            {cell.headline}
          </p>
          <LedgerBook ledger={cell.ledger} heading="h3" />
        </>
      )}
    </section>
  );
}
