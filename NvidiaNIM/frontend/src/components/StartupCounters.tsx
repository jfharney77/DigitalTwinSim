import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type {
  ContextFit,
  Fit,
  Ledger,
  StartupPhase,
  StartupState,
} from "../types";

const PHASE_LABEL: Record<StartupPhase, string> = {
  stopped: "stopped",
  proxy: "proxy up",
  detect: "detecting GPUs",
  select: "selecting a profile",
  download: "downloading the profile",
  load: "loading into GPU memory",
  ready: "ready",
  request: "serving a request",
  restart: "restarted from cache",
  rehost: "started on another host",
  unchanged: "serving the same request",
  failed: "backend stopped, never ready",
  killed: "killed by the startup probe",
  stuck: "killed again, for ever",
};

const FIT_LABEL: Record<Fit, string> = {
  compatible: "compatible",
  "low-memory": "low memory",
  incompatible: "incompatible",
};

function n(value: number): string {
  return value.toLocaleString("en-US");
}

export function StartupCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  ledger,
  contextFit,
}: {
  state: StartupState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  ledger: Ledger | null;
  // The full context length the "fits up to" line is quoted against.
  contextFit?: ContextFit | null;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>
          {state
            ? state.backendFailures !== undefined && state.phase === "load"
              ? "loading, then out of memory"
              : state.budgetSeconds !== undefined && state.phase === "select"
                ? "starting under the probe"
              : state.backendFailures !== undefined && state.phase === "restart"
                ? "restarted, same failure"
                : PHASE_LABEL[state.phase]
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>host · container starts</span>
        <span>{state ? `${state.host} · ${state.containerStarts}` : "—"}</span>
      </div>
      <div className="stat">
        <span>GPUs detected</span>
        <span>
          {state && state.gpuCount > 0
            ? `${state.gpuCount} × ${state.gpuMemoryGbEach} GB`
            : "not yet"}
        </span>
      </div>
      <div className="stat">
        <span>selected profile</span>
        <span className="hero cluster">{state?.selectedProfile || "not yet"}</span>
      </div>
      <div className="stat">
        <span>profiles compatible · in manifest</span>
        <span>
          {state && state.profiles.length > 0
            ? `${state.profilesCompatible} · ${state.profilesInManifest}`
            : `— · ${state?.profilesInManifest ?? 0}`}
        </span>
      </div>
      {state && state.profiles.length > 0 && (
        <table className="verdicts">
          <thead>
            <tr>
              <th>profile</th>
              <th>GB per GPU</th>
              <th>on this host</th>
            </tr>
          </thead>
          <tbody>
            {state.profiles.map((p) => (
              <tr key={p.description} className={p.selected ? "chosen" : ""}>
                <td>{p.description}</td>
                <td>{p.estimatedGbPerGpu}</td>
                <td>
                  {FIT_LABEL[p.fit]}
                  {p.selected
                    ? state.fallbackUsed
                      ? " · fallback, with a warning"
                      : " · selected"
                    : ""}
                  {contextFit && p.fit === "low-memory" && (
                    <span className="ctx-fit">
                      fits up to {n(p.maxContextTokens)} of{" "}
                      {n(contextFit.maxModelLen)} tokens
                    </span>
                  )}
                  {contextFit && p.fit === "compatible" && (
                    <span className="ctx-fit">
                      {n(p.concurrentAtFullContext)} at{" "}
                      {n(contextFit.maxModelLen)} tokens
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="stat">
        <span>profile files · downloaded · from cache</span>
        <span>
          {state
            ? `${state.profileFilesGb} · ${state.downloadedThisStartGb} · ${state.servedFromCacheGb} GB`
            : "0 · 0 · 0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>in this host's cache</span>
        <span>{state ? `${state.cacheGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>weights in GPU memory</span>
        <span>{state ? `${state.weightsInGpuMemoryGb} GB` : "0 GB"}</span>
      </div>
      {state?.backendFailures !== undefined && (
        <>
          <div className="stat">
            <span>estimate needed · GPU memory</span>
            <span>
              {state.estimatedGbNeeded
                ? `${state.estimatedGbNeeded} · ${state.gpuMemoryGbEach} GB (${state.memoryShortfallGb} GB short)`
                : "nothing selected"}
            </span>
          </div>
          <div className="stat">
            <span>backend starts that failed</span>
            <span>{state.backendFailures}</span>
          </div>
        </>
      )}
      {state?.budgetSeconds !== undefined && (
        <div className="stat">
          <span>attempt · seconds of the budget</span>
          <span>
            {state.attempt
              ? `${state.attempt} · ${state.attemptSeconds} of ${state.budgetSeconds} s`
              : "not started"}
          </span>
        </div>
      )}
      <div className="stat">
        <span>/v1/health/live · /v1/health/ready</span>
        <span>
          {state
            ? `${state.live ? "200" : "—"} · ${state.ready ? "200" : "not ready"}`
            : "— · —"}
        </span>
      </div>
      <div className="stat">
        <span>this step's request</span>
        <span className="cluster">
          {state && state.requestPath
            ? `POST ${state.requestPath} · ${state.requestModel}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>requests served</span>
        <span>{state ? state.requestsServed : 0}</span>
      </div>
      <div className="stat">
        <span>docker run to ready, this start</span>
        <span className="hero">
          {state && state.secondsToReady > 0 ? `${state.secondsToReady} s` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>clock</span>
        <span>{state ? `${state.clockSeconds} s` : "0 s"}</span>
      </div>
      {ledger && (
        <div className="mini runtime-sum">
          {ledger.starts.map((s, i) => (
            <span key={i}>
              Start {i + 1}, {s.host} ({s.gpus}): {s.selectedProfile},{" "}
              {s.downloadedGb} GB downloaded, {s.servedFromCacheGb} GB from
              cache, ready in {s.secondsToReady} s
              {contextFit
                ? `, holds ${n(s.concurrentAt8k)} conversations of ${n(contextFit.referenceContextTokens)} tokens`
                : ""}
              .{" "}
            </span>
          ))}
          The request sent to the two hosts differs in{" "}
          {ledger.applicationCodeChanges} of {ledger.fieldsCompared} fields.
          Without the mounted cache the restart would have fetched{" "}
          {n(ledger.bytesDownloadedOnRestartWithoutVolume)} bytes.
        </div>
      )}
      {state?.budgetSeconds !== undefined ? (
        <div className="mini" style={{ marginTop: 8 }}>
          Bytes downloaded on restart adds up what every attempt after the
          first fetched. It moves here whenever a killed container leaves the
          next one something to download. The budget is an operator's setting,
          and the gigabytes and seconds are illustrative.
        </div>
      ) : (
      <div className="mini" style={{ marginTop: 8 }}>
        Application code changes and bytes downloaded on restart read zero
        on every step. Both are computed: the first is a field-by-field
        diff of the request sent to each host, the second is the selected
        profile's files minus what the cache holds, and the test suite
        reruns the trace with a profile-specific model name and with no
        mounted cache to show each counter move. The startup order, the
        three fit classes and the endpoints are from NVIDIA's NIM for LLMs
        2.1.6 documentation. The model, its four profiles, the gigabytes,
        the seconds and the rule that the first fitting profile in manifest
        order wins are illustrative. The token figures in the table come
        from a model shape that is {contextFit?.shapeLabel ?? "illustrative"}.
      </div>
      )}
    </div>
  );
}
