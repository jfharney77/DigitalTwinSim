import type { DeskPhase, DeskState, LayoutRow, MonitorId, MonitorInfo } from "../types";
import { PowerSplit } from "./PowerSplit";
import { SOURCE_COLOR } from "./DeskView";

const PHASE_LABEL: Record<DeskPhase, string> = {
  standby: "standby, nothing connected",
  attach: "first laptop attached",
  display: "whole panel lit",
  hub: "hub and network up",
  second: "second computer connected",
  split: "panel split in two",
  kvm: "keyboard switched",
  four: "four computers, four regions",
  chain: "second screen chained",
  roam: "keyboard switched again",
  steady: "steady",
};

const LAYOUT_LABEL: Record<string, string> = {
  none: "nothing shown",
  "1x1": "one region",
  "2x1": "two regions, side by side",
  "2x2": "four regions, two by two",
};

const INPUT_LABEL: Record<string, string> = {
  thunderbolt: "Thunderbolt 4",
  displayport: "DisplayPort + USB-C",
  hdmi: "HDMI + USB-C",
};

function w(n: number): string {
  return `${Number.isInteger(n) ? n : n.toFixed(n < 10 ? 2 : 1)} W`;
}

function n(v: number): string {
  return v.toLocaleString("en-US");
}

export function DeskCounters({
  state,
  stepIndex,
  stepCount,
  panelPixels,
  maxWallWatts,
  layouts,
  monitor,
  monitors,
}: {
  monitor: MonitorId;
  monitors: MonitorInfo[];
  state: DeskState | null;
  stepIndex: number;
  stepCount: number;
  panelPixels: number;
  maxWallWatts: number;
  layouts: LayoutRow[];
}) {
  const shown = state?.sources.filter((s) => s.shown) ?? [];
  const owner = state?.sources.find((s) => s.hasKeyboard) ?? null;
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>phase</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>docks on the desk</span>
          <span className="hero">{state ? state.docksOnDesk : 0}</span>
        </div>
        <div className="stat">
          <span>extra monitors</span>
          <span className="hero">{state ? state.extraMonitors : 0}</span>
        </div>
        <div className="stat">
          <span>a conventional desk would hold</span>
          <span>
            {state
              ? `${state.cfMonitors} monitors · ${state.cfDocks} docks · ${state.cfKeyboards} keyboards`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>computers connected / shown</span>
          <span>
            {state ? `${state.sourcesConnected} / ${state.sourcesShown}` : "0 / 0"}
          </span>
        </div>
        <div className="stat">
          <span>cables to the monitor</span>
          <span>{state ? state.cablesToMonitor : 0}</span>
        </div>
        <div className="stat">
          <span>panel layout</span>
          <span>{state ? LAYOUT_LABEL[state.layout] : "—"}</span>
        </div>
        <div className="stat">
          <span>pixels handed out</span>
          <span className="hero">
            {state ? `${n(state.pixelsAssigned)} of ${n(panelPixels)}` : "—"}
          </span>
        </div>
        {shown.length > 0 && (
          <div className="mini ledger-sum">
            Pixels: {shown.map((s) => n(s.pixels)).join(" + ")} ={" "}
            {n(state?.pixelsAssigned ?? 0)}
          </div>
        )}
        <div className="stat">
          <span>keyboard and mouse belong to</span>
          <span>{owner ? owner.label : "nobody yet"}</span>
        </div>
        <div className="stat">
          <span>power contract (Thunderbolt port only)</span>
          <span>{state ? w(state.pdContractWatts) : "0 W"}</span>
        </div>
        <div className="stat">
          <span>wall supplies</span>
          <span>{state ? `${w(state.wallWatts)} of ${maxWallWatts}` : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Power: {w(state.displayWatts)} display + {w(state.hostWatts)} laptop +{" "}
            {w(state.downstreamWatts)} ports + {w(state.lossWatts)} loss ={" "}
            {w(state.wallWatts)} from the wall
          </div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          {monitor === "u5226kw"
            ? "Docks and extra monitors read zero from the first step to the last. The costs are on the other rows: cables climb to seven, and the pixels handed out never exceed the one panel."
            : "Docks read zero from the first step to the last. A second screen is chained near the end, so extra monitors reads 1; its own mains draw is not in this ledger."}{" "}
          The panel, the ports, the 140 W contract and the {maxWallWatts} W
          maximum are Dell's figures; the partition shapes, the watts drawn and
          the timings are illustrative.
        </div>
      </div>
      {state && (
        <div className="an-panel">
          <h2>Each computer's share</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Computer</th>
                <th>Region</th>
                <th>Stream / link</th>
              </tr>
            </thead>
            <tbody>
              {state.sources.map((s) => (
                <tr key={s.id}>
                  <td>
                    <span className="tw-swatch" style={{ ["--tw-swatch" as string]: SOURCE_COLOR[s.id] }}>{s.label}</span>
                    <span className="contract-terms">
                      {s.connected
                        ? `${INPUT_LABEL[s.input]} · ${s.cables} cable${s.cables === 1 ? "" : "s"}`
                        : "not connected"}
                    </span>
                    <span className="contract-terms">
                      {s.connected
                        ? `${s.hasKeyboard ? "has the keyboard" : "no keyboard"} · ${
                            s.chargeWatts > 0 ? `charging ${w(s.chargeWatts)}` : "not charged"
                          }`
                        : ""}
                    </span>
                  </td>
                  <td>
                    {s.shown ? `${s.regionWidthPx} × ${s.regionHeightPx}` : "—"}
                    <span className="contract-terms">
                      {s.shown ? `${n(s.pixels)} px` : s.connected ? "not shown" : ""}
                    </span>
                  </td>
                  <td>
                    {s.shown ? `${s.rawGbps.toFixed(1)} / ${s.linkGbps.toFixed(1)} Gb/s` : "—"}
                    <span className="contract-terms">
                      {s.shown
                        ? s.compressionNeeded > 1
                          ? `needs ${s.compressionNeeded.toFixed(2)} : 1`
                          : "fits uncompressed"
                        : ""}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Stream is the region's uncompressed rate at 120 Hz and 30 bits a
            pixel, without blanking; link is what that input's connection
            carries. Only the Thunderbolt computer is charged by the monitor.
          </div>
        </div>
      )}
      <PowerSplit monitors={monitors} current={monitor} />
      {layouts.length > 0 && (
        <div className="an-panel">
          <h2>Same panel, cut {layouts.length === 4 ? "four" : "two"} ways</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Layout</th>
                <th>Each region</th>
                <th>On DisplayPort 1.4</th>
              </tr>
            </thead>
            <tbody>
              {layouts.map((r) => (
                <tr key={r.layout} title={r.basis}>
                  <td>
                    {r.label}
                    <span className="contract-terms">
                      {r.regions} × {n(r.pixelsEach)} = {n(r.pixelsTotal)}
                    </span>
                  </td>
                  <td>
                    {r.regionWidthPx} × {r.regionHeightPx}
                    <span className="contract-terms">{r.diagonalInches}-inch diagonal</span>
                  </td>
                  <td>
                    {r.rawGbps.toFixed(1)} Gb/s
                    <span className="contract-terms">
                      {r.dp14Compression > 1
                        ? `needs ${r.dp14Compression.toFixed(2)} : 1`
                        : "fits uncompressed"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Every row sums to the panel. The resolution behind the diagonals is
            Dell's; the equal splits and the compression ratios are the twin's
            arithmetic.
          </div>
        </div>
      )}
    </>
  );
}
