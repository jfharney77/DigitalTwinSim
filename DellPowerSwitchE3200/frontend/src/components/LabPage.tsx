import { useEffect, useState } from "react";
import { fetchLabs, gradeLab } from "../api";
import { useLevel } from "../level";
import type { Lab, LabResult, PoeRequest } from "../types";
import { PoeControls } from "./PoeControls";
import "../poe.css";

const BEST_KEY = "e3200-lab-best";

function readBest(): Record<string, number> {
  try {
    return JSON.parse(window.localStorage.getItem(BEST_KEY) ?? "{}");
  } catch {
    return {};
  }
}

export function LabPage() {
  const level = useLevel();
  const [labs, setLabs] = useState<Lab[]>([]);
  const [request, setRequest] = useState<PoeRequest | null>(null);
  const [graded, setGraded] = useState<{
    of: PoeRequest;
    result: LabResult;
  } | null>(null);
  const [hints, setHints] = useState(0);
  const [best, setBest] = useState(readBest);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchLabs()
      .then((list) => {
        setLabs(list);
        setRequest((r) => r ?? list[0]?.start ?? null);
      })
      .catch((e) => setError(String(e)));
    // A level change re-grades the same build: only the words move.
    if (graded && labs[0])
      gradeLab(labs[0].id, graded.of)
        .then((result) => setGraded({ of: graded.of, result }))
        .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level]);

  const lab = labs[0];

  const run = () => {
    if (!lab || !request) return;
    gradeLab(lab.id, request)
      .then((result) => {
        setGraded({ of: request, result });
        setError(null);
        setBest((b) => {
          const next = {
            ...b,
            [lab.id]: Math.max(b[lab.id] ?? 0, result.score),
          };
          try {
            window.localStorage.setItem(BEST_KEY, JSON.stringify(next));
          } catch {
            /* private mode: keep it for this visit only */
          }
          return next;
        });
      })
      .catch((e) => setError(String(e)));
  };

  const result = graded?.result;
  const stale =
    graded && JSON.stringify(graded.of) !== JSON.stringify(request);

  return (
    <>
      <div className="an-hero">
        <h2>{lab?.title ?? "Lab"}</h2>
        {lab && <p>{lab.goal.statement}</p>}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {lab && (
          <section className="an-card poe-lab-goal">
            {lab.goal.constraints.map((c) => (
              <p key={c}>{c}</p>
            ))}
            <p>{lab.goal.deliveredWork}</p>
            <div className="btnrow">
              <button className="primary lab-run" onClick={run}>
                Run and grade
              </button>
              <button
                onClick={() => {
                  setRequest(lab.start);
                  setGraded(null);
                }}
              >
                Reset to the lab's start
              </button>
              <button
                disabled={hints >= lab.hints.length}
                onClick={() => setHints((n) => n + 1)}
              >
                Show a hint
              </button>
            </div>
            {lab.hints.slice(0, hints).map((h) => (
              <p key={h}>{h}</p>
            ))}
            {best[lab.id] != null && (
              <p className="mini">Best score on this device: {best[lab.id]}</p>
            )}
          </section>
        )}
        {result && (
          <section className="an-card lab-results">
            <h3>
              {result.passed ? "Passed" : "Not yet"}: {result.score} / 100
            </h3>
            <p>{result.verdict}</p>
            {stale && (
              <p>The settings have changed since this grade. Run it again.</p>
            )}
            <p>
              {Math.round(result.metrics.sourcedW)} W sourced ={" "}
              {Math.round(result.metrics.deviceW)} W at the devices +{" "}
              {Math.round(result.metrics.cableW)} W in the cable.
            </p>
            {result.objective && result.passed && (
              <p>
                {result.objective.label}: {result.objective.measured}{" "}
                {result.objective.unit}
              </p>
            )}
            {result.criteria.map((c) => (
              <details key={c.id} open={!c.passed}>
                <summary>
                  {c.passed ? "Met" : "Missed"}: {c.label} (measured{" "}
                  {c.measured} {c.unit}, needs {c.op} {c.threshold} {c.unit})
                </summary>
                <code>{c.equation}</code>
                <p>{c.why}</p>
              </details>
            ))}
            <p className="mini">
              Scores and temperatures are illustrative model outputs.
            </p>
          </section>
        )}
      </div>
      <aside className="controls">
        {request && <PoeControls value={request} onChange={setRequest} />}
      </aside>
    </>
  );
}
