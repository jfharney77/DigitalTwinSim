import type { Explain, SparesPlan, SparesSite } from "../types";
import { keepText, oneIn, pct, usd } from "../sparesFormat";

// The spares kit (DCI-074): what to leave in the cabinet before anything
// fails. The plan comes from the backend's pure planner, which runs the
// engine on this build's opening conditions; this component only shows it
// and owns the three site inputs.

export function SparesPanel({
  plan,
  site,
  onSite,
  explain,
  explainOn,
  error,
}: {
  plan: SparesPlan | null;
  site: SparesSite;
  onSite: (s: SparesSite) => void;
  explain: Explain | undefined;
  explainOn: boolean;
  error: string | null;
}) {
  const num = (key: "servers" | "visitDays" | "rollCost", min: number, max: number) => (
    <input
      type="number"
      min={min}
      max={max}
      value={site[key]}
      onChange={(e) => {
        const v = Math.round(+e.target.value);
        if (Number.isFinite(v) && v >= min && v <= max) onSite({ ...site, [key]: v });
      }}
    />
  );
  const fan = plan?.parts.find((p) => p.part === "fan");
  const c = plan?.conditions;
  return (
    <div className="an-panel spares-panel">
      <h2>Spares kit</h2>
      <div className="mini">
        What to leave in the cabinet between visits, for this build at this
        site. It follows the sliders above.
      </div>
      <div className="spares-inputs">
        <label className="field">Servers at the site{num("servers", 1, 48)}</label>
        <label className="field">Days between visits{num("visitDays", 7, 365)}</label>
        <label className="field">Unplanned trip, ${num("rollCost", 0, 10000)}</label>
        <label className="field">
          When the kit runs out
          <select
            value={site.policy}
            onChange={(e) => onSite({ ...site, policy: e.target.value as SparesSite["policy"] })}
          >
            <option value="roll">Send a truck</option>
            <option value="wait">Wait for the visit</option>
          </select>
        </label>
      </div>
      {error && <div className="mini rule-error">{error}</div>}
      {plan && c && (
        <>
          {!c.survives && <div className="mini rule-error">{c.note}</div>}
          <table className="spares-table">
            <thead>
              <tr>
                <th>Part</th>
                <th>Fail per visit</th>
                <th>Keep</th>
                <th>Runs out</th>
                <th>One fewer</th>
              </tr>
            </thead>
            <tbody>
              {plan.parts.map((p) => (
                <tr key={p.part} className={`spares-row spares-${p.part}`}>
                  <td>
                    {p.label}
                    <span className="spares-count"> ×{p.installed}</span>
                  </td>
                  <td className="spares-mu">{p.mu.toFixed(3)}</td>
                  <td className="spares-keep">
                    {keepText(p.recommended, p.label)}
                    {p.atLimit ? "+" : ""}
                  </td>
                  <td>{pct(p.stockoutPct)}</td>
                  <td>{p.stockoutPctOneFewer === null ? "" : pct(p.stockoutPctOneFewer)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Fail per visit is the number expected to fail between two visits.
            Runs out is the chance that more fail than the kit holds. The kit
            shown is the cheapest of 0 to 5, about {usd(plan.kitCost)} per
            visit interval at this page's illustrative prices.
          </div>
          {plan.parts.map((p) => (
            <div key={p.part} className={`mini spares-why spares-why-${p.part}`}>
              <strong>{p.label}.</strong> {p.reason}{" "}
              {p.afrRefPct}% a year at the reference
              {p.afrRefEstimated ? " (an estimate)" : " (Backblaze's fleet figure)"}, so{" "}
              {p.afrPct.toFixed(2)}% here.{" "}
              {p.recommended > 0 && oneIn(p.stockoutPct)
                ? `With ${keepText(p.recommended, p.label)} the kit runs out on ${oneIn(p.stockoutPct)}. `
                : ""}
              {p.degraded.text}
              {site.policy === "wait"
                ? ` A day one short is priced at ${usd(p.degraded.dayCost)}.`
                : ""}
            </div>
          ))}
          {fan && fan.cleanFilterMu !== null && fan.cleanFilterStockoutPct !== null && (
            <div className="mini spares-lever">
              <strong>The filter is the other lever.</strong> Between visits it
              goes from {c.foulingStartPct.toFixed(0)}% to{" "}
              {c.foulingEndPct.toFixed(0)}% fouled and the fans from{" "}
              {c.rpmStartPct.toFixed(0)}% to {c.rpmEndPct.toFixed(0)}% rpm
              {c.fansAtCap ? " (their cap)" : ""}. A filter that stayed clean
              would cut fan failures per visit from {fan.mu.toFixed(3)} to{" "}
              {fan.cleanFilterMu.toFixed(3)}, and the same kit would run out{" "}
              {pct(fan.cleanFilterStockoutPct)} of the time, not{" "}
              {pct(fan.stockoutPct)}.
            </div>
          )}
          {explainOn && explain && fan && (
            <div className="mini explain-card">
              <div className="explain-eq">{explain.equation}</div>
              <div className="explain-live">
                {fan.mu.toFixed(3)} = {site.servers} × {fan.perServer} × {fan.afrPct.toFixed(2)}% ×{" "}
                {site.visitDays}/365 · wear ×{fan.wear.multiplier.toFixed(2)} = rpm ×
                {fan.wear.rpmFactor.toFixed(2)} × air ×{fan.wear.tempFactor.toFixed(2)}
              </div>
              <div>{explain.explanation}</div>
              <div className="explain-chain">{explain.inputs.join(" → ")}</div>
            </div>
          )}
          <div className="mini spares-caveats">
            {plan.caveats.map((t, i) => (
              <p key={i}>{t}</p>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
