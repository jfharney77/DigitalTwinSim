import type { ConfigPreset, DeviceConfig, ShellMaterial, SkinCapMode, Validation } from "../types";
import { MATERIAL_LABEL } from "../feel";
import { isDeviceRow } from "../deviceRows";
import { AgingPanel } from "./AgingPanel";
import {
  AIO_PL2_W,
  AIO_PSU_W,
  BATTERY_WH,
  CHARGER_W,
  DESKTOP_CPU_PL1,
  DESKTOP_GPU_TGP,
  DESKTOP_PSU_W,
  LAPTOP_CPU_PL1,
  LAPTOP_GPU_TGP,
} from "../types";

// The build panel: product, form factor, silicon tiers, battery/PSU —
// with validation results inline.

/**
 * The config after a change of product. The Pro 24 All-in-One is one machine
 * (its own form factor and supply), so moving onto it sets those, and moving
 * off it takes them away again.
 */
export function withProduct(config: DeviceConfig, product: DeviceConfig["product"]): DeviceConfig {
  if (product === "pro") {
    return {
      ...config, product, formFactor: "aio", cpuPl1W: 65, cpuPl2W: 121, gpuTgpW: 0, npu: false,
      ramGb: 16, nvmeCount: 1, psuCapacityW: 160, psuClass: "bronze", panelW: 15, fanCount: null,
    };
  }
  const next: DeviceConfig = { ...config, product, fanCount: null };
  if (isDeviceRow(config)) {
    // Leaving an added product's row: back to the tier menus' own figures.
    for (const k of ["restW", "chassisBudgetW", "convertible", "shellAreaMm2", "gpuCores",
      "sinkMinW", "sinkMaxW", "cpuPl2W"] as const) delete next[k];
    Object.assign(next, { cpuPl1W: 55, gpuTgpW: 140, batteryWh: 90, chargerW: 240 });
  }
  if (config.formFactor === "aio") {
    Object.assign(next, {
      formFactor: "laptop", cpuPl1W: 55, gpuTgpW: 140, ramGb: 32, psuCapacityW: 1000,
    });
    delete next.cpuPl2W;
    delete next.psuClass;
    delete next.panelW;
  }
  if (product === "promax") next.formFactor = "laptop";
  else next.npu = false;
  return next;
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
  presets,
  validations,
  onChange,
  onPreset,
}: {
  config: DeviceConfig;
  presets: ConfigPreset[];
  validations: Validation[];
  onChange: (c: DeviceConfig) => void;
  onPreset: (p: ConfigPreset) => void;
}) {
  const laptop = config.formFactor === "laptop";
  const aio = config.formFactor === "aio";
  const cpuTiers = laptop ? LAPTOP_CPU_PL1 : DESKTOP_CPU_PL1;
  const gpuTiers = laptop ? LAPTOP_GPU_TGP : DESKTOP_GPU_TGP;

  const set = (patch: Partial<DeviceConfig>) => {
    const next = { ...config, ...patch };
    if (next.formFactor === "aio" || isDeviceRow(next)) {
      // One machine with its own figures: the tier menus do not apply.
      onChange(next);
      return;
    }
    // Keep tiers legal across form-factor / product moves.
    if (next.product === "promax") next.formFactor = "laptop";
    const cps = next.formFactor === "laptop" ? LAPTOP_CPU_PL1 : DESKTOP_CPU_PL1;
    const gps = next.formFactor === "laptop" ? LAPTOP_GPU_TGP : DESKTOP_GPU_TGP;
    if (!cps.includes(next.cpuPl1W)) next.cpuPl1W = cps[Math.floor(cps.length / 2)];
    if (!gps.includes(next.gpuTgpW)) next.gpuTgpW = gps[gps.length - 2];
    if (next.product !== "promax") next.npu = false;
    onChange(next);
  };
  const shell = config.shell ?? { palmRest: "not-stated" as const, underside: "not-stated" as const };
  const materials = Object.keys(MATERIAL_LABEL) as ShellMaterial[];
  const problems = validations.filter((v) => v.level !== "ok");
  const row = isDeviceRow(config);
  const chargers = config.sinkMaxW != null ? [20, 30, 45, 65, 100]
    : CHARGER_W.includes(config.chargerW) ? CHARGER_W
    : [...CHARGER_W, config.chargerW].sort((a, b) => a - b);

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

      <Row label="Product">
        <select
          value={config.product}
          onChange={(e) => onChange(withProduct(config, e.target.value as DeviceConfig["product"]))}
        >
          <option value="alienware">Alienware</option>
          <option value="promax">Pro Max Plus</option>
          <option value="pro">Dell Pro 24 All-in-One</option>
        </select>
      </Row>
      {config.product === "alienware" && (
        <Row label="Form factor">
          <select
            value={config.formFactor}
            onChange={(e) =>
              set({ formFactor: e.target.value as DeviceConfig["formFactor"] })
            }
          >
            <option value="laptop">Laptop</option>
            <option value="desktop">Desktop tower</option>
          </select>
        </Row>
      )}
      {aio && (
        <>
          <Row label="CPU base power">
            <span>{config.cpuPl1W} W</span>
          </Row>
          <Row label="CPU turbo limit">
            <select value={config.cpuPl2W ?? 121} onChange={(e) => set({ cpuPl2W: +e.target.value })}>
              {AIO_PL2_W.map((t) => (
                <option key={t} value={t}>{t} W</option>
              ))}
            </select>
          </Row>
          <Row label="Internal supply">
            <select
              value={config.psuCapacityW}
              onChange={(e) => {
                const w = +e.target.value;
                set({ psuCapacityW: w, psuClass: w === 160 ? "bronze" : "platinum" });
              }}
            >
              {AIO_PSU_W.map((w) => (
                <option key={w} value={w}>
                  {w === 160 ? "160 W, 80 PLUS Bronze" : "240 W, 80 PLUS Platinum (pairing to confirm)"}
                </option>
              ))}
            </select>
          </Row>
          <Row label="Panel">
            <span>{config.panelW ?? 0} W (estimate)</span>
          </Row>
          <div className="mini aio-note">
            Both efficiency curves are 80 PLUS thresholds, not measurements of
            Dell's supplies.
          </div>
        </>
      )}
      {row && (
        <>
          <Row label="CPU base power">
            <span>{config.cpuPl1W} W{config.cpuPl2W != null ? `, turbo ${config.cpuPl2W} W` : ""}</span>
          </Row>
          <Row label="GPU">
            <span>
              {config.gpuTgpW === 0 ? "integrated" : `${config.gpuTgpW} W (estimate)`}
              {config.gpuCores != null ? `, ${config.gpuCores.toLocaleString("en-US")} cores` : ""}
            </span>
          </Row>
          <div className="mini device-row-note">
            This build is one product's own figures, so the tier menus are fixed.
            The map and photo are the simulator's Pro Max interior, not this product's.
            Choose another product to get the menus back.
          </div>
        </>
      )}
      {!aio && !row && (<>
      <Row label={laptop ? "CPU PL1 tier" : "CPU tier"}>
        <select value={config.cpuPl1W} onChange={(e) => set({ cpuPl1W: +e.target.value })}>
          {cpuTiers.map((t) => (
            <option key={t} value={t}>{t} W</option>
          ))}
        </select>
      </Row>
      <Row label={laptop ? "GPU TGP tier" : "GPU tier"}>
        <select value={config.gpuTgpW} onChange={(e) => set({ gpuTgpW: +e.target.value })}>
          {gpuTiers.map((t) => (
            <option key={t} value={t}>{t === 0 ? "none" : `${t} W`}</option>
          ))}
        </select>
      </Row>
      </>)}
      {config.product === "promax" && (
        <Row label="Discrete NPU">
          <select
            value={config.npu ? "yes" : "no"}
            onChange={(e) => set({ npu: e.target.value === "yes" })}
          >
            <option value="no">Not fitted</option>
            <option value="yes">AI-100-class card</option>
          </select>
        </Row>
      )}
      <Row label={`RAM (${config.ramGb} GB)`}>
        <input
          type="range" min={16} max={128} step={16}
          value={config.ramGb}
          onChange={(e) => set({ ramGb: +e.target.value })}
        />
      </Row>
      {laptop && (
        <>
          <Row label="Battery">
            {row ? <span>{config.batteryWh} Wh</span> : (
            <select value={config.batteryWh} onChange={(e) => set({ batteryWh: +e.target.value })}>
              {BATTERY_WH.map((b) => (
                <option key={b} value={b}>{b} Wh</option>
              ))}
            </select>
            )}
          </Row>
          <Row label={`Battery health (${config.batteryHealthPct}%)`}>
            <input
              type="range" min={50} max={100} step={1}
              value={config.batteryHealthPct}
              onChange={(e) => set({ batteryHealthPct: +e.target.value })}
            />
          </Row>
          <AgingPanel onHealth={(pct) => set({ batteryHealthPct: pct })} />
          <Row label="Charger">
            <select value={config.chargerW} onChange={(e) => set({ chargerW: +e.target.value })}>
              {chargers.map((c) => (
                <option key={c} value={c}>{c} W</option>
              ))}
            </select>
          </Row>
        </>
      )}
      {!aio && (<>
      <Row label={laptop ? "Palm rest" : "Side panel"}>
        <select
          aria-label={laptop ? "Palm rest material" : "Side panel material"}
          value={shell.palmRest}
          onChange={(e) => set({ shell: { ...shell, palmRest: e.target.value as ShellMaterial } })}
        >
          {materials.map((m) => (
            <option key={m} value={m}>{MATERIAL_LABEL[m]}</option>
          ))}
        </select>
      </Row>
      {laptop && (
        <>
          <Row label="Underside">
            <select
              aria-label="Underside material"
              value={shell.underside}
              onChange={(e) => set({ shell: { ...shell, underside: e.target.value as ShellMaterial } })}
            >
              {materials.map((m) => (
                <option key={m} value={m}>{MATERIAL_LABEL[m]}</option>
              ))}
            </select>
          </Row>
          <Row label="Skin cap acts on">
            <select
              aria-label="What the skin cap is compared with"
              value={config.skinCapMode ?? "surface"}
              onChange={(e) => set({ skinCapMode: e.target.value as SkinCapMode })}
            >
              <option value="surface">surface temperature</option>
              <option value="contact">what the hand feels</option>
            </select>
          </Row>
        </>
      )}
      <div className="mini shell-note">
        Dell states no palm-rest or underside material for these machines
        on the pages read for this model, so the product presets leave it
        unstated. Choosing one here is a what-if.
      </div>
      </>)}
      {!laptop && !aio && (
        <Row label="PSU">
          <select value={config.psuCapacityW} onChange={(e) => set({ psuCapacityW: +e.target.value })}>
            {DESKTOP_PSU_W.map((c) => (
              <option key={c} value={c}>{c} W</option>
            ))}
          </select>
        </Row>
      )}
      {!laptop && !aio && (config.psuClass == null || config.psuClass === "gold") && (
        <Row label="PSU efficiency">
          <select
            value={config.psuClass ?? ""}
            onChange={(e) => {
              const next = { ...config };
              if (e.target.value === "gold") next.psuClass = "gold";
              else delete next.psuClass;
              onChange(next);
            }}
          >
            <option value="">90 / 92 / 89% (80 PLUS Gold at 230 V)</option>
            <option value="gold">87 / 90 / 87% (80 PLUS Gold at 115 V)</option>
          </select>
        </Row>
      )}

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
