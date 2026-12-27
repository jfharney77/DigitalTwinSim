import type {
  AttentionMode,
  DType,
  Execution,
  GpuProfile,
  SmemLayout,
  TileOrder,
  WorkloadKind,
  HostLinkEntry,
} from "../types";
import { totalCores } from "../types";
import { InfoDot } from "./InfoDot";
import { Leveled } from "./Leveled";

const DTYPES: DType[] = ["fp32", "fp16", "bf16", "int8", "fp8", "fp4"];

export function Controls({
  profiles,
  profileName,
  onProfile,
  kind,
  steps,
  onKind,
  onSteps,
  n,
  m,
  kDim,
  kvLen,
  prefill,
  onKvLen,
  onPrefill,
  attention,
  onAttention,
  specK,
  onSpecK,
  thermal,
  onThermal,
  thermalSeconds,
  onThermalSeconds,
  ambientC,
  onAmbientC,
  draftNoise,
  onDraftNoise,
  tileSize,
  dtype,
  execution,
  onExecution,
  gpus,
  onGpus,
  doubleBuffer,
  blockSize,
  speed,
  running,
  done,
  onN,
  onM,
  onKDim,
  onTileSize,
  onDtype,
  onDoubleBuffer,
  onBlockSize,
  smemLayout,
  onSmemLayout,
  l2Blocks,
  onL2Blocks,
  tileOrder,
  onTileOrder,
  groupRows,
  onGroupRows,
  pipeline,
  onPipeline,
  microbatches,
  onMicrobatches,
  hasLink,
  operandsAt,
  onOperandsAt,
  reuseCount,
  onReuseCount,
  hostLink,
  onSpeed,
  onRun,
  onStep,
  onReset,
  phaseLabel,
}: {
  profiles: GpuProfile[];
  profileName: string;
  onProfile: (name: string) => void;
  kind: WorkloadKind;
  steps: number;
  onKind: (k: WorkloadKind) => void;
  onSteps: (s: number) => void;
  n: number;
  m: number; // 0 = "= N" (square; spec_22 sentinel)
  kDim: number; // 0 = "= N"
  kvLen: number; // spec_26: starting KV-cache length (llm_decode only)
  prefill: boolean; // spec_26: prompt-block regime instead of decode
  onKvLen: (v: number) => void;
  onPrefill: (v: boolean) => void;
  attention: AttentionMode; // DCI-044 (llm_decode only)
  onAttention: (a: AttentionMode) => void;
  thermal: boolean; // DCI-001
  onThermal: (v: boolean) => void;
  thermalSeconds: number;
  onThermalSeconds: (v: number) => void;
  ambientC: number | null; // null = the profile's own inlet
  onAmbientC: (v: number | null) => void;
  specK: number; // DCI-045: draft length, 0 = off
  onSpecK: (k: number) => void;
  draftNoise: number;
  onDraftNoise: (v: number) => void;
  tileSize: number;
  dtype: DType;
  execution: Execution; // spec_23: "cuda" scalar path or "tensor" MMA path
  onExecution: (e: Execution) => void;
  gpus: number; // spec_27: 1, or 2 across the die-to-die link (matmul only)
  onGpus: (g: number) => void;
  doubleBuffer: boolean;
  blockSize: number; // spec_24: 0 = derived (one tile = one block)
  speed: number;
  running: boolean;
  done: boolean;
  onN: (n: number) => void;
  onM: (m: number) => void;
  onKDim: (k: number) => void;
  onTileSize: (t: number) => void;
  onDtype: (d: DType) => void;
  onDoubleBuffer: (v: boolean) => void;
  onBlockSize: (b: number) => void;
  smemLayout: SmemLayout; // DCI-019
  onSmemLayout: (l: SmemLayout) => void;
  l2Blocks: number; // DCI-029: 0 = no L2
  onL2Blocks: (b: number) => void;
  tileOrder: TileOrder;
  onTileOrder: (o: TileOrder) => void;
  groupRows: number;
  onGroupRows: (g: number) => void;
  pipeline: "" | "gpipe" | "1f1b"; // DCI-040
  onPipeline: (p: "" | "gpipe" | "1f1b") => void;
  microbatches: number;
  onMicrobatches: (m: number) => void;
  hasLink: boolean;
  operandsAt: "resident" | "host"; // TI-001
  onOperandsAt: (v: "resident" | "host") => void;
  reuseCount: number;
  onReuseCount: (v: number) => void;
  hostLink: HostLinkEntry | null; // null = no figures for this die
  onSpeed: (s: number) => void;
  onRun: () => void;
  onStep: () => void;
  onReset: () => void;
  phaseLabel: string;
}) {
  const selected = profiles.find((p) => p.name === profileName);
  // spec_23: the multipliers key set is the die's supported-dtype declaration.
  const tensorSpec = selected?.tensor ?? null;
  const tensorDtypes = tensorSpec ? Object.keys(tensorSpec.multipliers) : [];
  const dtypeDisabled = (d: DType): string | null => {
    if (execution !== "tensor") return null; // scalar path moves bytes only
    if (!tensorSpec) return `${selected?.name ?? "this die"} has no tensor units`;
    if (!tensorDtypes.includes(d)) {
      return d === "fp4"
        ? "fp4 is a property of the die — only B300-Blackwell-Ultra declares it"
        : `${selected?.name} has no tensor path for ${d} (supported: ${tensorDtypes.join(", ")})`;
    }
    return null;
  };
  return (
    <>
      <div className="an-panel">
        <h2>GPU</h2>
        <label className="field">
          <span className="field-head">
            Die profile
            <InfoDot title="Die profile">
              <p>
                A GPU is one chip of silicon — the <strong>die</strong>. This picks which
                die you're simulating, and the panel on the left draws its floor plan.
              </p>
              <p>
                The hierarchy: thousands of tiny multiply-add units called{" "}
                <strong>lanes</strong> (CUDA cores) are bundled into{" "}
                <strong>SMs</strong> (Streaming Multiprocessors — a worker crew with its
                own scheduler and fast scratchpad), tiled across the die alongside{" "}
                <strong>HBM</strong> — high-bandwidth memory, the large pool of
                device memory beside the chip. It is big and, next to an SM's
                scratchpad, slow. The drawing labels this tier HBM on every die;
                a laptop part such as the RTX 4060 uses GDDR6 in the same role.
                The <strong>L2 cache · interconnect</strong> bar across the top is
                the die-wide cache and wiring all SMs share; the strip inside
                each SM is its own shared-memory scratchpad, where tiles are
                staged.
              </p>
              <p>
                <code>Generic-128</code> = 8 SMs × 16 lanes = 128 lanes;{" "}
                <code>Generic-512</code> = 16 SMs × 32 lanes = 512 lanes. Each output cell
                of the result matrix is assigned to a lane, and you watch them light up.
                Dies are pure data, so adding a new one is a config change, not code.
              </p>
            </InfoDot>
          </span>
          <select value={profileName} onChange={(e) => onProfile(e.target.value)}>
            {profiles.map((p) => (
              <option key={p.name} value={p.name}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        {selected && (
          <div className="mini">
            {selected.sm.rows * selected.sm.cols} SMs ·{" "}
            {selected.coresPerSM.rows * selected.coresPerSM.cols} cores each ={" "}
            {totalCores(selected)} lanes
          </div>
        )}
        {/* spec_30: cross-navigation — only when the atlas maps this profile
            to a floorplan. Unmapped profiles show nothing: no disabled
            button apologizing for the generic dies. */}
        {selected?.dieId && (
          <div className="mini">
            <a href={`#anatomy/${selected.dieId}`}>See this die's anatomy →</a>
          </div>
        )}
      </div>

      <div className="an-panel">
        <h2>Workload</h2>
        <label className="field">
          <span className="field-head">
            Kind
            <InfoDot title="Workload kind">
              <p>
                <strong>Matrix multiply</strong> is a single matmul: two N×N
                matrices multiplied into a third. Each output cell is a row of A
                times a column of B — N multiply-adds, which this page counts as{" "}
                <strong>MACs</strong> (multiply-accumulates).
              </p>
              <p>
                <strong>Neural-net training step</strong> runs one step of
                gradient descent (SGD) on a tiny two-layer neural network (an
                MLP, multi-layer perceptron): the forward pass is two matmuls,
                backprop is three more, and the weight update is a cheap
                elementwise op. Same silicon, same tiling and bandwidth model —
                only the operands change.
              </p>
              <p>
                Two things to watch: training costs about <strong>3×</strong> an
                inference pass, and every backprop op is just a{" "}
                <strong>transposed matmul</strong>. There is no separate "backprop
                circuit".
              </p>
              <p>
                <strong>LLM token decode</strong> runs one token step
                of a toy transformer block. The interesting part is the{" "}
                <strong>KV cache</strong>: every new token re-reads it in full,
                so as context grows the bytes grow and the arithmetic barely
                does — the roofline dot slides left into the memory-bound
                regime.
              </p>
            </InfoDot>
          </span>
          <select
            value={kind}
            onChange={(e) => onKind(e.target.value as WorkloadKind)}
          >
            <option value="matmul">Matrix multiply</option>
            <option value="mlp_step">Neural-net training step</option>
            <option value="llm_decode">LLM token decode</option>
          </select>
        </label>
        {kind === "mlp_step" && (
          <>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                Training steps
                <InfoDot title="Training steps">
                  <p>
                    How many SGD steps to run back-to-back. Each step repeats the
                    same 8-op pipeline with the <strong>updated weights</strong>, so
                    the loss counter falls step over step — the network is learning
                    with arithmetic you can watch.
                  </p>
                </InfoDot>
              </span>
              <input
                type="range"
                min={1}
                max={10}
                value={steps}
                onChange={(e) => onSteps(Number(e.target.value))}
              />
            </label>
            <div className="mini">
              {steps === 1 ? "one SGD step" : `${steps} SGD steps · loss falls as weights update`}
            </div>
          </>
        )}
        {kind === "llm_decode" && (
          <>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                {prefill ? "Prompt blocks" : "Tokens to generate"}
                <InfoDot title="Tokens">
                  <p>
                    How many decode steps to run back-to-back. The KV cache
                    grows by one row per token, so <strong>later tokens
                    genuinely cost more</strong> than earlier ones — watch the
                    op strip pick up extra cache-block matmuls.
                  </p>
                </InfoDot>
              </span>
              <input
                type="range"
                min={1}
                max={10}
                value={steps}
                onChange={(e) => onSteps(Number(e.target.value))}
              />
            </label>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                KV cache length
                <InfoDot title="KV cache length">
                  <p>
                    The pile of past <strong>keys and values</strong> every new
                    token must re-read in full. More context = more bytes per
                    token, while the useful arithmetic barely grows.
                  </p>
                  <p>
                    That is the whole demo: as the slider grows, arithmetic
                    intensity falls and the regime badge flips from{" "}
                    <strong>compute-bound</strong> to{" "}
                    <strong>memory-bound</strong>. Nothing about the silicon
                    changed — the workload's <em>shape</em> did. This is why
                    decode speed is quoted in GB/s, not TFLOPs.
                  </p>
                  <p>
                    This slider is the cache <em>before</em> decoding starts.
                    The KV length counter reads one higher, because each token
                    appends its own key and value before it attends.
                  </p>
                </InfoDot>
              </span>
              <input
                type="range"
                min={8}
                max={64}
                value={kvLen}
                onChange={(e) => onKvLen(Number(e.target.value))}
              />
            </label>
            <div className="mini">
              {kvLen} cached tokens · {Math.ceil(kvLen / n)}×{" "}
              {n}-row cache block{Math.ceil(kvLen / n) > 1 ? "s" : ""} re-read
              per token
            </div>
            <div className="field-head" style={{ marginTop: 10 }}>
              <label className="check">
                <input
                  type="checkbox"
                  checked={prefill}
                  onChange={(e) => onPrefill(e.target.checked)}
                />
                Prefill (whole prompt block at once)
              </label>
              <InfoDot title="Prefill vs decode">
                <p>
                  <strong>Prefill</strong> runs the same op list for a whole
                  N-token prompt block at once, so the attention matmuls are
                  ordinary square matmuls with <strong>full operand
                  reuse</strong> — compute-bound at any cache length.
                </p>
                <p>
                  <strong>Decode</strong> produces one token per stream and
                  re-reads the whole cache to do it. Batch of tokens vs one
                  token: two regimes from one switch. The Dell Pro Max Plus
                  twin teaches the same split from the device side.
                </p>
              </InfoDot>
            </div>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                Attention
                <InfoDot title="Attention kernel">
                  <Leveled
                    novice={
                      <>
                        <p>
                          Attention compares every query with every key. That
                          makes a table of scores, one per pair, and the
                          table grows with the square of the text length.
                        </p>
                        <p>
                          <strong>Three ops</strong> writes the whole score
                          table to memory, reads it back for the softmax,
                          writes the weights, and reads them again.{" "}
                          <strong>Fused</strong> works on small blocks that
                          fit in each SM's scratchpad and keeps a running
                          maximum and sum per row, so the table never leaves
                          the chip.
                        </p>
                        <p>
                          The catch: with a small scratchpad the blocks are
                          small, and every block of queries has to read all
                          the keys and values again. Then fused moves more
                          bytes, not fewer. Here the tile size plays the
                          scratchpad: try tile size 1.
                        </p>
                      </>
                    }
                    standard={
                      <>
                        <p>
                          <strong>Three ops</strong> computes S = Q·Kᵀ/√d,
                          writes it, reads it for the softmax, writes P and
                          reads it for P·V: four N² round trips.
                        </p>
                        <p>
                          <strong>Fused</strong> (the FlashAttention scheme)
                          streams K and V through on-chip blocks with an
                          online softmax: a running row maximum m and sum ℓ
                          rescale what is already summed. S and P never reach
                          memory, so the footprint drops from N² to the blocks.
                        </p>
                        <p>
                          Traffic is another matter: K and V are re-read once
                          per query block, so the saving depends on on-chip
                          memory. The tile size is the toy's block; the
                          books show real sizes on this die.
                        </p>
                      </>
                    }
                    expert={
                      <p>
                        Fused: B_c = ⌊M/4db⌋, B_r = min(B_c, d); traffic
                        b(2Nd + 2Nd·⌈N/B_r⌉) against b(4Nd + 4N²), ratio
                        → 2B_r/d. Footprint O(Nd) against N². Decode (one
                        query row) saves only the 4S·b S/P round trip.
                      </p>
                    }
                  />
                </InfoDot>
              </span>
              <select
                className="attention-select"
                value={attention}
                onChange={(e) => onAttention(e.target.value as AttentionMode)}
              >
                <option value="unfused">Three ops (S, softmax, P·V)</option>
                <option value="fused">Fused (S stays on chip)</option>
              </select>
            </label>
            {!prefill && attention === "unfused" && (
              <>
                <label className="field" style={{ marginTop: 10 }}>
                  <span className="field-head">
                    Draft length (speculative decoding)
                    <InfoDot title="Speculative decoding">
                      <Leveled
                        novice={
                          <>
                            <p>
                              Making one token reads every weight for very
                              little arithmetic, so the arithmetic units mostly
                              wait. A small, fast draft model guesses the next
                              few tokens. The big model then checks all the
                              guesses in one pass, which costs about the same
                              weight read as making one token.
                            </p>
                            <p>
                              It keeps the guesses it agrees with, up to the
                              first one it does not, and adds one token of its
                              own. Good guesses mean several tokens per pass;
                              bad ones mean wasted drafting. 0 turns it off.
                            </p>
                          </>
                        }
                        standard={
                          <>
                            <p>
                              A draft proposes k tokens; the target verifies
                              all k in one k+1-row pass (the same weight read)
                              and keeps the longest accepted prefix plus one
                              token of its own. Acceptance uses the rejection
                              rule min(1, p/q), so the output follows the
                              target's distribution exactly.
                            </p>
                            <p>
                              With acceptance rate α, a pass yields
                              (1 − α^(k+1)) / (1 − α) tokens. Longer drafts pay
                              off only while α is high and the pass stays
                              memory-bound.
                            </p>
                          </>
                        }
                        expert={
                          <p>
                            S(k) = (1 − α^(k+1)) / ((1 − α)(kc + v(k))), v(k)
                            from the engine's cost of the k+1-row pass. Draft is
                            a perturbed copy of the target, c = 0.05
                            (illustrative). 0 = off.
                          </p>
                        }
                      />
                    </InfoDot>
                  </span>
                  <input
                    className="spec-k"
                    type="range"
                    min={0}
                    max={8}
                    value={specK}
                    onChange={(e) => onSpecK(Number(e.target.value))}
                  />
                </label>
                <div className="mini">
                  {specK === 0 ? "off: plain decode" : `${specK} draft token${specK > 1 ? "s" : ""} per pass`}
                </div>
                {specK > 0 && (
                  <label className="field" style={{ marginTop: 10 }}>
                    <span className="field-head">
                      Draft noise
                      <InfoDot title="Draft noise">
                        <p>
                          The draft is the target network with seeded noise
                          added to its weights, scaled to each matrix's typical
                          size. 0 makes the draft identical, so every guess is
                          accepted. More noise means more rejected guesses.
                          A perturbed copy is a kinder draft than a real
                          smaller model.
                        </p>
                      </InfoDot>
                    </span>
                    <input
                      className="draft-noise"
                      type="range"
                      min={0}
                      max={2}
                      step={0.25}
                      value={draftNoise}
                      onChange={(e) => onDraftNoise(Number(e.target.value))}
                    />
                  </label>
                )}
                {specK > 0 && <div className="mini">noise {draftNoise.toFixed(2)}</div>}
              </>
            )}
          </>
        )}
        <label className="field" style={{ marginTop: 10 }}>
          <span className="field-head">
            Matrix size N (N×N · N×N)
            <InfoDot title="Matrix size N">
              <p>
                The dimension of the square matrices being multiplied: an N×N matrix times
                an N×N matrix, producing an N×N result.
              </p>
              <p>
                Bigger N means more work — the total multiply-adds grow as{" "}
                <strong>N³</strong> (each of the N² output cells sums N products). It also
                means more output cells to spread across the lanes, so a larger N keeps
                more of the die busy.
              </p>
              <p>
                Kept small (2–8) on purpose: this is a mental-model tool, not GPU-scale.
                Changing N re-runs the simulation from scratch.
              </p>
            </InfoDot>
          </span>
          <input
            type="range"
            min={2}
            max={8}
            value={n}
            onChange={(e) => onN(Number(e.target.value))}
          />
        </label>
        <div className="mini">
          {(m || n)}×{(kDim || n)} · {(kDim || n)}×{n} → {(m || n)}×{n}
        </div>
        {kind === "matmul" && (
          <>
            <div className="field-head" style={{ marginTop: 10 }}>
              <label className="check">
                <input
                  type="checkbox"
                  checked={m !== 0 || kDim !== 0}
                  onChange={(e) => {
                    if (e.target.checked) {
                      onM(n);
                      onKDim(n);
                    } else {
                      onM(0);
                      onKDim(0);
                    }
                  }}
                />
                Rectangular (M×K×N)
              </label>
              <InfoDot title="Rectangular matmul (M, K, N)">
                <p>
                  Real matmuls are rarely square. <strong>M</strong> (rows of A
                  and C) and <strong>N</strong> (columns of B and C) size the
                  output — how many independent cells there are to spread across
                  the lanes. <strong>K</strong> is the shared dimension: how
                  deep each cell's dot-product accumulation runs. K never
                  appears in C's shape at all.
                </p>
                <p>
                  Shrinking K makes each cell cheaper; shrinking M or N makes
                  fewer cells. Watch the roofline: a tall-skinny shape (long K,
                  small output) has lower arithmetic intensity than a short-fat
                  one at the same total MACs.
                </p>
                <p>Off = square: M and K snap back to "= N".</p>
              </InfoDot>
            </div>
            {(m !== 0 || kDim !== 0) && (
              <>
                <label className="field" style={{ marginTop: 10 }}>
                  <span className="field-head">Rows M (A and C)</span>
                  <input
                    type="range"
                    min={2}
                    max={8}
                    value={m || n}
                    onChange={(e) => onM(Number(e.target.value))}
                  />
                </label>
                <label className="field" style={{ marginTop: 10 }}>
                  <span className="field-head">Depth K (shared dim)</span>
                  <input
                    type="range"
                    min={2}
                    max={8}
                    value={kDim || n}
                    onChange={(e) => onKDim(Number(e.target.value))}
                  />
                </label>
                <div className="mini">
                  A is {(m || n)}×{(kDim || n)}, B is {(kDim || n)}×{n} — each C
                  cell sums {(kDim || n)} products
                </div>
              </>
            )}
          </>
        )}
        <label className="field" style={{ marginTop: 10 }}>
          <span className="field-head">
            Tile size T (shared-memory block)
            <InfoDot title="Tile size T">
              <Leveled
                novice={
                  <>
                    <p>
                      Each SM (streaming multiprocessor, one of the die's worker
                      crews) has a small, fast scratchpad called shared memory.
                      The matrices live in the big, slow device memory the
                      drawing labels HBM. A <strong>tile</strong> is a T×T square
                      of the matrix copied into the scratchpad, multiplied
                      there, and written back before the next square is fetched.
                    </p>
                    <p>
                      Smaller T means more separate fetch, compute, write-back
                      trips. Each fetched number is then used fewer times before
                      it is thrown away, so the Roofline panel's intensity figure
                      falls as you shrink T. <code>T=N</code> means one tile holds
                      the whole matrix.
                    </p>
                    <p>
                      One thing this model leaves out: its scratchpad has no size
                      limit, so with double buffering off the whole-matrix tile
                      always comes out fastest here. With double buffering on, a
                      smaller tile can win, because the first fetch (the one
                      nothing can hide) is shorter; the Best setting panel finds
                      where. On real hardware the scratchpad is tiny, the whole matrix
                      never fits, and the choice is between small tiles and no
                      scratchpad at all, where every number is fetched from
                      device memory each time it is used. That is why real code
                      tiles. The guided tour on the Live tab shows both: the
                      uncached matmul takes 6.40 ms and the tiled one 1.50 ms.
                      The rule that holds in both worlds: use the largest tile
                      that fits.
                    </p>
                  </>
                }
                standard={
                  <>
                    <p>
                      A whole matrix rarely fits in an SM's small, fast scratchpad
                      (shared memory). So the work is broken into{" "}
                      <strong>tiles</strong>: T×T blocks are streamed in from HBM,
                      multiplied, and the next block is streamed in.
                    </p>
                    <p>
                      Smaller T = more separate load→compute→writeback trips, and
                      each loaded value is reused fewer times before it is
                      evicted, so arithmetic intensity falls with T.{" "}
                      <code>T=N</code> means one tile = the whole matrix.
                    </p>
                    <p>
                      What this model assumes: the scratchpad is unbounded, so
                      with double buffering off T=N is always fastest here; with
                      it on, a smaller T can win by shortening the unhidden first
                      load (the Best setting panel searches it). On hardware T is capped
                      by shared-memory size, and the comparison that matters is
                      tiled against untiled-from-device-memory, where every
                      operand is re-read on each use (tour lessons 4 and 5: 6.40
                      ms against 1.50 ms). Tiling wins on real parts because it
                      reuses data already in fast memory; the best T is the
                      largest that fits.
                    </p>
                  </>
                }
                expert={
                  <p>
                    T×T blocking through SM shared memory. Intensity falls with T
                    (less reuse per loaded value). The model's scratchpad is
                    unbounded, so T=N is optimal serially; double-buffered, the
                    optimum is the smallest T whose loads still hide behind
                    compute, traded against the prologue. On hardware T ≤
                    shared-memory capacity and the baseline is the uncached
                    read-per-operand kernel (tour lessons 4 and 5), not T=N.
                  </p>
                }
              />
            </InfoDot>
          </span>
          <input
            type="range"
            min={1}
            max={n}
            value={Math.min(tileSize || n, n)}
            onChange={(e) => onTileSize(Number(e.target.value))}
          />
        </label>
        <div className="mini">
          {tileSize >= n || tileSize <= 0
            ? `T=${n} — whole matrix, no tiling`
            : `T=${tileSize} — stream ${tileSize}×${tileSize} blocks through shared mem`}
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          <span className="field-head">
            Shared-memory layout of the A tile
            <InfoDot title="shared-memory layout">
              <Leveled
                novice={
                  <>
                    <p>
                      The scratchpad (shared memory) is split into 32 banks,
                      like 32 checkout lanes. Each bank can hand over one
                      4-byte word per cycle. A warp is 32 threads acting
                      together; when they all write at once, threads that need
                      different words from the same bank have to queue.
                    </p>
                    <p>
                      <strong>Row-major</strong> stores the tile the way it is
                      read: neighbouring threads write neighbouring words, one
                      per bank, no queue. <strong>Transposed</strong> stores it
                      turned on its side, a common move to make the reads from
                      device memory line up. Now neighbouring threads are a
                      whole row apart, and with 32-wide tiles every one of them
                      lands in the same bank: the store takes 32 cycles instead
                      of one.
                    </p>
                    <p>
                      <strong>Padding</strong> adds one unused word to the end
                      of every row. That shifts each row by one bank, so the
                      queue disappears. The strip under the die shows the 32
                      banks and how many words each one is asked for.
                    </p>
                    <p>
                      The trick is made for 32-wide tiles. With smaller tiles a
                      warp covers several rows, and some queueing can remain; at
                      T=31 padding makes it worse, because the row length becomes
                      32.
                    </p>
                  </>
                }
                standard={
                  <>
                    <p>
                      Shared memory has 32 banks of 4-byte words; a warp's
                      access takes as many cycles as the most distinct words any
                      one bank must serve (repeats are a broadcast). For a word
                      stride s that is gcd(s, 32).
                    </p>
                    <p>
                      Storing the A tile transposed (lane tx writes A_s[tx][ty])
                      puts consecutive lanes a row apart: stride T. At T=32 that
                      is a 32-way conflict. One word of padding per row makes the
                      stride 33, odd, and conflict-free. The strip under the die
                      shows the worst warp's bank loads; the extra cycles join
                      each load state, so double buffering hides them only while
                      compute is longer.
                    </p>
                    <p>
                      The model counts the real 32 addresses, so it also shows
                      where padding is not the fix: tiles narrower than a warp
                      span several rows, and T=31 padded becomes stride 32.
                    </p>
                  </>
                }
                expert={
                  <p>
                    32 x 4-byte banks; degree = max distinct words per bank
                    (gcd(stride, 32) for a strided warp). Only the A-tile store
                    is charged; B stores and the inner-product reads are clean in
                    every layout. Padding is one word per row (32/bits
                    elements). 32-bit access mode only.
                  </p>
                }
              />
            </InfoDot>
          </span>
          <select
            value={smemLayout}
            onChange={(e) => onSmemLayout(e.target.value as SmemLayout)}
          >
            <option value="row">Row-major (as read)</option>
            <option value="transposed">Transposed</option>
            <option value="transposed_padded">Transposed, padded one word</option>
          </select>
        </label>
        {kind === "mlp_step" && hasLink && (
          <>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                Pipeline across two dies
                <InfoDot title="the pipeline">
                  <Leveled
                    novice={
                      <>
                        <p>
                          Put layer 1 of the network on one die and layer 2 on
                          the other, and cut the batch into smaller pieces
                          called microbatches. While die 1 works on piece 1,
                          die 0 can start piece 2, like two stations on an
                          assembly line.
                        </p>
                        <p>
                          At the start and the end one die has nothing to do:
                          that idle time is the bubble. More pieces make the
                          bubble a smaller share. But layer 2 here has three of
                          the five multiplies, so die 1 is the slower station,
                          and the speedup can never pass 5/3, however many
                          pieces you use.
                        </p>
                        <p>
                          Smaller pieces also cost something: every piece has to
                          fetch the weights again. Try N=16 with 4
                          microbatches.
                        </p>
                      </>
                    }
                    standard={
                      <>
                        <p>
                          Stage 0 (die 0) holds Z1 and dW1; stage 1 (die 1)
                          holds Z2, dW2 and δ2·W2ᵀ. Activations cross the link
                          forward and gradients back, once per microbatch.
                          Gradients accumulate, and each die updates once, so
                          the weights match the one-die step.
                        </p>
                        <p>
                          With idealized costs the speedup is 5m/(3m+2): the
                          slower stage, not the die count, caps it at 5/3.
                          GPipe and 1F1B take the same time with two stages;
                          1F1B holds at most two microbatches of activations,
                          GPipe all m. Smaller microbatches reload the weights
                          more often.
                        </p>
                      </>
                    }
                    expert={
                      <p>
                        Two-stage pipeline, event-driven makespan on engine op
                        costs, full-duplex link. Idealized speedup 5m/(3m+2);
                        balanced stages 2m/(m+1), bubble 1/(m+1). Stash: m
                        (GPipe) vs min(m, 2) (1F1B) microbatches.
                      </p>
                    }
                  />
                </InfoDot>
              </span>
              <select
                value={pipeline}
                onChange={(e) => onPipeline(e.target.value as "" | "gpipe" | "1f1b")}
              >
                <option value="">Off (one die)</option>
                <option value="gpipe">GPipe</option>
                <option value="1f1b">1F1B</option>
              </select>
            </label>
            {pipeline !== "" && (
              <label className="field" style={{ marginTop: 10 }}>
                Microbatches
                <select
                  value={microbatches}
                  onChange={(e) => onMicrobatches(Number(e.target.value))}
                >
                  {Array.from({ length: n }, (_, i) => i + 1)
                    .filter((m) => n % m === 0 && n / m >= 2)
                    .map((m) => (
                      <option key={m} value={m}>
                        {m} ({n / m} rows each)
                      </option>
                    ))}
                </select>
              </label>
            )}
          </>
        )}
        {kind === "matmul" && (
          <>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                L2 cache: {l2Blocks === 0 ? "none" : `${l2Blocks} blocks`}
                <InfoDot title="the L2 cache and tile order">
                  <Leveled
                    novice={
                      <>
                        <p>
                          Between device memory and the SMs sits a bigger,
                          slower cache called L2. If a block of A or B was
                          fetched recently and is still in L2, the next fetch
                          comes from L2, four times faster here, and does not
                          touch device memory at all.
                        </p>
                        <p>
                          A <strong>block</strong> is one tile-sized piece of A
                          or B. The slider sets how many blocks L2 holds; when
                          it is full, the block used longest ago is dropped.
                        </p>
                        <p>
                          The <strong>tile order</strong> decides what is still
                          in the cache. Row by row, every tile row needs all of
                          B again, and B does not fit, so B comes from memory
                          every time. <strong>Grouped</strong> works through a
                          few rows of tiles together, so each piece of B is
                          reused by those rows while it is still in the cache.
                          With a cache too small for the group, grouping is
                          worse.
                        </p>
                        <p>
                          The sizes are made up for this small model; a real L2
                          holds megabytes.
                        </p>
                      </>
                    }
                    standard={
                      <>
                        <p>
                          An illustrative LRU L2 measured in operand blocks (an
                          A or B slice at one tile and k-step). A hit streams at
                          4x the memory rate and moves no DRAM bytes; a miss
                          costs what every load cost before. Intensity is then
                          MACs per DRAM byte, so the roofline point moves.
                        </p>
                        <p>
                          Row-major order re-reads all of B once per tile row
                          unless B fits. Grouped order (G tile rows at a time,
                          columns outer) re-reads B once per group, if the cache
                          holds G A strips and about two B strips. Too small a
                          cache for the group, and grouping loses.
                        </p>
                      </>
                    }
                    expert={
                      <p>
                        Block-granular LRU, hit = 4x bytes/cycle, serial
                        traversal. Misses: row nt·nk + nt²·nk; grouped(G)
                        nt·nk + (nt/G)·nt·nk when (G + 2)·nk blocks fit;
                        compulsory 2·nt·nk.
                      </p>
                    }
                  />
                </InfoDot>
              </span>
              <input
                type="range"
                min={0}
                max={128}
                step={8}
                value={l2Blocks}
                onChange={(e) => onL2Blocks(Number(e.target.value))}
              />
            </label>
            <label className="field" style={{ marginTop: 10 }}>
              Tile order
              <select
                value={tileOrder}
                onChange={(e) => onTileOrder(e.target.value as TileOrder)}
              >
                <option value="row">Row by row</option>
                <option value="col">Column by column</option>
                <option value="grouped">Grouped rows</option>
              </select>
            </label>
            {tileOrder === "grouped" && (
              <label className="field" style={{ marginTop: 10 }}>
                Rows per group: {groupRows}
                <input
                  type="range"
                  min={1}
                  max={8}
                  value={groupRows}
                  onChange={(e) => onGroupRows(Number(e.target.value))}
                />
              </label>
            )}
          </>
        )}
        <label className="field" style={{ marginTop: 10 }}>
          <span className="field-head">
            Block size (threads per block)
            <InfoDot title="Block size (threads per block)">
              <p>
                On real hardware you launch a grid of <strong>thread blocks</strong>, and
                each block claims warp slots (groups of threads that step together) on one SM until it finishes. Block size is
                a <strong>launch decision</strong>, made before the first instruction runs.
              </p>
              <p>
                It sets <strong>occupancy</strong> (see the Counters read-out): an SM can
                hold only so many resident threads <em>and</em> so many resident blocks —
                whichever budget runs out first wins. Tiny blocks waste the thread budget
                on the block ceiling; huge blocks leave slots stranded.
              </p>
              <p>
                <strong>Derived</strong> keeps today's implicit rule — one output tile is
                one block. An explicit size feeds the occupancy read-out only; the
                animation's cell-to-lane mapping is deliberately untouched.
              </p>
            </InfoDot>
          </span>
          <select
            value={blockSize}
            onChange={(e) => onBlockSize(Number(e.target.value))}
          >
            <option value={0}>Derived (one tile = one block)</option>
            {[32, 64, 128, 256, 512, 1024].map((b) => (
              <option key={b} value={b}>
                {b} threads
              </option>
            ))}
          </select>
        </label>
        <div className="mini">
          {blockSize === 0
            ? "auto — the tile's cells form the block"
            : `each block claims ${Math.ceil(
                blockSize / (selected?.warpSize ?? 32),
              )} warp slot${blockSize > (selected?.warpSize ?? 32) ? "s" : ""} on one SM`}
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          <span className="field-head">
            Precision (dtype)
            <InfoDot title="Precision (dtype)">
              <Leveled
                novice={
                  <>
                    <p>
                      How many bits store each number. Fewer bits means each
                      number takes less room and carries less detail.
                    </p>
                    <p>
                      <code>fp32</code> uses 4 bytes per number and keeps the most
                      detail. <code>fp16</code> and <code>bf16</code> use 2 bytes:
                      fp16 keeps finer detail over a narrow range of sizes, bf16
                      covers the same wide range as fp32 with coarser detail.{" "}
                      <code>int8</code> uses 1 byte and stores whole-number steps
                      only, so values are rounded to fit (quantized).
                    </p>
                    <p>
                      On this page the choice changes one thing: how many bytes
                      have to be fetched from device memory (HBM in the drawing).
                      Fewer bytes per number means shorter loads, so the lanes
                      spend less time waiting. The count of multiply-adds (MACs)
                      does not change.
                    </p>
                    <p>
                      Real AI systems use small number formats for three reasons
                      at once: bigger models fit in the same memory, less data
                      has to move, and special tensor hardware multiplies small
                      numbers faster.
                    </p>
                  </>
                }
                standard={
                  <>
                    <p>
                      How many bits store each number — same idea as{" "}
                      <code>int8</code> vs <code>float</code> vs{" "}
                      <code>double</code> in normal code. Fewer bits = smaller
                      footprint, less precision.
                    </p>
                    <p>
                      <code>fp32</code> = 4 bytes. <code>fp16</code> /{" "}
                      <code>bf16</code> = 2 bytes (fp16 has more mantissa bits;
                      bf16 keeps fp32's exponent range and gives up mantissa).{" "}
                      <code>int8</code> = 1 byte, quantized.
                    </p>
                    <p>
                      Here it feeds the <strong>bandwidth model</strong>: a
                      smaller dtype means fewer bytes to haul from HBM, so loads
                      are cheaper and lanes stall less. It changes data{" "}
                      <em>moved</em>, not the number of multiplies.
                    </p>
                    <p>
                      AI moved to fp16/bf16/int8 not only to save space (model
                      fit, KV-cache size, batch size): fewer bytes per value also
                      raises arithmetic intensity, so the lanes stall less, and
                      tensor cores run low-precision math faster.
                    </p>
                  </>
                }
                expert={
                  <p>
                    Bytes per element for the bandwidth model: bytes moved scale
                    with dtype width, MAC count does not, so intensity rises as
                    width falls. Low precision on real parts buys capacity (model
                    fit, KV cache, batch), bandwidth and tensor-core throughput
                    together.
                  </p>
                }
              />
            </InfoDot>
          </span>
          <select value={dtype} onChange={(e) => onDtype(e.target.value as DType)}>
            {DTYPES.map((d) => {
              const why = dtypeDisabled(d);
              return (
                <option key={d} value={d} disabled={why != null} title={why ?? undefined}>
                  {d}
                  {why != null ? " — no tensor path" : ""}
                </option>
              );
            })}
          </select>
        </label>
        <div className="mini">
          fewer bytes per element → less data to move from HBM
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          <span className="field-head">
            Execution
            <InfoDot title="Execution: CUDA cores vs tensor cores">
              <p>
                <strong>CUDA cores</strong> run the matmul the scalar way: one
                term of each dot product per step, one MAC (multiply-accumulate)
                per lane — the default on this page.
              </p>
              <p>
                <strong>Tensor cores</strong> are matrix-multiply-accumulate
                (MMA) units: one instruction consumes a whole 16-rank chunk of
                the dot product, at multipliers that grow as the dtype shrinks.
                Watch the die — the owning SM flashes as <em>one block</em>,
                because the SM's tensor units issue the MMA, not 128 scalar
                lanes.
              </p>
              <p>
                The roofline lesson: tensor cores multiply MACs/cycle,{" "}
                <strong>not</strong> bytes/cycle, so the ridge point moves
                right and the memory wall gets <em>worse</em>. Which dtypes are
                offered is a property of the die — fp4 exists only on the
                B300.
              </p>
              <p>
                Honesty ceiling: multipliers are teaching constants whose{" "}
                <em>ratios</em> track published dense-throughput tables; no
                sparsity, no clock effects, no per-unit scheduling, and low-
                precision numerics are not modeled — dtype affects bytes and
                rate only.
              </p>
            </InfoDot>
          </span>
          <select
            value={execution}
            onChange={(e) => onExecution(e.target.value as Execution)}
          >
            <option value="cuda">CUDA cores (scalar)</option>
            <option
              value="tensor"
              disabled={!tensorSpec}
              title={
                tensorSpec
                  ? undefined
                  : `${selected?.name ?? "this die"} has no tensor units — the generic teaching dies stay scalar`
              }
            >
              Tensor cores (MMA)
              {tensorSpec ? "" : " — not on this die"}
            </option>
          </select>
        </label>
        <div className="mini">
          {execution === "tensor" && tensorSpec
            ? `×${tensorSpec.multipliers[dtype] ?? "?"} MACs/cycle at ${dtype} · ${tensorSpec.mmaK} ranks per MMA step`
            : "scalar path — one term of each dot product per step, one MAC (multiply-accumulate) per lane"}
        </div>
        {kind === "matmul" && (
          <>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                GPUs (NVLink scale-up)
                <InfoDot title="Scale up to 2 GPUs">
                  <p>
                    Real training matmuls stopped fitting one die years ago.
                    The fix is the least glamorous move in parallel computing:
                    <strong> split the output</strong> — die 0 takes C's top
                    rows, die 1 the rest — run the same kernel on each, then{" "}
                    <strong>pay to exchange results over the link</strong>.
                  </p>
                  <p>
                    Compute halves, but communication is <em>added, not
                    hidden</em>: watch the trailing exchange phase. Small N
                    barely speeds up (the exchange dominates); large N
                    approaches — never reaches — <strong>2×</strong>.
                  </p>
                  <p>
                    The link is a <strong>feature of the die</strong>, not the
                    workload: H100 has NVLink 4, B300 has NVLink 5 at twice
                    the rate, and consumer dies have none — they scale out
                    over PCIe or not at all. The refusal is itself the lesson.
                  </p>
                </InfoDot>
              </span>
              <select
                value={gpus}
                onChange={(e) => onGpus(Number(e.target.value))}
              >
                <option value={1}>1 GPU</option>
                <option
                  value={2}
                  disabled={!selected?.link}
                  title={
                    selected?.link
                      ? undefined
                      : `${selected?.name ?? "this die"} has no die-to-die link — consumer dies scale out over PCIe or not at all`
                  }
                >
                  2 GPUs
                  {selected?.link
                    ? ` over ${selected.link.label}`
                    : " — no link on this die"}
                </option>
              </select>
            </label>
            <div className="mini">
              {gpus === 2 && selected?.link
                ? `split C's rows across two dies, all-gather over ${selected.link.label} (${selected.link.bytesPerCycle} B/cycle — far below HBM on purpose)`
                : selected?.link
                  ? `this die can scale up over ${selected.link.label}`
                  : "no link — asking this die to scale up is refused"}
            </div>
          </>
        )}
        {kind === "matmul" && gpus === 1 && (
          <>
            <label className="field" style={{ marginTop: 10 }}>
              <span className="field-head">
                Where A and B start
                <InfoDot title="Cold or resident operands">
                  <Leveled
                    novice={
                      <p>
                        The GPU has its own memory. If the two matrices are still
                        in the computer's main memory, they have to travel over a
                        cable-like link first, and the answer has to travel back.
                        That link is far slower than the GPU's own memory.
                      </p>
                    }
                    standard={
                      <p>
                        Resident: A and B are already in device memory. Host: they
                        are copied over the host link first and C is copied back,
                        which adds an upload and a download step to the trace.
                      </p>
                    }
                    expert={
                      <p>
                        Cold offload: A and B up, C down, at the link rate. Launch
                        latency is not modelled.
                      </p>
                    }
                  />
                </InfoDot>
              </span>
              <select
                className="operands-select"
                value={hostLink && !thermal ? operandsAt : "resident"}
                disabled={!hostLink || thermal}
                onChange={(e) => onOperandsAt(e.target.value as "resident" | "host")}
              >
                <option value="resident">On the GPU (resident)</option>
                <option value="host">On the host</option>
              </select>
            </label>
            <div className="mini">
              {!hostLink
                ? "No host link figures for this die. H100-SXM and RTX-4060-Laptop have them."
                : thermal
                  ? "Thermal mode repeats the kernel on data already on the GPU."
                  : hostLink.label}
            </div>
            {hostLink && !thermal && operandsAt === "host" && (
              <label className="field" style={{ marginTop: 10 }}>
                <span className="field-head">
                  Multiplies sharing one B: {reuseCount}
                </span>
                <input
                  className="reuse-slider"
                  type="range"
                  min={1}
                  max={1000}
                  value={reuseCount}
                  onChange={(e) => onReuseCount(Number(e.target.value))}
                />
              </label>
            )}
          </>
        )}
        <div className="field-head" style={{ marginTop: 10 }}>
          <label className="check">
            <input
              type="checkbox"
              checked={doubleBuffer}
              onChange={(e) => onDoubleBuffer(e.target.checked)}
            />
            Double-buffering (overlap load + compute)
          </label>
          <InfoDot title="Double-buffering">
            <p>
              Without it, a lane sits idle during each tile load — compute and memory take
              turns, so the expensive silicon waits on HBM.
            </p>
            <p>
              With it, the SM keeps <strong>two buffers</strong>: while the lanes compute on
              tile <em>k</em>, the hardware is already <strong>prefetching</strong> tile{" "}
              <em>k+1</em> in the background. The next tile is ready the moment compute
              finishes, so the load latency is <strong>hidden</strong> behind useful work.
            </p>
            <p>
              Watch the phase readout: with it on, "prefetching next tile" appears during
              compute and the stall time between tiles shrinks. This is a classic
              latency-hiding technique — trading a little extra memory for far better lane
              utilization.
            </p>
          </InfoDot>
        </div>
        <div className="mini">
          {doubleBuffer
            ? "prefetch next tile while computing — hides load stalls"
            : "off — cores stall on every load"}
        </div>
      </div>

      <div className="an-panel">
        <span className="field-head">
          <h2 className="with-info">Run</h2>
          <InfoDot title="Run controls">
            <Leveled
              novice={
                <>
                  <p>
                    <strong>Run</strong> plays the simulation like a film. The
                    whole sequence of states was computed in advance; the page
                    just shows them one after another.
                  </p>
                  <p>
                    <strong>Step</strong> moves forward exactly one state, which
                    is the best way to read the numbers in the Counters and
                    Roofline panels. <strong>Reset</strong> goes back to the
                    start.
                  </p>
                  <p>
                    <strong>Speed</strong> changes how fast the film plays. It
                    does not change any result. Go slowly to follow each tile
                    through its three phases: load (fetch from memory), compute
                    (multiply-adds), write-back (store the result).
                  </p>
                </>
              }
              standard={
                <>
                  <p>
                    <strong>Run</strong> plays the trace on a clock owned entirely
                    by the UI — the simulation itself is pure data with no notion
                    of time.
                  </p>
                  <p>
                    <strong>Step</strong> advances exactly one state so you can
                    inspect a single phase transition; <strong>Reset</strong>{" "}
                    returns to the start.
                  </p>
                  <p>
                    <strong>Speed</strong> retunes the playback interval live (it
                    does not change the simulation, only how fast you watch it).
                    Slower is better for following the load → compute → writeback
                    phases per tile.
                  </p>
                </>
              }
              expert={
                <p>
                  Playback over a precomputed trace; the clock is the UI's. Step =
                  one state, Speed = interval only, results unchanged.
                </p>
              }
            />
          </InfoDot>
        </span>
        <div className="btnrow">
          <button className="primary" onClick={onRun} disabled={running}>
            Run
          </button>
          <button onClick={onStep}>Step</button>
          <button onClick={onReset}>Reset</button>
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          Speed
          <input
            type="range"
            min={1}
            max={20}
            value={speed}
            onChange={(e) => onSpeed(Number(e.target.value))}
          />
        </label>
        <div className="phase">{done ? "✓ " : ""}{phaseLabel}</div>
      </div>
      {kind === "matmul" && gpus === 1 && selected?.thermal && (
        <div className="an-panel thermal-controls">
          <h2>Heat</h2>
          <div className="field-head">
            <label className="check">
              <input
                type="checkbox"
                className="thermal-toggle"
                checked={thermal}
                onChange={(e) => onThermal(e.target.checked)}
              />
              Run this kernel long enough to heat the die
            </label>
            <InfoDot title="Die temperature">
              <Leveled
                novice={
                  <>
                    <p>
                      A chip turns almost all its power into heat. The heat
                      has to cross the package and the cooler to reach the
                      air or water, and that takes seconds to minutes to
                      settle.
                    </p>
                    <p>
                      Hot silicon also leaks: some current flows even when
                      nothing is computed, and it grows as the chip warms. If
                      the die reaches its limit, the chip lowers its clock so
                      it makes less heat, and the work slows down.
                    </p>
                  </>
                }
                standard={
                  <p>
                    Runs the kernel back to back through a two-node thermal
                    network (die and package, then heatsink or cold plate),
                    with leakage that doubles every 25 °C and a governor that
                    cuts the clock above the limit. Memory-bound kernels run
                    cool; compute-bound ones heat. The trace does not change,
                    only time and energy.
                  </p>
                }
                expert={
                  <p>
                    C_d Ṫ_d = P(T_d, f) − (T_d − T_s)/R_ds; C_s Ṫ_s = (T_d − T_s)/R_ds
                    − (T_s − T_a)/R_sa; leakage ∝ 2^(T/25 K); lanes ∝ f³;
                    backward Euler, 50 ms steps. Constants are estimates.
                  </p>
                }
              />
            </InfoDot>
          </div>
          {thermal && (
            <>
              <label className="field" style={{ marginTop: 10 }}>
                <span className="field-head">
                  Inlet temperature: {(ambientC ?? selected.thermal.tAmbient).toFixed(0)} °C
                </span>
                <input
                  type="range"
                  className="thermal-ambient"
                  min={10}
                  max={50}
                  step={1}
                  value={ambientC ?? selected.thermal.tAmbient}
                  onChange={(e) => onAmbientC(Number(e.target.value))}
                />
              </label>
              <label className="field" style={{ marginTop: 10 }}>
                Run length
                <select
                  value={thermalSeconds}
                  onChange={(e) => onThermalSeconds(Number(e.target.value))}
                >
                  <option value={60}>1 minute</option>
                  <option value={300}>5 minutes</option>
                  <option value={900}>15 minutes</option>
                </select>
              </label>
            </>
          )}
        </div>
      )}
    </>
  );
}
