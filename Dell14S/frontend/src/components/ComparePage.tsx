import { useEffect, useState } from "react";
import { fetchCompare } from "../api";
import { useLevel } from "../level";
import { MixPanel } from "./MixPanel";
import type { ComparedClaim, CompareResponse } from "../types";

// Dell's six battery claims as average watts, grouped by laptop, each with the
// configuration its footnote names.

const WORKLOAD = {
  productivity: "Productivity",
  streaming: "Streaming",
  video: "Local video",
} as const;

function Claim({ c, scale }: { c: ComparedClaim; scale: number }) {
  return (
    <div className="claim-row">
      <div className="claim-head">
        <span>
          {WORKLOAD[c.workload]}, {c.hours} h
        </span>
        <span>{c.claimWatts.toFixed(2)} W</span>
      </div>
      <div className="claim-bar" style={{ width: `${(c.claimWatts / scale) * 100}%` }} />
      <p className="mini">
        {c.processor}, {c.memory}, {c.storage} SSD, {c.test}; {c.conditions}.
      </p>
      <p className="mini">
        Panel estimate {c.panelEstimateWatts.toFixed(2)} W, leaving{" "}
        {c.platformRemainderWatts.toFixed(2)} W.{" "}
        {c.residualPercent === null
          ? "Tested on one machine only, so there is nothing to check it against."
          : `A platform figure shared with the other size gives ${c.sharedModelWatts!.toFixed(
              2,
            )} W, ${c.residualPercent > 0 ? "+" : ""}${c.residualPercent}% off.`}
      </p>
    </div>
  );
}

export function ComparePage() {
  const [data, setData] = useState<CompareResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchCompare()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  const scale = data ? Math.max(...data.claims.map((c) => c.claimWatts)) : 1;
  const names = data ? [...new Set(data.claims.map((c) => c.name))] : [];

  return (
    <div className="claims-page">
      <div className="an-hero">
        <h2>Six claims, one battery</h2>
        <p>
          Both laptops carry 70 Wh, so each of Dell's battery times is an
          average draw: 70 Wh divided by the hours.
        </p>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <div className="claim-cards">
            {names.map((name) => (
              <section key={name} className="an-card">
                <h3>{name}</h3>
                {data.claims
                  .filter((c) => c.name === name)
                  .map((c) => (
                    <Claim key={c.workload} c={c} scale={scale} />
                  ))}
                <a
                  className="claim-source"
                  href={data.claims[0].source.url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {data.claims[0].source.label}
                </a>
              </section>
            ))}
          </div>
          <MixPanel />
          <section className="an-card">
            <h3>Streaming against productivity</h3>
            {data.ratios.map((r) => (
              <p key={r.machine}>
                {r.name}: {r.streamingHours} h ÷ {r.productivityHours} h = {r.ratio.toFixed(2)}
              </p>
            ))}
            <p>
              The two ratios are {data.ratioOfRatios.toFixed(2)} times apart:{" "}
              {data.streamingFactor.toFixed(2)} from the streaming claims and{" "}
              {data.productivityFactor.toFixed(2)} from the productivity claims.
            </p>
          </section>
          {data.findings.map((f) => (
            <section key={f.id} className="an-card">
              <h3>{f.title}</h3>
              <p>{f.text}</p>
            </section>
          ))}
          <section className="an-card">
            <h3>What is estimated, and what is not published</h3>
            <p>{data.estimateNote}</p>
            {data.notPublished.map((t) => (
              <p key={t}>{t}.</p>
            ))}
          </section>
          <section className="an-card">
            <h3>Where Dell's pages differ</h3>
            {data.conflicts.map((t) => (
              <p key={t}>{t}</p>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
