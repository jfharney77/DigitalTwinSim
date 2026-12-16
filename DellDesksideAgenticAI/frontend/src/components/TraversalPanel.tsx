import { useEffect, useState } from "react";
import { fetchTraversal } from "../api";
import { useLevel } from "../level";
import type { TraversalAttempt } from "../types";

// Shown beside the refused step: the same task with a planted instruction
// that asks for a path climbing out of an allowed folder. Every value is
// read from GET /api/traversal.

export function TraversalPanel() {
  const level = useLevel();
  const [data, setData] = useState<TraversalAttempt | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTraversal()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  return (
    <section className="an-panel traversal-panel">
      <h2>{data.title}</h2>
      <p className="mini">{data.explanation}</p>
      <dl className="traversal-paths">
        <dt>requested ({data.tool})</dt>
        <dd className="traversal-requested">{data.requested}</dd>
        <dt>resolves to</dt>
        <dd className="traversal-resolved">{data.resolved}</dd>
        <dt>allowed folder</dt>
        <dd>{data.rule}</dd>
      </dl>
      <div className="stat">
        <span>match on the text alone</span>
        <span>{data.textPrefixWouldAllow ? "would allow" : "would refuse"}</span>
      </div>
      <div className="stat">
        <span>match on the resolved path</span>
        <span>
          {data.decision === "deny" && !data.executed
            ? "refused, not executed"
            : "allowed and executed"}
        </span>
      </div>
      <div className="stat">
        <span>audit count if it ran anyway</span>
        <span>{data.outsidePolicyIfForced}</span>
      </div>
      <p className="mini">{data.note}</p>
      {data.sources.map((source) => (
        <a
          className="mini"
          key={source.url}
          href={source.url}
          target="_blank"
          rel="noreferrer"
        >
          {source.label}
        </a>
      ))}
    </section>
  );
}
