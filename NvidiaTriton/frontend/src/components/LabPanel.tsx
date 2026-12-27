import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { gradeLab, readBest, recordBest } from "../labs";
import type { Lab, LabResult } from "../labs";
import { useLevel } from "../level";
import type { Explain, Scenario } from "../types";
import "../labs.css";

// A graded lab (docs/LAB_PATTERN.md): the goal, the inputs, Run and grade,
// the per-criterion results, and progressive hints. The reader sets the
// scenario with the inputs passed in as `controls`; this panel only reads
// it. Grading is the backend's pure function. The panel holds no rules.

function fmt(n: number): string {
  return Number.isInteger(n) ? n.toLocaleString("en-US") : n.toFixed(Math.abs(n) < 10 ? 2 : 1);
}

// Generic over the body a lab grades: the batching labs grade a Scenario
// through /api/labs; the prefill lab (DCI-303) grades a PrefillAttempt
// through /api/prefill/labs and passes its own `grade`, `heading` and `lede`.
export function LabPanel<S = Scenario>({
  labs,
  lab,
  scenario,
  explains,
  controls,
  idleNote,
  onSelect,
  onLoadStart,
  onClose,
  grade = gradeLab as unknown as (id: string, body: S) => Promise<LabResult>,
  heading = "Labs",
  lede,
}: {
  labs: Lab<S>[];
  lab: Lab<S> | null;
  scenario: S | null;
  explains: Explain[];
  // The twin's own inputs for the scenario, and what they produced.
  controls: ReactNode;
  // One sentence: why doing nothing passes nothing on this twin.
  idleNote: string;
  onSelect: (lab: Lab<S>) => void;
  onLoadStart: (lab: Lab<S>) => void;
  onClose: () => void;
  grade?: (id: string, body: S) => Promise<LabResult>;
  heading?: string;
  lede?: string;
}) {
  const level = useLevel();
  const [result, setResult] = useState<LabResult | null>(null);
  const [graded, setGraded] = useState<S | null>(null);
  const [grading, setGrading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hintsShown, setHintsShown] = useState(0);
  const [best, setBest] = useState<Record<string, number>>(() => readBest());

  // A different lab starts clean.
  useEffect(() => {
    setResult(null);
    setGraded(null);
    setHintsShown(0);
    setError(null);
  }, [lab?.id]);

  const run = (sc: S | null) => {
    if (!lab || !sc) return;
    setGrading(true);
    grade(lab.id, sc)
      .then((r) => {
        setResult(r);
        setGraded(sc);
        setBest(recordBest(lab.id, r.score));
        setError(null);
      })
      .catch((e) => setError(String(e)))
      .finally(() => setGrading(false));
  };

  // The result carries leveled prose: a level change re-grades the same
  // scenario (grading is deterministic, so only the words change).
  useEffect(() => {
    if (graded) run(graded);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level]);

  const stale = result !== null && graded !== scenario;
  const explain = (id: string) => explains.find((e) => e.id === id) ?? null;

  return (
    <section className="lab-panel" aria-label={heading}>
      <h2>{heading}</h2>
      <p className="lab-lede">
        {lede ??
          "A lab gives you a goal instead of a script. Set the inputs, watch the map and the telemetry below play your run, then run and grade it."}{" "}
        Work delivered is always part of the grade. {idleNote} Scores and the
        work measure are illustrative.
      </p>
      <div className="lab-list">
        {labs.map((l) => (
          <button
            key={l.id}
            className={lab?.id === l.id ? "active" : ""}
            aria-pressed={lab?.id === l.id}
            onClick={() => onSelect(l)}
          >
            {l.title}
            <span className="lab-best">
              {`difficulty ${l.difficulty} of 3`}
              {l.id in best ? `, best ${best[l.id]}` : ""}
            </span>
          </button>
        ))}
        <button onClick={onClose}>Close labs</button>
      </div>

      {lab && (
        <div className="lab-grid">
          <div className="lab-goal">
            <h3>{lab.title}</h3>
            <p>{lab.goal.statement}</p>
            <ul>
              {lab.goal.constraints.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
              <li>{lab.goal.deliveredWork}</li>
            </ul>
            {lab.objective && (
              <p className="lab-meta">
                Beyond a pass: {lab.objective.direction} {/^[A-Z][a-z]/.test(lab.objective.label) ? lab.objective.label[0].toLowerCase() + lab.objective.label.slice(1) : lab.objective.label}.
                Full marks at {fmt(lab.objective.par)} {lab.objective.unit}.
              </p>
            )}
            {controls}
            <div className="lab-actions">
              <button
                className="primary lab-run"
                disabled={grading || !scenario}
                onClick={() => run(scenario)}
              >
                {grading ? "Grading…" : "Run and grade"}
              </button>
              <button onClick={() => onLoadStart(lab)}>Reset to the lab's start</button>
              {hintsShown < lab.hints.length && (
                <button className="lab-hint-btn" onClick={() => setHintsShown(hintsShown + 1)}>
                  {hintsShown === 0 ? "Show a hint" : "Show another hint"}
                </button>
              )}
            </div>
            {lab.hints.slice(0, hintsShown).map((h, i) => (
              <p key={i} className="lab-hint">{h}</p>
            ))}
          </div>

          <div className="lab-results" aria-live="polite">
            {error && <div className="mini an-error">{error}</div>}
            {grading && (
              <p className="mini lab-grading">
                Grading: running the engine. On the hosted site the first run
                loads the engine into the browser, which takes a moment.
              </p>
            )}
            {!grading && !result && !error && (
              <p className="mini">
                No grade yet. The start scenario does not pass. Change the
                inputs, then run and grade.
              </p>
            )}
            {result && (
              <>
                <p className={`lab-score ${result.passed ? "pass" : "fail"}`}>
                  {result.score} / 100
                </p>
                <p className="lab-verdict">
                  {result.verdict}
                  {stale && " The scenario has changed since this grade."}
                </p>
                {result.objective && result.passed && (
                  <>
                    <div className="mini">
                      {result.objective.label}: {fmt(result.objective.measured)}{" "}
                      {result.objective.unit} (full marks at {fmt(result.objective.par)})
                    </div>
                    <div className="lab-objective-bar">
                      <div
                        className="lab-objective-fill"
                        style={{ width: `${Math.round(100 * result.objective.fraction)}%` }}
                      />
                    </div>
                  </>
                )}
                {result.criteria.map((c) => {
                  const ex = explain(c.explainId);
                  return (
                    <details key={c.id} className="lab-criterion" open={!c.passed}>
                      <summary>
                        <span className={c.passed ? "mark-pass" : "mark-fail"}>
                          {c.passed ? "✓ met" : "✗ not met"}
                        </span>{" "}
                        {c.label}
                        <span className="lab-measured">
                          measured {fmt(c.measured)} {c.unit} (needs {c.op} {fmt(c.threshold)})
                        </span>
                      </summary>
                      <div className="lab-why">
                        <span className="lab-eq">{c.equation}</span>
                        {c.why}
                        {ex && (
                          <p className="lab-explain">
                            {ex.title}. {ex.explanation}
                          </p>
                        )}
                      </div>
                    </details>
                  );
                })}
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
