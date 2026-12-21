"""Data models for the GPU Matmul Visualizer.

These mirror the TypeScript interfaces in initial_spec.md (§3). Field names are
snake_case in Python but serialize to camelCase JSON so the React frontend can
consume them directly (macDone, macTotal, coreState, ...).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator, model_serializer, model_validator

from twinkit.models import CamelModel

# spec_27 added "exchange"; TI-001 "upload" and "download" (the host link).
Phase = Literal[
    "idle", "upload", "load", "compute", "writeback", "download", "exchange", "done"
]
CoreState = Literal["idle", "loading", "computing", "wrote", "mma"]  # spec_23
DType = Literal["fp32", "fp16", "bf16", "int8", "fp8", "fp4"]  # spec_04 + 23
Regime = Literal["memory", "compute"]
Limiter = Literal["threads", "blocks", "none"]  # spec_24: which budget ran out
Execution = Literal["cuda", "tensor"]  # spec_23: an enum, not a bool

# Bits per element by dtype (spec_23 widened spec_04's DTYPE_BYTES to bits —
# fp4 is half a byte, which integer bytes cannot express). Byte counts are
# computed as ceil(cells * bits / 8), which is exactly cells * bytes for every
# byte-aligned dtype, so all pre-fp4 arithmetic is unchanged.
DTYPE_BITS: dict[str, int] = {
    "fp32": 32,
    "fp16": 16,
    "bf16": 16,
    "int8": 8,
    "fp8": 8,
    "fp4": 4,
}


def dtype_bytes(dtype: str) -> float:
    """Bytes per element as a float (fp4 = 0.5). For byte accounting prefer
    ceil(cells * DTYPE_BITS[dtype] / 8), which stays integral."""
    return DTYPE_BITS[dtype] / 8


class SMGrid(CamelModel):
    rows: int = Field(ge=1)
    cols: int = Field(ge=1)


class Memory(CamelModel):
    stacks: int = Field(ge=1)
    label: str = "HBM"


class Bandwidth(CamelModel):
    """Illustrative (NOT real) rates for the memory/compute model (spec_04)."""

    bytes_per_cycle: int = 8  # HBM throughput
    macs_per_cycle: int = 4  # compute throughput


class Power(CamelModel):
    """Illustrative (NOT measured) power constants for the energy model
    (spec_25). Absolute watts are teaching estimates; only the *ratios*
    across the fleet are honest — each real profile's derived envelope
    tracks the part's public TDP/TGP figure (see profiles.py comments).
    Defaults suit the generic teaching dies, exactly as Bandwidth's do."""

    idle_w: float = Field(default=10.0, gt=0)  # floor the die burns doing nothing
    lane_w: float = Field(default=0.5, ge=0)  # added watts per lane doing math
    byte_w: float = Field(default=2.0, ge=0)  # added watts per byte/cycle of
    # foreground HBM traffic (loads and writebacks)


def state_power_watts(
    power: Power,
    bytes_per_cycle: int,
    *,
    active_cores: int,
    stalled: bool,
    mem_active: bool,
    prefetching: bool,
) -> float:
    """spec_25: watts for one SimState, purely from fields the state already
    carries plus the profile's constants. Deterministic; no clocks.

    - The idle floor always burns.
    - Lanes burn lane_w each only while actually doing math: a stalled LOAD's
      waiting lanes are parked, so a stall reads idle + memory watts while
      macDone stands still — the wasteful regime as a number.
    - Foreground memory traffic (loads, writebacks) burns byte_w per byte the
      memory system moves per modeled cycle. Background prefetch (spec_05)
      deliberately adds nothing: charging full memory watts per overlapped
      compute state would bill by duration, not by bytes, and could make
      double-buffering read as *costing* energy. The acknowledged undercount
      (hidden loads' bytes ride free) errs in the direction of the true
      lesson: reuse and overlap never cost more joules.
    """
    watts = power.idle_w
    if not stalled:
        watts += power.lane_w * active_cores
    if mem_active and not prefetching:
        watts += power.byte_w * bytes_per_cycle
    return watts


class Link(CamelModel):
    """Illustrative die-to-die link (spec_27). Absent => the die cannot scale
    up: gpus=2 requests 422 in main.py (consumer dies scale out over PCIe or
    not at all — the refusal is the lesson). Rates are illustrative like
    Bandwidth's, but the *ratios* are honest: NVLink 5 = 2x NVLink 4. The
    link rate is deliberately far below bandwidth.bytes_per_cycle — HBM is
    on package, the link crosses the board; that gap IS the cost model."""

    label: str
    bytes_per_cycle: int = Field(ge=1)


class HostLink(CamelModel):
    """TI-001: the link between the die's memory and the host's. Kept in
    profiles.HOST_LINKS, not on GpuProfile, so no earlier response changes.
    The sim scales bandwidth.bytes_per_cycle by ratio_to_memory; the GB/s
    figures are what the ratio is made of, with their provenance in source."""

    label: str
    ratio_to_memory: float = Field(gt=0, le=1)  # link GB/s over memory GB/s
    link_gb_s: float = Field(gt=0, alias="linkGbS")  # one direction
    memory_gb_s: float = Field(gt=0, alias="memoryGbS")
    # Peak FP32 multiply-accumulates, 10^12/s, when a vendor figure exists:
    # it places the crossover in real units. None = no single figure.
    fp32_tmacs: float | None = None
    source: str


class HostLinkEntry(HostLink):
    """TI-001: one row of GET /api/host-links."""

    profile: str


class HostTransfer(CamelModel):
    """TI-001 read-out (Summary.host): what a matmul costs when its operands
    start on the host. The trace is the first multiply, which carries B up;
    the per-multiply figures share B's copy over reuse_count multiplies."""

    label: str
    source: str
    bytes_per_cycle: float  # the link's rate in the sim's units
    up_bytes: int  # A and B, first multiply
    down_bytes: int  # C
    upload_cycles: int
    download_cycles: int
    link_cycles: int  # upload + download: the first multiply's
    serial_total_cycles: int  # link_cycles + serial_cycles
    pipelined_total_cycles: int  # link_cycles + pipelined_cycles
    reuse_count: int
    bytes_per_multiply: float  # A up + C down + B up / reuse_count
    link_cycles_per_multiply: float
    intensity: float  # MACs per byte over the link, per multiply
    ridge_point: float  # effective MACs per cycle / link bytes per cycle
    regime: Literal["link", "device"]  # intensity below the link ridge or not
    crossover_n: float  # square N where link cycles = compute cycles (sim units)
    # The same crossover from the vendor's GB/s and TMAC/s; FP32 scalar only.
    crossover_n_real: float | None


class TensorSpec(CamelModel):
    """Illustrative MMA capability (spec_23). Absent => no tensor path.

    The multipliers KEY SET is the supported-dtype declaration: a dtype absent
    from the dict is unsupported on this die (main.py 422s the pair before the
    engine ever sees it). units_per_sm is drawn, not simulated per-unit."""

    # to_camel would yield "unitsPerSm"; the spec/TS want "unitsPerSM"
    # (same gotcha as cores_per_sm).
    units_per_sm: int = Field(ge=1, alias="unitsPerSM")
    mma_m: int = 16  # tile shape one MMA step consumes (mmaM/mmaN/mmaK)
    mma_n: int = 16
    mma_k: int = 16
    # dtype -> throughput multiplier over bandwidth.macs_per_cycle.
    multipliers: dict[DType, float]


class Thermal(CamelModel):
    """DCI-001: a two-node thermal network (die with its package, then the
    heatsink or cold plate, then air or coolant), leakage, and a throttle.
    Every value is an estimate with its reasoning in profiles.THERMAL_SOURCES
    and the README; none is a vendor specification."""

    cooling: Literal["air", "liquid"]
    r_ds: float = Field(gt=0)  # K/W, junction to sink: package + interface
    r_sa: float = Field(gt=0)  # K/W, sink to air or coolant
    c_die: float = Field(gt=0)  # J/K, die + package lump
    c_sink: float = Field(gt=0)  # J/K, heatsink or cold plate
    t_ambient: float  # C, inlet air or coolant
    t_throttle: float  # C, the governor's limit
    hysteresis: float = Field(default=3.0, gt=0)  # K below the limit to recover
    clock_floor: float = Field(default=0.3, gt=0, le=1)  # lowest clock factor
    leak_fraction: float = Field(default=0.5, ge=0, lt=1)  # of idle_w at t_ref
    t_ref: float = 40.0  # C, where idle_w was set
    leak_doubling_k: float = Field(default=25.0, gt=0)  # K per doubling


class PdnStage(CamelModel):
    """DCI-118: one stage of the power-delivery ladder (app/pdn.py): series
    inductance and resistance into a node whose capacitor has an ESR.
    Every value is illustrative (profiles.PDN_SOURCES says how each was
    chosen); none is a vendor figure."""

    name: str
    l_h: float = Field(gt=0)  # series inductance, henries
    r_ohm: float = Field(ge=0)  # series resistance, ohms
    c_f: float = Field(gt=0)  # shunt capacitance, farads
    esr_ohm: float = Field(ge=0)  # the capacitor's series resistance, ohms


class Pdn(CamelModel):
    """DCI-118: a die's power-delivery ladder, regulator first, die last.
    Kept in profiles.PDN beside its reasoning, not on GpuProfile, so the
    profile every response echoes serialises exactly as before."""

    vdd_v: float = Field(gt=0)  # illustrative core rail: no vendor publishes it
    tolerance: float = Field(default=0.05, gt=0, lt=1)  # epsilon: allowed sag / V
    stages: list[PdnStage] = Field(min_length=1)


class GpuProfile(CamelModel):
    """Describes the die. Everything structural derives from this (spec §3)."""

    name: str
    sm: SMGrid
    # to_camel would yield "coresPerSm"; spec (and the TS types) want "coresPerSM".
    cores_per_sm: SMGrid = Field(alias="coresPerSM")
    memory: Memory
    has_l2_bus: bool = True
    bandwidth: Bandwidth = Field(default_factory=Bandwidth)  # spec_04
    # Per-SM residency limits (spec_24). Ada defaults so every existing profile
    # (and every persisted request) stays valid untouched. Plain to_camel gives
    # maxThreadsPerSm / maxBlocksPerSm / warpSize — the same casing DeviceInfo
    # in live.py already serializes, so no PerSM-style alias here.
    max_threads_per_sm: int = Field(default=1536, ge=1)
    max_blocks_per_sm: int = Field(default=24, ge=1)
    warp_size: int = Field(default=32, ge=1)
    # Tensor-core capability (spec_23). None = scalar-only die: tensor-mode
    # requests 422 in main.py, and the engine's fallback is the scalar path.
    tensor: TensorSpec | None = None
    # Cross-navigation (spec_30): the anatomy.py DieAnatomy id this profile
    # draws, or None when the museum has no matching floorplan. Plain to_camel
    # gives "dieId" — no alias gotcha. Nulls are honest and allowed in both
    # directions; the reverse map is derived in profiles.py, never authored.
    die_id: str | None = None
    # Power constants (spec_25). Default keeps every older profile and
    # persisted request valid untouched, exactly as Bandwidth did in spec_04.
    power: Power = Field(default_factory=Power)
    # Die-to-die link (spec_27). None = no scale-up path on this die.
    link: Link | None = None
    # DCI-044: the most shared memory one SM can give a kernel, in bytes,
    # filled only from the source named in profiles.SMEM_SOURCES. None = no
    # sourced figure (the generic teaching dies); the fused-attention books
    # then use llm's stated illustrative 100 KB. Plain to_camel gives
    # "smemBytesPerSm" (checked by hand against types.ts).
    smem_bytes_per_sm: int | None = Field(default=None, ge=1)
    # DCI-001: the die's thermal network. None = no thermal model (thermal
    # requests 422 in main.py).
    thermal: Thermal | None = None

    def envelope_watts(self) -> float:
        """spec_25 derived ceiling: every lane computing while foreground
        memory streams at full rate. No state may exceed it."""
        return (
            self.power.idle_w
            + self.power.lane_w * self.total_cores()
            + self.power.byte_w * self.bandwidth.bytes_per_cycle
        )

    def total_cores(self) -> int:
        return (
            self.sm.rows
            * self.sm.cols
            * self.cores_per_sm.rows
            * self.cores_per_sm.cols
        )


class Workload(CamelModel):
    kind: Literal["matmul", "mlp_step", "llm_decode"] = "matmul"
    n: int = Field(ge=2, le=64, alias="N")
    dtype: DType = "fp32"
    seed: int = 0  # deterministic operand pattern (spec_02)
    tile_size: int = 0  # T; 0 means whole matrix / no tiling (spec_03)
    double_buffer: bool = False  # overlap next-tile load with compute (spec_05)
    steps: int = Field(default=1, ge=1, le=10)  # SGD steps for mlp_step (spec_06)
    # Rectangular matmul (spec_22): A is M×K, B is K×N, C is M×N. 0 = "= n"
    # (the sentinel), so square stays the default and every old request is
    # untouched. Explicit alias="M"/"K": to_camel would emit lowercase m/k.
    # Python field is k_dim (not k) to avoid grep-shadowing SimState.k.
    m: int = Field(default=0, alias="M")
    k_dim: int = Field(default=0, alias="K")
    # Threads per thread-block (spec_24). 0 = "derived": one output tile is one
    # block (today's implicit rule, T² cells clamped to 1024) — the default
    # reproduces existing traces exactly. A nonzero value feeds the occupancy
    # read-out only; the cell→lane mapping and trace shape are untouched.
    block_size: int = Field(default=0, ge=0, le=1024)
    # LLM decode (spec_26): starting KV-cache length (to_camel gives kvLen
    # cleanly) and the prefill contrast switch. Ignored by other kinds — both
    # carry harmless defaults, so old requests are untouched.
    kv_len: int = Field(default=8, ge=8, le=64)
    prefill: bool = False
    # Execution path (spec_23). "cuda" (the default) is the scalar path every
    # spec_01–22 trace used — byte-for-byte unchanged. "tensor" steps whole
    # mma_k-rank MMA chunks per state; mlp_step and llm_decode inherit it for
    # free because they chain engine.simulate().
    execution: Execution = "cuda"
    # NVLink scale-up (spec_27): run the matmul data-parallel across two dies
    # of the same profile, with an explicit trailing exchange phase. Default 1
    # keeps every existing trace byte-identical (the spec_05/spec_23 pattern).
    gpus: int = Field(default=1, ge=1, le=2)
    # DCI-016: ask for Summary.tile_points, the roofline chart's sweep over
    # every tile size the slider offers. Off by default, so every earlier
    # request gets the summary it always got, byte for byte.
    roofline: bool = False
    # DCI-019: how the A tile is stored in shared memory. "row" (the default)
    # is conflict-free and reproduces every earlier trace byte for byte;
    # "transposed" serialises each warp's stores gcd(T, 32) ways;
    # "transposed_padded" adds one word per row and gets every cycle back.
    smem_layout: Literal["row", "transposed", "transposed_padded"] = "row"
    # DCI-019: ask for Summary.smem (the bank read-out) even for "row". Off by
    # default so earlier requests get the summary they always got.
    banks: bool = False
    # DCI-024: ask for Summary.waves (per-SM work, makespans, stream-K).
    waves: bool = False
    # DCI-029: an illustrative LRU L2 of `l2_blocks` operand blocks (0 = no
    # cache: every load goes to memory, as before) and the order the output
    # tiles are visited. Row-major with no cache is the earlier trace exactly.
    l2_blocks: int = Field(default=0, ge=0, le=4096)
    tile_order: Literal["row", "col", "grouped"] = "row"
    group_rows: int = Field(default=2, ge=1, le=16)
    # DCI-040: pipeline parallelism for mlp_step on two dies. None keeps
    # mlp_step single-die (and gpus=2 refused for it, as spec_27 had it).
    pipeline: Literal["gpipe", "1f1b"] | None = None
    microbatches: int = Field(default=1, ge=1, le=32)
    # DCI-044: llm_decode's attention as three ops (S, softmax, P·V: the
    # default, every earlier trace) or one fused op that streams K and V
    # through on-chip blocks and never writes S or P. Other kinds ignore it.
    attention: Literal["unfused", "fused"] = "unfused"
    # DCI-044: ask for Summary.attention (the two kernels' books) even when
    # unfused. Off by default so earlier summaries keep their bytes.
    attention_books: bool = False
    # DCI-045: speculative decoding for llm_decode. 0 = off (every earlier
    # trace); k > 0 drafts k tokens per pass with a perturbed copy of the
    # target and verifies them in one k+1-row pass. draft_noise is the
    # perturbation's scale in units of each weight matrix's rms (0 = the
    # draft is the target). Explicit aliases:
    # to_camel gives "speculativeK" and "draftNoise", checked by hand.
    speculative_k: int = Field(default=0, ge=0, le=8, alias="speculativeK")
    draft_noise: float = Field(default=1.0, ge=0.0, le=2.0, alias="draftNoise")
    # DCI-001: run this matmul back to back for thermal_seconds and report the
    # die's temperature, leakage and clock (Summary.thermal). Off by default;
    # the trace itself never changes. ambient_c overrides the profile's inlet.
    thermal: bool = False
    thermal_seconds: int = Field(default=300, ge=10, le=900)
    ambient_c: float | None = Field(default=None, ge=-20.0, le=60.0)
    # DCI-118: price each power edge of the trace on the die's power-delivery
    # ladder (Summary.pdn): the lanes wake over pdn_ramp_ns (0 = at once) and
    # pdn_stretch adds a droop detector that halves the clock. Off by default
    # and dropped from the echoed workload at its defaults (see _lean_wire),
    # so every earlier response keeps its bytes. to_camel gives "pdnRampNs".
    pdn: bool = False
    pdn_ramp_ns: float = Field(default=0.0, ge=0.0, le=20000.0)
    pdn_stretch: Literal["off", "naive", "hysteresis"] = "off"
    # DCI-133: a silicon wear-out ledger over the thermal run
    # (Summary.thermal.wear); needs thermal. design_life_years is the life
    # at the reference state. Dropped from the wire at their defaults too.
    wear: bool = False
    design_life_years: float = Field(default=5.0, gt=0.0, le=50.0)

    # TI-001: where A and B start. "host" adds an upload step before the first
    # load and a download step after the last writeback. reuse_count is how
    # many multiplies share one copy of B (read only when operands="host").
    operands: Literal["resident", "host"] = "resident"
    reuse_count: int = Field(default=1, ge=1, le=1000)

    @field_validator("m", "k_dim")
    @classmethod
    def _dim_zero_or_in_range(cls, v: int) -> int:
        if v != 0 and not (2 <= v <= 64):
            raise ValueError("must be 0 (= n) or between 2 and 64")
        return v

    @model_validator(mode="after")
    def _mlp_stays_square(self) -> "Workload":
        # spec_22: mlp_step's five chained matmuls share one square shape.
        # Reject rectangular params loudly (422) rather than ignoring them.
        # spec_26: llm_decode chains square matmuls the same way, and caps N
        # at 8 (§5 — at N=8, kv_len=64 a token is already 22 matmuls).
        if self.kind in ("mlp_step", "llm_decode") and (self.m or self.k_dim):
            raise ValueError(
                f"{self.kind} is square-only: M and K must be 0 (or omitted)"
            )
        if self.kind == "llm_decode" and self.n > 8:
            raise ValueError("llm_decode caps N at 8 (spec_26 §5)")
        if self.thermal and (self.kind != "matmul" or self.gpus != 1):
            # DCI-001: one kernel on one die, back to back. Chained workloads
            # and two dies are decisions left for later (README).
            raise ValueError("thermal mode runs a single matmul on one die")
        if self.pdn and self.gpus != 1:
            # DCI-118: one die's ladder; two dies' interleaved states would
            # read as edges between different dies.
            raise ValueError("the droop model prices one die's power edges (gpus 1)")
        if self.operands == "host" and (
            self.kind != "matmul" or self.gpus != 1 or self.thermal
        ):
            # TI-001: one offload of one kernel on one die. The thermal run
            # repeats the kernel back to back, which assumes resident data.
            raise ValueError(
                "operands on the host: a single matmul on one die, without thermal mode"
            )
        if self.wear and not self.thermal:
            raise ValueError("the wear ledger integrates the thermal run: set thermal")
        if self.kind == "llm_decode" and self.speculative_k and (
            self.prefill or self.attention == "fused"
        ):
            # DCI-045: speculation is a decode technique on the three-op path.
            raise ValueError(
                "speculative decoding needs decode (prefill off) and unfused attention"
            )
        # spec_27: the spec models one matmul across two dies; the chained
        # workloads (mlp_step, llm_decode) would need an exchange per op —
        # a different lesson (pipeline/tensor parallelism, deferred in §4).
        # Refuse loudly rather than sharding only some of the chain.
        if self.pipeline is not None:
            # DCI-040: layer 1 on die 0, layer 2 on die 1, the batch cut into
            # microbatches of at least two rows (spec_22's minimum M).
            if self.kind != "mlp_step" or self.gpus != 2:
                raise ValueError("pipeline needs kind mlp_step and gpus 2")
            if self.n % self.microbatches or self.n // self.microbatches < 2:
                raise ValueError(
                    "microbatches must divide N into slices of at least two rows"
                )
        if self.kind in ("mlp_step", "llm_decode") and self.gpus > 1 and (
            self.pipeline is None
        ):
            raise ValueError(
                f"{self.kind} is single-GPU only: spec_27 scale-up applies to "
                "the plain matmul (sharding a chained workload is pipeline "
                "parallelism, deliberately out of scope)"
            )
        return self

    @model_serializer(mode="wrap")
    def _lean_wire(self, handler):
        """DCI-118/133: the new switches leave the echoed workload when they
        hold their defaults, so an earlier request's response keeps its
        bytes."""
        data = handler(self)
        for key, default in _LEAN_WORKLOAD:
            if data.get(key, default) == default:
                data.pop(key, None)
        return data


_LEAN_WORKLOAD = (
    ("pdn", False), ("pdnRampNs", 0.0), ("pdnStretch", "off"),
    ("wear", False), ("designLifeYears", 5.0),
    ("operands", "resident"), ("reuseCount", 1), ("reuse_count", 1),
    ("pdn_ramp_ns", 0.0), ("pdn_stretch", "off"), ("design_life_years", 5.0),
)


class Occupancy(CamelModel):
    """Resident-warp budget for one launch config (spec_24). Fixed at launch —
    one block_size per run — so it rides on Summary, never SimState."""

    block_size: int  # effective threads per block (derived when workload says 0)
    warps_per_block: int  # warp-granular, like hardware
    blocks_resident: int  # min(block ceiling, thread ceiling)
    occupancy_pct: float  # claimed warp slots / slots the SM could hold
    limiter: Limiter  # which ceiling ran out first ("none" at exactly 100%)


class SimState(CamelModel):
    """Pure data emitted per step; the renderer consumes this (spec §3)."""

    cycle: int
    phase: Phase
    k: int
    mac_done: int
    mac_total: int
    mem_active: bool
    core_state: list[CoreState]
    active_cores: int
    utilization: float
    # Tiling context (spec_03); null outside a tile (idle/done) and k_tile is
    # null during writeback. Tile indices are in tile units (multiply by tile_size).
    tile_row: int | None = None
    tile_col: int | None = None
    k_tile: int | None = None
    # Bandwidth model (spec_04): cores waiting on HBM, and modeled cycles this
    # event costs (loads cost more than compute -> the UI dwells on them).
    stalled: bool = False
    cycle_cost: int = 1
    # Double-buffering (spec_05): the next tile is loading in the background while
    # these cores compute (overlap -> mem_active is also true here).
    prefetching: bool = False
    # MLP op context (spec_06); null for plain matmul workloads. op_index is
    # global across steps (step_index * ops_per_step + position).
    op_index: int | None = None
    op_count: int | None = None
    op_name: str | None = None
    step_index: int | None = None
    # Tensor-core mode (spec_23): this compute step is one MMA instruction —
    # the owning SM's lanes light as a block, not per-lane — and it consumed
    # ranks_per_step k-ranks at once (the final chunk may be partial).
    mma: bool = False
    ranks_per_step: int | None = None
    # Power model (spec_25): illustrative watts this state burns, derived by
    # state_power_watts() from the fields above at trace-build time. Energy
    # over the trace is Σ power_watts × cycle_cost (the Summary ledger).
    power_watts: float = 0.0
    # NVLink scale-up (spec_27): which die this state's core_state[] describes.
    # None for single-GPU traces and for the shared idle/exchange/done states —
    # one logical trace, interleaved per-die states (the wire stays lean).
    gpu: int | None = None


class SimulateRequest(CamelModel):
    profile: GpuProfile
    workload: Workload


class RooflinePoint(CamelModel):
    """One tile size placed on the roofline (DCI-016): the workload's
    arithmetic intensity at that T, and the throughput the roof allows there,
    min(effective MACs per cycle, bytes per cycle x intensity). Illustrative
    units, like every other roofline figure."""

    tile_size: int
    arithmetic_intensity: float  # MACs per byte
    attainable_macs_per_cycle: float  # the roof's height at that intensity


class SmemInfo(CamelModel):
    """Shared-memory bank read-out (DCI-019, app/smem.py). Present when the
    layout is not "row" or the request set `banks`, so earlier summaries keep
    their bytes."""

    layout: Literal["row", "transposed", "transposed_padded"]
    banks: int
    conflict_degree: int  # worst warp's cycles for one full A-tile store
    replay_cycles: int  # extra cycles over the whole run (Σ over loads)
    store_stride_elements: int  # distance between consecutive lanes' stores
    bytes_per_tile: int  # shared memory for one full A + B tile pair
    bank_loads: list[int]  # distinct words per bank, worst warp, full tile


class PipelineOp(CamelModel):
    """One block of the DCI-040 schedule: an op (F0, B0, S1, U) or a link
    transfer (fwd, bwd) on the event schedule's clock, and the trace states
    it covers."""

    op: Literal["F0", "B0", "S1", "U", "fwd", "bwd"]
    microbatch: int | None
    die: int | None
    start: int
    end: int
    first_state: int
    last_state: int
    step: int


class PipelineInfo(CamelModel):
    """DCI-040 read-out (app/pipeline.py)."""

    schedule: Literal["gpipe", "1f1b"]
    microbatches: int
    rows_per_microbatch: int
    stage_cycles: list[int]  # [die 0, die 1] per microbatch
    op_cycles: list[int]  # [F0, B0, S1] per microbatch
    transfer_cycles: int  # each way, per microbatch
    makespan_cycles: int  # the two dies running at once
    one_die_cycles: int  # the same microbatches on one die
    speedup: float
    bubble_fraction: float  # idle share of the two dies
    stash_bytes: int  # activations die 0 holds at its peak
    timeline: list[PipelineOp]


class L2Info(CamelModel):
    """DCI-029 read-out (app/l2.py). Blocks are A or B operand slices at one
    tile and k-step; capacity is illustrative, in blocks, not real MB."""

    capacity_blocks: int
    tile_order: Literal["row", "col", "grouped"]
    group_rows: int
    block_loads: int  # 2 per load state: hits + misses
    hits: int
    misses: int
    compulsory_misses: int  # each block once
    hit_rate: float
    dram_bytes: int  # what actually crossed from memory
    compulsory_bytes: int
    no_cache_bytes: int  # = bytes_moved, every load from memory
    # per load in visit order: bit 0 = A hit, bit 1 = B hit (0..3)
    load_hits: list[int]


class WaveInfo(CamelModel):
    """Wave quantization read-out (DCI-024, app/waves.py). Cycles are the
    Counters' compute-cycle unit; the animation still draws one tile at a
    time, while these numbers assume every SM runs at once."""

    sms: int
    tiles: int
    waves: int  # ceil(tiles / sms)
    idle_sms: int  # SMs with no tile at all under data-parallel
    wave_efficiency: float  # (mac_total / S) / busiest SM's MACs, in (0, 1]
    ideal_cycles: int  # = compute_cycles_total, the even-spread figure
    makespan_dp_cycles: int
    makespan_sk_cycles: int  # includes fixup_cycles
    split_tiles: int
    fixup_cycles: int
    schedule: Literal["data_parallel", "stream_k"]  # the faster one
    serial_cycles_waves: int  # serial_cycles with the makespan as compute
    pipelined_cycles_waves: int
    sm_work_macs: list[int]  # data-parallel, per SM (capped at 512)
    sm_work_macs_sk: list[int]  # stream-K, per SM (capped at 512)


class AttentionScale(CamelModel):
    """One row of the DCI-044 books at a real size (app/attention.py): one
    head of seq_len tokens, head dimension head_dim, on `smem_bytes` of
    on-chip memory with the FlashAttention block rule."""

    seq_len: int
    head_dim: int
    dtype_bytes: float
    smem_bytes: int
    block_rows: int  # B_r
    block_cols: int  # B_c
    query_blocks: int  # T_r
    unfused_bytes: int
    fused_bytes: int
    ratio: float  # unfused / fused: above 1 the fused kernel moves less
    footprint_unfused: int  # S in memory
    footprint_fused: int  # on-chip blocks, per SM
    this_die: bool  # uses this die's smem (else a reference capacity)


class AttentionInfo(CamelModel):
    """DCI-044 read-out: the attention kernels' memory books for this run
    (the toy's blocks are the tile size) and at real sizes on this die."""

    mode: Literal["unfused", "fused"]
    block_rows: int  # B_r in this run (prefill: T; decode: one query row)
    block_cols: int  # B_c in this run (= T)
    query_blocks: int  # T_r per step (prefill) or per stream (decode)
    key_blocks: int  # T_c at the last step
    unfused_bytes: int  # attention traffic over the run, unfused kernel
    fused_bytes: int  # the same, fused kernel
    footprint_unfused: int  # largest S held in memory at once
    footprint_fused: int  # on-chip working set per SM
    smem_bytes_per_sm: int  # the die's sourced figure, or the illustrative one
    smem_sourced: bool
    scale: list[AttentionScale]


class SpecK(CamelModel):
    """DCI-045: the closed form at one draft length, at the measured alpha."""

    k: int
    verify_cost: float  # v(k): the k+1-row pass in plain decode steps
    expected_tokens: float  # (1 - a^(k+1)) / (1 - a)
    speedup: float  # expected_tokens / (k c + v(k))


class SpecInfo(CamelModel):
    """DCI-045 read-out (app/spec_decode.py)."""

    k: int
    draft_noise: float
    draft_cost: float  # c: one draft token in plain decode steps (illustrative)
    passes: int
    proposed: int  # draft tokens made (k per pass)
    evaluated: int  # proposals the rule tested (it stops at a rejection)
    accepted: int
    measured_alpha: float  # accepted / evaluated
    tokens: int  # tokens emitted over the run
    tokens_per_pass: float  # measured
    expected_tokens_per_pass: float  # closed form at the measured alpha
    cycles_per_token: float  # drafts + verification, per emitted token
    plain_cycles_per_token: float  # one plain decode step per token
    speedup_vs_plain_decode: float
    best_k: int  # closed form at the measured alpha, k in 1..8
    by_k: list[SpecK]


class ThermalSample(CamelModel):
    """DCI-001: the die at the end of one sampled second."""

    t: float  # s since the start
    t_die: float  # C
    t_sink: float  # C
    power_w: float  # heat into the die now
    leak_w: float  # of which leakage
    clock: float  # clock factor, 1 = full
    throughput: float  # work done this second relative to full clock


class WearMechanism(CamelModel):
    """DCI-133: one silicon wear-out mechanism as an acceleration factor
    relative to the reference state R (app/wearout.py):

        AF = [ f^freq_exp V^volt_exp exp((ea/k)(1/T_R - 1/T)) ]^(1/time_exp)

    with V = f in the twin. time_exp < 1 is a power law in time (NBTI's
    1/6), which enters Miner's rule with its exponents divided by it."""

    key: str
    name: str
    ea_ev: float  # activation energy, eV (of the rate, before 1/time_exp)
    volt_exp: float  # voltage exponent
    freq_exp: float  # clock exponent (EM: J ~ C V f, J^n with V ~ f)
    time_exp: float = 1.0  # m in dV ~ t^m; 1 = a plain time to failure
    weight: float  # share of the damage at R (the three sum to 1)
    source: str
    estimated: bool  # True until every constant in the row is cited


class WearLife(CamelModel):
    """DCI-133: the modelled life at one steady operating point."""

    clock: float
    inlet_c: float
    t_die: float | None  # steady die temperature; None = thermal runaway
    life_years: float | None  # None = no steady state to wear at


class WearInfo(CamelModel):
    """DCI-133 read-out (ThermalInfo.wear): the run's damage by Miner's
    rule, as relative lives under estimated constants."""

    design_life_years: float  # life at the reference state
    reference_t_die: float  # T_R: the compute-bound reference kernel at f = 1
    reference_inlet_c: float
    life_years_at_run_rate: float  # run length / damage done in it
    damage_by_mechanism: dict[str, float]  # shares of the run's damage, sum 1
    sample_rates: list[float]  # damage per year at each sample's state
    life_if_clock: list[WearLife]  # this kernel steady at f = 0.8, 0.9, 1.0
    life_if_coolant: list[WearLife]  # at f = 1, inlet 10 K colder, as is, 10 K hotter
    mechanisms: list[WearMechanism]


class ThermalInfo(CamelModel):
    """DCI-001 read-out (app/thermal.py)."""

    cooling: Literal["air", "liquid"]
    seconds: int
    sample_seconds: float
    substep_seconds: float
    t_ambient: float
    t_throttle: float
    hysteresis: float
    clock_floor: float
    r_total: float  # K/W, die to ambient
    tau_die_s: float  # R_ds C_d
    tau_sink_s: float  # R_sa C_s
    duty_compute: float  # u_c at full clock
    duty_memory: float  # u_m at full clock
    steady_t_die: float | None  # fixed point at full clock, no governor; None = runaway
    peak_t_die: float
    throttled_fraction: float  # share of time below full clock
    leak_energy_joules: float
    energy_in_joules: float
    energy_out_joules: float
    stored_joules: float
    balance_error: float  # (in - out - stored) / in
    sustained_vs_burst: float  # last quarter's mean throughput / full clock
    samples: list[ThermalSample]
    # DCI-133: the wear ledger over this run. None unless Workload.wear, and
    # then left off the wire so earlier thermal answers keep their bytes.
    wear: WearInfo | None = None

    @model_serializer(mode="wrap")
    def _lean_wire(self, handler):
        data = handler(self)
        if self.wear is None:
            data.pop("wear", None)
        return data


class PdnStageInfo(CamelModel):
    """DCI-118: one ladder stage with its derived numbers."""

    name: str
    l_h: float
    r_ohm: float
    c_f: float
    esr_ohm: float
    z_ohm: float  # sqrt(L/C)
    f_hz: float  # 1 / (2 pi sqrt(LC))
    zeta: float  # ESR / (2 Z)


class PdnEdge(CamelModel):
    """DCI-118: one power edge of the trace: the state where the watts
    changed, priced on the ladder from rest. Rises sag; falls overshoot by
    the same amount (the ladder is linear), recorded with negative amps."""

    state: int  # index into the trace
    delta_w: float
    edge_amps: float  # delta_w / vdd (negative on a fall)
    droop_mv: float  # worst excursion, load line included
    droop_beyond_loadline_mv: float
    guardband_needed_mv: float  # sag below the band the rail must be raised by (rises only)


class PdnRampRow(CamelModel):
    """DCI-118: one row of the guardband-versus-ramp table for an edge."""

    ramp_ns: float  # 0 = step
    peak_sag_mv: float
    beyond_loadline_mv: float
    bound_mv: float  # R_tot dI + max_k min(dI Z_k, 2 L_k dI / t_r): a check, not a proof
    guardband_mv: float  # beyond minus the dynamic budget, if positive
    guardband_power_cost: float  # (1 + g/V)^2 - 1 of the dynamic power, always
    ramp_work_cost: float  # t_r / 2 per edge at EDGES_PER_SECOND


class StretchInfo(CamelModel):
    """DCI-118: the droop detector on one edge (nonlinear; app/pdn.py)."""

    mode: Literal["naive", "hysteresis"]
    release_ns: float  # the ramped restore (hysteresis only)
    worst_beyond_loadline_mv: float
    trips: int
    settled_ns: float | None  # last change of clock; None = still switching at the end
    span_ns: float
    lost_ns: float  # work lost, in nanoseconds of full clock
    stretched_fraction: float  # of the span spent below full clock
    mean_clock_last_us: float  # mean clock factor over the span's last microsecond


class PdnInfo(CamelModel):
    """DCI-118 read-out for a trace (Summary.pdn): every edge priced from
    rest on the die's ladder, the worst one, and what it would take to fix
    it. Every ladder constant is illustrative."""

    vdd_v: float
    tolerance: float
    r_total_ohm: float
    ramp_ns: float
    edges_per_second: float  # the rate the work cost is quoted at (illustrative)
    stages: list[PdnStageInfo]
    edges: list[PdnEdge]
    worst_state: int | None
    worst_edge_amps: float
    worst_droop_mv: float
    worst_beyond_loadline_mv: float
    budget_mv: float  # epsilon V minus the worst edge's load line: the dynamic budget
    min_safe_ramp_ns: float | None  # for the worst edge; 0 = a step fits; None = no ramp does
    guardband_needed_mv: float
    guardband_power_cost: float
    ramp_work_cost: float
    stretch: StretchInfo | None = None


class PdnRequest(CamelModel):
    """DCI-118: POST /api/pdn — the what-if full-die edge on one profile."""

    profile: str = "H100-SXM"
    ramp_ns: float = Field(default=184.0, ge=0.0, le=20000.0)


class PdnWavePoint(CamelModel):
    t_ns: float
    v: float  # die voltage, volts (nominal minus the sag)


class PdnLadder(CamelModel):
    """DCI-118: GET /api/pdn/ladders — which profiles carry a ladder."""

    profile: str
    vdd_v: float
    tolerance: float
    stages: list[PdnStageInfo]
    source: str


class PdnView(CamelModel):
    """DCI-118: POST /api/pdn — what if every lane woke at once."""

    profile: str
    vdd_v: float
    tolerance: float
    v_min: float  # vdd (1 - tolerance)
    r_total_ohm: float
    target_impedance_ohm: float  # epsilon V / dI
    full_die_watts: float  # lane_w x lanes
    edge_amps: float
    loadline_mv: float
    budget_mv: float  # epsilon V - R_tot dI
    stages: list[PdnStageInfo]
    stage_bounds_ns: list[float]  # 2 L_k dI / budget, per stage: single-stage, undamped
    min_safe_ramp_ns: float | None
    ramp_ns: float
    wave: list[PdnWavePoint]  # the die voltage after the edge at ramp_ns
    step_wave: list[PdnWavePoint]  # and as a step, for contrast
    table: list[PdnRampRow]
    edges_per_second: float
    stretch: list[StretchInfo]  # naive, then hysteresis with a ramped release
    source: str


class WearState(CamelModel):
    """DCI-133: one operating state of the planner's mix."""

    p: float = Field(gt=0, le=1)  # share of the device's time
    coolant_c: float = Field(ge=-20, le=60)  # inlet in this state
    kernel: Literal["compute", "memory"]


def _default_mix() -> list[WearState]:
    # DCI-133's worked mix: 60 % compute, 40 % memory-bound time; coolant
    # 25 C for 40 % of the time, 35 C for 40 %, 45 C for 20 %.
    return [
        WearState(p=ks * q, coolant_c=c, kernel=k)
        for k, ks in (("compute", 0.6), ("memory", 0.4))
        for c, q in ((25.0, 0.4), (35.0, 0.4), (45.0, 0.2))
    ]


class WearPolicy(CamelModel):
    """DCI-133: POST /api/wear/plan — clocks per state under a life budget."""

    profile: str = "H100-SXM"
    states: list[WearState] = Field(default_factory=_default_mix, min_length=1, max_length=24)
    target_years: float = Field(default=5.0, gt=0, le=100)
    design_life_years: float = Field(default=5.0, gt=0, le=50)
    f_max: float = Field(default=1.1, gt=0.3, le=1.3)


class WearPlanState(CamelModel):
    p: float
    coolant_c: float
    kernel: Literal["compute", "memory"]
    knee: float  # C/L: the clock below which the kernel slows (above 1: compute-bound)
    flat_clock: float
    clock: float  # equal marginal wear at the target life
    clock_same_throughput: float  # equal marginal wear at the flat policy's throughput
    t_die: float | None  # at `clock`


class WearPlanResult(CamelModel):
    profile: str
    target_years: float
    reference_t_die: float
    flat_clock: float  # one clock everywhere that meets the target life
    flat_throughput: float
    throughput: float  # equal marginal wear at the same life
    gain: float  # throughput / flat_throughput - 1
    lam: float  # the multiplier at the target life (wear per unit throughput)
    life_same_throughput: float  # equal marginal wear at the flat throughput
    life_gain: float  # life_same_throughput / target_years - 1
    states: list[WearPlanState]
    # clocks where some state's damage rate is not convex in f (checked on an
    # 81-point grid): the planner does not need convexity, the theorem's
    # uniqueness does. Empty when every state's rate is convex.
    nonconvex_at: list[float]


class Summary(CamelModel):
    """Analytical roofline read-out for the whole workload (spec_04)."""

    bytes_moved: int
    load_cycles_total: int
    compute_cycles_total: int
    arithmetic_intensity: float  # MACs per byte moved
    ridge_point: float  # intensity where memory- and compute-bound balance
    regime: Regime
    # Scheduling cost estimates (spec_05): serial vs double-buffered.
    serial_cycles: int
    pipelined_cycles: int
    # spec_24: the launch's resident-warp budget — the other percentage,
    # deliberately next to the roofline so both read-outs ride one response.
    occupancy: Occupancy
    # Energy ledger (spec_25), stamped by engine.attach_energy() over the
    # built trace (analyze() alone is trace-free and leaves the zeros).
    # Units are frankly modeled: a "cycle" is spec_04's illustrative cycle,
    # so these are illustrative joules — the comparisons are the product.
    energy_joules: float = 0.0
    avg_power_watts: float = 0.0  # energy ÷ Σ cycle_cost
    joules_per_mac: float = 0.0  # energy ÷ macTotal — this sim's tokens/J
    # NVLink scale-up read-outs (spec_27). exchange_cycles is the all-gather's
    # modeled cost; scaleup_speedup = serial 1-GPU cycles ÷ (max(die0, die1) +
    # exchange) — always < 2, approaching 2 as N³ compute swamps N² exchange.
    # Both keep their neutral defaults when gpus=1.
    exchange_cycles: int = 0
    scaleup_speedup: float = 1.0
    # DCI-016: the same workload at every tile size the slider offers, for the
    # roofline chart's hollow dots. None unless Workload.roofline asked for it
    # (and for llm_decode's decode accounting, which tile size does not move).
    tile_points: list[RooflinePoint] | None = None
    # DCI-019: shared-memory banks. None for "row" unless Workload.banks.
    smem: SmemInfo | None = None
    # DCI-024: wave quantization. None unless Workload.waves (single die).
    waves: WaveInfo | None = None
    # DCI-029: the L2 read-out. None unless the request has a cache.
    l2: L2Info | None = None
    # DCI-040: the pipeline read-out. None unless the request pipelines.
    pipeline: PipelineInfo | None = None
    # DCI-044: attention books. None unless fused or Workload.attention_books.
    attention: AttentionInfo | None = None
    # DCI-045: speculative decoding. None unless speculativeK > 0.
    speculative: SpecInfo | None = None
    # DCI-001: the die's temperature over a long run. None unless thermal.
    thermal: ThermalInfo | None = None
    # DCI-118: the trace's power edges on the die's ladder. None unless pdn.
    pdn: PdnInfo | None = None
    # TI-001: the host link. None unless operands="host".
    host: HostTransfer | None = None

    @model_serializer(mode="wrap")
    def _lean_wire(self, handler):
        """Leave tilePoints off the wire when nobody asked for it, so a
        summary for an earlier request serialises to the bytes it always did
        (the golden dumps and digests compare whole objects)."""
        data = handler(self)
        if self.tile_points is None:
            data.pop("tilePoints", None)
            data.pop("tile_points", None)
        if self.smem is None:
            data.pop("smem", None)
        if self.waves is None:
            data.pop("waves", None)
        if self.l2 is None:
            data.pop("l2", None)
        if self.pipeline is None:
            data.pop("pipeline", None)
        if self.attention is None:
            data.pop("attention", None)
        if self.speculative is None:
            data.pop("speculative", None)
        if self.thermal is None:
            data.pop("thermal", None)
        if self.pdn is None:
            data.pop("pdn", None)
        if self.host is None:
            data.pop("host", None)
        return data


class MlpOp(CamelModel):
    """One op in the training-step pipeline (spec_06). Matmul ops carry their
    operand snapshots (display-rounded); pointwise ops carry none."""

    name: str
    # DCI-044: "fused" is the one-op attention (a = Q, b = K, no C panel).
    kind: Literal["matmul", "pointwise", "fused"]
    a: list[list[float]] | None = None
    b: list[list[float]] | None = None
    a_label: str | None = None
    b_label: str | None = None
    c_label: str | None = None


class MlpInfo(CamelModel):
    """Training-step metadata riding in the simulate response (spec_06)."""

    ops: list[MlpOp]  # steps × ops_per_step, aligned with SimState.op_index
    ops_per_step: int
    loss: list[float]  # one per step
    eta: float


class FusedBlock(CamelModel):
    """One (query block i, key block j) step of the fused attention op
    (DCI-044): the online softmax's running row maximum m, running sum l and
    unnormalised partial output O after this key block. Display-rounded."""

    op_index: int
    state_index: int  # trace position of this block's compute state
    row0: int
    row1: int
    col0: int
    col1: int
    m: list[float]
    l: list[float]  # noqa: E741 (the paper's letter)
    o: list[list[float]]


class SpecPass(CamelModel):
    """DCI-045: one speculative pass. Tokens are ids in the toy's N-token
    vocabulary; ratio[i] = min(1, p(x)/q(x)) for proposal i (the acceptance
    probability the rejection rule drew against)."""

    proposed: list[int]
    ratio: list[float]
    accepted: int
    emitted: list[int]  # accepted prefix + one target token
    kv_len: int  # target cache length when the pass began


class LlmInfo(CamelModel):
    """LLM decode metadata riding in the simulate response (spec_26). Ops
    reuse the MlpOp wire shape so OpPipeline renders them unchanged."""

    ops: list[MlpOp]  # variable per token (6+2B matmuls + 5 pointwise)
    ops_per_token: list[int]  # op-strip boundaries; Σ == len(ops)
    kv_len: list[int]  # cache length S_t per token — grows by one row
    intensity: list[float]  # the number to watch, as loss was for spec_06
    softmax_row: list[float]  # final token's stream-0 attention weights
    prefill: bool
    # DCI-044: the fused op's running statistics, one entry per (i, j) block.
    # None unless attention is fused, and then left off the wire otherwise.
    fused_blocks: list[FusedBlock] | None = None
    # DCI-045: the speculative passes. None unless speculativeK > 0.
    spec_passes: list[SpecPass] | None = None

    @model_serializer(mode="wrap")
    def _lean_wire(self, handler):
        data = handler(self)
        if self.fused_blocks is None:
            data.pop("fusedBlocks", None)
            data.pop("fused_blocks", None)
        if self.spec_passes is None:
            data.pop("specPasses", None)
            data.pop("spec_passes", None)
        return data


class SimulateResponse(CamelModel):
    profile: GpuProfile
    workload: Workload
    total_cores: int
    mac_total: int
    # Resolved dims (spec_22): the sentinel rule (0 = "= n") applied server-
    # side so the frontend never re-derives it. Square workloads echo n thrice.
    m: int
    k: int
    n: int
    tile_size: int  # effective T after clamping (spec_03)
    summary: Summary  # spec_04
    a: list[list[float]]  # operand A (spec_02; floats for mlp_step)
    b: list[list[float]]  # operand B (spec_02)
    trace: list[SimState]
    mlp: MlpInfo | None = None  # spec_06
    llm: LlmInfo | None = None  # spec_26


class TuneConfig(CamelModel):
    """One searched configuration (DCI-005). `cycles` is the Counters panel's
    figure (serial or pipelined cycles); `energy_joules` is the spec_25 ledger
    the same run would report, evaluated in closed form by app/tune.py."""

    tile_size: int  # the slider value searched (0 = whole matrix)
    effective_tile: int  # T after clamping
    double_buffer: bool
    execution: Execution
    cycles: int
    energy_joules: float
    joules_per_mac: float
    ledger_cycles: int  # Σ cycleCost of the trace the energy is billed over
    bytes_moved: int
    load_cycles: int
    compute_cycles: int
    hidden_load_fraction: float  # share of load cycles overlapped with compute
    regime: Regime


class TuneSkip(CamelModel):
    execution: Execution
    reason: str


class TuneResult(CamelModel):
    """The whole search: every configuration, the winner per objective (an
    index into `configs`), the cycles-vs-energy Pareto front, and what was
    skipped and why."""

    dtype: DType
    configs: list[TuneConfig]
    best_cycles: int
    best_energy: int
    best_joules_per_mac: int
    pareto: list[int]
    reason_cycles: str
    reason_energy: str
    skipped: list[TuneSkip]


# -- DCI-208: a mixture-of-experts layer (app/moe.py) -------------------------


class MoeParams(CamelModel):
    """The drawn case's knobs. Four experts, two per die."""

    top_k: int = Field(default=2, ge=1, le=2)
    # Zipf exponent of the router's bias: 0 is a fair router. A teaching
    # knob, not a measured router.
    skew: float = Field(default=0.5, ge=0.0, le=2.0)
    capacity_factor: float = Field(default=1.0, ge=0.5, le=8.0)
    mode: Literal["padded", "dropless"] = "padded"
    placement: Literal["index", "round_robin", "lpt"] = "index"
    router_seed: int = Field(default=0, ge=0, le=9999)


class MoeRequest(CamelModel):
    """profile and workload as /api/simulate takes them; of the workload only
    N (2 to 8 tokens, also the hidden width), dtype, tileSize, doubleBuffer
    and execution are read."""

    profile: GpuProfile
    workload: Workload
    moe: MoeParams = Field(default_factory=MoeParams)


class MoeOp(CamelModel):
    op: Literal["gate", "dispatch", "expert", "combine"]
    die: int | None = None  # None: the link
    expert: int | None = None
    rows: int = 0  # token rows computed or moved
    start: int = 0
    end: int = 0
    first_state: int = 0
    last_state: int = -1


class MoeExpert(CamelModel):
    expert: int
    die: int
    routed: int  # tokens the router sent here
    processed: int  # of those, computed
    dropped: int  # of those, passed through the residual
    rows_run: int  # matmul rows actually executed (the capacity when padded)
    cycles: int


class MoeScaleRow(CamelModel):
    """One router skew of the 64-expert, top-8, 8-GPU table (GPU/spec_moe.md).
    Drops are the normal closed form; loads are expected loads."""

    skew: float
    hottest_over_fair: float
    drop_cf100: float
    drop_cf125: float
    drop_cf150: float
    drop_cf200: float
    cf_for_one_percent: float
    busiest_index: float  # busiest GPU's load over the mean
    busiest_round_robin: float
    busiest_lpt: float
    busiest_lpt_equal: float  # LPT held to E/G experts on every GPU
    max_experts_on_a_gpu_lpt: int
    padded_over_lpt: float
    one_per_gpu_hottest: float
    replicas_hottest: int
    expert_copies: int


class MoeInfo(CamelModel):
    experts: int
    tokens: int
    hidden: int
    capacity: int | None  # slots per expert when padded, None when dropless
    routed: int
    processed: int
    dropped: int
    picks: list[list[int]]  # per token, the experts the router chose
    expert_rows: list[MoeExpert]
    die_cycles: list[int]  # expert cycles per die
    gate_cycles: list[int]
    transfer_cycles: list[int]  # dispatch, combine
    transfer_bytes: list[int]  # both directions together, dispatch, combine
    step_cycles: int
    one_die_cycles: int
    speedup: float
    padded_rows: int  # rows computed that hold no token
    timeline: list[MoeOp]
    scale: list[MoeScaleRow]
    scale_all_to_all_bytes: int
    notes: list[str]


class MoeResponse(CamelModel):
    profile: GpuProfile
    workload: Workload
    moe: MoeParams
    total_cores: int
    mac_total: int
    trace: list[SimState]
    info: MoeInfo


# -- DCI-388: accumulator precision and summation order (app/numerics.py) -----

AccDType = Literal["fp32", "fp16", "bf16"]


class NumericsParams(CamelModel):
    """How the replay rounds. The workload's dtype is the input format; these
    are the accumulator's side. chunk_sum is a modelling switch ("sum each
    step's ranks in fp32 first"), not a statement about any machine."""

    acc_dtype: AccDType = "fp32"
    chunk_sum: bool = False
    # Split-K is analysed off the trace (the engine emits no such schedule):
    # this many running sums per cell and an fp32 reduction. 1 = not asked.
    split_k: int = Field(default=1, ge=1, le=16)


class NumericsRequest(CamelModel):
    """profile and workload as /api/simulate takes them: a single matmul on
    one die whose dtype is fp32, fp16 or bf16."""

    profile: GpuProfile
    workload: Workload
    numerics: NumericsParams = Field(default_factory=NumericsParams)


class NumericsCell(CamelModel):
    i: int
    j: int
    exact: float
    rounded: float
    rel_err: float  # |rounded - exact| / sum|x|


class NumericsBound(CamelModel):
    """A worst-case bound on |computed - exact| / sum|x| for this run's
    order. None = the formula says nothing here (n u >= 1)."""

    order: Literal["running", "chunked"]
    additions: int  # rounded additions per cell in the accumulator's format
    unit_roundoff: float  # u of the accumulator
    value: float | None


class NumericsStall(CamelModel):
    """From `from_value` up, adding `term` leaves the accumulator unchanged."""

    term: float
    what: Literal["smallest", "mean", "largest"]
    from_value: float


class NumericsSplit(CamelModel):
    workers: int
    wrong_cells: int
    max_rel_err: float


class NumericsResponse(CamelModel):
    """DCI-388: the trace's own additions, rounded. Every figure is computed
    by the replay except `bound`, which is a formula. The per-state lists
    align with the trace /api/simulate returns for the same body."""

    input_dtype: AccDType
    acc_dtype: AccDType
    chunk_sum: bool
    order: Literal["running", "chunked"]  # what the run really did
    m: int
    k: int
    n: int
    tile_size: int
    states: int
    max_step_ranks: int  # ranks the largest compute step took (1 = scalar)
    c_exact: list[list[float]]
    c_rounded: list[list[float]]
    # partials[i][j][c]: the accumulator after the step that brought the cell
    # to depth chunk_ends[c].
    chunk_ends: list[int]
    partials: list[list[list[float]]]
    max_rel_err: list[float]  # per state: largest error among cells so far
    wrong_cells: list[int]  # per state: cells whose accumulator is not exact
    stalled_adds: list[int]  # per state: additions that changed nothing
    cells: int
    wrong_cells_final: int
    stalled_adds_total: int
    worst_rel_err: float
    worst_cell: NumericsCell | None
    products_rounded: int  # products fp32 could not hold exactly
    terms_are_integers: bool
    largest_exact: float  # the largest |C| cell, exact
    integers_exact_to: int  # 2^p: every integer up to here is representable
    bound: NumericsBound
    stall: list[NumericsStall]
    split: NumericsSplit | None = None
    digest: str  # sha256 of c_rounded's bits


class NumericsStudyRow(CamelModel):
    """Mean of |computed - exact| / sum|x| over the trials, by order."""

    k: int
    fp32_running: float = Field(alias="fp32Running")
    fp16_running: float = Field(alias="fp16Running")
    bf16_running: float = Field(alias="bf16Running")
    fp16_blocked16: float = Field(alias="fp16Blocked16")
    fp16_blocked_sqrt: float = Field(alias="fp16BlockedSqrt")
    fp16_chunk16_fp32: float = Field(alias="fp16Chunk16Fp32")
    fp16_split16: float = Field(alias="fp16Split16")


class NumericsBoundRow(CamelModel):
    k: int
    fp16_running: float | None = Field(alias="fp16Running")
    fp16_blocked_sqrt: float | None = Field(alias="fp16BlockedSqrt")
    fp16_chunk16_fp32: float | None = Field(alias="fp16Chunk16Fp32")
    bf16_running: float | None = Field(alias="bf16Running")
    fp32_running: float | None = Field(alias="fp32Running")


class NumericsStagnationRow(CamelModel):
    """A running sum of U x V terms (mean 1/4) inside one binade."""

    acc: AccDType
    from_value: float
    to_value: float
    spacing: float
    lost: float  # chance a term is rounded away entirely
    mean: float  # mean step, against the true 0.25
    shortfall: float  # 1 - mean / 0.25


class NumericsDrift(CamelModel):
    acc: AccDType
    k: int
    exact_mean: float  # K / 4
    model_end: float  # the mean-field walk's end value
    measured_low: float  # the study's mean relative error for the same row


class NumericsStudy(CamelModel):
    """DCI-388: seeded sums past the twin's K <= 64. Estimates of typical
    behaviour on the study's own data, not measurements of any machine."""

    seed: int
    trials: int
    positive: list[NumericsStudyRow]  # U(0,1) x U(0,1), inputs rounded to bf16
    centred: list[NumericsStudyRow]  # (2U-1) x (2U-1)
    bounds: list[NumericsBoundRow]
    stagnation: list[NumericsStagnationRow]
    drift: list[NumericsDrift]
