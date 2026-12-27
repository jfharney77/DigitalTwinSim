import { Gauge } from "./Gauge";
import type { Explain, SimState, SkinCapMode } from "../types";
import { SKIN_CAP_C, fanAloneDba, feelsPhrase, governedC, loudnessPhrase } from "../feel";

// The instruments column: live readouts with explain-mode equations
// substituted with live values. The client-device additions over the
// R760 template: pl-state, battery/runtime, noise, FPS, tokens/joule.

function fmtW(w: number): string {
  return w >= 1000 ? `${(w / 1000).toFixed(2)} kW` : `${w.toFixed(0)} W`;
}

const PL_LABEL: Record<SimState["plState"], string> = {
  "idle": "idle",
  "pl2-boost": "boost window — CPU at PL2, GPU above TGP",
  "pl1": "sustained limits — CPU at PL1, GPU at TGP",
  "skin-limited": "SKIN-LIMITED — the case has the last word",
  "budget-limited": "BUDGET-LIMITED — CPU and GPU sharing one cooler",
  "adapter-limited": "ADAPTER-LIMITED — the pack is at its reserve, chips cut to fit",
};

function engineW(s: SimState): number {
  if (s.activeEngine === "npu") return s.npuPowerW;
  if (s.activeEngine === "gpu") return s.gpuPowerW;
  return s.cpuPowerW;
}

function substituted(id: string, s: SimState, roomDba: number, capMode: SkinCapMode): string {
  switch (id) {
    case "battery-test-reading":
      return "96 Wh ÷ 3.65 h = 26.3 W average";
    case "fan-noise": {
      const fan = fanAloneDba(s.noiseDba, roomDba);
      return fan === null
        ? `${s.noiseDba.toFixed(1)} dB(A): the room's ${roomDba.toFixed(0)} with no fan to hear`
        : `fan ${fan.toFixed(1)} + room ${roomDba.toFixed(0)}, added as energy = ${s.noiseDba.toFixed(1)} dB(A) at ${s.fanRpmPct.toFixed(0)}% speed`;
    }
    case "dust-airflow":
      return s.airflowPct == null
        ? `no dust: the air moved follows the ${s.fanRpmPct.toFixed(0)}% speed`
        : `${s.fanRpmPct.toFixed(0)}% speed moves the air ${s.airflowPct.toFixed(0)}% would in a clean machine`;
    case "contact-temperature":
      return s.skinContactC == null
        ? `surface ${s.skinTempC.toFixed(1)} °C; no shell material stated, so no contact temperature`
        : `surface ${s.skinTempC.toFixed(1)} °C, skin 33 °C → ${s.skinContactC.toFixed(1)} °C at first touch; ${s.skinContactLongC.toFixed(1)} °C after a long contact`;
    case "power-limits":
      return `${s.cpuPowerW.toFixed(0)} W under ${PL_LABEL[s.plState]}`;
    case "thermal-budget":
      return `${s.cpuPowerW.toFixed(0)} + ${s.gpuPowerW.toFixed(0)} + ${s.npuPowerW.toFixed(0)} W allocated`;
    case "skin-cap":
      return capMode === "contact" && governedC(s, capMode) !== s.skinTempC
        ? `palm rest feels ${governedC(s, capMode).toFixed(1)} °C of the ${SKIN_CAP_C} °C cap (surface ${s.skinTempC.toFixed(1)} °C)`
        : `skin ${s.skinTempC.toFixed(1)} °C of ${SKIN_CAP_C} °C cap`;
    case "battery-runtime":
      return s.batteryDischargeW > 0
        ? `${s.runtimeMin.toFixed(0)} min at ${s.systemPowerW.toFixed(0)} W`
        : `not discharging`;
    case "energy-identity":
      return `${(s.acInputW * s.psuEfficiency).toFixed(0)} + ${s.batteryDischargeW.toFixed(0)} = ${s.systemPowerW.toFixed(0)} + ${s.chargeW.toFixed(0)} W`;
    case "tokens-per-joule":
      return s.activeEngine
        ? `${s.tokensPerS.toFixed(1)} tok/s ÷ ${engineW(s).toFixed(0)} W engine = ${s.tokensPerJoule.toFixed(2)} · ÷ ${s.systemPowerW.toFixed(0)} W system = ${s.systemTokensPerJoule.toFixed(2)} tok/J (${s.activeEngine.toUpperCase()})`
        : "no inference running";
    default:
      return "";
  }
}

export function Instruments({
  state,
  explains,
  explainOn,
  hasBattery = true,
  requestedEngine = null,
  roomDba = 20,
  capMode = "surface",
  batteryReading = false,
}: {
  batteryReading?: boolean;  // the Pro Max 18 Plus: show its battery test as watts
  roomDba?: number;       // the room's background level the run used
  capMode?: SkinCapMode;  // what the skin cap is compared with
  state: SimState | null;
  explains: Explain[];
  explainOn: boolean;
  hasBattery?: boolean;   // the desktop tower has no pack to gauge
  // The engine the live workload is named after. When the build does not
  // carry it the engine falls back (NPU -> GPU -> CPU), and the readout
  // has to say so or a CPU result gets recorded as an NPU one.
  requestedEngine?: SimState["activeEngine"];
}) {
  const s = state;
  const fellBack =
    !!requestedEngine && !!s?.activeEngine && requestedEngine !== s.activeEngine;
  const ex = (id: string) => explains.find((e) => e.id === id);

  const Info = ({ id }: { id: string }) => {
    const e = ex(id);
    if (!explainOn || !e || !s) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div className="explain-live">{substituted(id, s, roomDba, capMode)}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  return (
    <div className="an-panel">
      <h2>Instruments</h2>
      {s && (
        <div className="gauge-row">
          <Gauge label="skin temp" unit="°C" value={s.skinTempC} min={15} max={60}
            bands={[{ to: 42, color: "#2596be" }, { to: 46, color: "#e8c33d" }, { to: 60, color: "#c8281e" }]}
            ticks={[46]} format={(v) => `${v.toFixed(1)}°`} />
          <Gauge label="CPU temp" unit="°C" value={s.cpuTempC} min={15} max={110}
            bands={[{ to: 85, color: "#2596be" }, { to: 100, color: "#e8c33d" }, { to: 110, color: "#c8281e" }]}
            ticks={[100]} format={(v) => `${v.toFixed(0)}°`} />
          {hasBattery && (
            <Gauge label="battery" unit="%" value={s.batteryPct} min={0} max={100}
            bands={[{ to: 15, color: "#c8281e" }, { to: 40, color: "#e8c33d" }, { to: 100, color: "#7fbf5a" }]}
            ticks={[]} format={(v) => `${v.toFixed(0)}%`} />
          )}
        </div>
      )}
      {s && !s.poweredOn && (
        <div className="mini rule-error">■ POWERED OFF — see the event log</div>
      )}
      {fellBack && (
        <div className="mini rule-warning">
          ▼ No {requestedEngine!.toUpperCase()} in this build — the run fell
          back to the {s!.activeEngine!.toUpperCase()}. The tokens/s and
          tokens/joule figures below are {s!.activeEngine!.toUpperCase()}
          {" "}numbers.
        </div>
      )}
      {s && (s.plState === "skin-limited" || s.plState === "budget-limited" || s.plState === "adapter-limited") && (
        <div className="mini rule-warning">▼ {PL_LABEL[s.plState]}</div>
      )}
      <div className="stat"><span>limit state</span><span>{s ? PL_LABEL[s.plState] : "—"}</span></div>
      <Info id="power-limits" />
      <div className="stat"><span>system power</span><span>{s ? fmtW(s.systemPowerW) : "—"}</span></div>
      <div className="stat"><span>wall draw</span><span>{s ? fmtW(s.acInputW) : "—"}</span></div>
      <Info id="energy-identity" />
      <div className="stat">
        <span>CPU · GPU · NPU</span>
        <span>{s ? `${s.cpuPowerW.toFixed(0)} · ${s.gpuPowerW.toFixed(0)} · ${s.npuPowerW.toFixed(0)} W` : "—"}</span>
      </div>
      <Info id="thermal-budget" />
      <div className="stat">
        <span>battery · charge</span>
        <span>
          {s && hasBattery
            ? `${s.batteryPct.toFixed(0)}%${s.chargeW > 0 ? " ⚡" : ""}${s.batteryDischargeW > 0 ? " ▼" : ""}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>runtime left</span>
        <span>{s && s.batteryDischargeW > 0 ? `${s.runtimeMin.toFixed(0)} min` : "—"}</span>
      </div>
      <Info id="battery-runtime" />
      {batteryReading && <Info id="battery-test-reading" />}
      <div className="stat"><span>CPU temp</span><span>{s ? `${s.cpuTempC.toFixed(1)} °C` : "—"}</span></div>
      <div className="stat"><span>GPU temp</span><span>{s ? `${s.gpuTempC.toFixed(1)} °C` : "—"}</span></div>
      <div className="stat">
        <span>skin temp</span>
        <span className={s && s.skinTempC > 44 ? "fan-overhead" : undefined}>
          {s ? `${s.skinTempC.toFixed(1)} °C / 46` : "—"}
        </span>
      </div>
      <div className="stat feels-row">
        <span>feels like{capMode === "contact" ? " (the cap acts on this)" : ""}</span>
        <span className={s && capMode === "contact" && governedC(s, capMode) > SKIN_CAP_C - 2 ? "fan-overhead" : undefined}>
          {s ? feelsPhrase(s) : "—"}
        </span>
      </div>
      <Info id="skin-cap" />
      <Info id="contact-temperature" />
      <div className="stat"><span>fans · noise</span><span>{s ? `${s.fanRpmPct.toFixed(0)}% · ${s.noiseDba.toFixed(0)} dB(A)` : "—"}</span></div>
      <div className="stat loudness-row">
        <span>loudness in a {roomDba.toFixed(0)} dB(A) room</span>
        <span>{s ? loudnessPhrase(s.noiseDba, roomDba) : "—"}</span>
      </div>
      <Info id="fan-noise" />
      <Info id="dust-airflow" />
      <div className="stat"><span>FPS proxy</span><span>{s && !s.activeEngine ? s.fpsProxy.toFixed(0) : "—"}</span></div>
      <div className="stat">
        <span>
          inference
          {s?.activeEngine
            ? fellBack
              ? ` — ${requestedEngine!.toUpperCase()} not fitted, running on the ${s.activeEngine.toUpperCase()}`
              : ` on the ${s.activeEngine.toUpperCase()}`
            : ""}
        </span>
        <span>{s && s.activeEngine ? `${s.tokensPerS.toFixed(1)} tok/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>tok/J (engine watts)</span>
        <span>{s && s.activeEngine ? s.tokensPerJoule.toFixed(2) : "—"}</span>
      </div>
      <div className="stat">
        <span>tok/J (system watts)</span>
        <span>{s && s.activeEngine ? s.systemTokensPerJoule.toFixed(2) : "—"}</span>
      </div>
      <Info id="tokens-per-joule" />
      <div className="mini" style={{ marginTop: 6 }}>
        A proxy model, not a benchmark: most constants are estimates, each
        carrying its units and a source tag in the model's constants file
        (backend/app/constants.py, served raw at /api/constants). The
        relationships are the point — watch what limits what.
      </div>
    </div>
  );
}
