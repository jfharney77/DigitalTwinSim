import type { MatmulResult, MatmulState } from "../types";

// "3.1 x 10^-7", matching the backend's wording.
export function sci(x: number): string {
  if (x === 0) return "0";
  const exp = Math.floor(Math.log10(x));
  const m = x / 10 ** exp;
  return `${m.toFixed(1)} x 10^${exp}`;
}

// One input's significand as FP32 holds it and as TF32 rounds it: the kept
// bits, then the dropped ones struck through.
export function BitsRow({ r }: { r: MatmulResult }) {
  const ex = r.example;
  return (
    <div className="bits" aria-label={`FP32 ${ex.fp32}, TF32 ${ex.tf32}`}>
      <div>
        <span className="bits-name">FP32</span>
        <code>
          {ex.fp32.slice(0, 12)}
          <span className="bits-dropped">{ex.dropped}</span>
        </code>
      </div>
      <div>
        <span className="bits-name">TF32</span>
        <code>{ex.tf32}</code>
      </div>
      <div className="mini">
        {ex.value.toFixed(7)} = significand x 2^{ex.exponent}; TF32 keeps 11 significant bits and drops 13.
      </div>
    </div>
  );
}

// The two paths side by side: error against the exact answer, time at peak.
export function ResultBody({ r }: { r: MatmulResult }) {
  return (
    <>
      <table className="cells paths">
        <thead>
          <tr>
            <th scope="col">Path</th>
            <th scope="col">Bits kept</th>
            <th scope="col">Peak</th>
            <th scope="col">Time at peak</th>
            <th scope="col">Error</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>FP32 cores</td>
            <td>24</td>
            <td>19.5 TFLOPS</td>
            <td>{r.fp32Ms.toLocaleString("en-US")} ms</td>
            <td className="err-fp32">{sci(r.fp32Error)}</td>
          </tr>
          <tr>
            <td>TF32 Tensor Cores</td>
            <td>11</td>
            <td>156 TFLOPS</td>
            <td>{r.tf32Ms.toLocaleString("en-US")} ms</td>
            <td className="err-tf32">{sci(r.tf32Error)}</td>
          </tr>
        </tbody>
      </table>
      <p className="verdict ok">
        <strong className="trade">
          {r.speedup}x the peak, {Math.round(r.errorRatio).toLocaleString("en-US")}x the error
        </strong>
      </p>
      <p className="mini">
        Error is max |C − exact| / max |exact| over a {Math.sqrt(r.outputs)} x {Math.sqrt(r.outputs)} block with k ={" "}
        {r.request.k.toLocaleString("en-US")}, computed exactly. {r.productsChecked.toLocaleString("en-US")} TF32
        products checked: {r.productsExact ? "every one exact in FP32" : "NOT all exact"}.
      </p>
    </>
  );
}

export function StepPanel({
  state,
  stepIndex,
  stepCount,
}: {
  state: MatmulState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      {state ? (
        <>
          <p className="mini path">
            This step: the {state.path === "fp32" ? "FP32 cores" : "TF32 Tensor Cores"}, {state.significandBits} bits,{" "}
            {state.peakTflops} TFLOPS
          </p>
          <BitsRow r={state.result} />
        </>
      ) : (
        "—"
      )}
      <div className="mini">Peaks from NVIDIA&apos;s Ampere In-Depth; the errors are the twin&apos;s exact arithmetic.</div>
    </div>
  );
}

export function RunPanel({ result }: { result: MatmulResult }) {
  return (
    <section className="an-panel verdict-panel">
      <h2>Your matmul, both ways</h2>
      <ResultBody r={result} />
      <BitsRow r={result} />
      <p className="mini">
        Times are 2n³ operations at peak only: no memory, launch or clock effects. PyTorch measured about 7x on its own
        A100 test, not 8.
      </p>
    </section>
  );
}
