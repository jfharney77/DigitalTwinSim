import type { Explain, SimState, Summary } from "../types";

// The instruments column: live readouts with explain-mode ⓘ cards that
// show the governing equation with live values substituted. The fan-power
// line is highlighted — it is the shared tax this simulator exists to
// make visible.

function fmtW(w: number): string {
  return w >= 1000 ? `${(w / 1000).toFixed(2)} kW` : `${w.toFixed(0)} W`;
}

function substituted(id: string, s: SimState): string {
  switch (id) {
    case "sled-power": {
      const hot = s.hottestSlot > 0 ? s.sledPowerW[s.hottestSlot - 1] : 0;
      return `hottest sled ${s.hottestSlot || "—"}: ${hot.toFixed(0)} W of ${s.sledPowerW.reduce((a, b) => a + b, 0).toFixed(0)} W total`;
    }
    case "fan-tax":
      return `${s.fanPowerW.toFixed(1)} W = ${s.aliveFans} × P_max × (${s.fanRpmPct.toFixed(0)}%)³ · driven by sled ${s.hottestSlot || "—"}`;
    case "fan-bill": {
      const top = Math.max(...s.sledFanNeedPct);
      const payer = s.sledFanBillW.indexOf(Math.max(...s.sledFanBillW));
      return `largest need ${top.toFixed(0)}% · sled ${payer + 1} pays ${s.sledFanBillW[payer].toFixed(1)} W of ${s.fanPowerW.toFixed(1)} W`;
    }
    case "wall-power":
      return `${fmtW(s.acPowerW)} = ${fmtW(s.dcPowerW)} / ${s.psuEfficiency.toFixed(3)}`;
    case "redundancy":
      return `pool: ${s.alivePsus} alive × 3000 W · feed A ${s.feedAUp ? "up" : "DOWN"} · feed B ${s.feedBUp ? "up" : "DOWN"}`;
    case "heat-balance":
      return `${s.exhaustC.toFixed(1)} °C = ${s.inletC.toFixed(1)} °C + ${s.dcPowerW.toFixed(0)} W / (ṁ·cp)`;
    default:
      return "";
  }
}

export function Instruments({
  state,
  explains,
  explainOn,
  sledKinds,
  openBays,
  selectedSlot,
  onSelectSlot,
  summary,
  billMode,
  onBillMode,
}: {
  /** Which split of the fan watts the bill shows. App owns it, because the
      chassis map's ribbons draw the same split (DCI-076). */
  billMode: "need" | "power";
  onBillMode: (mode: "need" | "power") => void;
  state: SimState | null;
  summary: Summary | null;
  explains: Explain[];
  explainOn: boolean;
  sledKinds: ("compute" | "storage" | "empty")[];
  /** Empty bays with no blank, at the cursor. */
  openBays: Set<number>;
  selectedSlot: number;
  onSelectSlot: (slot: number) => void;
}) {
  const s = state;
  // Both splits come from the trace.
  const setBillMode = onBillMode;
  const bill = s ? (billMode === "need" ? s.sledFanBillW : s.sledFanBillByPowerW) : [];
  const billWh = summary
    ? billMode === "need" ? summary.fanBillWh : summary.fanBillByPowerWh
    : [];
  const billTop = s ? Math.max(s.fanPowerW, 0.001) : 1;
  const ex = (id: string) => explains.find((e) => e.id === id);

  const Info = ({ id }: { id: string }) => {
    const e = ex(id);
    if (!explainOn || !e || !s) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div className="explain-live">{substituted(id, s)}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  const sledTotal = s ? s.sledPowerW.reduce((a, b) => a + b, 0) : 0;
  const throttled = s ? s.sledThrottling.filter(Boolean).length : 0;

  return (
    <div className="an-panel">
      <h2>Instruments</h2>
      {s && !s.poweredOn && (
        <div className="mini rule-error">■ CHASSIS DARK — see the event log</div>
      )}
      {s && throttled > 0 && (
        <div className="mini rule-error">▼ {throttled} sled(s) throttling</div>
      )}
      {s?.chassisCapped && (
        <div className="mini rule-warning">▼ chassis power budget capping all sleds</div>
      )}
      <div className="stat"><span>total DC power</span><span>{s ? fmtW(s.dcPowerW) : "—"}</span></div>
      <div className="stat"><span>wall (AC) power</span><span>{s ? fmtW(s.acPowerW) : "—"}</span></div>
      <Info id="wall-power" />
      <div className="stat"><span>sled power (Σ 8 bays)</span><span>{s ? fmtW(sledTotal) : "—"}</span></div>
      {/* The per-sled list: the evidence for "seven unchanged, one
          climbing". Click a row to edit that sled's workload. */}
      <div className="sled-list" aria-label="Power per sled">
        {sledKinds.map((kind, i) => (
          <button
            key={i}
            type="button"
            className={`stat sled-row${i === selectedSlot ? " active" : ""}`}
            onClick={() => onSelectSlot(i)}
          >
            <span>
              sled {i + 1}
              {kind === "storage" ? " · storage" : kind === "empty" ? (openBays.has(i) ? " · open bay" : " · blank") : ""}
              {s && s.hottestSlot === i + 1 ? " · hottest" : ""}
            </span>
            <span>
              {s && kind !== "empty"
                ? `${s.sledPowerW[i].toFixed(0)} W · ${s.sledTempC[i].toFixed(0)} °C`
                : "—"}
            </span>
          </button>
        ))}
      </div>
      <Info id="sled-power" />
      <div className="stat">
        <span>fan power (shared tax)</span>
        <span className="fan-overhead">{s ? `${s.fanPowerW.toFixed(1)} W` : "—"}</span>
      </div>
      <Info id="fan-tax" />
      {/* The fan bill: the same fan watts, split among the sleds. */}
      <div className="fan-bill" role="group" aria-label="Fan bill per sled">
        <div className="fan-bill-head">
          <span>fan bill</span>
          <span className="fan-bill-toggle">
            <button
              type="button"
              className={billMode === "need" ? "active" : ""}
              aria-pressed={billMode === "need"}
              onClick={() => setBillMode("need")}
            >
              By need
            </button>
            <button
              type="button"
              className={billMode === "power" ? "active" : ""}
              aria-pressed={billMode === "power"}
              onClick={() => setBillMode("power")}
            >
              By sled power
            </button>
          </span>
        </div>
        <div className="fan-bill-rows">
          {sledKinds.map((kind, i) => {
            const w = s && kind !== "empty" ? bill[i] ?? 0 : 0;
            const pct = Math.max(0, Math.min(100, (100 * w) / billTop));
            return (
              <div className="fan-bill-row" key={i}>
                <span className="fan-bill-name">sled {i + 1}</span>
                <span className="fan-bill-track" aria-hidden="true">
                  <span className="fan-bill-fill" style={{ width: `${pct}%` }} />
                </span>
                <span className="fan-bill-value">
                  {s && kind !== "empty"
                    ? `${w.toFixed(1)} W${billWh.length ? ` · ${(billWh[i] ?? 0).toFixed(1)} Wh` : ""}`
                    : "—"}
                </span>
              </div>
            );
          })}
        </div>
        <div className="mini fan-bill-note">
          {billMode === "need"
            ? "Each step up in fan power is split equally among the sleds that need the fans at least that fast, so a sled that only needs the floor pays only its part of the floor."
            : "The same fan watts split in proportion to each sled's power, for comparison. A quiet sled is charged for air it did not need."}{" "}
          Watts are for this moment and watt-hours for the whole run. This is
          the simulator's own allocation of the fan watts. It is not a
          measurement and not a Dell billing method.
        </div>
      </div>
      <Info id="fan-bill" />
      <div className="stat">
        <span>fans</span>
        <span>{s ? `${s.fanRpmPct.toFixed(0)}% · ${s.aliveFans}/9 alive` : "—"}</span>
      </div>
      <div className="stat">
        <span>hottest sled</span>
        <span>
          {s && s.hottestSlot > 0
            ? `sled ${s.hottestSlot} · ${s.sledTempC[s.hottestSlot - 1].toFixed(1)} °C`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>PSU pool</span>
        <span>{s ? `${s.alivePsus} alive · ${s.psuLoadPct.toFixed(0)}% · η ${(s.psuEfficiency * 100).toFixed(1)}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>AC feeds</span>
        <span>
          {s ? `A ${s.feedAUp ? "up" : "DOWN"} · B ${s.feedBUp ? "up" : "DOWN"}` : "—"}
        </span>
      </div>
      <Info id="redundancy" />
      <div className="stat"><span>fabric + mgmt</span><span>{s ? fmtW(s.fabricPowerW + s.mgmtPowerW) : "—"}</span></div>
      <div className="stat"><span>airflow</span><span>{s ? `${s.airflowCfm.toFixed(0)} CFM` : "—"}</span></div>
      {!!s?.bypassPct && (
        <div className="stat"><span>lost through open bays (estimate)</span><span>{s.bypassPct.toFixed(1)} %</span></div>
      )}
      <div className="stat"><span>exhaust</span><span>{s ? `${s.exhaustC.toFixed(1)} °C` : "—"}</span></div>
      <div className="stat"><span>ΔT intake→exhaust</span><span>{s ? `${s.deltaTC.toFixed(1)} °C` : "—"}</span></div>
      <Info id="heat-balance" />
      <div className="mini" style={{ marginTop: 6 }}>
        Most constants are estimates (see the footnote); the chassis facts —
        8 bays, 9 fans, 6× 3000 W — are Dell's. The point is the
        relationships: watch the shared fan line answer for whichever sled
        is hottest.
      </div>
    </div>
  );
}
