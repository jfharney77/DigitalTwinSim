// How many remote seats one link carries (DCI-225). Every number is the
// backend's; the panel only picks among the cells it was sent.
import { useEffect, useState } from "react";
import { fetchSeats } from "../api";
import type { SeatsResponse } from "../types";

const percent = (risk: number) => `${+(risk * 100).toFixed(2)}%`;

export function SeatsPanel({ level }: { level: number }) {
  const [data, setData] = useState<SeatsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [link, setLink] = useState(1000);
  const [risk, setRisk] = useState(0.001);
  useEffect(() => {
    fetchSeats()
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const chosen = data.choices.find((c) => c.linkMbps === link && c.risk === risk) ?? data.choices[0];
  const bins = chosen.histogram.slice(0, -1);
  const over = chosen.histogram[chosen.histogram.length - 1];
  const tallest = Math.max(...bins, over);
  const range = data.sweep.find((s) => s.linkMbps === link);

  return (
    <section className="seats">
      <h3>{data.title}</h3>
      <p>{data.intro}</p>
      <div className="seats-picks">
        <label>
          Link{" "}
          <select value={link} onChange={(e) => setLink(Number(e.target.value))}>
            {data.links.map((l) => (
              <option key={l.linkMbps} value={l.linkMbps}>
                {l.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Chance of running short{" "}
          <select value={risk} onChange={(e) => setRisk(Number(e.target.value))}>
            {data.risks.map((r) => (
              <option key={r} value={r}>
                {percent(r)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="seats-answer">
        <strong>{chosen.seats} seats</strong> on {chosen.linkName} at {percent(chosen.risk)}; their input
        sends {chosen.uplinkMbps} Mbit/s upstream.
      </p>
      <svg
        viewBox="0 0 320 90"
        role="img"
        aria-label={`Combined download rate of ${chosen.seats} seats, from 0 to ${chosen.usableMbps} Mbit/s; chance of more than that ${percent(chosen.overflowProbability)}.`}
      >
        {bins.map((p, i) => (
          <rect key={i} className="seats-bar" x={i * 9.5} y={70 - (p / tallest) * 66} width={8} height={(p / tallest) * 66} />
        ))}
        <rect className="seats-bar over" x={bins.length * 9.5 + 6} y={70 - (over / tallest) * 66} width={8} height={(over / tallest) * 66} />
        <text x={0} y={84}>0</text>
        <text x={bins.length * 9.5} y={84} textAnchor="end">{chosen.usableMbps} Mbit/s</text>
        <text x={320} y={84} textAnchor="end">over</text>
      </svg>
      <table>
        <thead>
          <tr>
            <th scope="col">Link</th>
            <th scope="col">All at peak</th>
            {data.risks.map((r) => (
              <th key={r} scope="col">
                {percent(r)} short
              </th>
            ))}
            <th scope="col">At the average</th>
          </tr>
        </thead>
        <tbody>
          {data.links.map((l) => (
            <tr key={l.linkMbps}>
              <th scope="row">{l.name}</th>
              <td>{l.peakSized}</td>
              {data.risks.map((r) => (
                <td key={r}>{data.choices.find((c) => c.linkMbps === l.linkMbps && c.risk === r)?.seats}</td>
              ))}
              <td>
                {l.averageSized} (short {Math.round(l.averageSizedOverflow * 100)}% of the time)
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="seats-note">
        {data.sweepNote}
        {range && ` ${range.name}: ${range.seatsLow} to ${range.seatsHigh} seats.`}
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">One seat is</th>
            <th scope="col">Mbit/s</th>
            <th scope="col">Estimated share of the day</th>
          </tr>
        </thead>
        <tbody>
          {data.mix.map((m) => (
            <tr key={m.phase}>
              <th scope="row">{m.activity}</th>
              <td>{m.rateMbps}</td>
              <td>{m.sharePercent}%</td>
            </tr>
          ))}
        </tbody>
      </table>
      {data.notes.map((n) => (
        <p key={n} className="seats-note">{n}</p>
      ))}
    </section>
  );
}
