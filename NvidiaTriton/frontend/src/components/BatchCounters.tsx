import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type {
  BatchPhase,
  BatchState,
  ComparisonRow,
  ModelSettings,
} from "../types";

const PHASE_LABEL: Record<BatchPhase, string> = {
  idle: "idle: nothing sent",
  load: "model loading",
  lone: "lone requests",
  stream: "stream: one per millisecond",
  backlog: "unbatched backlog",
  burst: "burst of sixteen",
  drain: "unbatched copy draining",
  done: "done: ledgers closed",
  armed: "loaded with a queue limit",
  surge: "surge: one per half millisecond",
  filling: "queue filling",
  overflow: "queue full: first rejection",
  shedding: "rejecting at the door",
  closed: "closed: rejections counted",
};

// A lab run's arrivals are the reader's, so its phase names carry no count.
const RUN_PHASE_LABEL: Partial<Record<BatchPhase, string>> = {
  lone: "lone requests answered",
  stream: "stream arriving",
  backlog: "after the stream",
  burst: "burst arriving",
  drain: "your configuration finished",
};

const n = (x: number) => x.toLocaleString("en-US");
// Microseconds shown as milliseconds, exactly.
const ms = (us: number) =>
  `${(us / 1000).toLocaleString("en-US", { maximumFractionDigits: 1 })} ms`;

export function BatchCounters({
  state,
  settings,
  comparison,
  stepIndex,
  viz,
  trace,
  stepCount,
  labRun = false,
}: {
  state: BatchState | null;
  settings: ModelSettings | null;
  comparison: ComparisonRow[];
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  // True while the trace is a reader's lab scenario, not the fixed one.
  labRun?: boolean;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>
          {state
            ? ((labRun ? RUN_PHASE_LABEL[state.phase] : undefined) ?? PHASE_LABEL[state.phase])
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>clock (illustrative)</span>
        <span>{state ? `t = ${ms(state.elapsedUs)}` : "t = 0 ms"}</span>
      </div>
      <div className="stat">
        <span>requests arrived</span>
        <span>{state ? n(state.arrived) : "0"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>at this instant</th>
            <th>batched</th>
            <th>unbatched</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>answered</td>
            <td className="cmp-ours">{state ? n(state.served) : 0}</td>
            <td>{state ? n(state.singleServed) : 0}</td>
          </tr>
          <tr>
            <td>on the GPU</td>
            <td className="cmp-ours">{state ? n(state.executing) : 0}</td>
            <td>{state ? n(state.singleExecuting) : 0}</td>
          </tr>
          <tr>
            <td>queued</td>
            <td className="cmp-ours">{state ? n(state.queued) : 0}</td>
            <td>{state ? n(state.singleQueued) : 0}</td>
          </tr>
          <tr>
            <td>{state?.queueLimit ? "rejected (queue full)" : "dropped"}</td>
            <td className="cmp-ours">{state ? n(state.requestsDropped) : 0}</td>
            <td>{state ? n(state.singleRequestsDropped) : 0}</td>
          </tr>
          <tr>
            <td>GPU time used</td>
            <td className="cmp-ours">{state ? ms(state.gpuBusyUs) : "0 ms"}</td>
            <td>{state ? ms(state.singleGpuBusyUs) : "0 ms"}</td>
          </tr>
          <tr>
            <td>slowest answer so far</td>
            <td className="cmp-ours">{state ? ms(state.maxLatencyUs) : "0 ms"}</td>
            <td>{state ? ms(state.singleMaxLatencyUs) : "0 ms"}</td>
          </tr>
        </tbody>
      </table>
      <div className="mini formula">
        The ledger, in each column: answered + on the GPU + queued +{" "}
        {state?.queueLimit ? "rejected" : "dropped"} = arrived, exactly, on
        every step.
      </div>
      {state?.queueLimit != null && (
        <div className="stat" style={{ marginTop: 10 }}>
          <span>queue limit (max_queue_size)</span>
          <span>
            {n(state.queued)} of {n(state.queueLimit)} in use
          </span>
        </div>
      )}
      <div className="stat" style={{ marginTop: 10 }}>
        <span>executions started (batched)</span>
        <span>{state ? n(state.batchesRun) : "0"}</span>
      </div>
      <div className="stat">
        <span>batch on the GPU now</span>
        <span>
          {state && state.batchOnGpu > 0
            ? `${state.batchOnGpu} of ${settings?.maxBatchSize ?? 8}`
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>longest batcher hold</span>
        <span>
          {state ? ms(state.maxBatcherHoldUs) : "0 ms"}
          {settings ? ` (limit ${ms(settings.maxQueueDelayUs)})` : ""}
        </span>
      </div>
      <div className="stat">
        <span>longest wait in the queue</span>
        <span>{state ? ms(state.maxQueueWaitUs) : "0 ms"}</span>
      </div>
      {comparison.length > 0 && (
        <table className="cmp-table">
          <thead>
            <tr>
              <th>whole sequence</th>
              <th>runs</th>
              <th>GPU</th>
              <th>lone</th>
              <th>stream /s</th>
            </tr>
          </thead>
          <tbody>
            {comparison.map((row) => (
              <tr
                key={row.id}
                className={row.id === "dynamic" ? "cmp-live" : undefined}
                title={`${row.setting}. Slowest stream answer ${ms(
                  row.streamMaxLatencyUs,
                )}, slowest burst answer ${ms(row.burstMaxLatencyUs)}.`}
              >
                <td>{row.name}</td>
                <td>{n(row.executions)}</td>
                <td>{ms(row.gpuBusyUs)}</td>
                <td>{ms(row.loneLatencyUs)}</td>
                <td>{n(row.streamThroughputPerS)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is read off the per-request records of one small
        scheduler, not typed in. Per request, latency = queue wait +
        execution time of its batch. The cost model (
        {settings ? ms(settings.execBaseUs) : "2 ms"} per execution plus{" "}
        {settings ? ms(settings.execPerItemUs) : "0.5 ms"} per request) and
        the arrival times are illustrative; the batcher's rules are the ones
        in Triton's documentation.
        {comparison.length > 0
          ? " The middle row of the lower table is Triton's default delay of 0."
          : ""}
      </div>
    </div>
  );
}
