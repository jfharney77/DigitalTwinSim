import type {
  FactoryConfig,
  FactoryPreset,
  JobPreset,
  TrainingJob,
  Validation,
} from "../types";
import { DEFAULT_SOFT_ERRORS, GPU_WATT_TIERS } from "../types";

// The build panel: size the factory's six blocks, with the validation
// findings inline — the sizing review as a live document.

// DCI-073: site altitude and the silent-corruption check. Off by default.
function SoftErrorRows({
  config, set,
}: {
  config: FactoryConfig;
  set: (patch: Partial<FactoryConfig>) => void;
}) {
  const se = config.softErrors ?? DEFAULT_SOFT_ERRORS;
  const put = (patch: Partial<typeof se>) => set({ softErrors: { ...se, ...patch } });
  return (
    <>
      <Row label="Soft errors">
        <select value={se.enabled ? "on" : "off"} onChange={(e) => put({ enabled: e.target.value === "on" })}>
          <option value="off">Off (every fault is a crash)</option>
          <option value="on">On (site altitude, ECC, silent corruption)</option>
        </select>
      </Row>
      {se.enabled && (
        <>
          <Row label={`Site altitude · ${se.site.altitudeM.toLocaleString("en-US")} m`}>
            <input
              type="range" min={0} max={4500} step={1}
              value={se.site.altitudeM}
              onChange={(e) => put({ site: { ...se.site, altitudeM: +e.target.value } })}
            />
          </Row>
          <Row label="Corruption check">
            <select
              value={se.verify.detector}
              onChange={(e) => put({ verify: { ...se.verify, detector: e.target.value as typeof se.verify.detector } })}
            >
              <option value="replica-hash">Replica hash compare</option>
              <option value="loss-spike">Loss-spike detector</option>
              <option value="both">Both</option>
              <option value="replay">Replay a period</option>
            </select>
          </Row>
          <Row label={`Verify every · ${se.verify.everyKCheckpoints} checkpoints`}>
            <input
              type="range" min={1} max={64} step={1}
              value={se.verify.everyKCheckpoints}
              onChange={(e) => put({ verify: { ...se.verify, everyKCheckpoints: +e.target.value } })}
            />
          </Row>
          <Row label={`Keep verified · ${se.verify.keepVerified}`}>
            <input
              type="range" min={1} max={16} step={1}
              value={se.verify.keepVerified}
              onChange={(e) => put({ verify: { ...se.verify, keepVerified: +e.target.value } })}
            />
          </Row>
        </>
      )}
    </>
  );
}

// TI-083: an unlimited free spare pool (the default), or a counted one.
function SpareRows({
  config, set,
}: {
  config: FactoryConfig;
  set: (patch: Partial<FactoryConfig>) => void;
}) {
  const res = config.resilience;
  const counted = res.spareGpus != null;
  const unit = res.spareUnitGpus ?? 1;
  const units = Math.floor((res.spareGpus ?? 0) / unit);
  const repairH = res.repairH ?? 24;
  const put = (patch: Partial<typeof res>) => set({ resilience: { ...res, ...patch } });
  return (
    <>
      <div className="field cfg-row">
        <span className="cfg-label">Spare GPUs</span>
        <div className="btnrow spare-mode">
          <button
            className={counted ? "" : "active"}
            aria-pressed={!counted}
            onClick={() => put({ spareGpus: undefined, spareUnitGpus: undefined, repairH: undefined })}
          >
            Unlimited
          </button>
          <button
            className={counted ? "active" : ""}
            aria-pressed={counted}
            onClick={() => { if (!counted) put({ spareGpus: 1 }); }}
          >
            Counted spares
          </button>
        </div>
      </div>
      {counted && (
        <>
          <Row label="Swap unit">
            <select
              value={unit}
              onChange={(e) => put({ spareUnitGpus: +e.target.value, spareGpus: units * +e.target.value })}
            >
              <option value={1}>One GPU</option>
              <option value={4}>A tray of 4 GPUs</option>
              <option value={8}>A node of 8 GPUs</option>
            </select>
          </Row>
          <Row label={`Spare units held · ${units} (${res.spareGpus} GPUs)`}>
            <input
              type="range" min={0} max={8} step={1}
              value={units}
              onChange={(e) => put({ spareGpus: +e.target.value * unit })}
            />
          </Row>
          <Row label={`Repair time · ${repairH} h (estimate)`}>
            <input
              type="range" min={4} max={168} step={4}
              value={repairH}
              onChange={(e) => put({ repairH: +e.target.value })}
            />
          </Row>
        </>
      )}
    </>
  );
}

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
  job,
  presets,
  jobPresets,
  validations,
  onChange,
  onJobChange,
  onPreset,
}: {
  config: FactoryConfig;
  job: TrainingJob;
  presets: FactoryPreset[];
  jobPresets: JobPreset[];
  validations: Validation[];
  onChange: (c: FactoryConfig) => void;
  onJobChange: (j: TrainingJob) => void;
  onPreset: (p: FactoryPreset) => void;
}) {
  const set = (patch: Partial<FactoryConfig>) => onChange({ ...config, ...patch });
  const problems = validations.filter((v) => v.level !== "ok");
  const gpus = config.compute.racks * config.compute.gpusPerRack;
  const demand = gpus * job.dataGbpsPerGpu;

  return (
    <div className="an-panel">
      <h2>Size the factory</h2>
      <div className="btnrow cfg-presets">
        {presets.map((p) => (
          <button key={p.id} title={p.blurb} onClick={() => onPreset(p)}>
            {p.name}
          </button>
        ))}
      </div>

      <Row label={`Racks · ${config.compute.racks} (${gpus.toLocaleString()} GPUs)`}>
        <input
          type="range" min={1} max={64} value={config.compute.racks}
          onChange={(e) =>
            set({ compute: { ...config.compute, racks: +e.target.value } })
          }
        />
      </Row>
      <Row label="GPU class">
        <select
          value={config.compute.gpuPeakW}
          onChange={(e) =>
            set({ compute: { ...config.compute, gpuPeakW: +e.target.value } })
          }
        >
          {GPU_WATT_TIERS.map((w) => (
            <option key={w} value={w}>
              {w} W {w === 700 ? "(H100-class)" : w === 1000 ? "(B200-class)" : "(GB200-class)"}
            </option>
          ))}
        </select>
      </Row>
      <Row label="Fabric">
        <select
          value={config.fabric.type}
          onChange={(e) =>
            set({ fabric: { ...config.fabric, type: e.target.value as FactoryConfig["fabric"]["type"] } })
          }
        >
          <option value="quantum-ib">Quantum InfiniBand</option>
          <option value="spectrum-x">Spectrum-X Ethernet</option>
        </select>
      </Row>
      <Row label={`Oversubscription · ${config.fabric.oversubscription.toFixed(1)}:1`}>
        <input
          type="range" min={1} max={4} step={0.5}
          value={config.fabric.oversubscription}
          onChange={(e) =>
            set({ fabric: { ...config.fabric, oversubscription: +e.target.value } })
          }
        />
      </Row>
      <Row label={`Data platform · ${config.data.storageGbps.toLocaleString()} GB/s (demand ${demand.toFixed(0)})`}>
        <input
          type="range" min={50} max={12000} step={50}
          value={config.data.storageGbps}
          onChange={(e) => set({ data: { storageGbps: +e.target.value } })}
        />
      </Row>
      <Row label={`Facility budget · ${config.facility.mwBudget.toFixed(2)} MW`}>
        <input
          type="range" min={0.1} max={12} step={0.05}
          value={config.facility.mwBudget}
          onChange={(e) =>
            set({ facility: { ...config.facility, mwBudget: +e.target.value } })
          }
        />
      </Row>
      <Row label="Cooling">
        <select
          value={config.facility.cooling}
          onChange={(e) =>
            set({ facility: { ...config.facility, cooling: e.target.value as FactoryConfig["facility"]["cooling"] } })
          }
        >
          <option value="liquid">Direct liquid (PUE ≈ 1.15)</option>
          <option value="air">Air (PUE ≈ 1.45)</option>
        </select>
      </Row>
      <Row label="Power cap acts on">
        <select
          className="cap-mode"
          value={config.facility.capMode ?? "clock"}
          onChange={(e) =>
            set({ facility: { ...config.facility, capMode: e.target.value as "clock" | "utilization" } })
          }
        >
          <option value="clock">GPU clock</option>
          <option value="utilization">Utilization</option>
        </select>
      </Row>
      <Row label={`Checkpoint interval · ${config.resilience.checkpointIntervalMin} min`}>
        <input
          type="range" min={5} max={720} step={5}
          value={config.resilience.checkpointIntervalMin}
          onChange={(e) =>
            set({
              resilience: {
                ...config.resilience,
                checkpointIntervalMin: +e.target.value,
              },
            })
          }
        />
      </Row>
      <Row label={`GPU MTBF · ${(config.resilience.gpuMtbfH / 1000).toFixed(0)}k h`}>
        <input
          type="range" min={10000} max={200000} step={5000}
          value={config.resilience.gpuMtbfH}
          onChange={(e) =>
            set({
              resilience: { ...config.resilience, gpuMtbfH: +e.target.value },
            })
          }
        />
      </Row>
      <SpareRows config={config} set={set} />
      <SoftErrorRows config={config} set={set} />
      <Row label={`Energy · $${config.costs.usdPerKwh.toFixed(2)}/kWh`}>
        <input
          type="range" min={0.03} max={0.3} step={0.01}
          value={config.costs.usdPerKwh}
          onChange={(e) =>
            set({ costs: { ...config.costs, usdPerKwh: +e.target.value } })
          }
        />
      </Row>

      <h2 style={{ marginTop: 10 }}>Training job</h2>
      <div className="btnrow cfg-presets">
        {jobPresets.map((p) => (
          <button key={p.id} onClick={() => onJobChange(p.job)}>
            {p.name}
          </button>
        ))}
      </div>
      <Row label={`Data appetite · ${job.dataGbpsPerGpu.toFixed(1)} GB/s per GPU`}>
        <input
          type="range" min={0.5} max={8} step={0.5}
          value={job.dataGbpsPerGpu}
          onChange={(e) => onJobChange({ ...job, dataGbpsPerGpu: +e.target.value })}
        />
      </Row>
      <div className="mini">
        Illustrative estimate. Image and multimodal pipelines read
        gigabytes per second per GPU. Text-only LLM pretraining reads far
        less, and its storage pressure comes from checkpoint writes.
      </div>

      <div className="rules">
        {problems.length === 0 && (
          <div className="mini rule-ok">✓ The design passes its own sizing review.</div>
        )}
        {problems.map((v) => (
          <div key={v.ruleId} className={`mini rule-${v.level}`} title={v.source}>
            {v.level === "error" ? "■" : "▲"} {v.message}
          </div>
        ))}
      </div>
    </div>
  );
}
