"""Pure engine for the DDR5 RDIMM.

``evaluate(request)`` is the only place burst time and bandwidth are
computed. ``simulate(scenario)`` returns one of three traces as plain data:
the default walk from slot power to the module's peak, the same cache line on
a DDR4 RDIMM, and a request stream that lands on one subchannel only. No
FastAPI, no IO, no clock, no randomness (AST-checked).

    burst ns       = burst length / MT/s x 1000
    subchannel GB/s = MT/s x data bits / 8 / 1000
    peak GB/s      = subchannels x subchannel GB/s

Every figure is a ceiling from arithmetic: refresh, bank conflicts, turnaround
and the controller's scheduling all take a share of it, and no share is
modelled here.
"""

from __future__ import annotations

from .leveling import L
from .models import BurstState, ChannelLoad, ModuleRequest, ModuleVerdict, ScenarioInfo
from .product import (
    BULK_V,
    BURST_LENGTH,
    CACHE_LINE_BYTES,
    DATA_BITS,
    DDR4_BURST_LENGTH,
    DDR4_DATA_BITS,
    DDR4_ECC_BITS,
    DDR4_MTS,
    DDR4_VDD_V,
    DEFAULT_MTS,
    ECC_BITS,
    SPEEDS_MTS,
    SUBCHANNELS,
    VDD_V,
)

#: Region ids, so the anatomy, the tour and the tests agree on spelling.
SIDE_A = ["dram-a", "ecc-a"]
SIDE_B = ["dram-b", "ecc-b"]
EDGES = ["edge-a", "edge-b"]
SENSORS = ["spd-hub", "ts-0", "ts-1"]


def burst_ns(mts: int, burst_length: int = BURST_LENGTH) -> float:
    """One burst on one channel, in nanoseconds."""
    return round(burst_length * 1000 / mts, 3)


def channel_gbs(mts: int, bits: int = DATA_BITS) -> float:
    """Data bandwidth of one channel at ``mts``, in GB/s (10^9 bytes)."""
    return round(mts * bits / 8 / 1000, 1)


def peak_gbs(mts: int, channels: int = SUBCHANNELS, bits: int = DATA_BITS) -> float:
    return round(channels * mts * bits / 8 / 1000, 1)


def bytes_per_burst(bits: int, burst_length: int) -> int:
    return bits * burst_length // 8


def evaluate(req: ModuleRequest) -> ModuleVerdict:
    """A request stream of ``lines`` 64-byte reads, ``share_on_a`` percent of
    them mapped to subchannel A. Each subchannel moves one line per burst and
    the two run independently, so the stream finishes when the busier one
    does. ``KeyError`` for a speed or a share the twin does not offer."""
    if req.mts not in SPEEDS_MTS:
        raise KeyError(f"mts {req.mts}")
    if not 0 <= req.share_on_a <= 100:
        raise KeyError(f"share_on_a {req.share_on_a}")
    if not 1 <= req.lines <= 1_000_000:
        raise KeyError(f"lines {req.lines}")
    on_a = round(req.lines * req.share_on_a / 100)
    on_b = req.lines - on_a
    per_line = BURST_LENGTH * 1000 / req.mts            # exact, ns
    ecc_per_line = bytes_per_burst(ECC_BITS, BURST_LENGTH)
    loads = [
        ChannelLoad(id=side, lines=n, data_bytes=n * CACHE_LINE_BYTES, ecc_bytes=n * ecc_per_line,
                    busy_ns=round(n * per_line, 1))
        for side, n in (("a", on_a), ("b", on_b))
    ]
    finish = max(on_a, on_b) * per_line
    delivered = round(req.lines * CACHE_LINE_BYTES / finish, 1)
    peak = peak_gbs(req.mts)
    lopsided = abs(on_a - on_b)
    if lopsided == 0:
        note = "Both subchannels carry the same number of lines, so the stream runs at the module's peak."
    elif min(on_a, on_b) == 0:
        note = "Every line maps to one subchannel. The other has nothing to do, so the stream gets half the peak."
    else:
        note = (
            f"The busier subchannel carries {lopsided:,} more line{'s' if lopsided > 1 else ''} than the other, "
            f"and the stream waits for it."
        )
    return ModuleVerdict(
        request=req, burst_ns=burst_ns(req.mts), subchannel_gbs=channel_gbs(req.mts), peak_gbs=peak,
        channels=loads, finish_ns=round(finish, 1), delivered_gbs=delivered,
        of_peak=round(delivered / peak, 3),
        ddr4_gbs=peak_gbs(DDR4_MTS, 1, DDR4_DATA_BITS),
        wide_bus_gbs=peak_gbs(req.mts, 1, 64),
        note=note,
    )


# --- The traces ---------------------------------------------------------------

STORY_ID = "first-cache-line"
DDR4_ID = "ddr4"
ONE_SIDED_ID = "one-sided"

SCENARIOS = [
    ScenarioInfo(
        id=STORY_ID, name="From slot power to two cache lines",
        summary="12 V in, 1.1 V made on the module, the SPD hub read, then one burst on each subchannel.",
        hero_metric="peak bandwidth",
        basis=(
            "Two 40-bit subchannels, BL16 and 64 bytes a burst, the 12 V PMIC and its 1.1 V VDD, the SPD hub "
            "on I3C, two temperature sensors and the shared RCD: Rambus's DDR5 pages, read 2026-12-21. "
            "DDR5-5600 is a JEDEC speed bin that was not read; the bandwidth is arithmetic."
        ),
    ),
    ScenarioInfo(
        id=DDR4_ID, name="The same cache line on DDR4",
        summary=L(
            novice=(
                "The memory stick DDR5 replaced reads the same 64 bytes as one wide path in eight steps, and "
                "the board, not the stick, makes its power."
            ),
            plain="A DDR4 stick: one 64-bit path, eight beats to a cache line, and its power made on the board.",
            standard="A DDR4-3200 RDIMM moves the same 64-byte line on one 72-bit channel in eight beats.",
            technical="DDR4-3200 RDIMM: 1 x 72-bit channel, BL8, 64 B in 2.5 ns, 25.6 GB/s.",
            expert="DDR4-3200: 1 ch x 64b, BL8, 25.6 GB/s.",
        ),
        hero_metric="peak bandwidth",
        basis=(
            "The 72-bit bus and BL8: Rambus's DDR5 blog, read 2026-12-21. DDR4-3200 and DDR4's 1.2 V are JEDEC "
            "figures that were not read."
        ),
    ),
    ScenarioInfo(
        id=ONE_SIDED_ID, name="Every line on one subchannel",
        summary=L(
            novice=(
                "Two halves only help if the work is shared between them. Here every request goes to one half, "
                "and the other half waits."
            ),
            plain="A stream that only uses one half of the stick gets half the speed, until it is spread over both.",
            standard="1,024 lines that all map to subchannel A run at half the peak; spread evenly, they run at all of it.",
            technical="1,024 x 64 B on A only: 22.4 GB/s; interleaved 512/512: 44.8 GB/s.",
            expert="All on A: 50%; interleaved: 100%.",
        ),
        hero_metric="delivered bandwidth",
        basis=(
            "The story is the twin's. Which address bits pick the subchannel is the memory controller's choice "
            "and is not published for any one processor here."
        ),
    ),
]
SCENARIO_BY_ID = {s.id: s for s in SCENARIOS}

_BURST = burst_ns(DEFAULT_MTS)
_SUB = channel_gbs(DEFAULT_MTS)
_PEAK = peak_gbs(DEFAULT_MTS)
_DDR4_BURST = burst_ns(DDR4_MTS, DDR4_BURST_LENGTH)
_DDR4_PEAK = peak_gbs(DDR4_MTS, 1, DDR4_DATA_BITS)
_ECC5 = bytes_per_burst(ECC_BITS, BURST_LENGTH)
_ECC4 = bytes_per_burst(DDR4_ECC_BITS, DDR4_BURST_LENGTH)


def _ddr5(step: int, phase: str, label: str, description: str, regions: list[str], *, powered: bool = True,
          lines: int = 0, busy: int = 0, delivered: float = 0.0, cost: int = 1) -> BurstState:
    return BurstState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        generation="DDR5", mts=DEFAULT_MTS, board_volts=BULK_V, dram_volts=VDD_V if powered else 0.0,
        rail_made_on="module" if powered else "none", channels=SUBCHANNELS, bus_bits=DATA_BITS,
        lines_in_flight=lines, channels_busy=busy, data_bytes=lines * CACHE_LINE_BYTES, ecc_bytes=lines * _ECC5,
        burst_ns=_BURST if lines else 0.0, peak_gbs=_PEAK, delivered_gbs=delivered, cycle_cost=cost,
    )


def _ddr4(step: int, phase: str, label: str, description: str, regions: list[str], *, lines: int = 0,
          delivered: float = 0.0, cost: int = 1) -> BurstState:
    return BurstState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        generation="DDR4", mts=DDR4_MTS, board_volts=DDR4_VDD_V, dram_volts=DDR4_VDD_V, rail_made_on="board",
        channels=1, bus_bits=DDR4_DATA_BITS, lines_in_flight=lines, channels_busy=1 if lines else 0,
        data_bytes=lines * CACHE_LINE_BYTES, ecc_bytes=lines * _ECC4, burst_ns=_DDR4_BURST if lines else 0.0,
        peak_gbs=_DDR4_PEAK, delivered_gbs=delivered, cycle_cost=cost,
    )


def _story() -> list[BurstState]:
    v = f"{VDD_V:g}"
    return [
        _ddr5(0, "slot-power", "The slot gives 12 V, and nothing at DRAM voltage", L(
            novice=(
                "The memory stick is pushed into its slot and the server switches on. The board sends it 12 "
                "volts, the same voltage that feeds the server's fans. Memory chips run on about one volt, and "
                "nothing on the board makes that for them. The stick has to make it itself."
            ),
            plain=(
                "Power on. The slot feeds the stick 12 V. The memory chips need about 1 V, and the board does "
                "not supply it: the stick makes its own."
            ),
            standard=(
                f"At power-on the slot delivers 12 V. No pin carries the DRAM's {v} V: on DDR5 that rail is not "
                f"the motherboard's job any more."
            ),
            technical=f"Slot supplies 12 V bulk to the PMIC; no {v} V VDD on the connector.",
            expert="12 V bulk in; VDD not on the slot.",
        ), ["pmic", *EDGES], powered=False),
        _ddr5(1, "pmic-rails", f"The module's own PMIC turns 12 V into {v} V", L(
            novice=(
                f"A small power chip on the stick, called the PMIC, turns the 12 volts into the {v} volts the "
                f"memory chips need. In older memory that conversion happened on the motherboard and travelled "
                f"through the slot. Making it right next to the chips keeps the voltage steady when they all "
                f"draw current at once."
            ),
            plain=(
                f"A power chip on the stick, the PMIC, makes the chips' {v} V from the 12 V. On DDR4 the board "
                f"made it; making it beside the chips keeps it steadier."
            ),
            standard=(
                f"The PMIC on the module makes the {v} V VDD from 12 V and feeds all forty DRAMs. Regulation has "
                f"moved from the motherboard onto the DIMM, a short path from regulator to chip."
            ),
            technical=f"On-DIMM PMIC: 12 V to {v} V VDD for 40 x4 DRAMs; regulation moved off the board.",
            expert=f"PMIC: 12 V to {v} V on-module.",
        ), ["pmic", *SIDE_A, *SIDE_B]),
        _ddr5(2, "spd-hub", "The host reads what the module is, over I3C", L(
            novice=(
                "Before using the memory, the server asks the stick what it is: its size, its speed, its "
                "timings. A chip called the SPD hub answers, over a slow side line separate from the data. "
                "Two more tiny chips report the stick's temperature, one at each end."
            ),
            plain=(
                "The server asks the stick's SPD hub for its size, speed and timings over a separate side bus. "
                "Two temperature sensors report from the ends."
            ),
            standard=(
                "The memory controller reads the SPD hub over the I3C sideband: capacity, speed bin and "
                "timings. The hub and the module's two temperature sensors report on that bus, not on the data "
                "pins."
            ),
            technical="SPD hub on I3C (sideband): config and timings read at boot; hub plus TS0/TS1 report temperature.",
            expert="SPD5 hub over I3C; TS0, TS1.",
        ), list(SENSORS)),
        _ddr5(3, "rcd-shared", "One RCD, two command buses", L(
            novice=(
                "The chip in the middle is the RCD. The server's commands, like read this or write that, "
                "arrive there first, and it passes them on to the memory chips. On DDR5 it sends them out on "
                "two separate sides: one for the left half of the stick and one for the right."
            ),
            plain=(
                "Commands reach the RCD in the middle first, and it re-sends them to the chips, separately to "
                "the left half and the right half."
            ),
            standard=(
                "The registering clock driver buffers command and address for the whole module and drives "
                "them out separately to the left and right halves. One RCD, two independent subchannels behind it."
            ),
            technical="Shared RCD: buffered CA, separate outputs per side, one per 40-bit subchannel.",
            expert="1 RCD, 2 CA ports.",
        ), ["rcd", *SIDE_A, *SIDE_B]),
        _ddr5(4, "one-burst", f"Subchannel A: one 64-byte cache line in 16 beats, {_BURST:g} ns", L(
            novice=(
                f"The processor asks for 64 bytes, one cache line, the amount it always fetches at a time. "
                f"The left half of the stick answers on its own 32 data wires. It takes sixteen beats to send "
                f"64 bytes that way, about {_BURST:.1f} billionths of a second at 5600. Eight more wires carry "
                f"check bits, so the server can catch errors."
            ),
            plain=(
                f"One 64-byte request goes to the left half. It sends the whole line over 32 wires in 16 beats, "
                f"{_BURST:g} ns, with 16 bytes of check bits on 8 more wires."
            ),
            standard=(
                f"A read on subchannel A: 32 data bits x 16 beats = 64 bytes, one whole cache line, in {_BURST:g} "
                f"ns at {DEFAULT_MTS} MT/s. Its 8 ECC bits carry {_ECC5} more bytes. One subchannel is "
                f"{_SUB:g} GB/s."
            ),
            technical=(
                f"Subchannel A, BL16 x 32b: 64 B + {_ECC5} B ECC in {_BURST:g} ns; {_SUB:g} GB/s per subchannel."
            ),
            expert=f"A: BL16, 64 B, {_BURST:g} ns, {_SUB:g} GB/s.",
        ), ["rcd", "dram-a", "ecc-a", "edge-a"], lines=1, busy=1, delivered=_SUB, cost=2),
        _ddr5(5, "two-at-once", f"Subchannel B fetches another line in the same {_BURST:g} ns", L(
            novice=(
                f"While the left half is busy, the right half takes a different request, for a different "
                f"address, and answers it at the same time. Two cache lines arrive in the time one takes. That "
                f"is the idea of DDR5: one memory stick behaves as two independent memories, each fetching a "
                f"whole cache line by itself."
            ),
            plain=(
                f"The right half takes a second request for a different address and serves it in the same "
                f"{_BURST:g} ns. One stick, two memories working at once."
            ),
            standard=(
                f"Subchannel B answers a second, unrelated request in the same {_BURST:g} ns: two 64-byte lines "
                f"in flight, {2 * _ECC5} bytes of ECC beside them. One module is two channels, and each one "
                f"returns a whole cache line on its own."
            ),
            technical=(
                f"A and B independent: 2 x 64 B in {_BURST:g} ns, {_PEAK:g} GB/s. Two requests in flight per DIMM."
            ),
            expert=f"A + B: 2 lines per {_BURST:g} ns, {_PEAK:g} GB/s.",
        ), ["rcd", *SIDE_A, *SIDE_B, *EDGES], lines=2, busy=2, delivered=_PEAK, cost=3),
        _ddr5(6, "same-peak", f"{_PEAK:g} GB/s: two halves, the same peak as one 64-bit bus", L(
            novice=(
                f"Add the halves together and the stick moves at most {_PEAK:g} gigabytes a second. A single "
                f"64-wire path at the same speed would move exactly as much. So splitting the stick does not "
                f"make it faster at its best. It means two requests can be worked on at once, so less time is "
                f"lost waiting. The older DDR4 stick at its top speed manages {_DDR4_PEAK:g}."
            ),
            plain=(
                f"Together the halves top out at {_PEAK:g} GB/s, the same as one 64-bit path at 5600. The split "
                f"buys two requests at once, not a higher peak. DDR4-3200 tops out at {_DDR4_PEAK:g}."
            ),
            standard=(
                f"Peak: 2 x {_SUB:g} = {_PEAK:g} GB/s, exactly what one 64-bit channel would carry at "
                f"{DEFAULT_MTS} MT/s. The second subchannel doubles the requests in flight, not the peak. "
                f"DDR4-3200's {_DDR4_PEAK:g} GB/s is lower because its transfer rate is lower."
            ),
            technical=(
                f"2 x 32b x {DEFAULT_MTS} = 1 x 64b x {DEFAULT_MTS} = {_PEAK:g} GB/s. Concurrency, not peak; "
                f"DDR4-3200 {_DDR4_PEAK:g}."
            ),
            expert=f"{_PEAK:g} GB/s = 64b at 5600; DDR4-3200 {_DDR4_PEAK:g}.",
        ), [*SIDE_A, *SIDE_B], lines=2, busy=2, delivered=_PEAK),
    ]


def _ddr4_story() -> list[BurstState]:
    return [
        _ddr4(0, "ddr4-one-bus", "A DDR4 RDIMM: one 72-bit channel, powered from the board", L(
            novice=(
                "Here is the same job on the older DDR4 stick. All of its chips form one wide path of 64 data "
                "wires plus 8 for checking. There is no power chip on the stick: the motherboard makes the "
                "memory's voltage and sends it through the slot."
            ),
            plain=(
                "On DDR4 the whole stick is one 64-bit path, plus 8 check bits. The board makes the chips' "
                "voltage and sends it through the slot."
            ),
            standard=(
                f"A DDR4 RDIMM is one 72-bit channel: 64 data bits and 8 ECC across the whole module. Its "
                f"{DDR4_VDD_V:g} V rail is made on the motherboard, not on the module."
            ),
            technical=f"DDR4 RDIMM: 1 x 72b channel; VDD {DDR4_VDD_V:g} V regulated on the board.",
            expert=f"DDR4: 1 x 72b, board VDD {DDR4_VDD_V:g} V.",
        ), [*SIDE_A, *SIDE_B, *EDGES]),
        _ddr4(1, "ddr4-one-line", f"One 64-byte line in 8 beats, {_DDR4_BURST:g} ns", L(
            novice=(
                f"The processor asks for its 64 bytes. All 64 wires answer together, so eight beats are enough. "
                f"At 3200 that takes {_DDR4_BURST:g} billionths of a second. The check bits travel alongside: "
                f"{_ECC4} bytes, half what a DDR5 stick sends per line."
            ),
            plain=(
                f"One 64-byte line over all 64 wires in 8 beats: {_DDR4_BURST:g} ns at 3200, with {_ECC4} bytes "
                f"of check bits."
            ),
            standard=(
                f"64 data bits x 8 beats = 64 bytes in {_DDR4_BURST:g} ns at {DDR4_MTS} MT/s, with {_ECC4} bytes "
                f"of ECC. DDR5 spends {_ECC5} bytes of ECC on the same line, because each 32-bit subchannel "
                f"carries 8 ECC bits of its own."
            ),
            technical=f"BL8 x 64b: 64 B + {_ECC4} B ECC in {_DDR4_BURST:g} ns. ECC 12.5% of data; DDR5 RDIMM 25%.",
            expert=f"BL8, 64 B, {_DDR4_BURST:g} ns, ECC 1/8.",
        ), [*SIDE_A, *SIDE_B, *EDGES], lines=1, delivered=_DDR4_PEAK, cost=2),
        _ddr4(2, "ddr4-peak", f"{_DDR4_PEAK:g} GB/s, one request at a time", L(
            novice=(
                f"That is the most this stick can do: {_DDR4_PEAK:g} gigabytes a second, one request at a "
                f"time. The DDR5 stick reaches {_PEAK:g}, mostly because it runs at a faster speed, and it can "
                f"also work on two requests at once."
            ),
            plain=(
                f"DDR4-3200 peaks at {_DDR4_PEAK:g} GB/s with one request at a time. DDR5-5600 reaches "
                f"{_PEAK:g}, from its higher rate, with two at a time."
            ),
            standard=(
                f"{_DDR4_PEAK:g} GB/s, one line in flight per module. DDR5-5600's {_PEAK:g} GB/s comes from the "
                f"transfer rate; the subchannels add a second request in flight on top."
            ),
            technical=f"DDR4-3200 {_DDR4_PEAK:g} GB/s, 1 in flight; DDR5-5600 {_PEAK:g} GB/s, 2 in flight.",
            expert=f"{_DDR4_PEAK:g} vs {_PEAK:g} GB/s; 1 vs 2 in flight.",
        ), [*SIDE_A, *SIDE_B], lines=1, delivered=_DDR4_PEAK),
    ]


def _one_sided() -> list[BurstState]:
    lopsided = evaluate(ModuleRequest(mts=DEFAULT_MTS, lines=1024, share_on_a=100))
    even = evaluate(ModuleRequest(mts=DEFAULT_MTS, lines=1024, share_on_a=50))
    slow, fast = lopsided.finish_ns, even.finish_ns
    return [
        _ddr5(0, "all-on-a", "1,024 lines, every one on subchannel A", L(
            novice=(
                "A program reads 1,024 cache lines, and by bad luck every address it uses belongs to the left "
                "half of the stick. Which half an address belongs to is decided by the processor's memory "
                "controller, not by the program."
            ),
            plain=(
                "A program reads 1,024 cache lines, and every one maps to the left half. The memory controller "
                "decides which half an address goes to."
            ),
            standard=(
                "1,024 reads whose addresses all map to subchannel A. The controller's address mapping picks the "
                "subchannel; this stream defeats it."
            ),
            technical="1,024 x 64 B reads, 100% mapped to subchannel A by the controller's address hash.",
            expert="1,024 lines, all on A.",
        ), ["rcd", "dram-a", "ecc-a", "edge-a"], lines=1, busy=1, delivered=lopsided.delivered_gbs),
        _ddr5(1, "b-waits", f"Subchannel B waits: {lopsided.delivered_gbs:g} GB/s, half the peak", L(
            novice=(
                f"The left half works through all 1,024 lines one after another, which takes about "
                f"{slow / 1000:.1f} millionths of a second. The right half has nothing to do the whole time. "
                f"The stick delivers {lopsided.delivered_gbs:g} gigabytes a second, half of what it could."
            ),
            plain=(
                f"A carries all 1,024 lines in {slow:,.0f} ns while B sits idle: {lopsided.delivered_gbs:g} "
                f"GB/s, half the {_PEAK:g} peak."
            ),
            standard=(
                f"Subchannel A is busy for {slow:,.1f} ns and B for none of it. The module delivers "
                f"{lopsided.delivered_gbs:g} GB/s of its {_PEAK:g}: a second channel only helps when the stream "
                f"reaches it."
            ),
            technical=f"A busy {slow:,.1f} ns, B idle: {lopsided.delivered_gbs:g} of {_PEAK:g} GB/s ({lopsided.of_peak:.0%}).",
            expert=f"{lopsided.delivered_gbs:g} GB/s, B idle.",
        ), ["dram-b", "ecc-b"], lines=1, busy=1, delivered=lopsided.delivered_gbs, cost=2),
        _ddr5(2, "interleaved", f"Spread 512 and 512: {even.delivered_gbs:g} GB/s in {fast:,.1f} ns", L(
            novice=(
                f"Now the same 1,024 lines are shared evenly, 512 to each half. Both work at once and the job "
                f"is done in half the time, about {fast / 1000:.1f} millionths of a second. That is the full "
                f"{even.delivered_gbs:g} gigabytes a second."
            ),
            plain=(
                f"Split 512 and 512, both halves work at once: done in {fast:,.0f} ns at the full "
                f"{even.delivered_gbs:g} GB/s."
            ),
            standard=(
                f"Interleaved, 512 lines on each subchannel: {fast:,.1f} ns, {even.delivered_gbs:g} GB/s, the "
                f"whole peak. Same lines, same module, half the time."
            ),
            technical=f"512/512: {fast:,.1f} ns, {even.delivered_gbs:g} GB/s, 100% of peak.",
            expert=f"512/512: {even.delivered_gbs:g} GB/s.",
        ), ["rcd", *SIDE_A, *SIDE_B, *EDGES], lines=2, busy=2, delivered=even.delivered_gbs),
    ]


_BUILDERS = {STORY_ID: _story, DDR4_ID: _ddr4_story, ONE_SIDED_ID: _one_sided}


def simulate(scenario: str = STORY_ID) -> list[BurstState]:
    """One trace, as pure data. ``KeyError`` for an unknown scenario."""
    return _BUILDERS[scenario]()
