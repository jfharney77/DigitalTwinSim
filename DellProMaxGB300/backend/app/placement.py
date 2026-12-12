"""Fill the HBM by bytes read per token, not by kind (DCI-154).

Pure arithmetic beside the engine: no IO, no randomness, no clock.

Decode is memory-bound, so a token's time is linear in the bytes it reads
from each pool: ``h / HBM_BW + l / LPDDR_BW``. Moving a byte that is read
``d`` times per token from LPDDR5X to HBM saves time in proportion to ``d``,
the item's **read density** (GB read per token per GB stored). Filling the
HBM in order of density is therefore a fractional knapsack, and the greedy
fill is optimal (``tests/test_placement.py`` checks it against brute force).

Three kinds of item: the dense layers and the KV cache are read in full on
every token (density 1); a routed expert is read when the router picks it,
so its density is its share of the routed reads over its size. The KV cache
grows with the context, so a long prompt changes what deserves the HBM.

Estimates, all labelled in the copy: the 8 GB dense part, 256 experts in
472 GB with 7 GB of routed reads per token, the Zipf popularity exponent
(fitted, not measured: :func:`calibrate_zipf` finds the exponent at which
212 GB of the hottest experts carry 4 of the 7 GB of routed reads, so the
engine's own 12 + 3 GB split comes back at zero context), and 0.1 MB of KV
cache per token of context (DeepSeek-V3's published config gives about
0.07 MB at 16-bit: 61 layers x (512 + 64) values x 2 bytes). The 32 GB the
engine keeps free of weights is kept free here too unless a case says not.
The placement is the best one; a runtime that pages its KV cache may not
let anyone pin it, and a router's popularity shifts with the prompt.
"""

from __future__ import annotations

from typing import NamedTuple

from .engine import (
    ACHIEVED_FRACTION,
    HBM_BW_GBPS,
    HBM_GB,
    HBM_GB_PER_TOKEN,
    LPDDR_BW_GBPS,
    LPDDR_GB,
    LPDDR_GB_PER_TOKEN,
    WEIGHTS_HBM_GB,
)
from .leveling import L
from .models import PlacementCase, PlacementResponse

# Estimates (see the module docstring).
DENSE_GB = 8.0
EXPERTS = 256
EXPERTS_GB = 472.0
EXPERT_READ_GB_PER_TOKEN = 7.0
KV_MB_PER_TOKEN = 0.1
# HBM the engine keeps free of weights: 252 - 220 = 32 GB.
RESERVE_GB = HBM_GB - WEIGHTS_HBM_GB
# Contexts the table and the panel show, tokens (k = 1,000).
CONTEXTS = [0, 8_000, 32_000, 128_000, 320_000]
LONG_CONTEXT = 128_000


class Item(NamedTuple):
    name: str
    kind: str  # "dense" | "expert" | "kv"
    gb: float
    read_gb_per_token: float

    @property
    def density(self) -> float:
        return self.read_gb_per_token / self.gb if self.gb else 0.0


class Placement(NamedTuple):
    # (item, GB of it placed in that pool)
    hbm: list[tuple[Item, float]]
    lpddr: list[tuple[Item, float]]

    def read(self, pool: str) -> float:
        part = self.hbm if pool == "hbm" else self.lpddr
        return sum(it.read_gb_per_token * gb / it.gb for it, gb in part if it.gb)

    def stored(self, pool: str, kind: str | None = None) -> float:
        part = self.hbm if pool == "hbm" else self.lpddr
        return sum(gb for it, gb in part if kind is None or it.kind == kind)


def place(
    items: list[Item],
    hbm_gb: float = HBM_GB,
    reserve_gb: float = RESERVE_GB,
    force_lpddr: tuple[str, ...] = (),
) -> Placement:
    """Greedy fractional fill: sort by read density (ties keep input order),
    fill ``hbm_gb - reserve_gb`` of HBM, split the boundary item, and send
    the rest to LPDDR5X. Kinds in ``force_lpddr`` never enter the HBM."""
    room = hbm_gb - reserve_gb
    order = sorted(range(len(items)), key=lambda i: -items[i].density)
    hbm: list[tuple[Item, float]] = []
    lpddr: list[tuple[Item, float]] = []
    for i in order:
        it = items[i]
        if it.kind in force_lpddr or room <= 0:
            lpddr.append((it, it.gb))
            continue
        take = min(it.gb, room)
        room -= take
        hbm.append((it, take))
        if take < it.gb:
            lpddr.append((it, it.gb - take))
    return Placement(hbm, lpddr)


def decode_tps(hbm_read: float, lpddr_read: float) -> float:
    """The engine's ``decode_rate`` without its truncation to an integer."""
    return ACHIEVED_FRACTION / (hbm_read / HBM_BW_GBPS + lpddr_read / LPDDR_BW_GBPS)


def placement_tps(p: Placement) -> float:
    return decode_tps(p.read("hbm"), p.read("lpddr"))


def expert_reads(s: float) -> list[float]:
    """Routed GB read per token by each expert, hottest first, Zipf(s)."""
    weights = [(i + 1) ** -s for i in range(EXPERTS)]
    total = sum(weights)
    return [EXPERT_READ_GB_PER_TOKEN * w / total for w in weights]


def kv_gb(context_tokens: int) -> float:
    return KV_MB_PER_TOKEN * context_tokens / 1000


def model_items(context_tokens: int, s: float) -> list[Item]:
    size = EXPERTS_GB / EXPERTS
    items = [Item("dense", "dense", DENSE_GB, DENSE_GB)]
    items += [Item(f"expert-{i}", "expert", size, r) for i, r in enumerate(expert_reads(s))]
    kv = kv_gb(context_tokens)
    if kv > 0:
        items.append(Item("kv-cache", "kv", kv, kv))
    return items


def _hot_expert_read(s: float, expert_gb: float) -> float:
    p = place(model_items(0, s), hbm_gb=DENSE_GB + expert_gb, reserve_gb=0)
    return p.read("hbm") - DENSE_GB


def calibrate_zipf() -> float:
    """The Zipf exponent at which the engine's placement (220 GB of weights in
    HBM, 12 GB of HBM reads per token) is the best placement: 212 GB of the
    hottest experts carry 12 - 8 = 4 GB of routed reads. Bisection; the hot
    share rises with ``s``."""
    target = HBM_GB_PER_TOKEN - DENSE_GB
    expert_gb = WEIGHTS_HBM_GB - DENSE_GB
    lo, hi = 0.0, 2.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if _hot_expert_read(mid, expert_gb) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


ZIPF_S = calibrate_zipf()


class Case(NamedTuple):
    context_tokens: int
    kv_in_hbm: bool
    reserve_gb: float
    s: float
    placement: Placement
    tokens_per_second: float


def run_case(
    context_tokens: int,
    kv_in_hbm: bool = True,
    reserve_gb: float = RESERVE_GB,
    s: float | None = None,
) -> Case:
    zs = ZIPF_S if s is None else s
    p = place(
        model_items(context_tokens, zs),
        reserve_gb=reserve_gb,
        force_lpddr=() if kv_in_hbm else ("kv",),
    )
    return Case(context_tokens, kv_in_hbm, reserve_gb, zs, p, placement_tps(p))


def marginal_expert_density(context_tokens: int = 0, s: float | None = None) -> float:
    """Density of the hottest expert left (partly) in LPDDR5X: what the next
    HBM gigabyte would buy if it went to an expert."""
    p = run_case(context_tokens, s=s).placement
    return max(it.density for it, _ in p.lpddr if it.kind == "expert")


# Sanity: at zero context the placement is the engine's own.
assert abs(run_case(0).placement.read("hbm") - HBM_GB_PER_TOKEN) < 1e-9
assert abs(run_case(0).placement.read("lpddr") - LPDDR_GB_PER_TOKEN) < 1e-9


# ---------------------------------------------------------------- response


def _k(tokens: int) -> str:
    return f"{tokens // 1000}k" if tokens else "no context"


def _case(id: str, label: str, c: Case) -> PlacementCase:
    p = c.placement
    r2 = lambda v: round(v, 2)  # noqa: E731
    return PlacementCase(
        id=id,
        label=label,
        context_tokens=c.context_tokens,
        kv_cache_gb=r2(kv_gb(c.context_tokens)),
        kv_in_hbm=c.kv_in_hbm,
        reserve_gb=c.reserve_gb,
        zipf_s=round(c.s, 3),
        hbm_dense_gb=r2(p.stored("hbm", "dense")),
        experts_in_hbm_gb=r2(p.stored("hbm", "expert")),
        hbm_kv_gb=r2(p.stored("hbm", "kv")),
        hbm_free_gb=r2(HBM_GB - p.stored("hbm")),
        lpddr_experts_gb=r2(p.stored("lpddr", "expert")),
        lpddr_kv_gb=r2(p.stored("lpddr", "kv")),
        hbm_read_gb_per_token=r2(p.read("hbm")),
        lpddr_read_gb_per_token=r2(p.read("lpddr")),
        tokens_per_second=round(c.tokens_per_second, 1),
    )


def placement_response() -> PlacementResponse:
    cases: list[PlacementCase] = []
    for ctx in CONTEXTS:
        cases.append(_case(f"ctx-{ctx}-kv-hbm", f"{_k(ctx)}, KV cache in HBM3e", run_case(ctx, True)))
        cases.append(
            _case(f"ctx-{ctx}-kv-lpddr", f"{_k(ctx)}, KV cache in LPDDR5X", run_case(ctx, False))
        )
    variants = [
        _case("no-free-0", "No HBM kept free, no context", run_case(0, True, reserve_gb=0)),
        _case("no-free-128k-kv-hbm", "No HBM kept free, 128k, KV in HBM3e",
              run_case(LONG_CONTEXT, True, reserve_gb=0)),
        _case("no-free-128k-kv-lpddr", "No HBM kept free, 128k, KV in LPDDR5X",
              run_case(LONG_CONTEXT, False, reserve_gb=0)),
        _case("flat-128k-kv-hbm", "Flat router, 128k, KV in HBM3e",
              run_case(LONG_CONTEXT, True, s=0.0)),
        _case("flat-128k-kv-lpddr", "Flat router, 128k, KV in LPDDR5X",
              run_case(LONG_CONTEXT, False, s=0.0)),
    ]
    return PlacementResponse(
        id="long-context",
        title="Fill the HBM by bytes read per token",
        zipf_s=round(ZIPF_S, 3),
        hbm_gb=HBM_GB,
        lpddr_gb=LPDDR_GB,
        dense_gb=DENSE_GB,
        experts=EXPERTS,
        experts_gb=EXPERTS_GB,
        kv_mb_per_token=KV_MB_PER_TOKEN,
        marginal_expert_density=round(marginal_expert_density(), 4),
        long_context_tokens=LONG_CONTEXT,
        cases=cases,
        variants=variants,
        estimates=[
            "Dense layers 8 GB, read in full every token (estimate).",
            "256 routed experts in 472 GB, 7 GB of routed reads per token (estimate).",
            f"Router popularity Zipf with exponent {ZIPF_S:.3f}, fitted so the engine's "
            "12 + 3 GB split is the best placement at zero context, not measured.",
            "KV cache 0.1 MB per token of context (estimate; DeepSeek-V3's published "
            "config works out to about 0.07 MB at 16-bit).",
            "The best placement: a runtime that pages its KV cache may not let you pin it.",
        ],
        summary=L(
            novice=(
                "The GPU's own memory (HBM) is small and very fast; the CPU's "
                "memory next to it (LPDDR5X) is big and about eighteen times "
                "slower for the GPU to read. So what goes in the fast memory "
                "should be whatever the GPU reads most often for every word "
                "it writes, not whatever kind of thing it is. The model's "
                "always-used layers are read every time. Its experts are "
                "each read only when picked, some often, most rarely. And the "
                "conversation so far (the KV cache) is read in full for every "
                "new word, and it grows as the conversation gets longer. So "
                "the conversation outranks every expert. With a long prompt "
                "of 128,000 tokens, keeping that 12.8 GB in the fast memory "
                "(and moving the rarest experts out to make room) gives about "
                "52 tokens a second; leaving it in the slow memory gives "
                "about 14. Every size and popularity figure here is an "
                "estimate, and real software may not let you choose."
            ),
            standard=(
                "Decode time is linear in the bytes each token reads from "
                "each memory, so the best placement fills HBM3e in order of "
                "read density: bytes read per token per byte stored. Dense "
                "layers and the KV cache have density 1; a routed expert's "
                "density is how often the router picks it. That is a "
                "fractional knapsack, and the greedy fill is optimal. With a "
                "Zipf router fitted to the engine's own 12 + 3 GB split "
                "(exponent about 0.31), the hottest expert left in LPDDR5X "
                "has density about 0.013, so the KV cache outranks it about "
                "75 to 1. At 128k tokens of context (12.8 GB of KV cache at "
                "an estimated 0.1 MB a token), keeping the KV cache in HBM "
                "and evicting the coldest 12.8 GB of experts gives 52.3 "
                "tokens/s; leaving it in LPDDR5X gives 14.4. At 320k it is "
                "40.5 against 6.7. With no context, the 32 GB the engine "
                "keeps free would be worth 72.5 tokens/s against 64.8 if "
                "filled with experts; the free space earns its keep only "
                "when a long context needs it. The dense size, expert count "
                "and reads, the router exponent and the KV size per token "
                "are estimates, and the twin shows the best placement, which "
                "a runtime that pages its KV cache may not reach."
            ),
            expert=(
                "Greedy fill by read density (fractional knapsack, optimal). "
                "Zipf s ≈ 0.312 reproduces 12/3 GB at 0 context; marginal "
                "expert density ≈ 0.013 vs KV 1. 128k: 52.3 tok/s KV in HBM, "
                "14.4 in LPDDR5X; 320k: 40.5 vs 6.7; 0 context, no reserve: "
                "72.5. All model shape figures are estimates."
            ),
        ),
    )
