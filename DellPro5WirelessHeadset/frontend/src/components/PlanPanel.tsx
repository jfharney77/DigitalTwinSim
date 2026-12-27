import { useEffect, useRef, useState } from "react";
import { fetchPlan } from "../api";
import { plan, secondYears } from "../packPlan";
import type { AncMode, PlanResponse } from "../types";

const MAX_H = 60;

interface Week {
  headset: string;
  callH: number;
  listenH: number;
  anc: AncMode;
}

const years = (y: number) => `${y.toFixed(1)} years`;

export function PlanPanel({ level }: { level: number }) {
  const [data, setData] = useState<PlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [week, setWeek] = useState<Week | null>(null);
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    fetchPlan()
      .then((d) => {
        setData(d);
        setWeek(
          (old) =>
            old ?? {
              headset: d.result.headset,
              callH: d.result.callH,
              listenH: d.result.listenH,
              anc: d.result.anc,
            },
        );
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  // /#plan opens the main page at this panel.
  const loaded = data !== null;
  useEffect(() => {
    if (!loaded) return;
    const show = () => {
      if (window.location.hash === "#plan")
        section.current?.scrollIntoView({ block: "start" });
    };
    show();
    window.addEventListener("hashchange", show);
    return () => window.removeEventListener("hashchange", show);
  }, [loaded]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data || !week) return null;

  const headset = data.headsets.find((h) => h.id === week.headset) ?? data.headsets[0];
  const p = plan(headset, week.callH, week.listenH, week.anc, data);
  // The bar is one year's fade, split by cause.
  const cycShare = p.cycleFadePctPerYear / p.fadePctPerYear;
  const pct = (x: number) => `${100 * x}%`;

  return (
    <section className="an-card battery-panel plan-panel" ref={section}>
      <h2>{data.title}</h2>
      <p className="battery-text">{data.intro}</p>
      <div className="btnrow plan-presets">
        {data.presets.map((preset) => (
          <button
            key={preset.id}
            className={
              preset.headset === week.headset &&
              preset.callH === week.callH &&
              preset.listenH === week.listenH &&
              preset.anc === week.anc
                ? "active"
                : ""
            }
            onClick={() =>
              setWeek({
                headset: preset.headset,
                callH: preset.callH,
                listenH: preset.listenH,
                anc: preset.anc,
              })
            }
          >
            {preset.label}
          </button>
        ))}
      </div>
      <div className="btnrow plan-headsets" role="group" aria-label="Headset">
        {data.headsets.map((h) => (
          <button
            key={h.id}
            className={h.id === week.headset ? "active" : ""}
            aria-pressed={h.id === week.headset}
            onClick={() => setWeek({ ...week, headset: h.id })}
          >
            {h.label}
          </button>
        ))}
        <button
          className={week.anc === "on" ? "active" : ""}
          aria-pressed={week.anc === "on"}
          onClick={() => setWeek({ ...week, anc: week.anc === "on" ? "off" : "on" })}
        >
          ANC {week.anc}
        </button>
      </div>
      <label className="battery-slider">
        <span>Calls {week.callH} h a week</span>
        <input
          type="range"
          min={0}
          max={MAX_H}
          step={1}
          value={week.callH}
          onChange={(e) => setWeek({ ...week, callH: Number(e.target.value) })}
        />
      </label>
      <label className="battery-slider">
        <span>Listening {week.listenH} h a week</span>
        <input
          type="range"
          min={0}
          max={MAX_H}
          step={1}
          value={week.listenH}
          onChange={(e) => setWeek({ ...week, listenH: Number(e.target.value) })}
        />
      </label>
      <p className="battery-total plan-result">
        <strong>About {years(p.yearsToEnd)} to 80 % (the twin's estimate).</strong>{" "}
        {headset.endNote}{" "}
        {p.outlivesWarranty
          ? `That is after Dell's ${data.warrantyYears}-year warranty ends, when the pack would hold about ${p.capacityAtWarrantyPct.toFixed(0)} %.`
          : `That is inside Dell's ${data.warrantyYears}-year warranty.`}
      </p>
      <div
        className="battery-bar"
        role="img"
        aria-label={`Fade a year: ${p.cycleFadePctPerYear.toFixed(1)} % from cycling and ${p.calendarFadePctPerYear.toFixed(1)} % from age`}
      >
        <div className="battery-media" style={{ left: 0, width: pct(cycShare) }} />
        <div className="battery-call" style={{ left: pct(cycShare), width: pct(1 - cycShare) }} />
      </div>
      <div className="battery-key">
        <span className="battery-key-media">
          cycling {p.cycleFadePctPerYear.toFixed(1)} % a year
        </span>
        <span className="battery-key-call">
          age {p.calendarFadePctPerYear.toFixed(1)} % a year
        </span>
      </div>
      <table className="host-table plan-table">
        <tbody>
          <tr>
            <td>Current on a call, and listening</td>
            <td>
              {p.talkMa.toFixed(1)} mA, {p.listenMa.toFixed(1)} mA
            </td>
            <td>Dell's hours divided</td>
          </tr>
          <tr>
            <td>Charge the week uses</td>
            <td>
              {p.weekMah.toFixed(0)} mAh, {p.cyclesPerWeek.toFixed(2)} of the pack
            </td>
            <td>assumed week</td>
          </tr>
          <tr>
            <td>Full cycles a year</td>
            <td>{p.cyclesPerYear.toFixed(0)}</td>
            <td>{data.weeksPerYear} weeks assumed</td>
          </tr>
          <tr>
            <td>Fade a year</td>
            <td>{p.fadePctPerYear.toFixed(1)} %</td>
            <td>
              {(100 * data.cycleFadePerCycle).toFixed(2)} % a cycle and{" "}
              {(100 * data.calendarFadePerYear).toFixed(1)} % a year assumed
            </td>
          </tr>
          <tr>
            <td>Share of the fade owed to age</td>
            <td>{(100 * p.calendarShare).toFixed(0)} %</td>
            <td>estimate</td>
          </tr>
          <tr>
            <td>Listening on a charge at 80 %, ANC off</td>
            <td>{p.listenAncOffHAtEnd.toFixed(0)} h</td>
            <td>run time assumed to scale</td>
          </tr>
          <tr>
            <td>Packs a year for 100 headsets</td>
            <td>{p.packsPer100PerYear.toFixed(0)}</td>
            <td>estimate, steady state</td>
          </tr>
        </tbody>
      </table>
      <p className="mini">{data.assumption}</p>
      {!headset.replaceable && <p className="mini">{data.sealedNote}</p>}
      <h2 className="line-second">A second estimate</h2>
      <table className="host-table second-table">
        <tbody>
          <tr>
            <td>The linear rule above</td>
            <td>{years(p.yearsToEnd)}</td>
          </tr>
          {data.second.rests.map((rest) => {
            const y = secondYears(p.cyclesPerYear, rest.calCoef, data.second, data.endOfLife);
            return (
              <tr key={rest.id}>
                <td>Shared ageing model. {rest.label}</td>
                <td>{y === null ? `more than ${data.second.horizonYears} years` : years(y)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mini">{data.secondNote}</p>
    </section>
  );
}
