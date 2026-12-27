// Package watts against seconds, the line coloured by what binds, the junction
// temperature dashed on a second axis (DCI-173). The numbers are the
// backend's: this draws them.
import { useState } from "react";
import "../charts/vizpalette.css";
import "./turbo.css";
import { BINDING_LABEL, bindingSegments } from "./turboSegments";
import type { TurboBinding, TurboSample } from "./turboSegments";

export interface TurboParameter {
  name: string;
  value: number;
  unit: string;
  source: string;
}

export interface TurboProfile {
  id: string;
  label: string;
  note: string;
  pl1W: number;
  pl2W: number;
  railCapW: number | null;
  sustainedW: number;
  changes: TurboSample[];
  samples: TurboSample[];
  parameters: TurboParameter[];
}

export interface TurboData {
  mode: string;
  modes: string[];
  title: string;
  intro: string;
  profiles: TurboProfile[];
  notes: string[];
}

const W = 640;
const H = 240;
const LEFT = 44;
const RIGHT = 44;
const TOP = 12;
const BOTTOM = 30;
const TEMP_MAX = 120;

export function TurboPanel({ data }: { data: TurboData }) {
  const [picked, setPicked] = useState<string | null>(null);
  const profile = data.profiles.find((p) => p.id === picked) ?? data.profiles[0];
  if (!profile) return null;
  const samples = profile.samples;
  const end = samples[samples.length - 1]?.seconds || 1;
  const top = Math.ceil((Math.max(profile.pl2W, ...samples.map((s) => s.powerW)) * 1.1) / 50) * 50;
  const x = (s: number) => LEFT + (s / end) * (W - LEFT - RIGHT);
  const y = (w: number) => H - BOTTOM - (w / top) * (H - TOP - BOTTOM);
  const yt = (c: number) => H - BOTTOM - (c / TEMP_MAX) * (H - TOP - BOTTOM);
  const path = (pts: TurboSample[], f: (s: TurboSample) => number) =>
    pts.map((p, i) => `${i ? "L" : "M"}${x(p.seconds).toFixed(1)} ${f(p).toFixed(1)}`).join(" ");
  const used = [...new Set(samples.map((s) => s.binding))] as TurboBinding[];
  const story = profile.changes
    .map((c) => `${BINDING_LABEL[c.binding]} from ${c.seconds} s at ${c.powerW} W`)
    .join("; ");
  const xTicks = [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(end * f));

  return (
    <section className="tw-viz tw-turbo">
      <h3>{data.title}</h3>
      <p>{data.intro}</p>
      {data.profiles.length > 1 && (
        <div className="tw-turbo-picks">
          {data.profiles.map((p) => (
            <button
              key={p.id}
              type="button"
              aria-pressed={p.id === profile.id}
              className={p.id === profile.id ? "primary" : ""}
              onClick={() => setPicked(p.id)}
            >
              {p.label}
            </button>
          ))}
        </div>
      )}
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${profile.label}. Binding limit: ${story}. Sustained ${profile.sustainedW} W.`}
      >
        {[0, profile.pl1W, profile.pl2W].map((w, i) => (
          <g key={i}>
            <path className="tw-turbo-tick" d={`M${LEFT - 5} ${y(w)}h5`} />
            <text x={LEFT - 8} y={y(w) + 4} textAnchor="end">{Math.round(w)}</text>
          </g>
        ))}
        {[35, 70, 105].map((c) => (
          <g key={c}>
            <path className="tw-turbo-tick" d={`M${W - RIGHT} ${yt(c)}h5`} />
            <text x={W - RIGHT + 8} y={yt(c) + 4}>{c}°</text>
          </g>
        ))}
        {xTicks.map((s) => (
          <text key={s} x={x(s)} y={H - 12} textAnchor="middle">{s} s</text>
        ))}
        <path className="tw-turbo-temp" d={path(samples, (s) => yt(s.junctionC))} />
        {bindingSegments(samples).map((seg, i) => (
          <path
            key={i}
            className="tw-turbo-power"
            data-binding={seg.binding}
            d={path(seg.points, (s) => y(s.powerW))}
          />
        ))}
      </svg>
      <ul className="tw-turbo-legend">
        {used.map((b) => (
          <li key={b}>
            <span className="tw-turbo-swatch" data-binding={b} />
            {BINDING_LABEL[b]}
          </li>
        ))}
        <li>
          <span className="tw-turbo-swatch temp" />
          junction temperature, right axis
        </li>
      </ul>
      <p className="tw-turbo-note">{profile.note}</p>
      {data.notes.map((n) => (
        <p key={n} className="tw-turbo-note">{n}</p>
      ))}
      <details>
        <summary>Inputs and where each came from</summary>
        <table>
          <tbody>
            {profile.parameters.map((p) => (
              <tr key={p.name}>
                <th scope="row">{p.name}</th>
                <td>{p.value} {p.unit}</td>
                <td>{p.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
