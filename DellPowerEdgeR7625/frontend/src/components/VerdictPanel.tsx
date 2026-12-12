import type { Build, TraceState } from "../types";
import { TWIN } from "../twin";

// The verdict, the counters at the cursor, and every Dell rule that binds
// the build with its source. A rule nobody re-read is marked "reading".
export function VerdictPanel({
  build,
  state,
  stepIndex,
  stepCount,
}: {
  build: Build | null;
  state: TraceState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>{TWIN.verdictHeading}</h2>
      {build && (
        <>
          <div className={`verdict ${build.refused ? "verdict-refused" : "verdict-ok"}`}>
            {build.headline}
          </div>
          <p className="mini verdict-reason">{build.reason}</p>
        </>
      )}
      <div className="stat">
        <span>step</span>
        <span>
          {stepCount > 0 ? stepIndex + 1 : 0} / {stepCount}
        </span>
      </div>
      {state?.counters.map((c) => (
        <div className={c.hero ? "stat stat-hero" : "stat"} key={c.label}>
          <span>{c.label}</span>
          <span>{c.value}</span>
        </div>
      ))}
    </div>
  );
}

export function FindingsCard({ build }: { build: Build }) {
  return (
    <section className="an-card findings-card">
      <h3 className="grid-title">Every rule that binds this build</h3>
      <ul className="findings">
        {build.findings.map((f, i) => (
          <li key={`${f.rule}-${i}`} className={`finding finding-${f.verdict}`}>
            <span className="finding-verdict">{f.verdict}</span> {f.text}
            <div className="mini finding-source">
              <a href={f.url} target="_blank" rel="noreferrer">
                {f.source}
              </a>
              {f.verified ? "" : " · reading (quoted, not re-read)"}: &ldquo;{f.quote}&rdquo;
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
