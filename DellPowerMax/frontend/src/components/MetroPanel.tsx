import { useEffect, useState } from "react";
import { hostedHref } from "@twinsim/twin-ui";
import { fetchMetro } from "../api";
import { useLevel } from "../level";
import type { MetroArrayState, MetroStep, MetroStudy } from "../types";

const ARRAY_TEXT: Record<MetroArrayState, string> = {
  serving: "Serving",
  stopped: "Stopped",
  destroyed: "Destroyed",
};
const n = (v: number) => v.toLocaleString("en-US");

// #usecases/mission-critical-metro/<failure>/<arbiter>
const FAILURES = ["link", "preferred-site", "other-site"];
const ARBITERS = ["bias", "witness"];
function fromHash(): { failure: string; arbiter: string } {
  const [, , failure, arbiter] = window.location.hash.split("/");
  return {
    failure: FAILURES.includes(failure) ? failure : FAILURES[0],
    arbiter: ARBITERS.includes(arbiter) ? arbiter : ARBITERS[0],
  };
}

function Cross({ x, y, r }: { x: number; y: number; r: number }) {
  return (
    <path
      className="metro-cross"
      d={`M${x - r} ${y - r}L${x + r} ${y + r}M${x + r} ${y - r}L${x - r} ${y + r}`}
    />
  );
}

function Site({
  x,
  name,
  state,
}: {
  x: number;
  name: string;
  state: MetroArrayState;
}) {
  return (
    <g>
      <rect className="metro-site" x={x} y={120} width={230} height={150} rx={10} />
      <text x={x + 115} y={142} textAnchor="middle">
        {name}
      </text>
      <rect className={`metro-array metro-${state}`} x={x + 35} y={160} width={160} height={70} rx={6} />
      <text className="metro-strong" x={x + 115} y={191} textAnchor="middle">
        PowerMax
      </text>
      <text className="metro-strong" x={x + 115} y={213} textAnchor="middle">
        {ARRAY_TEXT[state]}
      </text>
      {state === "destroyed" && <Cross x={x + 115} y={195} r={62} />}
    </g>
  );
}

/** Two sites, the link between them, and the witness above, outside both. */
function Drawing({ step, witness }: { step: MetroStep; witness: boolean }) {
  const lostSite =
    step.preferred === "destroyed" ? "preferred" : step.other === "destroyed" ? "other" : null;
  const reaches = (side: "preferred" | "other") => lostSite !== side;
  return (
    <svg
      className="metro-drawing"
      viewBox="0 0 640 300"
      role="img"
      aria-label={
        `Preferred array ${ARRAY_TEXT[step.preferred].toLowerCase()}, other array ` +
        `${ARRAY_TEXT[step.other].toLowerCase()}, link ${step.link}` +
        (witness ? ", witness at a third site" : ", no witness")
      }
    >
      {witness ? (
        <g>
          <rect className="metro-site metro-witness-site" x={235} y={8} width={170} height={70} rx={10} />
          <text x={320} y={34} textAnchor="middle">
            Third site
          </text>
          <text className="metro-strong" x={320} y={60} textAnchor="middle">
            Witness
          </text>
          {reaches("preferred") && <path className="metro-wire" d="M235 50L135 120" />}
          {reaches("other") && <path className="metro-wire" d="M405 50L505 120" />}
        </g>
      ) : (
        <text x={320} y={46} textAnchor="middle">
          No witness: bias decides
        </text>
      )}
      <Site x={20} name="Preferred site" state={step.preferred} />
      <Site x={390} name="Other site" state={step.other} />
      <path className={step.link === "up" ? "metro-wire" : "metro-wire metro-wire-down"} d="M250 195L390 195" />
      <text x={320} y={180} textAnchor="middle">
        link
      </text>
      {step.link === "cut" && <Cross x={320} y={195} r={14} />}
    </svg>
  );
}

export function MetroPanel() {
  const [choice, setChoice] = useState(fromHash);
  const [study, setStudy] = useState<MetroStudy | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [at, setAt] = useState(2);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchMetro(choice.failure, choice.arbiter)
      .then((s) => {
        if (stale) return;
        setError(null);
        setStudy(s);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [choice.failure, choice.arbiter, level]);

  const choose = (next: { failure: string; arbiter: string }) => {
    setChoice(next);
    window.history.replaceState(
      null,
      "",
      `#usecases/mission-critical-metro/${next.failure}/${next.arbiter}`,
    );
  };

  if (error) return <div className="mini an-error">{error}</div>;
  if (!study) return null;
  const step = study.steps[at] ?? study.steps[study.steps.length - 1];
  const name = (list: MetroStudy["failures"], id: string) =>
    list.find((c) => c.id === id)?.name ?? id;

  return (
    <div className="an-card metro-panel">
      <h3>Which array keeps serving after a failure?</h3>
      <p>{study.intro}</p>

      <div className="uc-tabs" role="group" aria-label="What fails">
        {study.failures.map((f) => (
          <button
            key={f.id}
            className={f.id === choice.failure ? "active" : ""}
            aria-pressed={f.id === choice.failure}
            onClick={() => choose({ ...choice, failure: f.id })}
          >
            {f.name}
          </button>
        ))}
      </div>
      <div className="uc-tabs" role="group" aria-label="What decides">
        {study.arbiters.map((a) => (
          <button
            key={a.id}
            className={a.id === choice.arbiter ? "active" : ""}
            aria-pressed={a.id === choice.arbiter}
            onClick={() => choose({ ...choice, arbiter: a.id })}
          >
            {a.name}
          </button>
        ))}
      </div>
      <div className="uc-tabs" role="group" aria-label="Moment">
        {study.steps.map((s) => (
          <button
            key={s.step}
            className={s.step === step.step ? "active" : ""}
            aria-pressed={s.step === step.step}
            onClick={() => setAt(s.step)}
          >
            {s.label}
          </button>
        ))}
      </div>

      <Drawing step={step} witness={study.arbiter === "witness"} />
      <p className="metro-text">
        {step.description} {step.ruling}
      </p>

      <div className="metro-hero">
        <span className="metro-hero-value">{n(step.ackedWritesDivergent)}</span>
        <span>acknowledged writes that have diverged</span>
      </div>
      <div className="stat">
        <span>acknowledged writes lost</span>
        <span>{n(step.rpoWritesLost)}</span>
      </div>
      <div className="stat">
        <span>service to hosts</span>
        <span className={`metro-service metro-service-${step.service}`}>
          {step.service === "up" ? "Up" : "Stopped"}
        </span>
      </div>
      <div className="stat">
        <span>writes acknowledged so far</span>
        <span>{n(step.writesAcked)}</span>
      </div>
      <p className="mini">{study.countersNote}</p>

      <h3>All six outcomes</h3>
      <table className="sps-table metro-outcomes">
        <thead>
          <tr>
            <th>what fails</th>
            <th>decided by</th>
            <th>preferred array</th>
            <th>other array</th>
            <th>service</th>
          </tr>
        </thead>
        <tbody>
          {study.outcomes.map((o) => (
            <tr
              key={`${o.failure}-${o.arbiter}`}
              className={o.failure === study.failure && o.arbiter === study.arbiter ? "metro-chosen" : ""}
            >
              <td>{name(study.failures, o.failure)}</td>
              <td>{name(study.arbiters, o.arbiter)}</td>
              <td>{ARRAY_TEXT[o.preferred]}</td>
              <td>{ARRAY_TEXT[o.other]}</td>
              <td className={`metro-service-${o.service}`}>{o.service === "up" ? "Up" : "Stopped"}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>If both sides kept writing</h3>
      <p>{study.counterfactualNote}</p>
      <table className="sps-table metro-counterfactual">
        <thead>
          <tr>
            <th>link cut, nobody stops</th>
            <th>only on preferred</th>
            <th>only on other</th>
            <th>diverged</th>
          </tr>
        </thead>
        <tbody>
          {study.counterfactual.map((s) => (
            <tr key={s.step}>
              <td>{s.label}</td>
              <td>{n(s.writesOnlyOnPreferred)}</td>
              <td>{n(s.writesOnlyOnOther)}</td>
              <td>{n(s.ackedWritesDivergent)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>{study.counterfactual[study.counterfactual.length - 1]?.description}</p>

      <h3>The witness</h3>
      <p>{study.witnessNote}</p>
      <h3>What this leaves out</h3>
      <ul>
        {study.leftOut.map((t) => (
          <li key={t}>{t}</li>
        ))}
      </ul>
      <p>
        Distance adds latency to every mirrored write. See the{" "}
        <a href={hostedHref("PhysicsStorage", 5206, "#scenario=sync-distance")}>
          synchronous distance scenario
        </a>
        .
      </p>
      <div className="an-sources">
        {study.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </div>
    </div>
  );
}
