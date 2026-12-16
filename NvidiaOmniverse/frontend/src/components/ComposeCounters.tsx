import { TraceHeroCounters } from "@twinsim/twin-ui";
import { fmtSpeed } from "../speed";
import type { Viz } from "@twinsim/twin-ui";
import type { ComposePhase, ComposeState } from "../types";

const PHASE_LABEL: Record<ComposePhase, string> = {
  empty: "no files yet",
  asset: "robot exported to USD",
  root: "root layer authored",
  reference: "robot referenced and placed",
  simulate: "simulation layer on the stage",
  override: "override written, not listed",
  resolve: "override listed, stage recomposed",
  mute: "override muted",
  update: "asset re-exported beneath",
  composed: "four files, stage composed",
  missing: "referenced file missing",
  reads: "stage read without it",
  restored: "file restored by its owner",
  stock: "two modes and a payload",
  select: "collaborative selected",
  unmask: "review and simulation muted",
  variant: "speed only inside the variants",
  unload: "payload unloaded",
  deselect: "selection muted",
  flatten: "stage flattened to one file",
};

const FILE_NAME: Record<string, string> = {
  "layer-root": "cell.usda",
  "layer-review": "review.usda",
  "layer-sim": "sim.usda",
  "layer-layout": "layout.usda",
  "layer-asset": "robot.usd",
  "layer-geom": "robot_geom.usdc",
  "layer-flat": "cell_flat.usda",
};

const OWNER_NAME: Record<string, string> = {
  "tool-cad": "CAD tool",
  "tool-layout": "layout tool",
  "tool-sim": "simulation tool",
  "tool-review": "reviewer",
};

export function ComposeCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
}: {
  state: ComposeState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
}) {
  const speed =
    state && state.composedMaxSpeed !== null
      ? `${fmtSpeed(state.composedMaxSpeed)} m/s`
      : "—";
  const from =
    state && state.winningLayer ? ` from ${FILE_NAME[state.winningLayer]}` : "";
  return (
    <>
      <div className="an-panel">
        <h2>Stage</h2>
        <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
        <div className="stat">
          <span>phase</span>
          <span className="phase-name">
            {state ? PHASE_LABEL[state.phase] : "—"}
          </span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>composed speed limit</span>
          <span className="composed-value">
            {speed}
            {from}
          </span>
        </div>
        {state?.unresolvedReferences !== undefined && (
          <>
            <div className="stat">
              <span>unresolved references</span>
              <span className={state.unresolvedReferences ? "cf-bad" : ""}>
                {state.unresolvedReferences}
                {state.missingFiles && state.missingFiles.length > 0
                  ? ` (${state.missingFiles.map((id) => FILE_NAME[id] ?? id).join(", ")})`
                  : ""}
              </span>
            </div>
            <div className="stat">
              <span>prims on the stage</span>
              <span>{state.primsOnStage}</span>
            </div>
          </>
        )}
        {state?.variantSets?.map((v) => (
          <div className="stat" key={v.name}>
            <span>{v.name} selection</span>
            <span className="variant-selection">
              {v.selection ?? "none"}
              {v.selectedBy ? ` from ${FILE_NAME[v.selectedBy]}` : ""}
            </span>
          </div>
        ))}
        {state?.payloadLoaded !== undefined && (
          <>
            <div className="stat">
              <span>{state.payloadFile}</span>
              <span>{state.payloadLoaded ? "loaded" : "not loaded"}</span>
            </div>
            <div className="stat">
              <span>prims on the stage</span>
              <span>{state.primsOnStage}</span>
            </div>
          </>
        )}
        <div className="stat">
          <span>composed mass</span>
          <span>
            {state && state.composedMassKg !== null
              ? `${state.composedMassKg.toFixed(0)} kg`
              : "—"}
          </span>
        </div>
        {state?.opinionsDiscarded !== undefined && (
          <>
            <div className="stat">
              <span>flat file speed limit</span>
              <span className="flat-speed">
                {state.flatMaxSpeed == null
                  ? "not written yet"
                  : `${fmtSpeed(state.flatMaxSpeed)} m/s`}
              </span>
            </div>
            <div className="stat">
              <span>flat file mass</span>
              <span className="flat-mass">
                {state.flatMassKg == null
                  ? "not written yet"
                  : `${state.flatMassKg.toFixed(0)} kg`}
              </span>
            </div>
            <div className="stat">
              <span>opinions discarded by flattening</span>
              <span className={state.opinionsDiscarded ? "cf-bad" : ""}>
                {state.opinionsDiscarded}
              </span>
            </div>
          </>
        )}
        <div className="stat">
          <span>files changed by their owner</span>
          <span>{state ? state.editsByOwner : 0}</span>
        </div>
        <div className="stat">
          <span>exports into USD</span>
          <span>{state ? state.exportsToUsd : 0}</span>
        </div>
        <div className="stat">
          <span>opinions authored</span>
          <span>{state ? state.opinionsAuthored : 0}</span>
        </div>
        <div className="stat">
          <span>
            resolved + shadowed + ignored
            {state?.opinionsUnselected !== undefined
              ? " + unselected + unloaded"
              : ""}
          </span>
          <span>
            {state
              ? `${state.valuesResolved} + ${state.opinionsShadowed} + ${state.opinionsIgnored}${
                  state.opinionsUnselected !== undefined
                    ? ` + ${state.opinionsUnselected} + ${state.opinionsUnloaded}`
                    : ""
                }`
              : "0 + 0 + 0"}
          </span>
        </div>
        <div className="stat">
          <span>layer sites consulted</span>
          <span>{state ? state.opinionsConsidered : 0}</span>
        </div>
        <div className="stat">
          <span>stage ends (illustrative)</span>
          <span>{state ? `t+${state.elapsedMinutes}m` : "t+0m"}</span>
        </div>
      </div>

      <div className="an-panel">
        <h2>Opinions on the speed limit</h2>
        {state && state.opinions.length > 0 ? (
          state.opinions.map((o) => (
            <div className="stat" key={`${o.layer}-${o.arc}`}>
              <span>
                {FILE_NAME[o.layer]} · {o.arc}
              </span>
              <span>
                {fmtSpeed(o.value)} {o.wins ? "· wins" : "· shadowed"}
              </span>
            </div>
          ))
        ) : (
          <div className="mini">No layer on the stage has one yet.</div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          Strongest first. The stage reads the top row. Every other row is
          still written in its file.
        </div>
      </div>

      <div className="an-panel">
        <h2>File ledger</h2>
        {state && state.files.length > 0 ? (
          state.files.map((f) => (
            <div className="stat ledger-row" key={f.layer}>
              <span>
                {f.file} · {OWNER_NAME[f.owner]}
              </span>
              <span className="digest">
                {f.digest}
                {f.changed ? " · written" : ""}
                {f.muted ? " · muted" : ""}
              </span>
            </div>
          ))
        ) : (
          <div className="mini">Nothing on disk yet.</div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          Each digest is the first twelve characters of a SHA-256 over the
          file's content, computed by the backend. Step through the override
          and watch sim.usda and robot.usd: their digests do not move. A row
          marked written changed at this step, and the writer was always the
          owner named beside it. The one export into USD is the CAD tool's,
          on the way in; it is counted, and it is the only conversion. Values
          and timings are illustrative.
        </div>
      </div>
    </>
  );
}
