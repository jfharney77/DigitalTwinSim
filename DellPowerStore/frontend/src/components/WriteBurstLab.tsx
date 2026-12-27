import { useEffect, useState } from "react";
import { fetchWriteBurst } from "../api";
import { useLevel } from "../level";
import type { BurstCase, WriteBurstResponse } from "../types";
import {
  describeCase,
  findCase,
  num,
  polyline,
  rateAxisMax,
  seconds,
  ticks,
  xAt,
  yAt,
} from "../writeburst.ts";
import type { Box } from "../writeburst.ts";

// One SVG, two strips on a shared time axis: the cache level above, the rate
// the host is acknowledged at below.
const W = 680;
const H = 330;
const LEVEL: Box = { x: 56, y: 26, w: 520, h: 110 };
const RATE: Box = { x: 56, y: 176, w: 520, h: 110 };

function Chart({ data, c }: { data: WriteBurstResponse; c: BurstCase }) {
  const xMax = data.horizonS;
  const rMax = rateAxisMax(data.rate, c.destageRate);
  const lMax = data.cacheGb * 1.12;
  const xEnd = xAt(data.lengthS, LEVEL, xMax);
  const right = LEVEL.x + LEVEL.w + 8;
  // Keep the two rate labels apart when the rates are close.
  const yBurst = yAt(data.rate, RATE, rMax);
  let yDestage = yAt(c.destageRate, RATE, rMax);
  if (Math.abs(yDestage - yBurst) < 13) yDestage = yBurst + (c.destageRate > data.rate ? -13 : 13);
  return (
    <svg
      className="wb-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={describeCase(c, data.rate, data.lengthS)}
    >
      {[LEVEL, RATE].map((b, i) => (
        <g key={i}>
          <rect className="wb-plot" x={b.x} y={b.y} width={b.w} height={b.h} />
          <rect className="wb-burst" x={b.x} y={b.y} width={xEnd - b.x} height={b.h} />
        </g>
      ))}
      <text className="wb-title" x={LEVEL.x} y={LEVEL.y - 10}>
        Cache level, GB
      </text>
      <text className="wb-title" x={RATE.x} y={RATE.y - 10}>
        Rate the host is acknowledged at, GB/s
      </text>

      {ticks(data.cacheGb, 4).map((v) => (
        <text key={v} className="wb-tick" x={LEVEL.x - 8} y={yAt(v, LEVEL, lMax) + 4} textAnchor="end">
          {v}
        </text>
      ))}
      {ticks(rMax, 4).map((v) => (
        <text key={v} className="wb-tick" x={RATE.x - 8} y={yAt(v, RATE, rMax) + 4} textAnchor="end">
          {v}
        </text>
      ))}
      {ticks(xMax, 6).map((t) => (
        <text key={t} className="wb-tick" x={xAt(t, RATE, xMax)} y={RATE.y + RATE.h + 16} textAnchor="middle">
          {t}
        </text>
      ))}
      <text className="wb-note" x={right} y={RATE.y + RATE.h + 16}>
        seconds
      </text>
      <text className="wb-tick" x={xEnd} y={RATE.y + RATE.h + 32} textAnchor="middle">
        burst ends
      </text>

      <line className="wb-ref" x1={LEVEL.x} x2={LEVEL.x + LEVEL.w} y1={yAt(data.cacheGb, LEVEL, lMax)} y2={yAt(data.cacheGb, LEVEL, lMax)} />
      <text className="wb-note" x={right} y={yAt(data.cacheGb, LEVEL, lMax) + 4}>
        full {num(data.cacheGb)} GB
      </text>
      <line className="wb-ref" x1={LEVEL.x} x2={LEVEL.x + LEVEL.w} y1={yAt(data.highWaterGb, LEVEL, lMax)} y2={yAt(data.highWaterGb, LEVEL, lMax)} />
      <text className="wb-note" x={right} y={yAt(data.highWaterGb, LEVEL, lMax) + 4}>
        high-water {num(data.highWaterGb)}
      </text>
      <polyline className="wb-level" points={polyline(c.series.timesS, c.series.cacheGb, LEVEL, xMax, lMax)} />

      <line className="wb-ref" x1={RATE.x} x2={RATE.x + RATE.w} y1={yAt(c.destageRate, RATE, rMax)} y2={yAt(c.destageRate, RATE, rMax)} />
      <text className="wb-note" x={right} y={yDestage + 4}>
        destage {num(c.destageRate)}
      </text>
      <text className="wb-note" x={right} y={yBurst + 4}>
        burst {num(data.rate)}
      </text>
      <polyline className="wb-rate" points={polyline(c.series.timesS, c.series.hostRate, RATE, xMax, rMax)} />
    </svg>
  );
}

function Dial<T extends string | number>({
  label,
  className,
  options,
  value,
  onPick,
}: {
  label: string;
  className: string;
  options: { value: T; text: string }[];
  value: T;
  onPick: (v: T) => void;
}) {
  return (
    <div className={`wb-dial ${className}`} role="group" aria-label={label}>
      <span className="wb-dial-label">{label}</span>
      <div className="wb-options">
        {options.map((o) => (
          <button
            key={String(o.value)}
            className={o.value === value ? "active" : ""}
            aria-pressed={o.value === value}
            onClick={() => onPick(o.value)}
          >
            {o.text}
          </button>
        ))}
      </div>
    </div>
  );
}

export function WriteBurstLab() {
  const level = useLevel();
  const [data, setData] = useState<WriteBurstResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rate, setRate] = useState(6);
  const [length, setLength] = useState(60);
  const [dataId, setDataId] = useState("precompressed");
  const [nodes, setNodes] = useState(2);

  useEffect(() => {
    let live = true;
    fetchWriteBurst(rate, length)
      .then((r) => {
        if (!live) return;
        setData(r);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [rate, length, level]);

  if (error) return <div className="an-card wb-lab mini an-error">{error}</div>;
  if (!data) return null;
  const c = findCase(data.cases, dataId, nodes);
  const rows = data.dataTypes.map((d) => ({ d, c: findCase(data.cases, d.id, nodes) }));

  return (
    <div className="an-card wb-lab">
      <h3>{data.title}</h3>
      {data.explain.map((p, i) => (
        <p className="uc-para" key={i}>
          {p}
        </p>
      ))}

      <div className="wb-dials">
        <Dial
          label="Data"
          className="wb-data"
          value={dataId}
          onPick={setDataId}
          options={data.dataTypes.map((d) => ({
            value: d.id,
            text: `${d.name} (${num(d.drr)}:1)`,
          }))}
        />
        <Dial
          label="Burst rate"
          className="wb-rate-dial"
          value={rate}
          onPick={setRate}
          options={data.rates.map((v) => ({ value: v, text: `${v} GB/s` }))}
        />
        <Dial
          label="Burst length"
          className="wb-length-dial"
          value={length}
          onPick={setLength}
          options={data.lengths.map((v) => ({ value: v, text: `${v} s` }))}
        />
        <Dial
          label="Nodes serving"
          className="wb-nodes"
          value={nodes}
          onPick={setNodes}
          options={[
            { value: 2, text: "Both nodes" },
            { value: 1, text: "One node out" },
          ]}
        />
      </div>

      {c && (
        <>
          <p className="wb-verdict" aria-live="polite">
            {c.verdict}
          </p>
          <div className="wb-stats">
            <div className="stat">
              <span>Destage rate</span>
              <span>
                {num(c.destageRate)} GB/s, set by {c.limitedBy === "drives" ? "the drives" : "reduction throughput"}
              </span>
            </div>
            <div className="stat">
              <span>Free burst at full rate</span>
              <span className="wb-free">{seconds(c.freeBurstS, "unlimited")}</span>
            </div>
            <div className="stat">
              <span>Host rate after</span>
              <span>{num(c.hostRateAfter)} GB/s</span>
            </div>
            <div className="stat">
              <span>Acknowledged</span>
              <span className="wb-acked">
                {num(c.acknowledgedGb)} of {num(c.offeredGb)} GB
              </span>
            </div>
            <div className="stat">
              <span>Cache drains in</span>
              <span>{c.fills ? seconds(c.drainS) : "nothing to drain"}</span>
            </div>
          </div>
          <div className="wb-chart">
            <Chart data={data} c={c} />
          </div>
        </>
      )}

      <table className="wb-table">
        <caption>
          The same {num(data.rate)} GB/s burst on each kind of data,{" "}
          {nodes === 2 ? "both nodes serving" : "one node out"}
        </caption>
        <thead>
          <tr>
            <th>Data</th>
            <th>Reduction</th>
            <th>Destage, GB/s</th>
            <th>Reaches high-water</th>
            <th>Free burst</th>
            <th>Host rate after, GB/s</th>
            <th>Drain from full</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(
            ({ d, c: rc }) =>
              rc && (
                <tr key={d.id} className={d.id === dataId ? "wb-current" : ""}>
                  <td>{d.name}</td>
                  <td>{num(d.drr)}:1</td>
                  <td>{num(rc.destageRate)}</td>
                  <td>{seconds(rc.timeToHighWaterS)}</td>
                  <td>{seconds(rc.freeBurstS, "unlimited")}</td>
                  <td>{num(rc.hostRateAfter)}</td>
                  <td>{rc.drainFromFullS === null ? "never full" : seconds(rc.drainFromFullS)}</td>
                </tr>
              ),
          )}
        </tbody>
      </table>

      <h4>What the numbers rest on</h4>
      <ul className="wb-constants">
        {data.constants.map((k) => (
          <li key={k.id}>
            <span className="wb-k-head">
              {k.label}: {num(k.value)} {k.unit}
              <span className="wb-badge">{k.basis}</span>
            </span>
            <span className="wb-k-why">{k.reasoning}</span>
          </li>
        ))}
      </ul>
      <p className="wb-caveat">{data.caveat}</p>
      <div className="an-sources">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </div>
    </div>
  );
}
