import type { ConfigPreset, DataConfig, Validation } from "../types";

function Row({
  label,
  stack,
  children,
}: {
  label: string;
  stack?: boolean;
  children: React.ReactNode;
}) {
  // stack: label above a full-width control, for the long product names
  // that a 128px label column left clipped.
  return (
    <label className={`field cfg-row${stack ? " cfg-row-stack" : ""}`}>
      <span className="cfg-label">{label}</span>
      {children}
    </label>
  );
}

// Mean hours between chance crossings of ±k on unit Gaussian noise, 1/p.
// erfc by Abramowitz–Stegun 7.1.26 is enough for a label; the engine's
// own figure is exact.
function falseAlarmHours(k: number): string {
  const x = k / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * x);
  const erfc =
    t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))))
    * Math.exp(-x * x);
  const h = 1 / erfc;
  return h >= 1e6 ? h.toExponential(1) : h >= 100 ? Math.round(h).toLocaleString("en-US") : h.toFixed(1);
}

export function BuildPanel({
  config,
  presets,
  validations,
  onChange,
  onPreset,
}: {
  config: DataConfig;
  presets: ConfigPreset[];
  validations: Validation[];
  onChange: (c: DataConfig) => void;
  onPreset: (p: ConfigPreset) => void;
}) {
  const set = (patch: Partial<DataConfig>) => onChange({ ...config, ...patch });
  const problems = validations.filter((v) => v.level !== "ok");
  const p = config.product;

  return (
    <div className="an-panel">
      <h2>Build</h2>
      <div className="btnrow cfg-presets">
        {presets.map((pr) => (
          <button key={pr.id} title={pr.blurb} onClick={() => onPreset(pr)}>
            {pr.name}
          </button>
        ))}
      </div>

      <Row label="Product" stack>
        <select
          value={p}
          onChange={(e) => set({ product: e.target.value as DataConfig["product"] })}
        >
          <option value="aidataplatform">AI Data Platform · pipeline</option>
          <option value="cloudiq">Dell AIOps (formerly CloudIQ) · console</option>
        </select>
      </Row>
      {p === "aidataplatform" && (
        <>
          {(
            [
              ["Ingest", "ingestTbh"],
              ["Process", "processTbh"],
              ["Index", "indexTbh"],
              ["Serve", "serveTbh"],
            ] as const
          ).map(([label, key]) => (
            <Row key={key} label={`${label} (${config[key]} TB/h)`}>
              <input
                type="range" min={1} max={60} value={config[key]}
                onChange={(e) => set({ [key]: +e.target.value } as Partial<DataConfig>)}
              />
            </Row>
          ))}
          <Row label="GPU processing">
            <select
              value={config.gpuProcessing ? "on" : "off"}
              onChange={(e) => set({ gpuProcessing: e.target.value === "on" })}
            >
              <option value="off">Off</option>
              <option value="on">On (×6, estimate)</option>
            </select>
          </Row>
          <Row label="GPU analytics">
            <select
              value={config.gpuAnalytics ? "on" : "off"}
              onChange={(e) => set({ gpuAnalytics: e.target.value === "on" })}
            >
              <option value="off">Off</option>
              <option value="on">On (up to ×6, Dell claim)</option>
            </select>
          </Row>
          <Row label="KV-cache offload">
            <select
              value={config.kvOffload ? "on" : "off"}
              onChange={(e) => set({ kvOffload: e.target.value === "on" })}
            >
              <option value="off">Off (GPU memory only)</option>
              <option value="on">On (×4 sessions, +12% token)</option>
            </select>
          </Row>
        </>
      )}
      {p === "cloudiq" && (
        <>
          <Row label={`Anomaly k (${config.anomalyK}σ)`}>
            <input
              type="range" min={1} max={6} step={0.5} value={config.anomalyK}
              onChange={(e) => set({ anomalyK: +e.target.value })}
            />
          </Row>
          <Row label="Metric noise">
            <select
              value={config.noiseMode ?? "timetable"}
              onChange={(e) => set({ noiseMode: e.target.value as DataConfig["noiseMode"] })}
            >
              <option value="timetable">Timetable (teaching default)</option>
              <option value="gaussian">Gaussian, seeded</option>
            </select>
          </Row>
          {config.noiseMode === "gaussian" && (
            <>
              <Row label="Detector">
                <select
                  value={config.detector ?? "threshold"}
                  onChange={(e) => set({ detector: e.target.value as DataConfig["detector"] })}
                >
                  <option value="threshold">Threshold |x| &gt; k</option>
                  <option value="cusum">CUSUM, same false-alarm rate</option>
                  <option value="ewma">EWMA, same false-alarm rate</option>
                </select>
              </Row>
              <Row label={`Noise seed (${config.noiseSeed ?? 1})`}>
                <input
                  type="number" min={0} max={1000000} step={1} value={config.noiseSeed ?? 1}
                  onChange={(e) => set({ noiseSeed: Math.max(0, Math.round(+e.target.value)) })}
                />
              </Row>
              <div className="mini">
                One metric crosses ±{config.anomalyK}σ by chance about once every{" "}
                {falseAlarmHours(config.anomalyK)} h (1/p, p = 2(1 − Φ(k))); three
                metrics are watched.
              </div>
            </>
          )}
          {(
            [
              ["Weight: capacity", "weightCapacity"],
              ["Weight: performance", "weightPerformance"],
              ["Weight: config", "weightConfig"],
            ] as const
          ).map(([label, key]) => (
            <Row key={key} label={`${label} (${config[key]})`}>
              <input
                type="range" min={0} max={100} value={config[key]}
                onChange={(e) => set({ [key]: +e.target.value } as Partial<DataConfig>)}
              />
            </Row>
          ))}
        </>
      )}

      <h2 style={{ marginTop: 12 }}>Configuration rules</h2>
      {problems.length === 0 && (
        <div className="mini rule-ok">✓ Nothing to warn about — yet.</div>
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
