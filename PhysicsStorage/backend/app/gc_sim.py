"""A garbage-collection simulation that checks ``flash.wa_fifo`` (DCI-023).

Never imported by ``engine.py``, ``labs.py`` or ``main.py``: it exists so a
test can confirm the closed form against a log that is actually cleaned, and
so the table in ``spec_flash_wear.md`` can be regenerated:

    cd PhysicsStorage/backend && python3 -m app.gc_sim

The model is the one the closed form assumes, built literally:

* ``blocks`` erase blocks of ``pages_per_block`` pages, one write frontier
  shared by host writes and cleaner copies (a single log, no hot/cold split).
* ``live_pages`` logical pages, every one written once before the run, then
  overwritten uniformly at random.
* When the count of erased blocks falls below ``reserve``, a victim is
  cleaned: its still-valid pages are copied to the frontier and it is erased.
  ``fifo`` takes the block that was filled longest ago; ``greedy`` takes the
  full block with the fewest valid pages.
* Warm-up and measurement are counted in whole turns of the log (programs of
  one flash-worth of pages), so a nearly full log, which programs ten pages
  per host page, warms up as thoroughly as a nearly empty one.

**The reserve and alpha.** Erased blocks waiting in reserve hold no data, so
the flash the log really cycles through is less than ``blocks`` times
``pages_per_block``. The simulation measures it instead of estimating it:
at each victim selection it counts the pages programmed and not yet erased,
``T``. Under FIFO that is exactly how many pages were programmed between the
victim's first page and its cleaning.

Two finite-block corrections turn ``T`` into the age the closed form means.
A page at offset ``u`` in the victim is ``T - u`` programs old, ``B / 2``
less than ``T`` on average (``B`` = pages per block). And programs do not
alternate evenly between host writes and copies: each cleaning cycle is a run
of ``x B`` copies followed by ``(1 - x) B`` host writes, and a victim is
always selected at the end of a host run, so a window that ends there holds
``x (1 - x) B / 2`` more host writes than its length times ``(1 - x)``
(average of ``min(r, (1 - x) B) - (1 - x) r`` over a remainder ``r`` uniform
in one cycle). That is worth ``x B / 2`` extra programs of age. Together:

    alpha_effective = live_pages / (mean(T) - (1 - x) * B / 2)

with ``x`` the measured mean valid fraction of a victim. Both corrections
vanish as blocks become small beside the log; at 512 blocks they move alpha
by about 0.1 %, which is 2 % of write amplification at alpha 0.95. The same
definition is applied to the greedy run so the two are compared on equal
flash.

Deterministic: the only randomness is a 64-bit linear congruential generator
seeded by the caller. No imports beyond ``typing``, so the module is as clean
under the purity scan as the engine, although the engine never uses it.
"""

from __future__ import annotations

from typing import NamedTuple

_MASK = (1 << 64) - 1
# Knuth's MMIX multiplier and increment.
_A = 6364136223846793005
_C = 1442695040888963407


class GcResult(NamedTuple):
    policy: str
    alpha_nominal: float      # live pages / all pages, reserve ignored
    alpha_effective: float    # live pages / flash actually in circulation
    write_amplification: float   # programs / host writes, measured
    victim_valid_fraction: float  # mean valid share of a cleaned block
    host_writes: int
    programs: int
    cleans: int


def simulate_gc(
    alpha_nominal: float,
    policy: str = "fifo",
    *,
    blocks: int = 512,
    pages_per_block: int = 64,
    reserve: int = 2,
    warm_turns: float = 6.0,
    measure_turns: float = 16.0,
    seed: int = 0,
) -> GcResult:
    if policy not in ("fifo", "greedy"):
        raise ValueError(f"unknown policy {policy!r}")
    if reserve < 2:
        raise ValueError("reserve must be at least 2 blocks: a clean may roll the frontier")
    b_pages = pages_per_block
    total = blocks * b_pages
    live = int(round(alpha_nominal * total))
    if not 0 < live <= (blocks - reserve - 1) * b_pages:
        raise ValueError("live pages do not fit beside the reserve and a frontier block")
    greedy = policy == "greedy"

    where = [-1] * live                 # logical page -> physical slot
    content = [-1] * total              # physical slot -> logical page
    valid = [0] * blocks                # valid pages per block
    free = list(range(blocks - 1, 0, -1))   # erased blocks, popped from the end
    full: list[int] = []                # full blocks in the order they filled
    full_head = 0                       # FIFO read position into ``full``
    is_full = [False] * blocks
    frontier = 0
    fill = 0                            # pages programmed in the frontier

    state = (seed * 2 + 1) & _MASK

    programs = 0
    host = 0
    cleans = 0
    valid_at_clean = 0
    programmed_at_clean = 0

    def program(lp: int) -> None:
        """Append logical page ``lp`` at the frontier."""
        nonlocal frontier, fill, programs
        old = where[lp]
        if old >= 0:
            valid[old // b_pages] -= 1
        slot = frontier * b_pages + fill
        content[slot] = lp
        where[lp] = slot
        valid[frontier] += 1
        fill += 1
        programs += 1
        if fill == b_pages:
            full.append(frontier)
            is_full[frontier] = True
            frontier = free.pop()
            fill = 0

    def clean() -> None:
        nonlocal full_head, cleans, valid_at_clean, programmed_at_clean
        if greedy:
            victim = -1
            best = b_pages + 1
            for blk in range(blocks):
                if is_full[blk] and valid[blk] < best:
                    best = valid[blk]
                    victim = blk
        else:
            victim = full[full_head]
            full_head += 1
        # Pages programmed and not yet erased, the victim's own included.
        programmed_at_clean += (blocks - len(free) - 1) * b_pages + fill
        valid_at_clean += valid[victim]
        cleans += 1
        is_full[victim] = False
        base = victim * b_pages
        for slot in range(base, base + b_pages):
            lp = content[slot]
            if lp >= 0 and where[lp] == slot:
                program(lp)
            content[slot] = -1
        free.append(victim)

    def settle() -> None:
        while len(free) < reserve:
            clean()

    # Fill: every logical page written once, in order.
    for lp in range(live):
        program(lp)
        settle()

    def run(turns: float) -> None:
        nonlocal state, host
        target = programs + int(turns * total)
        while programs < target:
            state = (state * _A + _C) & _MASK
            program((state >> 33) % live)
            host += 1
            settle()

    run(warm_turns)
    if not greedy and full_head > 4 * blocks:
        del full[:full_head]
        full_head = 0
    programs = host = cleans = valid_at_clean = programmed_at_clean = 0
    run(measure_turns)

    mean_programmed = programmed_at_clean / cleans
    x_mean = valid_at_clean / (cleans * b_pages)
    return GcResult(
        policy=policy,
        alpha_nominal=live / total,
        alpha_effective=live / (mean_programmed - (1.0 - x_mean) * b_pages / 2.0),
        write_amplification=programs / host,
        victim_valid_fraction=x_mean,
        host_writes=host,
        programs=programs,
        cleans=cleans,
    )


ALPHAS = (0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.85, 0.90, 0.95)


def table(seed: int = 0, **kw: float) -> list[tuple[GcResult, GcResult]]:
    """One (fifo, greedy) pair per alpha in ``ALPHAS``."""
    return [
        (simulate_gc(a, "fifo", seed=seed, **kw), simulate_gc(a, "greedy", seed=seed, **kw))  # type: ignore[arg-type]
        for a in ALPHAS
    ]


def _main() -> None:
    from .flash import wa_fifo

    print("| alpha nominal | alpha effective (FIFO) | WA closed form | WA FIFO sim | "
          "sim / closed | alpha effective (greedy) | WA greedy sim | greedy / closed |")
    print("|---|---|---|---|---|---|---|---|")
    for fifo, greedy in table():
        cf = wa_fifo(fifo.alpha_effective, 0.0001, 0.9999)
        cg = wa_fifo(greedy.alpha_effective, 0.0001, 0.9999)
        print(
            f"| {fifo.alpha_nominal:.2f} | {fifo.alpha_effective:.4f} | {cf:.3f} | "
            f"{fifo.write_amplification:.3f} | {fifo.write_amplification / cf:.3f} | "
            f"{greedy.alpha_effective:.4f} | {greedy.write_amplification:.3f} | "
            f"{greedy.write_amplification / cg:.3f} |"
        )


if __name__ == "__main__":
    _main()
