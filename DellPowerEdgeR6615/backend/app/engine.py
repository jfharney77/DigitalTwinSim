"""Pure engine for the Dell PowerEdge R6615.

``evaluate(dimms, dimm_gb)`` is the only place capacity and bandwidth are
computed. ``simulate(scenario)`` returns one of three traces as plain data:
the default walk from one module to twelve of the largest, and two ways to
grow the same 768 GB server to 1,536. No FastAPI, no IO, no clock, no
randomness (AST-checked).

    capacity GB  = modules x module size
    ceiling GB/s = channels with a module x 4800 MT/s x 8 bytes

Each channel has one slot, so there is no second module to slow the bus and no
slot left once all twelve are filled. The ceiling is an upper bound from
arithmetic; a program gets less, and an uneven board less again.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    BoardRequest,
    BoardVerdict,
    Contrast,
    CurveLine,
    CurvePoint,
    Growth,
    PopulateState,
    ScenarioInfo,
)
from .product import (
    BUS_MTS,
    BYTES_PER_TRANSFER,
    CHANNELS,
    CPU_BY_ID,
    DEFAULT_CPU,
    FEWEST_CORES,
    MATRIX_NOTE,
    MODULE_BY_GB,
    MODULES,
    MOST_CORES,
    SLOTS,
    SUCCESSOR_CHANNELS,
    SUCCESSOR_ONE_DPC_MTS,
    SUCCESSOR_SLOTS,
    SUCCESSOR_TWO_DPC_MTS,
    UNBALANCED,
    heatsinks,
)

DIMMS = [f"dimm-{n}" for n in range(1, SLOTS + 1)]


def ceiling_gbs(channels: int, mts: int = BUS_MTS) -> float:
    """Channels x millions of transfers a second x 8 bytes, in GB/s (10^9)."""
    return round(channels * mts * BYTES_PER_TRANSFER / 1000, 1)


def evaluate(dimms: int, dimm_gb: int) -> tuple[int, float, float | None]:
    """(capacity GB, ceiling GB/s, seconds to read it all once) for ``dimms``
    identical modules, one to a channel. ``KeyError`` for a build the board
    cannot hold or a module Dell does not list."""
    if not 0 <= dimms <= SLOTS:
        raise KeyError(f"dimms {dimms}")
    if dimm_gb not in MODULE_BY_GB:
        raise KeyError(f"dimm_gb {dimm_gb}")
    capacity = dimms * dimm_gb
    ceiling = ceiling_gbs(dimms)
    return capacity, ceiling, round(capacity / ceiling, 2) if dimms else None


def growth(dimms: int, dimm_gb: int) -> Growth:
    """The least work that doubles a board: add the same module again if the
    empty slots hold enough, otherwise take every module out, because all
    modules on the board must be the same size."""
    capacity, _, _ = evaluate(dimms, dimm_gb)
    target = 2 * capacity
    if 2 * dimms <= SLOTS:
        return Growth(
            target_gb=target, possible=True, dimm_gb=dimm_gb, modules_bought=dimms, modules_removed=0,
            ceiling_gbs=ceiling_gbs(2 * dimms),
            text=f"Add {dimms} more {dimm_gb} GB module{'s' if dimms > 1 else ''} to empty slots. Nothing comes out.",
        )
    spare = SLOTS - dimms
    room = "No slot is empty" if not spare else f"Only {spare} slot{'s are' if spare > 1 else ' is'} empty"
    # The fewest modules that reach the target exactly, at a size Dell lists.
    for module in sorted(MODULE_BY_GB, reverse=True):
        count = target // module
        if count * module == target and dimms <= count <= SLOTS:
            return Growth(
                target_gb=target, possible=True, dimm_gb=module, modules_bought=count, modules_removed=dimms,
                ceiling_gbs=ceiling_gbs(count),
                text=(
                    f"Take out all {dimms} and fit {count} x {module} GB. {room}, and every module on the board "
                    f"must be the same size."
                ),
            )
    return Growth(
        target_gb=target, possible=False, dimm_gb=0, modules_bought=0, modules_removed=0, ceiling_gbs=0.0,
        text=f"Not in this server: no listed module reaches {target:,} GB in {SLOTS} slots without dropping channels.",
    )


def judge(req: BoardRequest) -> BoardVerdict:
    """Everything the twin can say about one board and processor."""
    if not 1 <= req.dimms <= SLOTS:
        raise KeyError(f"dimms {req.dimms}")
    if req.cpu not in CPU_BY_ID:
        raise KeyError(f"cpu {req.cpu}")
    capacity, ceiling, sweep = evaluate(req.dimms, req.dimm_gb)
    cpu, module = CPU_BY_ID[req.cpu], MODULE_BY_GB[req.dimm_gb]
    balanced = req.dimms == CHANNELS
    assert sweep is not None
    return BoardVerdict(
        board=req, capacity_gb=capacity, spare_slots=SLOTS - req.dimms, bus_mts=BUS_MTS, ceiling_gbs=ceiling,
        sweep_seconds=sweep, balanced=balanced, balance_note="" if balanced else UNBALANCED,
        module_basis=module.basis, module_note=module.note, cores=cpu.cores, cpu_watts=cpu.watts,
        cpu_listed=cpu.listed, per_core_gbs=round(ceiling / cpu.cores, 1), heatsinks=list(heatsinks(cpu.watts)),
        thermal_note=MATRIX_NOTE, growth=growth(req.dimms, req.dimm_gb),
    )


def contrast() -> Contrast:
    """Every full build of this server and of its successor. The successor's
    speeds are that twin's constants (tests/test_contrast.py)."""

    def point(dimms: int, gb: int, channels: int, mts: int, basis: str) -> CurvePoint:
        return CurvePoint(dimms=dimms, dimm_gb=gb, capacity_gb=dimms * gb, mts=mts,
                          ceiling_gbs=ceiling_gbs(channels, mts), basis=basis)

    other = dict(twin_directory="DellPowerEdgeR6715", twin_port=5287)
    return Contrast(
        lines=[
            CurveLine(
                id="r6615", machine="PowerEdge R6615", how="12 modules, one per channel",
                points=[point(SLOTS, m.gb, CHANNELS, BUS_MTS, m.basis) for m in MODULES],
            ),
            CurveLine(
                id="r6715-one", machine="PowerEdge R6715", how="12 modules, one per channel", **other,
                points=[point(SUCCESSOR_CHANNELS, gb, SUCCESSOR_CHANNELS, SUCCESSOR_ONE_DPC_MTS, "twin")
                        for gb in SUCCESSOR_TWO_DPC_MTS],
            ),
            CurveLine(
                id="r6715-two", machine="PowerEdge R6715", how="24 modules, two per channel", **other,
                points=[point(SUCCESSOR_SLOTS, gb, SUCCESSOR_CHANNELS, mts, "twin")
                        for gb, mts in SUCCESSOR_TWO_DPC_MTS.items()],
            ),
        ],
        note=(
            "The R6715 figures are read from that twin, which took them from Dell's R6715 manual. "
            "All of them are ceilings, channels x MT/s x 8 bytes, not measurements."
        ),
    )


# --- The traces ---------------------------------------------------------------

STORY_ID = "one-size"
OUTGROW_ID = "outgrow"
ROOM_ID = "room-to-grow"

SCENARIOS = [
    ScenarioInfo(
        id=STORY_ID, name="From 16 GB to 3 TB",
        summary="One module, half the channels, then all twelve at four module sizes.",
        hero_metric="bandwidth ceiling",
        basis=(
            "Slot count, 3 TB maximum and 4800 MT/s: Dell's shop pages, read 2026-12-19. The ceiling is "
            "arithmetic. The 128 GB module is quoted from Dell's manual and was not read again."
        ),
    ),
    ScenarioInfo(
        id=OUTGROW_ID, name="A full board has to grow",
        summary=L(
            novice=(
                "A server bought with every memory slot filled needs twice the memory. With no empty slot "
                "anywhere, all twelve memory sticks have to come out first."
            ),
            plain="Every slot is full and the server needs twice the memory, so all twelve sticks are replaced.",
            standard="Twelve 64 GB modules must become 1,536 GB. No slot is spare, so all twelve come out.",
            technical="768 to 1,536 GB from 12 x 64: no free slot, full replacement with 12 x 128.",
            expert="12 x 64 to 12 x 128: rip and replace.",
        ),
        hero_metric="modules taken out",
        basis=(
            "The story is the twin's. That every module must be the same size is Dell's manual as quoted in "
            "this twin's specification; it was not read again."
        ),
    ),
    ScenarioInfo(
        id=ROOM_ID, name="Half filled, with room to grow",
        summary=L(
            novice=(
                "The same two sizes, bought the other way: six big memory sticks first and six more later. "
                "Nothing is thrown away, but until the second six arrive memory runs at half its top speed."
            ),
            plain="Six big sticks now and six later: nothing is replaced, but memory is limited to half speed until then.",
            standard="Six 128 GB modules, then six more. Nothing is removed; until then half the channels are empty.",
            technical="6 x 128 then 12 x 128: zero modules removed, 6 of 12 channels idle in the meantime.",
            expert="6 x 128, +6 later: half the ceiling until then.",
        ),
        hero_metric="bandwidth ceiling",
        basis=(
            "The story is the twin's. The half ceiling is channels x 4800 MT/s x 8 bytes. A search excerpt of "
            "Dell's manual says an uneven board loses performance and gives no figure."
        ),
    ),
]
SCENARIO_BY_ID = {s.id: s for s in SCENARIOS}


def _state(step: int, phase: str, label: str, description: str, regions: list[str], dimms: int, dimm_gb: int,
           *, removed: int = 0, cpu: str = DEFAULT_CPU, cost: int = 1) -> PopulateState:
    capacity, ceiling, sweep = evaluate(dimms, dimm_gb)
    cores = CPU_BY_ID[cpu].cores
    return PopulateState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        dimms=dimms, dimm_gb=dimm_gb if dimms else 0, spare_slots=SLOTS - dimms, capacity_gb=capacity,
        bus_mts=BUS_MTS if dimms else 0, ceiling_gbs=ceiling, sweep_seconds=sweep,
        balanced=dimms == CHANNELS, modules_removed=removed, cpu=cpu, cores=cores,
        per_core_gbs=round(ceiling / cores, 1), cycle_cost=cost,
    )


def _story() -> list[PopulateState]:
    one = ceiling_gbs(1)
    half = ceiling_gbs(6)
    full = ceiling_gbs(SLOTS)
    s_cap, _, s_sweep = evaluate(SLOTS, 16)
    d_cap, _, d_sweep = evaluate(SLOTS, 64)
    b_cap, _, b_sweep = evaluate(SLOTS, 256)
    few, many = CPU_BY_ID[FEWEST_CORES], CPU_BY_ID[MOST_CORES]
    few_gbs, many_gbs = round(full / few.cores, 1), round(full / many.cores, 1)
    next_one = ceiling_gbs(SUCCESSOR_CHANNELS, SUCCESSOR_ONE_DPC_MTS)
    next_two = ceiling_gbs(SUCCESSOR_CHANNELS, SUCCESSOR_TWO_DPC_MTS[64])
    return [
        _state(0, "one-module", f"One 16 GB module: one channel of twelve, {one:g} GB/s at most", L(
            novice=(
                f"The processor reaches its memory through twelve separate paths, called channels. Each "
                f"channel ends in exactly one slot. Put one memory stick in, and one channel works while "
                f"eleven stand idle. That single path can carry at most {one:g} gigabytes every second."
            ),
            plain=(
                f"Each of the twelve memory channels has one slot. With a single 16 GB stick, one channel "
                f"works and eleven sit empty: {one:g} GB/s at most."
            ),
            standard=(
                f"Twelve channels, one slot each. One module lights one channel: {BUS_MTS} MT/s x 8 bytes = "
                f"{one:g} GB/s. Eleven channels carry nothing."
            ),
            technical=f"1 of 12 channels populated: 4.8 GT/s x 8 B = {one:g} GB/s ceiling.",
            expert=f"1 x 16: 1 ch, {one:g} GB/s.",
        ), ["cpu", "dimm-1"], 1, 16),
        _state(1, "half-the-channels", f"Six 64 GB modules: 384 GB, half the ceiling at {half:g} GB/s", L(
            novice=(
                f"Six bigger sticks give plenty of memory, 384 GB. But only six of the twelve paths are in "
                f"use, so the most the processor can read is {half:g} GB a second, half of what it could "
                f"have. Dell also warns that an uneven board runs slower, without saying by how much."
            ),
            plain=(
                f"Six 64 GB sticks make 384 GB, but half the channels are still empty, so the limit is half: "
                f"{half:g} GB/s. Dell warns that uneven boards are slower still."
            ),
            standard=(
                f"384 GB on six channels: {half:g} GB/s, half the board's ceiling. An excerpt of Dell's "
                f"manual warns that unbalanced memory loses performance and gives no figure, so treat this "
                f"as an upper bound."
            ),
            technical=f"6 of 12 channels, 384 GB, {half:g} GB/s upper bound; unbalanced, loss not published.",
            expert=f"6 x 64: 384 GB, {half:g} GB/s, unbalanced.",
        ), ["cpu", *DIMMS[:6]], 6, 64),
        _state(2, "twelve-small", f"Twelve 16 GB modules: half the memory, twice the ceiling at {full:g} GB/s", L(
            novice=(
                f"Swap the six big sticks for twelve small ones. The server now holds less, only {s_cap} GB, "
                f"yet it can read twice as fast, because all twelve paths are working. {full:g} GB a second "
                f"is the most this server's memory will ever do."
            ),
            plain=(
                f"Twelve small sticks hold just {s_cap} GB, half as much as before, but every channel works "
                f"and the limit doubles to {full:g} GB/s. It goes no higher than this."
            ),
            standard=(
                f"{s_cap} GB, half the capacity of the last build and twice the bandwidth: 12 channels x "
                f"{BUS_MTS} MT/s x 8 bytes = {full:g} GB/s. This is the server's maximum. Filling slots sets "
                f"the ceiling; module size has no part in it."
            ),
            technical=f"All 12 channels at 1 DPC: {full:g} GB/s with {s_cap} GB. Ceiling reached at the smallest module.",
            expert=f"12 x 16: {s_cap} GB, {full:g} GB/s, the max.",
        ), ["cpu", *DIMMS], SLOTS, 16, cost=2),
        _state(3, "twelve-default", f"Twelve 64 GB modules: {d_cap} GB, still {full:g} GB/s", L(
            novice=(
                f"Now twelve of the stick Dell's shop page selects for you, 64 GB each. The memory is four "
                f"times larger and the speed limit has not moved. The label on that stick says 5600, but "
                f"this processor runs memory at {BUS_MTS}, so a faster label would not help either."
            ),
            plain=(
                f"Twelve 64 GB sticks, the shop page's choice: four times the memory, the same {full:g} GB/s. "
                f"They are labelled 5600 and run at {BUS_MTS}."
            ),
            standard=(
                f"The shop page's selected module. Four times the capacity, the same {full:g} GB/s. The "
                f"modules are sold as 5600 or 6400 MT/s and every processor on the page is listed as "
                f"DDR5-4800, so the label does not move the ceiling either."
            ),
            technical=f"12 x 64 RDIMM-5600 at {BUS_MTS}: {d_cap} GB, {full:g} GB/s, {d_sweep:g} s to read it all.",
            expert=f"12 x 64: {d_cap} GB, {full:g} GB/s.",
        ), DIMMS, SLOTS, 64),
        _state(4, "twelve-dense", f"Twelve 128 GB modules: 1,536 GB, still {full:g} GB/s", L(
            novice=(
                f"Double the size of every stick and the server holds 1,536 GB. The twelve paths are the "
                f"same twelve paths, so the limit is still {full:g} GB a second."
            ),
            plain=f"Sticks twice as big, so 1,536 GB. Same twelve channels, same {full:g} GB/s.",
            standard=(
                f"1,536 GB in the same twelve slots at the same {full:g} GB/s. In a server with two slots per "
                f"channel there would be another way to reach this size; here there is one."
            ),
            technical=f"12 x 128, 1 DPC: 1,536 GB, {full:g} GB/s. No 2 DPC alternative exists.",
            expert=f"12 x 128: 1.5 TB, {full:g} GB/s.",
        ), DIMMS, SLOTS, 128),
        _state(5, "twelve-largest", f"Twelve 256 GB modules: 16 times the capacity, the same {full:g} GB/s", L(
            novice=(
                f"The biggest sticks take the server to {b_cap:,} GB, Dell's 3 TB limit. That is sixteen "
                f"times the memory of the twelve small sticks, and it is read at exactly the same top speed. "
                f"So reading all of it once takes sixteen times longer: {b_sweep:g} seconds instead of "
                f"{s_sweep:g}. On this server you choose one thing, the size of the stick."
            ),
            plain=(
                f"{b_cap:,} GB is Dell's 3 TB limit: sixteen times the twelve small sticks at the same "
                f"{full:g} GB/s. Reading it all once takes {b_sweep:g} s, against {s_sweep:g} s."
            ),
            standard=(
                f"{b_cap:,} GB, Dell's 3 TB maximum. From {s_cap} GB to here capacity grew sixteen times and "
                f"the ceiling did not move, so a full read takes {b_sweep:g} s where it took {s_sweep:g} s. "
                f"Module size is the only capacity choice this board has."
            ),
            technical=(
                f"{b_cap:,} GB at {full:g} GB/s: 16x capacity, 1x bandwidth, full sweep {s_sweep:g} to "
                f"{b_sweep:g} s at the ceiling."
            ),
            expert=f"12 x 256: 3 TB, {full:g} GB/s; sweep {b_sweep:g} s.",
        ), ["cpu", *DIMMS], SLOTS, 256, cost=3),
        _state(6, "cores-share", f"Per core: {few_gbs:g} GB/s on 16 cores, {many_gbs:g} on 128", L(
            novice=(
                f"The processor's cores share that fixed amount. With Dell's smallest listed choice, "
                f"{few.cores} cores, each can have up to {few_gbs:g} GB a second. With the largest, "
                f"{many.cores} cores, each gets {many_gbs:g}. Once the board is full, choosing the processor "
                f"is the only way left to change how much each core gets."
            ),
            plain=(
                f"All cores share the {full:g} GB/s: {few_gbs:g} each on the {few.cores}-core EPYC {few.id}, "
                f"{many_gbs:g} each on the {many.cores}-core EPYC {many.id}."
            ),
            standard=(
                f"{full:g} GB/s divided by the cores: {few_gbs:g} GB/s each on the EPYC {few.id} "
                f"({few.cores} cores), {many_gbs:g} on the EPYC {many.id} ({many.cores}). With the ceiling "
                f"fixed, the processor choice decides a core's share."
            ),
            technical=f"Per-core ceiling {few_gbs:g} ({few.cores}C) to {many_gbs:g} GB/s ({many.cores}C).",
            expert=f"{few_gbs:g} to {many_gbs:g} GB/s per core.",
        ), ["cpu"], SLOTS, 256, cpu=MOST_CORES),
        _state(7, "beside-the-successor", "The same 1,536 GB on the R6715: two ways there, one here", L(
            novice=(
                f"The newer R6715 has two slots on every path. It can reach 1,536 GB with twelve big sticks "
                f"at {next_one:g} GB a second, or with twenty-four smaller ones at only {next_two:g}, because "
                f"a second stick on a path slows every path. The R6615 never faces that choice. It has one "
                f"way to 1,536 GB, and it always runs at {full:g}."
            ),
            plain=(
                f"The R6715 has twice the slots: 1,536 GB is {next_one:g} GB/s with twelve big sticks or "
                f"{next_two:g} with twenty-four smaller ones. Here there is one way, at {full:g}."
            ),
            standard=(
                f"The R6715 reaches 1,536 GB as 12 x 128 GB at {next_one:g} GB/s or 24 x 64 GB at "
                f"{next_two:g}, because a second module on a channel slows the bus. The R6615 sits between "
                f"them at {full:g} and has no second arrangement to pick."
            ),
            technical=(
                f"1.5 TB: R6715 1 DPC {next_one:g}, R6715 2 DPC {next_two:g}, R6615 {full:g} GB/s (1 DPC only)."
            ),
            expert=f"1.5 TB: R6715 {next_one:g} / {next_two:g}; R6615 {full:g}.",
        ), DIMMS, SLOTS, 128),
    ]


def _outgrow() -> list[PopulateState]:
    full = ceiling_gbs(SLOTS)
    return [
        _state(0, "bought-full", f"Bought with 12 x 64 GB: 768 GB, {full:g} GB/s, no slot spare", L(
            novice=(
                f"This server arrives with every slot filled. It is the right way to buy speed: all twelve "
                f"memory paths work, so it can read {full:g} GB a second. It also means there is nowhere to "
                f"add anything."
            ),
            plain=f"All twelve slots hold a 64 GB stick: 768 GB at the full {full:g} GB/s, and no room to add more.",
            standard=f"12 x 64 GB reaches the full {full:g} GB/s on day one. Every slot is used.",
            technical=f"12 x 64 at 1 DPC: 768 GB, {full:g} GB/s, 0 free slots.",
            expert=f"12 x 64: {full:g} GB/s, 0 free.",
        ), DIMMS, SLOTS, 64),
        _state(1, "no-slot-left", "The workload needs 1,536 GB, and there is no slot to add to", L(
            novice=(
                "Two years on, the database needs twice the memory. In many servers you would slide in "
                "another set of sticks. Here there is no empty slot, and sticks of different sizes may not "
                "be mixed, so swapping just a few is not allowed."
            ),
            plain=(
                "The database needs twice the memory. No slot is empty and sizes may not be mixed, so nothing "
                "can simply be added."
            ),
            standard=(
                "1,536 GB is needed. There is no empty slot, and Dell's rule against mixing capacities rules "
                "out replacing only some of the modules."
            ),
            technical="Target 1,536 GB: 0 free slots, no mixed capacities, so no partial upgrade exists.",
            expert="Need 1.5 TB: no free slot, no mixing.",
        ), ["cpu", *DIMMS], SLOTS, 64),
        _state(2, "all-twelve-out", "All twelve modules come out", L(
            novice=(
                "The server is switched off and all twelve working sticks are pulled. They hold 768 GB "
                "between them and none of it goes back in. For a moment the board is bare."
            ),
            plain="Power off, and all twelve good sticks come out. None goes back in.",
            standard="Powered off, twelve working modules are removed: 768 GB that this server can no longer use.",
            technical="12 of 12 RDIMMs pulled; 768 GB stranded.",
            expert="12 out, 768 GB stranded.",
        ), DIMMS, 0, 64, removed=SLOTS, cost=3),
        _state(3, "refilled", f"Refilled with 12 x 128 GB: 1,536 GB, the same {full:g} GB/s", L(
            novice=(
                f"Twelve 128 GB sticks go in. The server has the memory it needed, at the same {full:g} GB a "
                f"second as on the first day. The whole upgrade bought space, and none of it bought speed."
            ),
            plain=f"Twelve 128 GB sticks go in: twice the memory, and the same {full:g} GB/s as before.",
            standard=(
                f"12 x 128 GB: capacity doubles and the ceiling is the {full:g} GB/s it always was. Twelve "
                f"modules bought, twelve removed."
            ),
            technical=f"12 x 128: 1,536 GB, {full:g} GB/s; 12 bought, 12 removed.",
            expert=f"12 x 128: 2x GB, 1x GB/s.",
        ), DIMMS, SLOTS, 128, removed=SLOTS),
    ]


def _room() -> list[PopulateState]:
    full, half = ceiling_gbs(SLOTS), ceiling_gbs(6)
    h_sweep, f_sweep = evaluate(6, 128)[2], evaluate(SLOTS, 64)[2]
    return [
        _state(0, "bought-half", "Bought with 6 x 128 GB: 768 GB and six slots left empty", L(
            novice=(
                "This buyer knows the server will grow. They buy the same 768 GB, but as six big sticks, and "
                "leave six slots empty for later."
            ),
            plain="The same 768 GB, bought as six big sticks, with six slots kept free for later.",
            standard="The same 768 GB as six 128 GB modules, with six slots held back for growth.",
            technical="6 x 128: 768 GB, 6 slots and 6 channels unpopulated.",
            expert="6 x 128: 768 GB, 6 free.",
        ), DIMMS[:6], 6, 128),
        _state(1, "runs-at-half", f"Until then, six idle channels: {half:g} GB/s at most", L(
            novice=(
                f"The empty slots are not free of charge. Each one is a memory path doing nothing, so the "
                f"server can read {half:g} GB a second at most, half of what a full board does. Reading all "
                f"768 GB once takes at least {h_sweep:g} seconds instead of {f_sweep:g}. Dell warns the real "
                f"loss is larger and does not say how much."
            ),
            plain=(
                f"Six empty slots are six idle channels, so the limit is {half:g} GB/s, half a full board's. "
                f"Dell warns an uneven board loses more, with no figure."
            ),
            standard=(
                f"Six empty slots are six idle channels: {half:g} GB/s against {full:g}, and {h_sweep:g} s to "
                f"read 768 GB against {f_sweep:g}. This is an upper bound; the manual's warning about "
                f"unbalanced memory carries no number."
            ),
            technical=f"{half:g} of {full:g} GB/s; sweep {h_sweep:g} vs {f_sweep:g} s; unbalanced penalty unpublished.",
            expert=f"{half:g} GB/s, sweep {h_sweep:g} s, plus imbalance.",
        ), ["cpu", *DIMMS[6:]], 6, 128, cost=3),
        _state(2, "six-more", f"Six more 128 GB modules: 1,536 GB, {full:g} GB/s, nothing removed", L(
            novice=(
                f"When the day comes, six more sticks go into the empty slots. Nothing is thrown away, and "
                f"the speed limit doubles to {full:g} GB a second along with the memory. Both buyers end with "
                f"the same server. One paid with twelve discarded sticks, the other with slower memory until "
                f"today."
            ),
            plain=(
                f"Six more sticks fill the board: 1,536 GB at {full:g} GB/s, with nothing thrown away. The "
                f"price was slower memory until today."
            ),
            standard=(
                f"The board fills: 1,536 GB, {full:g} GB/s, no module removed. It ends where the full board's "
                f"upgrade ends. That buyer discarded twelve modules; this one ran at half the ceiling "
                f"until now."
            ),
            technical=f"+6 x 128: 12 channels, 1,536 GB, {full:g} GB/s, 0 removed.",
            expert=f"+6: 1.5 TB, {full:g} GB/s, 0 out.",
        ), DIMMS, SLOTS, 128),
    ]


_BUILDERS = {STORY_ID: _story, OUTGROW_ID: _outgrow, ROOM_ID: _room}


def simulate(scenario: str = STORY_ID) -> list[PopulateState]:
    """One trace, as pure data. ``KeyError`` for an unknown scenario."""
    return _BUILDERS[scenario]()
