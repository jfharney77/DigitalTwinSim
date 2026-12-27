import { useEffect, useRef, useState } from "react";
import { fetchMix } from "../api";
import { useLevel } from "../level";
import {
  EQUAL_THIRDS,
  energyShares,
  mixHours,
  productivityRange,
  setShare,
  streamingOfRest,
  WORKLOADS,
  type Shares,
} from "../mix";
import type { MixResponse, MixScreen, MixWorkload } from "../types";

// The reader's own mix of Dell's three workloads, on both laptops at once.
// Deep link: #compare/mix.

const NAME: Record<MixWorkload, string> = {
  productivity: "Productivity",
  streaming: "Streaming",
  video: "Local video",
};

const percent = (x: number) => `${Math.round(x * 100)}%`;

function Bar({ label, shares }: { label: string; shares: Shares }) {
  const text = WORKLOADS.map((w) => `${NAME[w].toLowerCase()} ${percent(shares[w])}`).join(", ");
  return (
    <>
      <p className="mini mix-bar-label">
        {label}: {text}
      </p>
      <div className="mix-bar" role="img" aria-label={`${label}: ${text}`}>
        {WORKLOADS.map((w) => (
          <div key={w} className={`mix-${w}`} style={{ width: `${shares[w] * 100}%` }} />
        ))}
      </div>
    </>
  );
}

function Machine({ name, screen, shares }: { name: string; screen: MixScreen; shares: Shares }) {
  const hours = mixHours(screen.rows, shares);
  const average = screen.rows.reduce((sum, r) => sum + shares[r.workload] * r.hours, 0);
  const used = screen.rows.filter((r) => shares[r.workload] > 0);
  const processors = [...new Set(used.map((r) => r.processor))];
  const estimated = screen.panel !== null;
  return (
    <div>
      <h4>{name}</h4>
      <div>
        <span className="mix-hours">{hours.toFixed(1)} h</span>{" "}
        {estimated ? "estimated, " : ""}at {(70 / hours).toFixed(2)} W
      </div>
      <p className="mini">
        The average of the hours, weighted by time, would say {average.toFixed(1)} h.
      </p>
      <Bar label="Share of your time" shares={shares} />
      <Bar label="Share of the battery" shares={energyShares(screen.rows, shares)} />
      <p className="mini">
        {processors.length > 1
          ? `This mix draws on tests of ${processors.join(" and ")}.`
          : `Every part of this mix was tested on a ${processors[0]}.`}
      </p>
      {screen.rows.map((r) => (
        <p key={r.workload} className="mini">
          {NAME[r.workload]} {r.watts.toFixed(2)} W
          {estimated ? " (estimate)" : `, ${r.hours} h`}. Tested on {r.testedOn}.
        </p>
      ))}
    </div>
  );
}

export function MixPanel() {
  const [data, setData] = useState<MixResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [screenId, setScreenId] = useState("dell");
  const [shares, setShares] = useState<Shares>(EQUAL_THIRDS);
  const [need, setNeed] = useState<number | null>(null);
  const panel = useRef<HTMLElement | null>(null);
  const scrolled = useRef(false);
  const level = useLevel();

  useEffect(() => {
    fetchMix()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    if (data && !scrolled.current && window.location.hash === "#compare/mix") {
      scrolled.current = true;
      panel.current?.scrollIntoView();
    }
  }, [data]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const screenOf = (screens: MixScreen[]) => screens.find((s) => s.id === screenId)!;
  const screens = data.machines[0].screens;
  const estimated = screenOf(screens).panel !== null;
  const hoursNeeded = need ?? data.defaultNeedHours;
  const ofRest = streamingOfRest(shares);

  return (
    <section className="an-card mix-panel" ref={panel}>
      <h3>Your mix of work</h3>
      <p>{data.lead}</p>
      <label>
        Figures{" "}
        <select value={screenId} onChange={(e) => setScreenId(e.target.value)}>
          {screens.map((s) => (
            <option key={s.id} value={s.id}>
              {s.label}
            </option>
          ))}
        </select>
      </label>
      <p className="mini">{estimated ? data.screenNote : data.dellNote}</p>
      <div className="mix-presets">
        <button onClick={() => setShares(EQUAL_THIRDS)}>Equal thirds</button>
        {WORKLOADS.map((w) => (
          <button key={w} onClick={() => setShares(setShare(EQUAL_THIRDS, w, 1))}>
            All {NAME[w].toLowerCase()}
          </button>
        ))}
      </div>
      {WORKLOADS.map((w) => (
        <label key={w} className="mix-slider">
          <span>
            <span className={`mix-swatch mix-${w}`} />
            {NAME[w]}
          </span>
          <input
            type="range"
            min={0}
            max={100}
            step={1}
            value={Math.round(shares[w] * 100)}
            onChange={(e) => setShares(setShare(shares, w, Number(e.target.value) / 100))}
          />
          <span>{percent(shares[w])}</span>
        </label>
      ))}
      <div className="claim-cards">
        {data.machines.map((m) => (
          <Machine key={m.machine} name={m.name} screen={screenOf(m.screens)} shares={shares} />
        ))}
      </div>
      <p>{data.meanNote}</p>

      <h3>I need {hoursNeeded} hours away from a socket</h3>
      <label className="mix-slider">
        <span>Hours needed</span>
        <input
          type="range"
          min={8}
          max={40}
          step={1}
          value={hoursNeeded}
          onChange={(e) => setNeed(Number(e.target.value))}
        />
        <span>{hoursNeeded} h</span>
      </label>
      {data.machines.map((m) => {
        const range = productivityRange(
          screenOf(m.screens).rows,
          data.batteryWh,
          hoursNeeded,
          ofRest,
        );
        return (
          <p key={m.machine} className="mix-need">
            <strong>{m.name}:</strong>{" "}
            {range === null
              ? "no productivity share reaches it with this balance of streaming and local video."
              : range[0] === 0 && range[1] === 1
                ? "any productivity share reaches it."
                : range[0] === 0
                  ? `productivity can be at most ${Math.floor(range[1] * 100)}% of the time.`
                  : `productivity must be at least ${Math.ceil(range[0] * 100)}% of the time.`}
          </p>
        );
      })}
      <p className="mini">{data.needNote}</p>
      <p className="mini">{data.testNote}</p>
    </section>
  );
}
