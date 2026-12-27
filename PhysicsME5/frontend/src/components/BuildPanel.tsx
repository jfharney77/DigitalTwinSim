import type { ArrayConfig, ConfigPreset, Validation } from "../types";
import { DRIVE_TB_OPTIONS, MODEL_MAX_DRIVES, WRITE_PENALTY } from "../types";
import { QUEUE_DEPTHS, queueDepthOption } from "../driveModel";

// The build panel: array configuration with the validation results
// inline — a miniature of a storage sizing guide.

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
  config: ArrayConfig;
  presets: ConfigPreset[];
  validations: Validation[];
  onChange: (c: ArrayConfig) => void;
  onPreset: (p: ConfigPreset) => void;
}) {
  const set = (patch: Partial<ArrayConfig>) => {
    const next = { ...config, ...patch };
    // Keep the drive count legal for the enclosure.
    next.driveCount = Math.min(next.driveCount, MODEL_MAX_DRIVES[next.model]);
    next.spares = Math.min(next.spares, Math.max(0, next.driveCount - 2));
    // ADAPT has no designated spares: its spare space is on every drive.
    if (patch.raidLevel === "adapt") next.spares = 0;
    // Only 7.2k drives have a drive model behind a queue depth.
    if (next.driveType !== "hdd-7.2k") delete next.queueDepth;
    onChange(next);
  };
  const problems = validations.filter((v) => v.level !== "ok");
  // The queue-depth rule states the ceiling it applied; show it by the control.
  const queueNote = validations.find((v) => v.ruleId === "queue-depth" && v.level === "ok");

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

      <Row label="Enclosure">
        <select
          value={config.model}
          onChange={(e) => set({ model: e.target.value as ArrayConfig["model"] })}
        >
          <option value="ME5012">ME5012 (12× 3.5″)</option>
          <option value="ME5024">ME5024 (24× 2.5″)</option>
        </select>
      </Row>
      <Row label="Drive type">
        <select
          value={config.driveType}
          onChange={(e) => set({ driveType: e.target.value as ArrayConfig["driveType"] })}
        >
          <option value="hdd-7.2k">7.2k NL-SAS HDD (~80 IOPS)</option>
          <option value="hdd-10k">10k SAS HDD (~170 IOPS)</option>
          <option value="ssd">SAS SSD (~20k IOPS)</option>
        </select>
      </Row>
      {config.driveType === "hdd-7.2k" && (
        <Row label="Drive queue depth">
          <select
            className="qd-select"
            value={config.queueDepth ?? ""}
            aria-label="Commands each 7.2k drive may hold"
            onChange={(e) => set({ queueDepth: e.target.value === "" ? undefined : +e.target.value })}
          >
            <option value="">{queueDepthOption(undefined)}</option>
            {QUEUE_DEPTHS.map((q) => (
              <option key={q} value={q}>{queueDepthOption(q)}</option>
            ))}
          </select>
        </Row>
      )}
      {config.driveType === "hdd-7.2k" && queueNote && (
        <div className="mini" title={queueNote.source}>{queueNote.message}</div>
      )}
      <Row label={`Drives (${config.driveCount})`}>
        <input
          type="range" min={2} max={MODEL_MAX_DRIVES[config.model]}
          value={config.driveCount}
          onChange={(e) => set({ driveCount: +e.target.value })}
        />
      </Row>
      <Row label="Drive size">
        <select value={config.driveTb} onChange={(e) => set({ driveTb: +e.target.value })}>
          {DRIVE_TB_OPTIONS.map((tb) => (
            <option key={tb} value={tb}>{tb} TB</option>
          ))}
        </select>
      </Row>
      <Row label="RAID level">
        <select
          value={config.raidLevel}
          onChange={(e) => set({ raidLevel: e.target.value as ArrayConfig["raidLevel"] })}
        >
          <option value="1">RAID 1 — mirror pair (write ×2)</option>
          <option value="10">RAID 10 — striped mirrors (write ×2)</option>
          <option value="5">RAID 5 — single parity (write ×4)</option>
          <option value="6">RAID 6 — dual parity (write ×6)</option>
          <option value="adapt">ADAPT — distributed RAID, no spare drive (write ×6)</option>
        </select>
      </Row>
      {config.raidLevel === "adapt" && (
        <Row label="ADAPT stripe">
          <select
            value={config.adaptWidth ?? 8}
            onChange={(e) => set({ adaptWidth: +e.target.value as 8 | 16 })}
          >
            <option value={8}>8+2 — faster rebuild</option>
            <option value={16}>16+2 — more capacity (20+ drives)</option>
          </select>
        </Row>
      )}
      <Row label={`Space holding data (${config.allocatedPct ?? 100}%)`}>
        <input
          type="range" min={5} max={100} step={5}
          value={config.allocatedPct ?? 100}
          aria-label="Share of the pool that holds data (quick rebuild)"
          onChange={(e) => set({ allocatedPct: +e.target.value })}
        />
      </Row>
      <Row label={`Hot spares (${config.spares})`}>
        <input
          type="range" min={0} max={4} value={config.spares}
          onChange={(e) => set({ spares: +e.target.value })}
        />
      </Row>
      <Row label={`SSD read cache (${(config.readCacheTb ?? 0) > 0 ? `${config.readCacheTb} TB` : "none"})`}>
        <input
          type="range" min={0} max={4} step={0.1}
          value={config.readCacheTb ?? 0}
          aria-label="SSD read cache size in TB"
          onChange={(e) => set({ readCacheTb: +(+e.target.value).toFixed(1) })}
        />
      </Row>
      {(config.readCacheTb ?? 0) > 0 && (
        <>
          <Row label="Cache SSDs">
            <select
              value={config.readCacheSsds ?? 1}
              onChange={(e) => set({ readCacheSsds: +e.target.value })}
            >
              <option value={1}>1 SSD (NRAID)</option>
              <option value={2}>2 SSDs (RAID 0)</option>
            </select>
          </Row>
          <Row label="Read skew">
            <select
              value={config.readSkewAlpha ?? 1.0}
              onChange={(e) => set({ readSkewAlpha: +e.target.value })}
            >
              <option value={0.8}>Broad (α 0.8)</option>
              <option value={1.0}>Typical (α 1.0)</option>
              <option value={1.2}>Hot set (α 1.2)</option>
            </select>
          </Row>
          <Row label="Hot volume">
            <select
              value={config.hotVolumeTb ?? 20}
              onChange={(e) => set({ hotVolumeTb: +e.target.value })}
            >
              {[5, 10, 20, 40].map((tb) => (
                <option key={tb} value={tb}>{tb} TB</option>
              ))}
            </select>
          </Row>
        </>
      )}
      <Row label="Controllers">
        <select value={config.controllers} onChange={(e) => set({ controllers: +e.target.value })}>
          <option value={2}>2 — active-active (standard)</option>
          <option value={1}>1 — no failover partner</option>
        </select>
      </Row>
      <Row label="Host interface">
        <select
          value={config.hostInterface}
          onChange={(e) =>
            set({ hostInterface: e.target.value as ArrayConfig["hostInterface"] })
          }
        >
          <option value="iSCSI">25 GbE iSCSI</option>
          <option value="SAS">12 Gb SAS</option>
          <option value="FC">32 Gb Fibre Channel</option>
        </select>
      </Row>
      <div className="mini">
        Write penalty at this level: ×{WRITE_PENALTY[config.raidLevel]} disk
        I/Os per host write.
      </div>

      <h2 style={{ marginTop: 12 }}>Configuration rules</h2>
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
