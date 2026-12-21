import { useEffect, useRef, useState } from "react";
import { fetchPlan } from "../api";
import { clampCalls, day } from "../dayPlan";
import type { PlanResponse } from "../types";

interface Choice {
  callsH: number;
  hours: number;
  anc: boolean;
}

const PRESETS: { label: string; choice: Choice }[] = [
  { label: "Mostly focus: 2 h of calls", choice: { callsH: 2, hours: 8, anc: true } },
  { label: "Half on calls: 4 h", choice: { callsH: 4, hours: 8, anc: true } },
  { label: "Support desk: 8 h of calls", choice: { callsH: 8, hours: 8, anc: true } },
];

const same = (a: Choice, b: Choice) =>
  a.callsH === b.callsH && a.hours === b.hours && a.anc === b.anc;

// One day of the reader's own on the ledger. The sum is repeated on the page
// (dayPlan.ts) so the sliders answer with no backend.
export function DayPlanPanel({ level }: { level: number }) {
  const [data, setData] = useState<PlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    fetchPlan()
      .then((d) => {
        setData(d);
        setChoice(
          (old) => old ?? { callsH: d.result.callsH, hours: d.result.hours, anc: d.result.anc },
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
  if (!data || !choice) return null;

  const d = day(data, choice.callsH, choice.anc, choice.hours);
  const share = Math.min(1, d.mah / data.capacityMah);
  const callShare = d.mah > 0 ? (share * d.callsMah) / d.mah : 0;
  const pct = (x: number) => `${100 * x}%`;

  return (
    <section className="an-card battery-panel plan-panel" ref={section}>
      <h2>{data.title}</h2>
      <p className="battery-text">{data.intro}</p>
      <div className="btnrow plan-presets">
        {PRESETS.map((preset) => (
          <button
            key={preset.label}
            className={same(preset.choice, choice) ? "active" : ""}
            onClick={() => setChoice(preset.choice)}
          >
            {preset.label}
          </button>
        ))}
        <button
          className={choice.anc ? "active" : ""}
          aria-pressed={choice.anc}
          onClick={() => setChoice({ ...choice, anc: !choice.anc })}
        >
          ANC {choice.anc ? "on" : "off"}
        </button>
      </div>
      <label className="battery-slider">
        <span>Worn {choice.hours} h a day</span>
        <input
          type="range"
          min={1}
          max={data.maxHours}
          step={0.5}
          value={choice.hours}
          onChange={(e) => {
            const hours = Number(e.target.value);
            setChoice({ ...choice, hours, callsH: clampCalls(choice.callsH, hours) });
          }}
        />
      </label>
      <label className="battery-slider">
        <span>Calls {choice.callsH} h of those</span>
        <input
          type="range"
          min={0}
          max={choice.hours}
          step={0.5}
          value={choice.callsH}
          onChange={(e) =>
            setChoice({ ...choice, callsH: clampCalls(Number(e.target.value), choice.hours) })
          }
        />
      </label>
      <p className="battery-total plan-result">
        <strong>
          About {d.mah.toFixed(1)} mAh a day, so about {d.daysPerCharge?.toFixed(1)} days per
          charge (the twin's estimate).
        </strong>{" "}
        Calls take {d.callsMah.toFixed(1)} mAh at {d.talkMa.toFixed(2)} mA and listening{" "}
        {d.listenMah.toFixed(1)} mAh at {d.listenMa.toFixed(2)} mA. Dell's 15 minutes on the dock
        puts back {data.quickChargeMah} mAh, {d.quickChargeShareOfDayPct?.toFixed(0)} % of this
        day.
      </p>
      <div
        className="battery-bar"
        role="img"
        aria-label={`One day uses ${d.shareOfPackPct.toFixed(0)} percent of the 750 mAh pack: ${d.callsMah.toFixed(1)} mAh on calls and ${d.listenMah.toFixed(1)} mAh on listening`}
      >
        <div className="battery-full" style={{ left: 0, width: "100%" }} />
        <div className="battery-media" style={{ left: 0, width: pct(callShare) }} />
        <div
          className="battery-call"
          style={{ left: pct(callShare), width: pct(share - callShare) }}
        />
      </div>
      <div className="battery-key">
        <span className="battery-key-media">calls {d.callsMah.toFixed(1)} mAh</span>
        <span className="battery-key-call">listening {d.listenMah.toFixed(1)} mAh</span>
        <span>the outline is the full 750 mAh pack</span>
      </div>
      <p className="mini">{data.assumption}</p>
    </section>
  );
}
