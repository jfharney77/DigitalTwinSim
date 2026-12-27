import { useState } from "react";
import type { Arithmetic } from "../types";
import { fmtMs, incastMs, ratioText } from "../spines";

const n = (x: number) => x.toLocaleString("en-US");

// What the map's counters rest on: the design table (spines against leaves),
// the buffer against an incast (with the one estimate the reader can change),
// Dell's three packet rates against the port arithmetic, and the quoted power
// figures. Every Dell number comes from the backend's arithmetic block; the
// incast sum is the same as backend/app/fabric.py::incast_ms.
export function FabricCard({ arithmetic }: { arithmetic: Arithmetic }) {
  const a = arithmetic;
  const [sharePct, setSharePct] = useState(Math.round(a.bufferShareEstimate * 100));
  const [senders, setSenders] = useState(a.incastSenders);
  const ms = incastMs(a.bufferMb, sharePct / 100, senders, a.portGbps);
  const whole = incastMs(a.bufferMb, 1, senders, a.portGbps);
  // Power band: 0 to the quoted maximum on a 520-unit track.
  const W = 520;
  const x = (watts: number) => 20 + (watts / a.maxWatts) * W;
  return (
    <div className="an-card budget-card fabric-card">
      <h2>Leaves, buffer, packets and power</h2>

      <h3>How many leaves the spines hold</h3>
      <div className="budget-scroll">
        <table className="builds-table designs-table">
          <thead>
            <tr>
              <th>Spines</th>
              <th>Links per leaf per spine</th>
              <th>Leaves</th>
              <th>Server ports</th>
              <th>Leaf ratio</th>
              <th>One spine away</th>
              <th>Uplink lost</th>
              <th>Typical draw</th>
            </tr>
          </thead>
          <tbody>
            {a.designs.map((d) => (
              <tr key={d.spines}>
                <td>{d.spines}</td>
                <td>{d.linksPerLeafPerSpine}</td>
                <td>{d.leaves}</td>
                <td>{n(d.serverPorts)}</td>
                <td>{ratioText(d.oversub)}</td>
                <td>
                  {d.uplinkGbpsOneDown > 0
                    ? `${d.uplinkGbpsOneDown} Gb/s, ${ratioText(d.oversubOneDown)}`
                    : "every rack cut off"}
                </td>
                <td>{d.shareLostPct}%</td>
                <td>{n(d.typicalWatts)} W</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Leaves = {a.spinePorts} ports / links per leaf per spine. Every row uses all{" "}
        {a.spinePorts} ports of each spine. {a.leafDesignNote} A leaf is{" "}
        {a.leafServerPorts} × {a.leafServerGbps} = {n(a.leafDownGbps)} Gb/s down against{" "}
        {a.leafUplinks} × {a.portGbps} = {a.leafUplinks * a.portGbps} Gb/s up. The draw is the
        spine count times {a.typicalWatts} W, quoted and not re-read.
      </p>

      <h3>The buffer against an incast</h3>
      <div className="ports-inputs">
        <label className="ports-field">
          <span>Senders into one {a.portGbps} GbE port</span>
          <input
            type="number"
            min={2}
            max={31}
            value={senders}
            onChange={(e) => {
              const v = Math.round(Number(e.target.value));
              setSenders(Number.isFinite(v) ? Math.max(2, Math.min(31, v)) : 2);
            }}
          />
        </label>
        <label className="ports-field">
          <span>Share of the buffer one port may take, % (estimate)</span>
          <input
            type="number"
            min={1}
            max={100}
            value={sharePct}
            onChange={(e) => {
              const v = Math.round(Number(e.target.value));
              setSharePct(Number.isFinite(v) ? Math.max(1, Math.min(100, v)) : 1);
            }}
          />
        </label>
      </div>
      <dl className="budget-figures" aria-live="polite">
        <div>
          <dt>Buffer (Dell comparison page)</dt>
          <dd>{a.bufferMb} MB</dd>
        </div>
        <div>
          <dt>Arriving faster than leaving by</dt>
          <dd>{(senders - 1) * a.portGbps} Gb/s</dd>
        </div>
        <div>
          <dt>Time until the share is full</dt>
          <dd className="incast-ms">{fmtMs(ms)}</dd>
        </div>
        <div>
          <dt>Time until the whole buffer is full</dt>
          <dd className="incast-whole">{fmtMs(whole)}</dd>
        </div>
      </dl>
      <p className="mini">
        Dell gives the buffer as {a.bufferMb} MB in all and does not say how much one congested
        port may hold; the {Math.round(a.bufferShareEstimate * 100)}% this card opens on is this
        twin's estimate. With {a.incastSenders} senders that is {a.incastShareMs.toFixed(2)} ms,
        and {a.incastWholeMs.toFixed(2)} ms for the whole buffer. After that the spine drops or
        pauses; congestion control is not modelled here. The same Dell page lists a latency of{" "}
        {a.latencyNs} ns.
      </p>

      <h3>Packet rate: three Dell figures</h3>
      <div className="budget-scroll">
        <table className="forwarding-table">
          <thead>
            <tr>
              <th>As printed</th>
              <th>Line rate at {a.capacityGbps / 1000} Tb/s only for frames of</th>
              <th className="src">Where</th>
            </tr>
          </thead>
          <tbody>
            {a.forwardingFigures.map((f) => (
              <tr key={f.bpps}>
                <td>{f.printed}</td>
                <td>{f.lineRateFrameBytes.toFixed(1)} bytes or more</td>
                <td className="src">{f.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The twin does not pick one. By its own arithmetic, {a.capacityGbps / 1000} Tb/s of
        64-byte frames (84 bytes on the wire) is {a.minFrameBpps.toFixed(2)} billion packets a
        second, which rounds to the first figure. The ports add to {n(a.portSumGbps)} Gb/s (
        {a.spinePorts} × {a.portGbps} + {a.fibrePorts} × {a.fibreGbps}); Dell's{" "}
        {a.capacityGbps / 1000} Tbps is the {a.spinePorts} QSFP28 ports alone.
      </p>

      <h3>Power: quoted, not re-read</h3>
      <svg
        className="power-band"
        viewBox={`0 0 ${W + 40} 70`}
        role="img"
        aria-label={`Typical draw ${a.typicalWatts} watts against a maximum of ${a.maxWatts} watts, both quoted and not re-read`}
      >
        <rect className="band-track" x={20} y={24} width={W} height={18} rx={3} />
        <rect className="band-fill" x={20} y={24} width={x(a.typicalWatts) - 20} height={18} rx={3} />
        <text x={x(a.typicalWatts)} y={16} textAnchor="middle">
          {a.typicalWatts} W typical
        </text>
        <text x={20 + W} y={16} textAnchor="end">
          {a.maxWatts} W maximum
        </text>
        <text className="band-note" x={20} y={60}>
          0 W
        </text>
        <text className="band-note" x={20 + W} y={60} textAnchor="end">
          one spine; quoted, not re-read
        </text>
      </svg>
      <p className="mini">{a.powerProvenance}</p>
    </div>
  );
}
