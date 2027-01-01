import { useEffect, useRef } from "react";
import { LedgerBook } from "./LedgerBook";
import type { IdeaColours, IdeaWhatIf } from "./types";

/**
 * The same arithmetic with the reader's numbers. Every answer was worked out by
 * the engine and came with the page, so choosing one asks nobody anything. The page
 * holds the choices, because it also keeps them in the address (hash.ts).
 */
export function WhatIfPanel({
  whatIf,
  colours,
  picks,
  onPicks,
  linked,
}: {
  whatIf: IdeaWhatIf;
  colours?: IdeaColours | null;
  picks: number[];
  onPicks: (picks: number[]) => void;
  /** The page was opened on a link to these choices: bring them into view. */
  linked?: boolean;
}) {
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    if (linked) panel.current?.scrollIntoView?.({ block: "start" });
  }, [linked]);
  const cell = whatIf.cells.find((c) => c.key === picks.join("-"));
  return (
    <section ref={panel} className="an-card idea-whatif" aria-label={whatIf.title}>
      <h3>{whatIf.title}</h3>
      <p className="idea-whatif-intro">{whatIf.intro}</p>
      <div className="idea-knobs">
        {whatIf.knobs.map((k, i) => (
          <label className="field" key={k.id}>
            {k.label}
            <select
              value={picks[i]}
              onChange={(e) => onPicks(picks.map((p, j) => (j === i ? Number(e.target.value) : p)))}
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
          <LedgerBook ledger={cell.ledger} colours={colours} heading="h3" />
        </>
      )}
    </section>
  );
}
