import type { SpecInfo, SpecPass } from "../types";

// DCI-045: what the draft bought. Measured acceptance beside the closed
// form's prediction, cycles per token against plain decode, the speedup the
// closed form gives at every draft length, and the pass under the cursor as
// a row of kept and rejected guesses. Every number is from the response.

export function SpecPanel({
  spec,
  passes,
  pass,
}: {
  spec: SpecInfo;
  passes: SpecPass[];
  pass: number;
}) {
  const cur = passes[pass] ?? null;
  const top = Math.max(...spec.byK.map((r) => r.speedup), 1);
  return (
    <div className="an-panel spec-panel" data-alpha={spec.measuredAlpha} data-best-k={spec.bestK}>
      <h2>Speculative decoding</h2>
      {cur && (
        <div className="spec-pass" aria-label={`pass ${pass + 1}: ${cur.accepted} of ${spec.k} guesses kept`}>
          <span className="spec-pass-label">pass {pass + 1}</span>
          {cur.proposed.map((tok, i) => {
            const tested = i < cur.ratio.length;
            const kept = i < cur.accepted;
            const cls = kept ? "kept" : tested ? "rejected" : "untested";
            return (
              <span key={i} className={`spec-tok ${cls}`} title={tested ? `accepted with probability ${cur.ratio[i].toFixed(2)}` : "never tested: an earlier guess was rejected"}>
                {kept ? "✓" : tested ? "✗" : "·"} t{tok}
              </span>
            );
          })}
          <span className="spec-tok bonus" title="the target's own token">+ t{cur.emitted[cur.emitted.length - 1]}</span>
        </div>
      )}
      <div className="stat spec-alpha">
        <span>guesses accepted (α)</span>
        <span>
          {spec.accepted} of {spec.evaluated} tested · {spec.measuredAlpha.toFixed(2)}
        </span>
      </div>
      <div className="stat spec-tpp" data-measured={spec.tokensPerPass} data-expected={spec.expectedTokensPerPass}>
        <span>tokens per pass</span>
        <span>
          {spec.tokensPerPass.toFixed(2)} (closed form {spec.expectedTokensPerPass.toFixed(2)})
        </span>
      </div>
      <div className="stat">
        <span>cycles per token</span>
        <span>
          {spec.cyclesPerToken.toFixed(0)} against {spec.plainCyclesPerToken.toFixed(0)} plain
        </span>
      </div>
      <div className="stat spec-speedup" data-speedup={spec.speedupVsPlainDecode}>
        <span>speedup against plain decode</span>
        <span>×{spec.speedupVsPlainDecode.toFixed(2)}</span>
      </div>
      <p className="mini">
        Closed form at the measured α, by draft length (best k = {spec.bestK}):
      </p>
      <div className="spec-bars" role="list">
        {spec.byK.map((r) => (
          <div
            key={r.k}
            role="listitem"
            className={`spec-bar-row${r.k === spec.k ? " now" : ""}${r.k === spec.bestK ? " best" : ""}`}
            data-k={r.k}
            data-speedup={r.speedup}
          >
            <span className="spec-bar-k">k = {r.k}</span>
            <span className="spec-bar-track">
              <span className="spec-bar" style={{ width: `${(100 * r.speedup) / top}%` }} />
            </span>
            <span className="spec-bar-v">×{r.speedup.toFixed(2)}</span>
          </div>
        ))}
      </div>
      <p className="mini">
        The closed form assumes each guess is accepted independently with
        probability α; v(k), the verification pass in plain decode steps,
        comes from the engine's cost of that pass on this die. The draft is a
        perturbed copy of the target, a kinder draft than a real smaller
        model, and its cost of {spec.draftCost} plain steps per token is
        illustrative. Over {spec.passes} passes α is a small sample.
      </p>
    </div>
  );
}
