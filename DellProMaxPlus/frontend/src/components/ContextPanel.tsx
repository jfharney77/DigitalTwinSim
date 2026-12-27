import type { CacheMode, ContextMode, ContextResponse } from "../types";

// DCI-164: how much context fits beside the weights. Every number is read
// from GET /api/context; the controls only pick which row to show.

export interface ContextChoice {
  tokens: number;
  cacheMode: CacheMode;
  kvBits: number;
  npu1Layers: number;
}

export function choiceFrom(c: ContextResponse): ContextChoice {
  return {
    tokens: c.defaultTokens,
    cacheMode: c.defaultCacheMode,
    kvBits: c.defaultKvBits,
    npu1Layers: c.defaultNpu1Layers,
  };
}

export function contextMode(
  data: ContextResponse,
  choice: ContextChoice,
): ContextMode | undefined {
  return data.modes.find(
    (m) =>
      m.cacheMode === choice.cacheMode &&
      m.kvBits === choice.kvBits &&
      m.npu1Layers === choice.npu1Layers,
  );
}

const n = (v: number) => v.toLocaleString("en-US");
const BANK_NAME: Record<string, string> = { "npu-1": "NPU 1", "npu-2": "NPU 2" };

export function ContextPanel({
  data,
  choice,
  onChoice,
}: {
  data: ContextResponse;
  choice: ContextChoice;
  onChoice: (c: ContextChoice) => void;
}) {
  const row = data.cases.find(
    (c) =>
      c.contextTokens === choice.tokens &&
      c.cacheMode === choice.cacheMode &&
      c.kvBits === choice.kvBits &&
      c.npu1Layers === choice.npu1Layers,
  );
  const mode = contextMode(data, choice);
  if (!row || !mode) return null;
  const set = (part: Partial<ContextChoice>) => onChoice({ ...choice, ...part });
  return (
    <section className="an-panel context-panel">
      <h2>{data.title}</h2>
      <p className="mini">{data.intro}</p>
      <label className="field">
        Context length
        <select
          aria-label="Context length"
          value={choice.tokens}
          onChange={(e) => set({ tokens: Number(e.target.value) })}
        >
          {data.contextLengths.map((t) => (
            <option key={t} value={t}>
              {n(t)} tokens
            </option>
          ))}
        </select>
      </label>
      <fieldset className="context-toggle">
        <legend>Cache kept by each layer</legend>
        {(
          [
            ["full", "Full, every layer"],
            ["chunked", "Chunked, 36 layers stop at 8,192"],
          ] as const
        ).map(([value, label]) => (
          <label key={value}>
            <input
              type="radio"
              name="context-cache"
              checked={choice.cacheMode === value}
              onChange={() => set({ cacheMode: value })}
            />
            {label}
          </label>
        ))}
      </fieldset>
      <fieldset className="context-toggle">
        <legend>Cache precision</legend>
        {[16, 8].map((bits) => (
          <label key={bits}>
            <input
              type="radio"
              name="context-bits"
              checked={choice.kvBits === bits}
              onChange={() => set({ kvBits: bits })}
            />
            {bits}-bit
          </label>
        ))}
      </fieldset>
      <label className="field">
        Layers on each NPU
        <select
          aria-label="Layer split"
          value={choice.npu1Layers}
          onChange={(e) => set({ npu1Layers: Number(e.target.value) })}
        >
          {data.npu1LayerChoices.map((l) => (
            <option key={l} value={l}>
              {l} and {48 - l}
            </option>
          ))}
        </select>
      </label>
      {!row.fits && (
        <p className="context-refusal" role="status">
          {row.message}
        </p>
      )}
      <div className="stat">
        <span>KV cache</span>
        <span className="context-kv">{row.kvGb} GB</span>
      </div>
      <div className="stat">
        <span>headroom left of {data.headroomGb} GB</span>
        <span className="context-left">{row.headroomLeftGb} GB</span>
      </div>
      <div className="stat">
        <span>decode at this context</span>
        <span className="context-rate">
          {row.tokensPerSecond === null ? "—" : `${row.tokensPerSecond} tok/s`}
        </span>
      </div>
      {row.banks.map((b) => (
        <div className="stat" key={b.regionId}>
          <span>
            {BANK_NAME[b.regionId]}: {b.weightsGb} GB weights, {b.kvGb} GB cache
          </span>
          <span>
            {b.fits
              ? `${b.headroomGb} GB free`
              : `over by ${Math.abs(b.headroomGb)} GB`}
          </span>
        </div>
      ))}
      <div className="stat">
        <span>longest context that fits</span>
        <span className="context-max">{n(mode.maxTokens)} tokens</span>
      </div>
      <div className="stat">
        <span>with {data.reserveGb} GB kept for the runtime</span>
        <span>{n(mode.maxTokensWithReserve)} tokens</span>
      </div>
      {mode.firstBankToFill && (
        <p className="mini">
          {BANK_NAME[mode.firstBankToFill]} fills first and sets the limit.
        </p>
      )}
      {row.fits && row.message && <p className="mini">{row.message}</p>}
      <p className="mini">{data.notes}</p>
    </section>
  );
}
