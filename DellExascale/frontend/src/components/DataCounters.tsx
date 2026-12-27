import type { DataPhase, DataState } from "../types";

const PHASE_LABEL: Record<DataPhase, string> = {
  idle: "idle — no job attached",
  mount: "client mounting",
  layout: "fetching layout",
  stripe: "parallel read fanning out",
  feed: "GPUs saturated",
  checkpoint: "checkpoint burst",
  tier: "tiering to object",
  steady: "training loop",
};

function tbps(gbps: number): string {
  return gbps >= 1000 ? `${Math.round(gbps / 100) / 10} Tb/s` : `${gbps} Gb/s`;
}

// The division behind the checkpoint's duration, shown on that step only.
function CheckpointSum({ state }: { state: DataState }) {
  const { checkpointTb: tb, checkpointSeconds, checkpointCompareGbps } = state;
  if (tb === null || checkpointSeconds === null || checkpointCompareGbps === null) {
    return null;
  }
  const tbPerS = (gbps: number) => gbps / 8000;
  const seconds = (gbps: number) => tb / tbPerS(gbps);
  const fmt = (n: number) => `${Math.round(n * 10) / 10}`;
  const allowance = checkpointSeconds - Math.ceil(seconds(state.throughputGbps));
  return (
    <div className="ckpt-sum">
      <div className="stat">
        <span>storage write</span>
        <span>
          {fmt(tb)} TB / {fmt(tbPerS(state.throughputGbps))} TB/s ={" "}
          {fmt(seconds(state.throughputGbps))} s
        </span>
      </div>
      <div className="stat">
        <span>same state, narrow path</span>
        <span>
          {fmt(tb)} TB / {fmt(tbPerS(checkpointCompareGbps))} TB/s ={" "}
          {fmt(seconds(checkpointCompareGbps))} s
        </span>
      </div>
      <div className="mini">
        This step lasts {checkpointSeconds} s: the write rounded up to whole
        seconds, plus {allowance} s to pause the job and commit. Estimates:
        a trillion parameters at 12 bytes each with optimizer state, and the write
        rate. The narrow path is a comparison, not a product. Gathering state
        from the GPUs is not counted and often takes longer.
      </div>
    </div>
  );
}

export function DataCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: DataState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const mdsInPath =
    state !== null && state.activeRegions.includes("metadata");
  return (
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
        <span>throughput</span>
        <span>{state ? tbps(state.throughputGbps) : "0 Gb/s"}</span>
      </div>
      <div className="stat">
        <span>servers streaming</span>
        <span>{state ? `${state.dataServersStreaming} / 4` : "0 / 4"}</span>
      </div>
      <div className="stat">
        <span>layout held</span>
        <span>{state ? (state.layoutHeld ? "yes" : "no") : "—"}</span>
      </div>
      <div className="stat">
        <span>metadata in path</span>
        <span>{state
            ? mdsInPath
              ? "yes"
              : state.layoutHeld
                ? "no — bypassed"
                : "no"
            : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      {state && <CheckpointSum state={state} />}
      <div className="mini" style={{ marginTop: 8 }}>
        Watch two rows together. Once the client holds a layout, the
        metadata server drops out of the path and stays out — and throughput
        is the sum of the servers streaming, not one controller's ceiling.
        That is what makes this a parallel file system. Values are typical,
        meant to show shape and order of magnitude.
      </div>
    </div>
  );
}
