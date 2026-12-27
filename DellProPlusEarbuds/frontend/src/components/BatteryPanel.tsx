import { useEffect, useRef, useState } from "react";
import { fetchBattery } from "../api";
import { plan } from "../batteryPlan";
import type { BatteryResponse } from "../types";

const MAX_H = 8;

const hours = (h: number) =>
  h > 0 && h < 1 ? `${Math.round(h * 60)} min` : `${Number(h.toFixed(2))} h`;
const share = (x: number) => Number(x.toFixed(3)).toString();

export function BatteryPanel({ level }: { level: number }) {
  const [data, setData] = useState<BatteryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [day, setDay] = useState<{ media: number; call: number } | null>(null);
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    fetchBattery()
      .then((d) => {
        setData(d);
        setDay((old) => old ?? { media: d.mediaH, call: d.callH });
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  // /#battery opens the day page at this panel.
  const loaded = data !== null;
  useEffect(() => {
    if (!loaded) return;
    const show = () => {
      if (window.location.hash === "#battery")
        section.current?.scrollIntoView({ block: "start" });
    };
    show();
    window.addEventListener("hashchange", show);
    return () => window.removeEventListener("hashchange", show);
  }, [loaded]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data || !day) return null;

  const p = plan(day.media, day.call, data);
  // The outlined box is one full charge; a longer day runs past it.
  const span = Math.max(1, p.chargeUsed);
  const pct = (x: number) => `${(100 * x) / span}%`;

  return (
    <section className="an-card battery-panel" ref={section}>
      <h2>{data.title}</h2>
      <p className="battery-text">{data.intro}</p>
      <div className="btnrow">
        {data.presets.map((preset) => (
          <button
            key={preset.id}
            className={
              preset.mediaH === day.media && preset.callH === day.call ? "active" : ""
            }
            onClick={() => setDay({ media: preset.mediaH, call: preset.callH })}
          >
            {preset.label}
          </button>
        ))}
      </div>
      <label className="battery-slider">
        <span>Music {hours(day.media)}</span>
        <input
          type="range"
          min={0}
          max={MAX_H}
          step={0.25}
          value={day.media}
          onChange={(e) => setDay({ ...day, media: Number(e.target.value) })}
        />
      </label>
      <label className="battery-slider">
        <span>Calls {hours(day.call)}</span>
        <input
          type="range"
          min={0}
          max={MAX_H}
          step={0.25}
          value={day.call}
          onChange={(e) => setDay({ ...day, call: Number(e.target.value) })}
        />
      </label>
      <div
        className="battery-bar"
        role="img"
        aria-label={`Music ${share(p.mediaShare)} of a charge, calls ${share(
          p.callShare,
        )}, total ${share(p.chargeUsed)}`}
      >
        <div className="battery-full" style={{ width: pct(1) }} />
        <div className="battery-media" style={{ left: 0, width: pct(p.mediaShare) }} />
        <div
          className="battery-call"
          style={{ left: pct(p.mediaShare), width: pct(p.callShare) }}
        />
        {p.overflow > 0 && (
          <div className="battery-over" style={{ left: pct(1), width: pct(p.overflow) }} />
        )}
      </div>
      <div className="battery-key">
        <span className="battery-key-media">music {share(p.mediaShare)}</span>
        <span className="battery-key-call">calls {share(p.callShare)}</span>
        {p.overflow > 0 && (
          <span className="battery-key-over">past one charge {share(p.overflow)}</span>
        )}
      </div>
      <p className="battery-total">
        <strong>{share(p.chargeUsed)} of one charge.</strong>{" "}
        {p.fits ? data.fitsText : data.doesNotFitText}
      </p>
      {p.stop && (
        <p className="battery-text">
          Taking the music first, the earbuds stop {hours(p.stop.hoursIntoBlock)} into
          the {p.stop.kind === "call" ? "calls" : "music"}. Making up the difference
          takes {p.quickChargesNeeded} {p.quickChargesNeeded === 1 ? "spell" : "spells"}{" "}
          of {data.quickChargeMinutes} minutes in the case (estimate).
        </p>
      )}
      <p className="battery-text">
        <strong>1 h of calls = {data.musicHoursPerCallHour} h of music.</strong>
      </p>
      <p className="mini">{data.assumption}</p>
      <p className="mini">{data.ancNote}</p>
      <p className="mini">{data.caseNote}</p>
    </section>
  );
}
