import { useState } from "react";
import { month } from "../datacap";
import type { DataCapResponse } from "../types";

function gb(x: number): string {
  return `${Math.round(x).toLocaleString("en-US")} GB`;
}

// The month's data against a connection's cap (TI-073). The bitrates are the
// backend's (illustrative); hours, cap and other use are the reader's.
export function DataCapPanel({ data }: { data: DataCapResponse }) {
  const [hours, setHours] = useState(data.hours);
  const [cap, setCap] = useState(data.capGb);
  const [other, setOther] = useState(data.otherGb);
  const months = data.rows.map((r) => ({ r, m: month(r.gbPerHour, hours, cap, other) }));
  const binding = months.find((x) => x.m.fits)?.r ?? null;
  const top = data.rows[0];

  return (
    <section className="an-panel datacap-panel">
      <h2>Data against your cap</h2>
      <label className="field">
        Hours played a month: {hours}
        <input
          className="datacap-hours"
          type="range"
          min={0}
          max={200}
          step={1}
          value={hours}
          onChange={(e) => setHours(Number(e.target.value))}
        />
      </label>
      <label className="field">
        Monthly data cap: {gb(cap)}
        <input
          className="datacap-cap"
          type="range"
          min={100}
          max={3000}
          step={50}
          value={cap}
          onChange={(e) => setCap(Number(e.target.value))}
        />
      </label>
      <label className="field">
        Other household use, GB
        <input
          className="datacap-other"
          type="number"
          min={0}
          step={50}
          value={other}
          onChange={(e) => setOther(Math.max(0, Number(e.target.value) || 0))}
        />
      </label>
      {months.map(({ r, m }) => {
        // The bar's full width is whichever is larger, the month or the cap.
        const scale = Math.max(cap, m.totalGb, 1);
        return (
          <div
            key={r.id}
            className="datacap-row"
            data-rung={r.id}
            data-fits={m.fits}
            data-month={Math.round(m.monthGb)}
          >
            <div>
              <strong>{r.label}</strong>: {r.bitrateMbps} Mbit/s, {r.gbPerHour.toFixed(1)} GB an hour
            </div>
            <div
              className="datacap-bar"
              role="img"
              aria-label={`${gb(m.totalGb)} of a ${gb(cap)} cap`}
            >
              <span className="datacap-other-use" style={{ width: `${(100 * other) / scale}%` }} />
              <span className="datacap-play" style={{ width: `${(100 * m.monthGb) / scale}%` }} />
              <span className="datacap-mark" style={{ left: `${(100 * cap) / scale}%` }} />
            </div>
            <div>
              {gb(m.monthGb)} of play{other > 0 ? `, ${gb(m.totalGb)} with the rest` : ""}.{" "}
              {m.fits
                ? `${gb(cap - m.totalGb)} to spare.`
                : other >= cap
                  ? "The rest of the household has already used the cap."
                  : `The cap runs out at hour ${m.hoursToCap.toFixed(1)} of ${hours}.`}
            </div>
          </div>
        );
      })}
      <p className="datacap-binding">
        {binding
          ? `The best stream that stays under this cap is ${binding.label}.`
          : "None of these streams stays under this cap."}
      </p>
      {top.requiredMbps !== null && top.requiredGbPerHour !== null && (
        <p className="datacap-requirement">
          The {top.bitrateMbps} Mbit/s is this twin’s illustrative bitrate. NVIDIA asks for a{" "}
          {top.requiredMbps} Mbit/s connection for {top.label}. A stream using all of it would be{" "}
          {top.requiredGbPerHour.toFixed(2)} GB an hour, {gb(hours * top.requiredGbPerHour)} for{" "}
          {hours} hours.
        </p>
      )}
      <p>
        Paid memberships include {data.allowanceHours} hours a month, and up to{" "}
        {data.rolloverHours} unused hours roll over. The cap is your own figure; no provider’s
        plan is quoted here.
      </p>
      <p>{data.note}</p>
      <p>
        {data.sources.map((s, i) => (
          <span key={s.url}>
            {i > 0 ? "; " : "Source: "}
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </span>
        ))}
      </p>
    </section>
  );
}
