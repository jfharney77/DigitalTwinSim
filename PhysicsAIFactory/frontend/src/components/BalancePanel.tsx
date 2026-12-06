import { useEffect, useRef, useState } from "react";
import { balanceFactory } from "../api";
import { useLevel } from "../level";
import type {
  BalanceConstraint,
  BalanceKnob,
  BalanceKnobs,
  BalanceResult,
  FactoryConfig,
  TrainingJob,
} from "../types";

// The balancer (DCI-009): one button that asks the backend's pure
// balance.py to search storage, oversubscription, rack count and checkpoint
// interval for the cheapest token inside the power budget. Every sentence
// and number shown here comes from the response; the panel only lays it out.
// App.tsx does not render it while the labs are open, so it never hands
// out a graded answer.

const CONSTRAINT_WORDS: Record<BalanceConstraint, [string, string]> = {
  // [plain, standard]
  data: ["waiting for data", "data"],
  fabric: ["the network", "fabric"],
  power: ["the power limit", "power"],
  failures: ["failures", "failures"],
};

const KNOB_WORDS: Record<BalanceKnob, string> = {
  storage: "storage",
  fabric: "oversubscription",
  racks: "racks",
  checkpoint: "checkpoint interval",
};

function knobValue(knob: BalanceKnob, k: BalanceKnobs): string {
  switch (knob) {
    case "storage":
      return `${k.storageGbps.toLocaleString("en-US", { maximumFractionDigits: 0 })} GB/s`;
    case "fabric":
      return `${k.oversubscription}:1`;
    case "racks":
      return `${k.racks}`;
    case "checkpoint":
      return `${k.checkpointIntervalMin} min`;
  }
}

const money = (v: number | null) => (v === null ? "none" : `$${v.toFixed(2)}`);

export function BalancePanel({
  config,
  job,
  durationH,
  onApply,
}: {
  config: FactoryConfig;
  job: TrainingJob;
  durationH: number;
  onApply: (config: FactoryConfig) => void;
}) {
  const level = useLevel();
  const plain = level <= 2;
  const [result, setResult] = useState<BalanceResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // The request the shown result answers. A level change re-asks it, so the
  // sentences follow the reading level; a build change makes it stale.
  const asked = useRef<{ config: FactoryConfig; job: TrainingJob; durationH: number } | null>(null);
  const stale =
    result !== null &&
    asked.current !== null &&
    (asked.current.config !== config || asked.current.job !== job || asked.current.durationH !== durationH);

  const run = (req: { config: FactoryConfig; job: TrainingJob; durationH: number }) => {
    asked.current = req;
    setLoading(true);
    balanceFactory(req)
      .then((r) => {
        setResult(r);
        setError(null);
      })
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  };

  const firstLevel = useRef(level);
  useEffect(() => {
    if (level === firstLevel.current) return;
    firstLevel.current = level;
    if (asked.current && result) run(asked.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level]);

  return (
    <div className="an-panel balance-panel">
      <h2>Balance this factory</h2>
      <p className="mini">
        {plain
          ? "Ask the model to try more or less storage, network, racks and saving, one change at a time, and keep each change that makes a million tokens cheaper without going over the power limit. It tells you what was holding the factory back at each step."
          : "A greedy search over storage, oversubscription, racks and checkpoint interval for the lowest $/Mtok inside the power budget, naming the constraint at each step. Nominal conditions: timed events are left out."}
      </p>
      <div className="btnrow">
        <button
          className="primary balance-run"
          disabled={loading}
          onClick={() => run({ config, job, durationH })}
        >
          {loading ? "Balancing…" : "Balance this factory"}
        </button>
        {result?.finalConfig && !stale && result.steps.length > 0 && (
          <button className="balance-apply" onClick={() => onApply(result.finalConfig!)}>
            Use this build
          </button>
        )}
      </div>
      {error && <p className="mini an-error">{error}</p>}
      {stale && (
        <p className="mini balance-stale">
          The build has changed since this answer. Balance again to search from the new one.
        </p>
      )}
      {result && (
        <div className="balance-result" aria-live="polite">
          <p className="balance-headline">{result.headline}</p>
          {result.steps.length > 0 && (
            <ul className="balance-steps">
              {result.steps.map((s) => (
                <li key={s.index} className={`balance-step bc-${s.constraint}`}>
                  <div className="balance-step-head">
                    <span className="balance-constraint">
                      {plain ? "held back by " : "constraint: "}
                      {CONSTRAINT_WORDS[s.constraint][plain ? 0 : 1]}
                    </span>
                    <span className="balance-move">
                      {KNOB_WORDS[s.knob]} {knobValue(s.knob, s.before)} → {knobValue(s.knob, s.after)}
                      {s.forced ? (plain ? " (to fit the power limit)" : " (forced: over budget)") : ""}
                    </span>
                  </div>
                  <p className="mini">{s.narration}</p>
                </li>
              ))}
            </ul>
          )}
          {result.final && (
            <div className="balance-figures">
              <div className="stat"><span>$ / Mtok, start → found</span><span>{money(result.start.usdPerMtok)} → {money(result.final.usdPerMtok)}</span></div>
              <div className="stat"><span>idle for data, start → found</span><span>{result.start.idleDataPct.toFixed(1)}% → {result.final.idleDataPct.toFixed(1)}%</span></div>
              <div className="stat"><span>peak facility / budget</span><span>{result.final.peakFacilityMw.toFixed(2)} / {result.final.mwBudget.toFixed(2)} MW</span></div>
              <div className="stat"><span>builds simulated</span><span>{result.evaluations}</span></div>
            </div>
          )}
          {result.checkpoint?.note && <p className="mini balance-note">{result.checkpoint.note}</p>}
          {result.notes.map((n, i) => (
            <p key={i} className="mini balance-note">{n}</p>
          ))}
        </div>
      )}
    </div>
  );
}
