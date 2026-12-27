import { useEffect, useRef, useState } from "react";
import { fetchChallenge } from "../api";
import { useLevel } from "../level";
import type { ChallengeAnswer } from "../types";

// TI-089: the off-host decision against an attacker who answers for the agent,
// under three designs. Every verdict comes from backend/app/challenge.py.

export function ChallengePanel({
  onReach,
}: {
  // The regions to mark on the map, or null to leave it unmarked.
  onReach: (ids: string[] | null) => void;
}) {
  const level = useLevel();
  const [answer, setAnswer] = useState<ChallengeAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [marked, setMarked] = useState(false);
  const ref = useRef<HTMLElement | null>(null);

  useEffect(() => {
    fetchChallenge()
      .then((a) => (setAnswer(a), setError(null)))
      .catch((e) => setError(String(e)));
  }, [level]);

  // #challenge opens the page on this panel.
  const loaded = answer !== null;
  useEffect(() => {
    const show = () => {
      if (window.location.hash === "#challenge") {
        ref.current?.scrollIntoView({ block: "start" });
      }
    };
    if (loaded) show();
    window.addEventListener("hashchange", show);
    return () => window.removeEventListener("hashchange", show);
  }, [loaded]);

  const reach = answer?.reachRegionIds;
  useEffect(() => {
    onReach(marked && reach ? reach : null);
    return () => onReach(null);
  }, [marked, reach, onReach]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!answer) return null;
  return (
    <section className="challenge-panel" ref={ref}>
      <h2>{answer.title}</h2>
      <p>{answer.assumption}</p>
      <label className="ch-reach">
        <input
          type="checkbox"
          checked={marked}
          onChange={(e) => setMarked(e.target.checked)}
        />
        mark the assumed attacker&apos;s reach on the map
      </label>
      <div className="ch-designs">
        {answer.designs.map((d) => (
          <div key={d.id} className="ch-design" data-design={d.id}>
            <h3>{d.name}</h3>
            <p className="mini">{d.summary}</p>
            {d.outcomes.map((o) => (
              <div key={o.attacker} className="ch-outcome">
                <p>{o.attackerName}</p>
                <p className={o.falsePasses ? "ch-verdict ch-false" : "ch-verdict"}>
                  {o.falsePasses ? "false pass" : o.verdict}
                </p>
                <p className="mini">{o.why}</p>
              </div>
            ))}
            <div className="stat">
              <span>false passes</span>
              <span>{d.falsePasses}</span>
            </div>
          </div>
        ))}
      </div>
      <p className="mini">
        In every row the firmware has {answer.designs[0]?.outcomes[0]?.differingBytes}{" "}
        bytes altered and {answer.designs[0]?.outcomes[0]?.verdictsDecidedOnHost}{" "}
        verdicts are decided on the host.
      </p>
      <h3>About the product</h3>
      <ul className="ch-sources">
        {answer.sources.map((s) => (
          <li key={s.url}>
            {s.text}{" "}
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.howRead === "opened" ? "source" : "source (search excerpt only)"}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
