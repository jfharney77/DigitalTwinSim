import { useEffect, useState } from "react";
import { fetchTtl } from "../api";
import { dominantKnob } from "../ttlSentence";
import type { TtlInputs, TtlResponse, TtlRow } from "../types";

const secs = (s: number) => (Number.isInteger(s) ? `${s} s` : `${s.toFixed(1)} s`);
const wait = (s: number | null) =>
  s === null ? "unbounded" : s < 1 ? `${Math.round(s * 1000)} ms` : `${s.toFixed(1)} s`;

function Slider({ label, show, value, min, max, step, onChange }: {
  label: string;
  show: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="ttl-slider">
      <span>{label}: <strong>{show}</strong></span>
      <input type="range" min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}

// How long should a grant live? Shown beside the trace on the grant and
// breach steps; the trace itself does not change.
export function TtlPanel() {
  const [data, setData] = useState<TtlResponse | null>(null);
  // null until the reader moves something: the default is a plain GET.
  const [inputs, setInputs] = useState<TtlInputs | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchTtl(inputs ?? undefined)
        .then((r) => {
          if (!live) return;
          setData(r);
          setError(null);
        })
        .catch((e) => live && setError(String(e)));
    }, inputs ? 120 : 0);
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [inputs]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const now = inputs ?? data.inputs;
  const set = (patch: Partial<TtlInputs>) => setInputs({ ...now, ...patch });
  const push = now.detectDelayS !== null;
  const { chosen } = data;
  const rows: TtlRow[] = data.rows.some((r) => r.ttlS === chosen.ttlS)
    ? data.rows
    : [...data.rows, chosen].sort((a, b) => b.ttlS - a.ttlS);

  return (
    <section className="ttl" aria-label="How long should a grant live?">
      <h3>How long should a grant live?</h3>
      <div className="ttl-sliders">
        <Slider label="Grant TTL" show={secs(now.ttlS)} value={now.ttlS}
          min={20} max={600} step={5} onChange={(ttlS) => set({ ttlS })} />
        <Slider label="Active sessions" show={now.sessions.toLocaleString("en-US")}
          value={now.sessions} min={500} max={5000} step={250}
          onChange={(sessions) => set({ sessions })} />
        <Slider label="Engine rate" show={`${now.engineRate} decisions/s`}
          value={now.engineRate} min={10} max={200} step={5}
          onChange={(engineRate) => set({ engineRate })} />
        {push && (
          <Slider label="Theft to revocation" show={secs(now.detectDelayS!)}
            value={now.detectDelayS!} min={1} max={120} step={1}
            onChange={(detectDelayS) => set({ detectDelayS })} />
        )}
        <label className="ttl-check">
          <input type="checkbox" checked={push}
            onChange={(e) => set({ detectDelayS: e.target.checked ? 20 : null })} />
          Push revocation
        </label>
      </div>
      <p className="ttl-verdict">
        {dominantKnob(chosen.ttlS, now.detectDelayS, chosen.meanDecisionS)}
      </p>
      <table>
        <thead>
          <tr>
            <th>TTL</th>
            <th>Decisions/s</th>
            <th>Engine load</th>
            <th>Mean decision</th>
            <th>Exposure, no push</th>
            {push && <th>Exposure, push</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.ttlS} className={r.ttlS === chosen.ttlS ? "ttl-chosen" : undefined}>
              <td>{secs(r.ttlS)}</td>
              <td>{r.decisionsPerS.toFixed(1)}</td>
              <td>{Math.round(r.load * 100)}%</td>
              <td>{wait(r.meanDecisionS)}</td>
              <td>{secs(r.exposureNoPushS)}</td>
              {push && <td>{secs(r.exposurePushS!)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Exposure is the average time a stolen grant stays usable. Push assumes
        the theft is detected; an undetected one lasts as if there were no
        push. At or below {secs(data.ttlFloorS)} the engine saturates.
      </p>
      <p className="mini">
        Renewal storms: sessions that start together renew together, a burst
        that takes {secs(data.burstDrainS)} to drain.{" "}
        {chosen.stormRenewals === null
          ? `At ${secs(chosen.ttlS)} the burst cannot spread below ${Math.round(now.targetLoad * 100)}% engine load.`
          : `With ${Math.round(now.jitter * 100)}% jitter at ${secs(chosen.ttlS)}, a lifetime drawn once per session spreads the burst below ${Math.round(now.targetLoad * 100)}% engine load after ${chosen.stormRenewals} renewals, about ${Math.round((chosen.stormRenewals * chosen.ttlS) / 60)} minutes. Redrawn at every renewal it takes about ${chosen.stormRenewalsRedrawn}.`}
      </p>
      <p className="mini">
        Estimates, not Dell figures: {data.estimates.join("; ")}.
      </p>
    </section>
  );
}
