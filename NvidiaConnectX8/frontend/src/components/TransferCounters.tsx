import type { PathModel, TransferPhase, TransferState } from "../types";

const PHASE_LABEL: Record<TransferPhase, string> = {
  idle: "idle — nothing set up",
  open: "kernel creating the queue pair",
  register: "kernel pinning and registering memory",
  connect: "kernel connecting the queue pair",
  armed: "armed — the kernel's last call is made",
  transfer: "transfer — GPU memory to GPU memory",
  complete: "completions read in user space",
  reuse: "second tensor — no setup",
  teardown: "kernel unpinning and freeing",
};

const QP_LABEL: Record<TransferState["queuePairState"], string> = {
  none: "none",
  reset: "RESET",
  init: "INIT",
  rtr: "ready to receive",
  rts: "ready to send",
};

function fmtMs(ms: number): string {
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${ms} ms`;
}

export function TransferCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: TransferState | null;
  arithmetic: PathModel | null;
  stepIndex: number;
  stepCount: number;
}) {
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
        <span>host-memory copies per byte</span>
        <span>{state ? state.hostMemoryCopies : 0}</span>
      </div>
      <div className="stat">
        <span>kernel crossings per message</span>
        <span>{state ? state.kernelCrossingsPerMessage : 0}</span>
      </div>
      <div className="stat">
        <span>control-path kernel calls so far</span>
        <span>{state ? state.controlPathKernelCalls : 0}</span>
      </div>
      <div className="stat">
        <span>queue pair</span>
        <span>{state ? QP_LABEL[state.queuePairState] : "none"}</span>
      </div>
      <div className="stat">
        <span>GPU memory pinned, per server</span>
        <span>{state ? `${state.pinnedGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>delivered to the far GPU</span>
        <span>
          {state
            ? `${state.payloadDeliveredGb} GB · ${state.messagesCompleted} messages`
            : "0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>payload on the link</span>
        <span>{state ? `${state.linkGbps} Gb/s` : "0 Gb/s"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtMs(state.elapsedMs) : "0 ms"}</span>
      </div>
      <h2 style={{ marginTop: 14 }}>The same transfer over a TCP socket</h2>
      <div className="stat">
        <span>host-memory copies per byte</span>
        <span>{arithmetic ? arithmetic.socketHostMemoryCopies : "—"}</span>
      </div>
      <div className="stat">
        <span>kernel crossings per message</span>
        <span>
          {arithmetic ? arithmetic.socketKernelCrossingsPerMessage : "—"}
        </span>
      </div>
      <div className="stat">
        <span>written into host memory so far</span>
        <span>{state ? `${state.cfHostBytesWrittenGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>system calls so far</span>
        <span>{state ? state.cfKernelCrossings : 0}</span>
      </div>
      {arithmetic && (
        <div className="stat">
          <span>{arithmetic.tensorGb} GB, first byte to last</span>
          <span>
            {fmtMs(arithmetic.socketTransferMs)} against{" "}
            {fmtMs(arithmetic.setupMs + arithmetic.transferMs)} with setup
          </span>
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The two counters at the top are the numbers this arrangement exists
        to keep at zero, and they are counted from the route drawn on the
        map. The socket figures are counted the same way from the dashed
        route, for plain send and recv. The kernel's own work is the
        control-path counter: it rises during setup and teardown and holds
        still while data moves. The 800 Gb/s link rate is NVIDIA's figure;
        the tensor size, message size, timings and the host copy rate are
        illustrative.
      </div>
    </div>
  );
}
