import { useState } from "react";
import type { Arithmetic } from "../types";
import { COPPER_PORTS, UPLINK_GBPS, fmtPct, rowPlan } from "../ports";
import type { RackInput } from "../ports";

const n = (x: number) => x.toLocaleString("en-US");

function rackFrom(a: Arithmetic): RackInput {
  const count = (id: string) => a.rackRows.find((r) => r.id === id)?.count ?? 0;
  return {
    servers: count("idrac"),
    secondBmc: a.secondBmc,
    fabricSwitches: count("leaf"),
    pdus: count("pdu"),
    controllers: count("ctrl"),
  };
}

function NumberField({
  label,
  value,
  max,
  onChange,
}: {
  label: string;
  value: number;
  max: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="ports-field">
      <span>{label}</span>
      <input
        type="number"
        min={0}
        max={max}
        value={value}
        onChange={(e) => {
          const v = Math.round(Number(e.target.value));
          onChange(Number.isFinite(v) ? Math.max(0, Math.min(max, v)) : 0);
        }}
      />
    </label>
  );
}

// What the map's counters rest on: how many racks 48 ports cover (an input
// the reader can change), Dell's capacity figures against the port sum, and
// the power figures. Every Dell number comes from the backend's arithmetic
// block; the rack planner is the same sum as backend/app/budget.py.
export function PortsCard({ arithmetic }: { arithmetic: Arithmetic }) {
  const a = arithmetic;
  const [rack, setRack] = useState<RackInput>(() => rackFrom(a));
  const plan = rowPlan(rack);
  const set = (patch: Partial<RackInput>) => setRack((r) => ({ ...r, ...patch }));
  // Load bar: 0 to one supply's rating on a 520-unit track.
  const W = 520;
  const x = (watts: number) => 20 + (watts / a.psuWatts) * W;
  return (
    <div className="an-card budget-card ports-card">
      <h2>Ports, packets and power</h2>

      <h3>How many racks one switch manages</h3>
      <div className="ports-inputs">
        <NumberField label="Servers a rack" value={rack.servers} max={48} onChange={(v) => set({ servers: v })} />
        <label className="ports-field ports-check">
          <input
            type="checkbox"
            checked={rack.secondBmc}
            onChange={(e) => set({ secondBmc: e.target.checked })}
          />
          <span>Second management port per server</span>
        </label>
        <NumberField label="Data-fabric switches" value={rack.fabricSwitches} max={8} onChange={(v) => set({ fabricSwitches: v })} />
        <NumberField label="PDUs with a network card" value={rack.pdus} max={8} onChange={(v) => set({ pdus: v })} />
        <NumberField label="Rack controller or CDU" value={rack.controllers} max={4} onChange={(v) => set({ controllers: v })} />
      </div>
      <dl className="budget-figures" aria-live="polite">
        <div>
          <dt>Management ports a rack</dt>
          <dd className="plan-per-rack">{plan.perRack}</dd>
        </div>
        <div>
          <dt>Racks one switch covers</dt>
          <dd className="plan-racks">{plan.racks}</dd>
        </div>
        <div>
          <dt>Copper ports used</dt>
          <dd className="plan-used">
            {plan.used} of {COPPER_PORTS}
          </dd>
        </div>
        <div>
          <dt>Spare</dt>
          <dd className="plan-spare">{plan.spare}</dd>
        </div>
        <div>
          <dt>Most the copper could offer</dt>
          <dd>
            {plan.copperGbps} of {UPLINK_GBPS} Gb/s
          </dd>
        </div>
      </dl>
      <p className="mini">
        {a.illustrativeNote} The planner counts whole racks: 48 ports divided by
        the ports a rack needs, rounded down.{" "}
        {plan.racks === 0
          ? "One rack of this size does not fit on one switch."
          : `The ${plan.spare} spare ports are what a failed port or a late addition is paid from.`}{" "}
        Whatever the rack holds, the copper side stays under the {UPLINK_GBPS} Gb/s of
        uplink, so the port count is the limit.
      </p>
      <div className="budget-scroll">
        <table className="builds-table">
          <thead>
            <tr>
              <th>Build</th>
              <th>Ports a rack</th>
              <th>Racks</th>
              <th>Ports used</th>
              <th>Spare</th>
              <th className="note">Note</th>
            </tr>
          </thead>
          <tbody>
            {a.builds.map((b) => (
              <tr key={b.id} className={b.id === a.buildId ? "current" : undefined}>
                <td>{b.name}</td>
                <td>{b.endpointsPerRack}</td>
                <td>{b.racks}</td>
                <td>{b.portsUsed}</td>
                <td>{b.portsFree}</td>
                <td className="note">{b.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>The port sum and Dell's two capacity figures</h3>
      <dl className="budget-figures">
        <div>
          <dt>
            {a.copperPorts} × {a.copperGbps} + {a.fibrePorts} × {a.fibreGbps} + {a.uplinkPorts} × {a.uplinkGbps}
          </dt>
          <dd className="port-sum">{a.portSumGbps} Gb/s</dd>
        </div>
        <div>
          <dt>Fabric capacity, full duplex (Dell product page)</dt>
          <dd>{a.fabricGbps} Gb/s</dd>
        </div>
        <div>
          <dt>Switch capacity (Dell comparison page)</dt>
          <dd>{a.comparisonCapacityGbps} Gbps</dd>
        </div>
        <div>
          <dt>Copper against uplink</dt>
          <dd>
            {a.downlinkGbps} / {a.uplinkTotalGbps} Gb/s
          </dd>
        </div>
      </dl>
      <p className="mini">
        Twice the port sum is {2 * a.portSumGbps} Gb/s, Dell's full-duplex figure exactly, so
        every port can run at line rate at once. The comparison page prints the
        one-way figure.
      </p>

      <h3>Forwarding rate: two Dell figures</h3>
      <div className="budget-scroll">
        <table className="forwarding-table">
          <thead>
            <tr>
              <th>As printed</th>
              <th>In Mpps</th>
              <th className="src">Where</th>
            </tr>
          </thead>
          <tbody>
            {a.forwardingFigures.map((f) => (
              <tr key={f.mpps}>
                <td>{f.printed}</td>
                <td>{n(f.mpps)}</td>
                <td className="src">{f.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        The twin does not pick one. By its own arithmetic, {a.portSumGbps} Gb/s of 64-byte
        frames (84 bytes on the wire) is {a.minFrameMpps.toFixed(1)} Mpps: under the product
        page's figure and over the comparison page's, which is line rate only for frames of{" "}
        {Math.round(a.comparisonLineRateFrameBytes)} bytes or more. The comparison page also
        lists a {a.bufferMb} MB buffer and {a.latencyUs} µs latency.
      </p>

      <h3>Power: one supply carries the maximum</h3>
      <svg
        className="power-band"
        viewBox={`0 0 ${W + 40} 70`}
        role="img"
        aria-label={`Maximum draw ${a.maxWatts} watts against one ${a.psuWatts} watt supply: ${fmtPct(a.loadPctOneSupply)}`}
      >
        <rect className="band-track" x={20} y={24} width={W} height={18} rx={3} />
        <rect className="band-fill" x={20} y={24} width={x(a.maxWatts) - 20} height={18} rx={3} />
        <text x={x(a.maxWatts)} y={16} textAnchor="middle">
          {a.maxWatts} W maximum
        </text>
        <text x={20 + W} y={16} textAnchor="end">
          {a.psuWatts} W, one supply
        </text>
        <text className="band-note" x={20} y={60}>
          0 W
        </text>
        <text className="band-note" x={20 + W} y={60} textAnchor="end">
          {fmtPct(a.loadPctOneSupply)} on one supply, {fmtPct(a.loadPctTwoSupplies)} each on two
        </text>
      </svg>
      <dl className="budget-figures">
        <div>
          <dt>Maximum power (Dell product page)</dt>
          <dd>{a.maxWatts} W</dd>
        </div>
        <div>
          <dt>Maximum thermal output (Dell product page)</dt>
          <dd className="btu-published">{a.btuPublished} BTU/hr</dd>
        </div>
        <div>
          <dt>{a.maxWatts} W as heat (computed)</dt>
          <dd>{a.btuFromWatts.toFixed(1)} BTU/hr</dd>
        </div>
        <div>
          <dt>{a.btuPublished} BTU/hr as power (computed)</dt>
          <dd>{a.wattsFromBtu.toFixed(1)} W</dd>
        </div>
      </dl>
      <p className="mini">
        Dell's page gives both {a.maxWatts} W and {a.btuPublished} BTU/hr as maximums, and they
        do not agree: one watt is 3.412 BTU/hr. The twin shows both and uses {a.maxWatts} W for
        the supply load, the larger of the two. Dell's page gives no typical draw, so no
        trace step carries a measured wattage. The page says the supplies are "80% or better"
        efficient; Dell's blog says 80 PLUS Platinum. Even sharing between two supplies is
        assumed.
      </p>
    </div>
  );
}
