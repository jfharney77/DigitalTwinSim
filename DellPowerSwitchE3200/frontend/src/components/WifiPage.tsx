import { useEffect, useRef, useState } from "react";
import { fetchWifi, planWifi } from "../api";
import { useLevel } from "../level";
import type {
  WifiPage as WifiPageData,
  WifiRadio,
  WifiReport,
  WifiRequest,
} from "../types";
import {
  fmtChance,
  fmtPort,
  fmtRate,
  mcsSpan,
  portSentence,
  portState,
  ringOpacity,
  scaleX,
} from "../wifi";
import "../wifi.css";

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** The access point's goodput, by radio, against the three Multigig speeds. */
function PortBar({ report }: { report: WifiReport }) {
  const max = 10;
  const x0 = 10;
  const w = 580;
  const frame = report.request.fairness === "frame";
  const parts = report.radios.map((r) => (frame ? r.frameMbps : r.airtimeMbps) / 1000);
  const x = (gbps: number) => scaleX(gbps, max, x0, w);
  const label =
    `The access point can send ${fmtRate(report.apMbps)}: ` +
    report.radios
      .map((r, i) => `${fmtRate(parts[i] * 1000)} on ${r.bandGhz} GHz`)
      .join(" and ") +
    ". " +
    report.ports.map(portSentence).join(" ");
  let at = 0;
  return (
    <svg viewBox="0 0 600 92" role="img" aria-label={label} className="wifi-portbar">
      <rect className="wifi-track" x={x0} y={30} width={w} height={24} />
      {report.radios.map((r, i) => {
        const start = at;
        at += parts[i];
        return (
          <rect
            key={r.bandGhz}
            className={`wifi-band b${r.bandGhz}`}
            x={x(start)}
            y={30}
            width={x(at) - x(start)}
            height={24}
          />
        );
      })}
      {report.ports.map((p) => (
        <g key={p.portGbe} className={`wifi-mark ${portState(p)}`}>
          <rect x={x(p.ipGoodputGbps) - 1.5} y={20} width={3} height={44} />
          <text x={x(p.ipGoodputGbps)} y={14} textAnchor={p.portGbe === 10 ? "end" : "middle"}>
            {fmtPort(p.portGbe)}
          </text>
          <text x={x(p.ipGoodputGbps)} y={80} textAnchor={p.portGbe === 10 ? "end" : "middle"}>
            {p.ipGoodputGbps.toFixed(2)} Gb/s
          </text>
        </g>
      ))}
      <text x={x0} y={80}>
        0
      </text>
    </svg>
  );
}

/** One radio's cell from above: rings by rate, and one seeded layout. */
function CellDisc({ radio, radiusM }: { radio: WifiRadio; radiusM: number }) {
  const r = 100;
  const px = (m: number) => (r * m) / radiusM;
  const dead = radio.clients.filter((c) => c.mcs == null).length;
  const label =
    `${radio.bandGhz} GHz radio, ${radio.widthMhz} MHz channel, cell of ${radiusM} m: ` +
    `${mcsSpan(radio.rings)}; ` +
    radio.rings
      .map((g) =>
        g.mcs == null
          ? `no link beyond ${g.innerM.toFixed(1)} m (${g.sharePct.toFixed(0)}% of the area)`
          : `MCS ${g.mcs} out to ${g.outerM.toFixed(1)} m (${g.sharePct.toFixed(0)}% of the area)`,
      )
      .join(", ") +
    `. ${radio.clients.length} clients drawn in one seeded layout` +
    (dead ? `, ${dead} of them without a link.` : ".");
  return (
    <figure className="wifi-cell">
      <svg viewBox="-110 -110 220 220" role="img" aria-label={label}>
        <circle className="wifi-disc" r={r} />
        {/* Outermost first, so each faster ring paints over the slower one. */}
        {[...radio.rings].reverse().map((g) =>
          g.mcs == null ? null : (
            <circle
              key={g.mcs}
              className="wifi-ring"
              r={px(g.outerM)}
              fillOpacity={ringOpacity(g.mcs)}
            />
          ),
        )}
        <circle className="wifi-edge" r={r} />
        {radio.clients.map((c, i) => (
          <circle
            key={i}
            className={c.mcs == null ? "wifi-client dead" : "wifi-client"}
            cx={px(c.xM)}
            cy={-px(c.yM)}
            r={3.2}
          />
        ))}
        <rect className="wifi-ap" x={-5} y={-5} width={10} height={10} />
      </svg>
      <figcaption>
        {radio.bandGhz} GHz, {radio.widthMhz} MHz: {fmtRate(radio.airtimeMbps)} airtime-fair,{" "}
        {fmtRate(radio.frameMbps)} per-frame. {mcsSpan(radio.rings)};{" "}
        {radio.edgeSnrDb.toFixed(1)} dB at the edge.
      </figcaption>
    </figure>
  );
}

/** 48 access points against the uplinks. */
function UplinkBar({ report }: { report: WifiReport }) {
  const u = report.uplink;
  const mean = u.meanPeaking * u.peakGbps;
  const max = Math.max(u.allPeakingGbps, u.ipGoodputGbps) * 1.02;
  const x0 = 10;
  const w = 580;
  const x = (g: number) => scaleX(g, max, x0, w);
  // Keep the two end labels apart when the capacity is close to the total.
  const capRight = x(u.ipGoodputGbps) > 420;
  const label =
    `48 access points at ${u.peakGbps.toFixed(2)} Gb/s each are ${u.allPeakingGbps.toFixed(0)} Gb/s if all peak; ` +
    `the mean in the busy hour is ${mean.toFixed(0)} Gb/s; the uplinks carry ${u.ipGoodputGbps.toFixed(1)} Gb/s of IP, ` +
    `which is ${u.kMax} access points at peak. Chance of more than that at once: ${fmtChance(u.pOverflow)}.`;
  return (
    <svg viewBox="0 0 600 84" role="img" aria-label={label} className="wifi-uplinkbar">
      <rect className="wifi-track" x={x0} y={28} width={x(u.allPeakingGbps) - x0} height={22} />
      <rect className="wifi-band b5" x={x0} y={28} width={x(mean) - x0} height={22} />
      <rect className="wifi-cap" x={x(u.ipGoodputGbps) - 1.5} y={18} width={3} height={42} />
      <text x={x(u.ipGoodputGbps)} y={12} textAnchor={capRight ? "end" : "middle"}>
        uplinks {u.ipGoodputGbps.toFixed(1)} Gb/s
      </text>
      <text x={x0} y={74}>
        busy-hour mean {mean.toFixed(0)} Gb/s
      </text>
      <text x={x0 + w} y={74} textAnchor="end">
        all 48 at peak {u.allPeakingGbps.toFixed(0)} Gb/s
      </text>
    </svg>
  );
}

function Result({ report, page }: { report: WifiReport; page: WifiPageData }) {
  const u = report.uplink;
  const frame = report.request.fairness === "frame";
  return (
    <div className="wifi-result">
      <section className="an-card">
        <h3>One access point against its port</h3>
        <p className="wifi-lead">
          Both radios sending as fast as the air allows: <strong>{fmtRate(report.apMbps)}</strong>{" "}
          ({frame ? "per-frame" : "airtime"} fairness; {fmtRate(report.apFrameMbps)} per-frame,{" "}
          {fmtRate(report.apAirtimeMbps)} airtime-fair). A model estimate.
        </p>
        <PortBar report={report} />
        <ul className="wifi-ports">
          {report.ports.map((p) => (
            <li key={p.portGbe} className={portState(p)}>
              {portSentence(p)}
              {p.layoutsOverPct > 0 && p.layoutsOverPct < 100 && (
                <> {Math.round(p.layoutsOverPct)}% of 400 drawn client layouts are above it.</>
              )}
            </li>
          ))}
        </ul>
      </section>

      <section className="an-card">
        <h3>The cell</h3>
        <p className="wifi-lead">
          Each radio's cell from above. A stronger tint is a faster rate; the dots are{" "}
          {report.request.clients} clients in one drawn layout. The figures are the mean over every
          layout.
        </p>
        <div className="wifi-cells">
          {report.radios.map((r) => (
            <CellDisc key={r.bandGhz} radio={r} radiusM={report.request.radiusM} />
          ))}
        </div>
      </section>

      <section className="an-card">
        <h3>Forty-eight of them on the uplinks</h3>
        <p className="wifi-lead">
          Each access point can put {u.peakGbps.toFixed(2)} Gb/s on the uplinks through its{" "}
          {fmtPort(report.request.portGbe)} port. The {u.capacityGbps.toFixed(0)} Gb/s of uplink
          holds <strong>{Math.min(u.kMax, 48)}</strong> at peak together. With each one busy{" "}
          {Math.round(report.request.q * 100)}% of the time, the chance that more than that
          coincide is <strong className="wifi-overflow">{fmtChance(u.pOverflow)}</strong>
          {report.request.rho > 0 && (
            <> (it would be {fmtChance(u.pOverflowIndependent)} if the peaks were independent)</>
          )}
          .
        </p>
        <UplinkBar report={report} />
        <table className="wifi-table">
          <caption>The same chance at other busy-hour shares</caption>
          <thead>
            <tr>
              <th scope="col">busy share q</th>
              {report.overflowByQ.map((o) => (
                <th scope="col" key={o.q}>
                  {Math.round(o.q * 100)}%
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">overflow</th>
              {report.overflowByQ.map((o) => (
                <td key={o.q}>{fmtChance(o.pOverflow)}</td>
              ))}
            </tr>
          </tbody>
        </table>
      </section>

      <section className="an-card">
        <h3>How far the estimates move it</h3>
        <p className="wifi-lead">
          The same cell with the path-loss exponent and the aggregation window changed, and the
          slowest port that still carries it. A preamble 20% shorter or longer moves this cell
          between {fmtRate(report.preambleHighMbps)} and {fmtRate(report.preambleLowMbps)}.
        </p>
        <table className="wifi-table">
          <thead>
            <tr>
              <th scope="col">path-loss exponent</th>
              {[64, 256, 1024].map((k) => (
                <th scope="col" key={k}>
                  {k.toLocaleString("en-US")}-frame window
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {[3, 3.5, 4].map((n) => (
              <tr key={n}>
                <th scope="row">{n.toFixed(1)}</th>
                {report.sweep
                  .filter((s) => s.pathExp === n)
                  .map((s) => (
                    <td key={s.window}>
                      {fmtRate(s.apMbps)}, {fmtPort(s.smallestPortGbe)}
                    </td>
                  ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="an-card">
        <h3>When the clients send</h3>
        <p className="wifi-lead">
          The access point sending to everyone is one talker. Clients all uploading at once
          collide: every station at the top 160 MHz rate, queues full.
        </p>
        <table className="wifi-table">
          <thead>
            <tr>
              <th scope="col">stations</th>
              <th scope="col">collision chance</th>
              <th scope="col">total goodput</th>
              <th scope="col">share of the radio rate</th>
            </tr>
          </thead>
          <tbody>
            {page.contention.map((c) => (
              <tr key={c.stations}>
                <th scope="row">{c.stations}</th>
                <td>{c.collisionP.toFixed(2)}</td>
                <td>{fmtRate(c.goodputMbps)}</td>
                <td>{c.shareOfPhy.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="wifi-lead">
          One slow client among {page.slowClient.fastClients} fast ones: taking turns by frames,
          the cell carries {fmtRate(page.slowClient.frameMbps)} and the slow client holds{" "}
          {page.slowClient.slowestAirSharePct.toFixed(0)}% of the air for{" "}
          {page.slowClient.slowestBitSharePct.toFixed(1)}% of the bits. Taking turns by time it
          carries {fmtRate(page.slowClient.airtimeMbps)}, {page.slowClient.penaltyPct.toFixed(0)}%
          more of which the frame turns give up. At the top 320 MHz rate a transmission is{" "}
          {page.windows
            .map((k) => `${Math.round(k.efficiency * 100)}% payload with a ${k.window.toLocaleString("en-US")}-frame window`)
            .join(", ")}
          .
        </p>
      </section>
    </div>
  );
}

function Controls({
  value,
  onChange,
}: {
  value: WifiRequest;
  onChange: (r: WifiRequest) => void;
}) {
  const set = (patch: Partial<WifiRequest>) => onChange({ ...value, ...patch });
  return (
    <div className="poe-form wifi-form">
      <label className="field">
        cell radius: {value.radiusM} m
        <input
          type="range"
          min={3}
          max={25}
          step={0.5}
          value={value.radiusM}
          onChange={(e) => set({ radiusM: Number(e.target.value) })}
        />
      </label>
      <label className="field">
        clients on each radio: {value.clients}
        <input
          type="range"
          min={1}
          max={40}
          value={value.clients}
          onChange={(e) => set({ clients: Number(e.target.value) })}
        />
      </label>
      <label className="field">
        frames in one transmission, at most
        <select
          value={value.window}
          onChange={(e) => set({ window: Number(e.target.value) as WifiRequest["window"] })}
        >
          <option value={64}>64 (Wi-Fi 5 clients)</option>
          <option value={256}>256 (Wi-Fi 6)</option>
          <option value={1024}>1,024 (Wi-Fi 7)</option>
        </select>
      </label>
      <label className="field">
        clients take turns by
        <select
          value={value.fairness}
          onChange={(e) => set({ fairness: e.target.value as WifiRequest["fairness"] })}
        >
          <option value="airtime">time on the air</option>
          <option value="frame">transmissions</option>
        </select>
      </label>
      <label className="field">
        port speed the access point links at
        <select
          value={value.portGbe}
          onChange={(e) => set({ portGbe: Number(e.target.value) as WifiRequest["portGbe"] })}
        >
          <option value={2.5}>2.5 GbE</option>
          <option value={5}>5 GbE</option>
          <option value={10}>10 GbE</option>
        </select>
      </label>
      <label className="field">
        share of the busy hour an access point is at peak: {Math.round(value.q * 100)}%
        <input
          type="range"
          min={0}
          max={1}
          step={0.05}
          value={value.q}
          onChange={(e) => set({ q: Number(e.target.value) })}
        />
      </label>
      <label className="field">
        how much the peaks move together: {value.rho.toFixed(2)}
        <input
          type="range"
          min={0}
          max={0.9}
          step={0.05}
          value={value.rho}
          onChange={(e) => set({ rho: Number(e.target.value) })}
        />
      </label>
      <label className="field wifi-check">
        <input
          type="checkbox"
          checked={value.rearUplinks}
          onChange={(e) => set({ rearUplinks: e.target.checked })}
        />
        use the two rear 100 GbE ports as uplinks too
      </label>
    </div>
  );
}

function Figures({ report }: { report: WifiReport }) {
  const u = report.uplink;
  const rows: [string, string][] = [
    ["access point goodput (estimate)", fmtRate(report.apMbps)],
    ["slowest port that carries it", fmtPort(report.smallestPortGbe)],
    ["uplink capacity", `${u.capacityGbps.toFixed(0)} Gb/s`],
    ["access points at peak the uplinks hold", `${Math.min(u.kMax, 48)} of 48`],
    ["chance of more than that at once", fmtChance(u.pOverflow)],
  ];
  return (
    <section className="an-panel poe-figures wifi-figures">
      <h2>Port and uplink</h2>
      {rows.map(([label, value]) => (
        <div className="stat" key={label}>
          <span>{label}</span>
          <span>{value}</span>
        </div>
      ))}
    </section>
  );
}

export function WifiPage() {
  const level = useLevel();
  const [page, setPage] = useState<WifiPageData | null>(null);
  const [request, setRequest] = useState<WifiRequest | null>(null);
  const [report, setReport] = useState<WifiReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);

  useEffect(() => {
    fetchWifi()
      .then((p) => {
        setPage(p);
        setRequest((r) => r ?? p.report.request);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    if (!request || !page) return;
    const mine = ++latest.current;
    // The opening request is already answered; do not ask twice.
    (same(request, page.report.request) ? Promise.resolve(page.report) : planWifi(request))
      .then((r) => {
        if (mine !== latest.current) return;
        setReport(r);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [request, page]);

  return (
    <>
      <div className="an-hero">
        <h2>Which port speed a Wi-Fi 7 access point fills</h2>
        <p>
          A radio's headline rate is not what it delivers. Distance lowers the rate, every
          transmission carries fixed overhead, and clients share the air. This page estimates
          what one dual-radio access point can send, compares it with 2.5, 5 and 10 GbE, and
          asks how many such access points the uplinks hold. The access point is a generic one
          and every figure is a model estimate, not Dell's.
        </p>
        {page && (
          <div className="btnrow poe-presets">
            {page.presets.map((p) => (
              <button
                key={p.id}
                className={same(p.request, request) ? "active" : ""}
                onClick={() => setRequest(p.request)}
              >
                {p.title}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {report && page && <Result report={report} page={page} />}
        {page && (
          <section className="an-card poe-explain">
            <h3>How the numbers are computed</h3>
            {page.explains.map((e) => (
              <div key={e.id}>
                <h4>{e.title}</h4>
                <code>{e.equation}</code>
                <p>{e.text}</p>
              </div>
            ))}
            {page.notes.map((n) => (
              <p key={n}>{n}</p>
            ))}
            <h4>What was read for the constants</h4>
            <ul className="wifi-sources">
              {page.sources.map((s) => (
                <li key={s.url}>
                  <a href={s.url} target="_blank" rel="noreferrer">
                    {s.label}
                  </a>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
      <aside className="controls">
        {request && <Controls value={request} onChange={setRequest} />}
        {report && <Figures report={report} />}
      </aside>
    </>
  );
}
