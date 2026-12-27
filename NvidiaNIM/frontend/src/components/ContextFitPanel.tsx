import type { ContextFit, Fit } from "../types";

const FIT_LABEL: Record<Fit, string> = {
  compatible: "compatible",
  "low-memory": "low memory",
  incompatible: "incompatible",
};

function n(value: number): string {
  return value.toLocaleString("en-US");
}

// The Explain entry for "fits only with a shorter context": the formula,
// the numbers it multiplies and the worked rows for the host on screen.
// Every figure is read from the API response; nothing is computed here.
export function ContextFitPanel({
  fit,
  host,
}: {
  fit: ContextFit;
  host: string | null;
}) {
  const onHost = fit.rows.filter((r) => r.host === host);
  const rows = onHost.length > 0 ? onHost : fit.rows;
  return (
    <section className="an-panel context-fit" aria-labelledby="context-fit-title">
      <h2 id="context-fit-title">{fit.title}</h2>
      <p className="an-desc">
        Model shape: {fit.shapeLabel}.
      </p>
      <p className="an-desc ctx-formula">{fit.formula}</p>
      <div className="stat">
        <span>layers</span>
        <span>{n(fit.layers)}</span>
      </div>
      <div className="stat">
        <span>KV heads per layer</span>
        <span>{n(fit.kvHeads)}</span>
      </div>
      <div className="stat">
        <span>head dimension</span>
        <span>{n(fit.headDim)}</span>
      </div>
      <div className="stat">
        <span>vectors per head (key, value)</span>
        <span>{n(fit.vectorsPerHead)}</span>
      </div>
      <div className="stat">
        <span>bytes per element ({fit.kvDtype})</span>
        <span>{n(fit.bytesPerKvElement)}</span>
      </div>
      <p className="an-desc ctx-formula">{fit.worked}</p>
      <div className="stat">
        <span>full context</span>
        <span>{n(fit.maxModelLen)} tokens</span>
      </div>
      <div className="stat">
        <span>KV cache at full context</span>
        <span>
          {n(fit.fullContextKvBytes)} bytes ({fit.fullContextKvGb} GB in the
          estimate)
        </span>
      </div>
      <div className="stat">
        <span>cache block</span>
        <span>
          {n(fit.kvBlockTokens)} tokens · {n(fit.bytesPerBlock)} bytes
        </span>
      </div>
      <ul className="ctx-rows">
        {rows.map((r) => (
          <li key={`${r.host}-${r.profile}`}>
            <span className="ctx-row-head">
              {r.host} ({r.gpus}) · {r.profile} · {FIT_LABEL[r.fit]}
              {r.selected ? " · selected" : ""}
            </span>
            <span className="ctx-row-body">
              {r.fit === "incompatible"
                ? "weights do not fit"
                : `${n(r.kvFreeGb)} GB free for the cache · up to ${n(r.maxContextTokens)} tokens · ${n(r.concurrentAtFullContext)} at ${n(fit.maxModelLen)} · ${n(r.concurrentAt8k)} at ${n(fit.referenceContextTokens)}`}
            </span>
          </li>
        ))}
      </ul>
      <p className="an-desc">{fit.explanation}</p>
      <p className="an-desc">{fit.blockBasis}</p>
      <p className="an-desc">{fit.notModelled}</p>
      <div className="an-sources">
        {fit.sources.map((src) => (
          <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
            {src.label} ↗
          </a>
        ))}
      </div>
    </section>
  );
}
