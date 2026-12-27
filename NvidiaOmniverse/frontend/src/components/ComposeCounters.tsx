import { TraceHeroCounters } from "@twinsim/twin-ui";
import { fmtSpeed } from "../speed";
import { ARC_LABEL, FILE_NAME, sourceLine } from "../arcs";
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
  "one-robot": "one robot, one local limit",
  "second-robot": "second robot referenced",
  class: "robot inherits an empty class",
  safety: "class rule on the stage",
  "mute-safety": "class rule muted",
  default: "gripper specializes a default",
  strip: "asset value removed",
};

const OWNER_NAME: Record<string, string> = {
  "tool-cad": "CAD tool",
  "tool-layout": "layout tool",
  "tool-sim": "simulation tool",
  "tool-review": "reviewer",
  "tool-safety": "safety officer",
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
        {!state?.robots && (
          <div className="stat">
            <span>composed speed limit</span>
            <span className="composed-value">
              {speed}
              {from}
            </span>
          </div>
        )}
        {state?.robots?.map((r) => (
          <div className="stat" key={r.prim}>
            <span>{r.name} speed limit</span>
            <span className="robot-speed">
              {r.maxSpeed === null ? "—" : `${fmtSpeed(r.maxSpeed)} m/s`} ·{" "}
              {sourceLine(r.speedLayer, r.speedArc)}
            </span>
          </div>
        ))}
        {state?.robots && (
          <>
            <div className="stat">
              <span>class rule on {state.classPath}</span>
              <span className="class-rule">
                {state.classRule == null
                  ? state.classInherited
                    ? "no opinion yet"
                    : "class not declared"
                  : `${fmtSpeed(state.classRule)} m/s${
                      state.classRuleMuted ? " · muted" : ""
                    }`}
              </span>
            </div>
            <div className="stat">
              <span>robots the rule reaches</span>
              <span className="rule-reach">
                {state.classRuleReaches}, wins on {state.classRuleWinsOn}
              </span>
            </div>
            {state.robots.map((r) => (
              <div className="stat" key={`grip-${r.prim}`}>
                <span>{r.name} grip force</span>
                <span className="robot-grip">
                  {r.gripForce === null ? "—" : r.gripForce.toFixed(0)} ·{" "}
                  {sourceLine(r.gripLayer, r.gripArc)}
                </span>
              </div>
            ))}
            <div className="stat">
              <span>default on {state.defaultPath}</span>
              <span className="default-reach">
                {state.defaultValue == null
                  ? "not declared"
                  : `${state.defaultValue.toFixed(0)} · reaches ${state.defaultReaches}, wins on ${state.defaultWinsOn}`}
              </span>
            </div>
            <div className="stat">
              <span>robots changed at this step</span>
              <span>{state.robotsChanged}</span>
            </div>
            <div className="stat">
              <span>prims on the stage</span>
              <span>{state.primsOnStage}</span>
            </div>
          </>
        )}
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
        {state?.opinionsWinning !== undefined && (
          <div className="stat">
            <span>values on the stage</span>
            <span>{state.valuesResolved}</span>
          </div>
        )}
        <div className="stat">
          <span>
            {state?.opinionsWinning !== undefined ? "winning" : "resolved"} +
            shadowed + ignored
            {state?.opinionsUnselected !== undefined
              ? " + unselected + unloaded"
              : ""}
          </span>
          <span>
            {state
              ? `${state.opinionsWinning ?? state.valuesResolved} + ${state.opinionsShadowed} + ${state.opinionsIgnored}${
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

      {state?.robots && (
        <div className="an-panel">
          <h2>Opinions on each robot</h2>
          {state.robots.map((r) => (
            <div key={r.prim} className="robot-opinions">
              <div className="mini robot-opinions-name">{r.prim}, speed limit</div>
              {r.speedOpinions.map((o) => (
                <div className="stat" key={`${o.layer}-${o.path}`}>
                  <span>
                    {FILE_NAME[o.layer]} · {o.path} · {ARC_LABEL[o.arc]}
                  </span>
                  <span>
                    {fmtSpeed(o.value)} {o.wins ? "· wins" : "· shadowed"}
                  </span>
                </div>
              ))}
              <div className="mini robot-opinions-name">{r.prim}/Gripper, grip force</div>
              {r.gripOpinions.map((o) => (
                <div className="stat" key={`${o.layer}-${o.path}`}>
                  <span>
                    {FILE_NAME[o.layer]} · {o.path} · {ARC_LABEL[o.arc]}
                  </span>
                  <span>
                    {o.value.toFixed(0)} {o.wins ? "· wins" : "· shadowed"}
                  </span>
                </div>
              ))}
            </div>
          ))}
          <div className="mini" style={{ marginTop: 8 }}>
            Strongest first, in the order OpenUSD ranks them: local, inherited,
            variant, reference, payload, specialized. The path is where the
            opinion is written in its own file. An inherited or specialized
            opinion is written on the class, not on the robot.
          </div>
        </div>
      )}

      {!state?.robots && (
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
      )}

      <div className="an-panel">
        <h2>File ledger</h2>
        {state && state.files.length > 0 ? (
          state.files.map((f) => (
            <div className="stat ledger-row" key={f.layer}>
              <span>
                {f.file} · {OWNER_NAME[f.owner] ?? f.owner}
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
