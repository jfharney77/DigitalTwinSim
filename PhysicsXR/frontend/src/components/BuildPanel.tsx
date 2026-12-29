import type {
  ConfigPreset,
  ServerConfig,
  Validation,
} from "../types";
import { DIMM_COUNTS, PLATFORM_TDP_TIERS, PSU_CAPACITIES, XR7620_PSU_CAPACITIES } from "../types";

// The build panel: configuration controls with the validation results
// inline — the mini thermal-restriction (and rugged-deployment) document.

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="field cfg-row">
      <span className="cfg-label">{label}</span>
      {children}
    </label>
  );
}

export function BuildPanel({
  config,
  presets,
  validations,
  onChange,
  onPreset,
}: {
  config: ServerConfig;
  presets: ConfigPreset[];
  validations: Validation[];
  onChange: (c: ServerConfig) => void;
  onPreset: (p: ConfigPreset) => void;
}) {
  const set = (patch: Partial<ServerConfig>) => {
    const next = { ...config, ...patch };
    // Keep the CPU tier legal when the platform changes.
    const tiers = PLATFORM_TDP_TIERS[next.platform];
    if (!tiers.includes(next.cpuTdpW)) {
      next.cpuTdpW = next.platform === "xr7620" ? tiers[1] : tiers[tiers.length - 1];
    }
    // Keep the supply one the platform lists.
    if (next.platform === "xr7620" && !XR7620_PSU_CAPACITIES.includes(next.psuCapacityW)) {
      next.psuCapacityW = 1400;
    }
    // On the AC line the request carries no battery field at all.
    if (next.feed === "ac") {
      delete next.feed;
      delete next.cableOhm;
      delete next.batteryAh;
      delete next.batteryStartPct;
    }
    // The linear airflow rule is the default, and the request says nothing.
    if (next.airflowModel !== "network") {
      delete next.airflowModel;
      delete next.fanBackflow;
      delete next.fanZoning;
    }
    if (next.fanZoning !== "zone-first") delete next.fanZoning;
    onChange(next);
  };
  const dc = config.feed === "dc48";
  const xr7620 = config.platform === "xr7620";
  const psuSizes = xr7620 ? XR7620_PSU_CAPACITIES : PSU_CAPACITIES;
  const problems = validations.filter((v) => v.level !== "ok");
  // On the XR7620 the ceiling is the lesson, so it is shown when it passes too.
  const ceiling = validations.find((v) => v.ruleId === "xr7620-ceiling" && v.level === "ok");

  return (
    <div className="an-panel">
      <h2>Build</h2>
      <div className="btnrow cfg-presets">
        {presets.map((p) => (
          <button key={p.id} title={p.blurb} onClick={() => onPreset(p)}>
            {p.name}
          </button>
        ))}
      </div>

      <Row label="Platform">
        <select value={config.platform} onChange={(e) => set({ platform: e.target.value as ServerConfig["platform"] })}>
          <option value="xr8000">XR8000 (sled, Xeon SP)</option>
          <option value="xr4000">XR4000 (stackable, Xeon D)</option>
          <option value="xr7620">XR7620 (2U, two Xeon SP, GPUs)</option>
        </select>
      </Row>
      <Row label="CPU TDP tier">
        <select value={config.cpuTdpW} onChange={(e) => set({ cpuTdpW: +e.target.value })}>
          {PLATFORM_TDP_TIERS[config.platform].map((t) => (
            <option key={t} value={t}>{t} W</option>
          ))}
        </select>
      </Row>
      <Row label="Thermal rating">
        <select value={config.thermalConfig} onChange={(e) => set({ thermalConfig: e.target.value as ServerConfig["thermalConfig"] })}>
          <option value="standard">Standard (−5…55 °C)</option>
          <option value="extended">Extended (−20…65 °C, select)</option>
        </select>
      </Row>
      <Row label="DIMMs">
        <select value={config.dimms} onChange={(e) => set({ dimms: +e.target.value })}>
          {DIMM_COUNTS.map((d) => (
            <option key={d} value={d}>{d}× DDR5</option>
          ))}
        </select>
      </Row>
      <Row label="Drive type">
        <select value={config.driveType} onChange={(e) => set({ driveType: e.target.value as ServerConfig["driveType"] })}>
          <option value="ssd">SSD (no moving parts)</option>
          <option value="hdd">HDD (cheaper, spins)</option>
        </select>
      </Row>
      <Row label={`Drives (${config.drives})`}>
        <input
          type="range" min={0} max={8}
          value={config.drives}
          onChange={(e) => set({ drives: +e.target.value })}
        />
      </Row>
      <Row label={xr7620 ? "A2 / L4 cards" : "Accelerators"}>
        <select value={config.accelsSingleWide} onChange={(e) => set({ accelsSingleWide: +e.target.value })}>
          {[0, 1, 2].map((n) => <option key={n} value={n}>{n}× 75 W</option>)}
        </select>
      </Row>
      {xr7620 && (
        <>
          <Row label="Full-length GPUs">
            <select value={config.accelsDoubleWide} onChange={(e) => set({ accelsDoubleWide: +e.target.value })}>
              {[0, 1, 2, 3].map((n) => <option key={n} value={n}>{n}× double-width</option>)}
            </select>
          </Row>
          <Row label="GPU model">
            <select value={config.gpuModel} onChange={(e) => set({ gpuModel: e.target.value as ServerConfig["gpuModel"] })}>
              <option value="a30">NVIDIA A30 (165 W)</option>
              <option value="a100">NVIDIA A100 80G (300 W)</option>
              <option value="a800">NVIDIA A800 (300 W)</option>
              <option value="intel-300">Intel 300 W card</option>
              <option value="l40s">NVIDIA L40S (350 W)</option>
            </select>
          </Row>
          <Row label="Drive media">
            <select value={config.storageMedia} onChange={(e) => set({ storageMedia: e.target.value as ServerConfig["storageMedia"] })}>
              <option value="e3s">E3.S NVMe</option>
              <option value="u2-nvme">2.5-inch U.2 NVMe</option>
              <option value="micron-7400-960">Micron 7400 960 GB</option>
              <option value="micron-7400-480">Micron 7400 480 GB</option>
            </select>
          </Row>
          <Row label="Optics">
            <select value={config.optics} onChange={(e) => set({ optics: e.target.value as ServerConfig["optics"] })}>
              <option value="none">None</option>
              <option value="sfp">SFP</option>
              <option value="qsfp85">QSFP rated 85 °C</option>
              <option value="qsfp70">QSFP rated 70 °C</option>
            </select>
          </Row>
          <Row label="Access side">
            <select value={config.access} onChange={(e) => set({ access: e.target.value as ServerConfig["access"] })}>
              <option value="front">Front-accessed</option>
              <option value="rear">Rear-accessed (up to 45 °C)</option>
            </select>
          </Row>
        </>
      )}
      <Row label={`I/O cards (${config.ioCardW} W)`}>
        <input
          type="range" min={0} max={100} step={5}
          value={config.ioCardW}
          onChange={(e) => set({ ioCardW: +e.target.value })}
        />
      </Row>
      <Row label="PSUs">
        <select
          value={`${config.psuCount}/${config.redundancy}`}
          onChange={(e) => {
            const [count, red] = e.target.value.split("/");
            set({ psuCount: +count, redundancy: red as ServerConfig["redundancy"] });
          }}
        >
          <option value="1/1+0">1 (single feed — edge reality)</option>
          <option value="2/1+1">2 (1+1 redundant)</option>
          <option value="2/1+0">2 (combined, 2+0)</option>
        </select>
      </Row>
      <Row label="PSU capacity">
        <select value={config.psuCapacityW} onChange={(e) => set({ psuCapacityW: +e.target.value })}>
          {psuSizes.map((c) => <option key={c} value={c}>{c} W</option>)}
        </select>
      </Row>
      <Row label="Supply efficiency at full load">
        <select
          value={config.psuCurve ?? "earlier"}
          onChange={(e) => set({ psuCurve: e.target.value as "earlier" | "certified" })}
        >
          <option value="earlier">94% (earlier figure, no source)</option>
          <option value="certified">91% (80 PLUS Titanium minimum)</option>
        </select>
      </Row>

      <Row label="Airflow behind the fans">
        <select
          value={config.airflowModel ?? "linear"}
          onChange={(e) => set({ airflowModel: e.target.value as "linear" | "network" })}
        >
          <option value="linear">One shared stream (simple rule)</option>
          <option value="network">Ducts and back-flow (estimate)</option>
        </select>
      </Row>
      {config.airflowModel === "network" && (
        <Row label="A fan that stops">
          <select
            value={config.fanBackflow ?? "stopped"}
            onChange={(e) => set({ fanBackflow: e.target.value as "stopped" | "flap" })}
          >
            <option value="stopped">Leaks back through its rotor</option>
            <option value="flap">Has a back-flow flap</option>
          </select>
        </Row>
      )}
      {config.airflowModel === "network" && (
        <Row label="Fan control">
          <select
            className="fan-zoning"
            value={config.fanZoning ?? "common"}
            onChange={(e) => set({ fanZoning: e.target.value as "common" | "zone-first" })}
          >
            <option value="common">One speed for every fan</option>
            <option value="zone-first">Each duct on its own (zone-first)</option>
          </select>
        </Row>
      )}

      <Row label="Feed">
        <select
          value={config.feed ?? "ac"}
          onChange={(e) => set(
            e.target.value === "dc48"
              ? { feed: "dc48", cableOhm: 0.2, batteryAh: 100, batteryStartPct: 100 }
              : { feed: "ac" },
          )}
        >
          <option value="ac">AC line (120 V)</option>
          <option value="dc48">-48 V DC battery</option>
        </select>
      </Row>
      {dc && (
        <>
          <Row label={`Cable loop (${(config.cableOhm ?? 0.2).toFixed(2)} Ω)`}>
            <input
              type="range" min={0} max={1} step={0.05}
              value={config.cableOhm ?? 0.2}
              onChange={(e) => set({ cableOhm: +e.target.value })}
            />
          </Row>
          <Row label={`Battery (${config.batteryAh ?? 100} Ah)`}>
            <input
              type="range" min={5} max={400} step={5}
              value={config.batteryAh ?? 100}
              onChange={(e) => set({ batteryAh: +e.target.value })}
            />
          </Row>
          <Row label={`Charge at start (${config.batteryStartPct ?? 100}%)`}>
            <input
              type="range" min={1} max={100}
              value={config.batteryStartPct ?? 100}
              onChange={(e) => set({ batteryStartPct: +e.target.value })}
            />
          </Row>
        </>
      )}

      <h2 style={{ marginTop: 12 }}>Configuration rules</h2>
      {ceiling && (
        <div className="mini rule-ok ceiling-rule" title={ceiling.source}>
          {ceiling.message}
        </div>
      )}
      {problems.length === 0 && (
        <div className="mini rule-ok">✓ This build passes every rule.</div>
      )}
      {problems.map((v) => (
        <div key={v.ruleId} className={`mini rule-${v.level}`} title={v.source}>
          {v.level === "error" ? "✕ " : "△ "}
          {v.message}
        </div>
      ))}
    </div>
  );
}
