import type { CacheMode, ProbeReadout } from "../types";

const SHOWN_ATTEMPTS = 6;

// The calculator for the probe-too-short scenario: the two settings, both
// hosts against the budget they give, and host B's attempts. Every number is
// read from the API response; the backend does the arithmetic.
export function ProbePanel({
  probe,
  threshold,
  cache,
  onThreshold,
  onCache,
}: {
  probe: ProbeReadout;
  threshold: number;
  cache: CacheMode;
  onThreshold: (n: number) => void;
  onCache: (c: CacheMode) => void;
}) {
  const hostB = probe.hosts[probe.hosts.length - 1];
  const operator = probe.defaults[0];
  const hidden = hostB.attempts.length - SHOWN_ATTEMPTS;
  return (
    <section className="an-panel probe-panel" aria-labelledby="probe-title">
      <h2 id="probe-title">Startup probe</h2>
      <label className="field">
        failureThreshold: {threshold} (periodSeconds {probe.periodSeconds})
        <input
          type="range"
          min={1}
          max={probe.maxFailureThreshold}
          value={threshold}
          onChange={(e) => onThreshold(Number(e.target.value))}
        />
      </label>
      <div className="stat">
        <span>time allowed to become ready</span>
        <span className="probe-budget">{probe.budgetSeconds} s</span>
      </div>
      <div className="btnrow">
        <button onClick={() => onThreshold(probe.scenarioFailureThreshold)}>
          Short probe ({probe.scenarioFailureThreshold})
        </button>
        <button onClick={() => onThreshold(operator.failureThreshold)}>
          NIM Operator default ({operator.failureThreshold})
        </button>
      </div>
      <label className="field" style={{ marginTop: 10 }}>
        Cache
        <select value={cache} onChange={(e) => onCache(e.target.value as CacheMode)}>
          {probe.cacheOptions.map((o) => (
            <option key={o.id} value={o.id}>
              {o.label}
            </option>
          ))}
        </select>
      </label>
      <ul className="ctx-rows probe-hosts">
        {probe.hosts.map((h) => (
          <li key={h.host}>
            <strong>
              {h.host}:{" "}
              {h.readyOnAttempt > 0 ? `ready on attempt ${h.readyOnAttempt}` : "never ready"}
            </strong>
            <br />
            cold start {h.coldSeconds} s, minimum threshold {h.minimumThreshold}
            <br />
            warm start {h.warmSeconds} s, minimum threshold {h.minimumThresholdWarm}
          </li>
        ))}
      </ul>
      <ul className="ctx-rows probe-attempts">
        {hostB.attempts.slice(0, SHOWN_ATTEMPTS).map((a) => (
          <li key={a.number}>
            {hostB.host}, attempt {a.number}: {a.downloadedGb} GB fetched,{" "}
            {a.fromCacheGb} GB from cache,{" "}
            {a.ready ? `ready at ${a.seconds} s` : `killed at ${a.seconds} s`}
          </li>
        ))}
        {hidden > 0 && <li>and {hidden} more attempts</li>}
        {hostB.readyOnAttempt === 0 && <li>Every later attempt repeats the last one.</li>}
      </ul>
      {probe.defaults.map((d) => (
        <p key={d.source} className="an-desc">
          {d.source} default: {d.failureThreshold} failures at {d.periodSeconds} s, {d.budgetSeconds} s
          {d.initialDelaySeconds === null ? "" : ` after a ${d.initialDelaySeconds} s initial delay`}.
        </p>
      ))}
      <p className="an-desc">
        Thresholds are {probe.periodSeconds} s periods with no initial delay, and rest on this
        twin's illustrative link speed, file sizes and load rate.
      </p>
    </section>
  );
}
