"""Pure trace engine for the Dell 15 (DC15250).

``simulate(scenario)`` returns nine steps: the laptop as dell.com sells it
(one 16 GB module, one slot empty), its boot, the memory it finds, the name
the driver gives the graphics, one illustrative pass, a swap to two modules,
the reboot, the same pass again, and a summary. No FastAPI, no IO, no timers,
no randomness; the frontend owns the playback clock.

Every memory figure is computed in ``app/memory.py`` from the module count and
the transfer rate. The identity: bandwidth in use plus bandwidth left on the
table is the two-channel figure on every step.

The step durations are pacing for the clock field, not measurements.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import memory
from .leveling import L
from .models import ChannelState, Roofline, RooflinePoint, Scenario
from .profiles import DELL, ESTIMATE, INTEL

PHASE_ORDER = (
    "boxed", "boot", "enumerate", "brand", "render", "upgrade", "reboot",
    "render2", "done",
)

AS_SOLD = "as-sold"
DATA_ONLY = "data-only-type-c"
HEAVY = "compute-bound-pass"


@dataclass(frozen=True)
class Build:
    """What a scenario changes: the transfer rate and the workload. The two
    module layouts are the same in all of them."""

    id: str
    speed_mts: int
    workload_flop_per_byte: float
    # Why the memory runs at this rate, in three registers.
    speed_novice: str
    speed_standard: str
    speed_expert: str


BUILDS: dict[str, Build] = {
    AS_SOLD: Build(
        id=AS_SOLD,
        speed_mts=DELL["ddr5_mts_dp_pd_chassis"],
        workload_flop_per_byte=ESTIMATE["workload_flop_per_byte"],
        speed_novice=(
            "The shop page says the stick can go up to 5600, but Intel says "
            "this processor stops at 5200, and Dell's manual gives 5200 for "
            "the laptop body whose USB-C socket can drive a monitor."
        ),
        speed_standard=(
            "dell.com rates the module up to 5600 MT/s; 5200 is the "
            "processor's DDR5 limit on Intel's page and the manual's figure "
            "for the chassis whose USB-C port has DisplayPort and Power "
            "Delivery."
        ),
        speed_expert="Module rated 5600; 5200 per Intel and the manual (DP/PD chassis).",
    ),
    DATA_ONLY: Build(
        id=DATA_ONLY,
        speed_mts=DELL["ddr5_mts_data_only_chassis"],
        workload_flop_per_byte=ESTIMATE["workload_flop_per_byte"],
        speed_novice=(
            "The shop page says the stick can go up to 5600, but Dell's "
            "manual gives 4400 for the laptop body whose USB-C socket only "
            "carries data. The manual does not say why."
        ),
        speed_standard=(
            "dell.com rates the module up to 5600 MT/s; 4400 is the manual's "
            "figure for the chassis whose USB-C port is data only. The "
            "manual gives no reason for the lower rate."
        ),
        speed_expert="Module rated 5600; 4400 per the manual (data-only chassis).",
    ),
    HEAVY: Build(
        id=HEAVY,
        speed_mts=DELL["ddr5_mts_dp_pd_chassis"],
        workload_flop_per_byte=ESTIMATE["heavy_workload_flop_per_byte"],
        speed_novice=(
            "The shop page says the stick can go up to 5600, but Intel says "
            "this processor stops at 5200, and Dell's manual gives 5200 for "
            "the laptop body whose USB-C socket can drive a monitor."
        ),
        speed_standard=(
            "dell.com rates the module up to 5600 MT/s; 5200 is the "
            "processor's DDR5 limit on Intel's page and the manual's figure "
            "for the chassis whose USB-C port has DisplayPort and Power "
            "Delivery."
        ),
        speed_expert="Module rated 5600; 5200 per Intel and the manual (DP/PD chassis).",
    ),
}

SCENARIOS: list[Scenario] = [
    Scenario(
        id=AS_SOLD,
        name=L(standard="As sold, then a second module", novice="The laptop as sold, then upgraded"),
        summary=L(
            standard=(
                "One 16 GB DDR5 module at 5200 MT/s, a pass of 10 operations "
                "a byte, then two 8 GB modules."
            ),
            novice=(
                "The laptop with the single memory stick it is sold with, "
                "running a light game. Then the stick is swapped for two "
                "smaller ones and the game is run again."
            ),
            plain=(
                "One memory module, a light graphics job, then two modules "
                "and the same job."
            ),
            technical=(
                "1 x 16 GB DDR5-5200, memory-bound pass at 10 FLOP/byte, "
                "then 2 x 8 GB."
            ),
            expert="1 x 16 to 2 x 8, DDR5-5200, 10 FLOP/B.",
        ),
    ),
    Scenario(
        id=DATA_ONLY,
        name=L(standard="The 4400 MT/s chassis", novice="The slower-memory version"),
        summary=L(
            standard=(
                "The same steps on the chassis Dell's manual lists with DDR5 "
                "at 4400 MT/s: every bandwidth figure is 15% lower, and the "
                "second module still doubles it."
            ),
            novice=(
                "Dell's manual says one version of this laptop runs its "
                "memory more slowly. Everything here is a little slower, and "
                "a second stick still doubles the memory supply."
            ),
            plain=(
                "The version whose manual entry gives slower memory. Lower "
                "numbers, same doubling."
            ),
            technical=(
                "DDR5-4400 (data-only USB-C chassis): 35.2 and 70.4 GB/s, "
                "ridge 56.7 and 28.4 FLOP/byte."
            ),
            expert="DDR5-4400: 35.2 / 70.4 GB/s.",
        ),
    ),
    Scenario(
        id=HEAVY,
        name=L(standard="A compute-bound pass", novice="A job that hardly reads memory"),
        summary=L(
            standard=(
                "A pass of 64 operations a byte, above the one-module ridge "
                "point of 48: the second module changes the name and not the "
                "speed."
            ),
            novice=(
                "A job that does a lot of sums on each piece of data it "
                "reads. It is held back by the graphics, not the memory, so "
                "a second stick changes the name on the screen and nothing "
                "else for this job."
            ),
            plain=(
                "A job limited by the graphics, not by memory. A second "
                "module does not speed it up."
            ),
            technical=(
                "64 FLOP/byte exceeds the single-channel ridge (48): "
                "attainable rate equals the compute ceiling on both layouts."
            ),
            expert="64 FLOP/B > ridge 48: no gain.",
        ),
    ),
]

SCENARIO_IDS = tuple(s.id for s in SCENARIOS)

ESTIMATE_NOTE = L(
    standard=(
        "From Intel: 96 execution units, 1.3 GHz, two channels, DDR5 up to "
        "5200 MT/s, and the naming rule. From Dell: two slots, the module "
        "sold, the transfer rate by chassis. The twin's own: 16 operations "
        "per unit per cycle, the workloads of 10 and 64 operations a byte, "
        "4 bytes a pixel, and every step duration. Peak bandwidth is a "
        "ceiling; a real pass reads less."
    ),
    novice=(
        "Intel's numbers here are the 96 graphics units, their top speed, "
        "the two memory channels and the rule about the name. Dell's are "
        "the two sockets, the one stick sold and the memory speed. The rest "
        "are this twin's own guesses: how much work each unit does, how "
        "heavy the jobs are, and how long each step takes. The memory "
        "figures are upper limits, and real programs get less."
    ),
    plain=(
        "Intel gives the graphics units, their speed, the channels and the "
        "naming rule. Dell gives the slots, the module and the memory "
        "speed. The workloads, the work per unit and the step times are the "
        "twin's estimates. The bandwidth figures are ceilings."
    ),
    technical=(
        "Sourced: 96 EU, 1.3 GHz, 2 channels, DDR5-5200, brand rule "
        "(Intel); 2 SODIMM slots, 1 x 16 GB, DDR5 4400/5200 by chassis "
        "(Dell). Estimated: 16 FLOP per EU-cycle, 10 and 64 FLOP/byte, "
        "32-bit scan-out, durations. Bandwidth is theoretical peak."
    ),
    expert="Intel: EU, GHz, channels, rule. Dell: slots, module, MT/s. Rest estimated; peaks only.",
)

_ACTIVE = {
    "boxed": ["dimm-a", "dimm-b"],
    "boot": ["soc", "dimm-a", "dc-in"],
    "enumerate": ["soc", "dimm-a"],
    "brand": ["gpu", "dimm-a"],
    "render": ["gpu", "dimm-a", "panel", "fan"],
    "upgrade": ["dimm-a", "dimm-b"],
    "reboot": ["soc", "dimm-a", "dimm-b"],
    "render2": ["gpu", "dimm-a", "dimm-b", "panel", "fan"],
    "done": ["gpu", "dimm-a", "dimm-b"],
}

#: (phase, modules at the end of the step, GB each, powered, seconds, dwell)
_STEPS = (
    ("boxed", 1, 16, False, 60, 2),
    ("boot", 1, 16, True, 20, 2),
    ("enumerate", 1, 16, True, 5, 3),
    ("brand", 1, 16, True, 10, 3),
    ("render", 1, 16, True, 600, 4),
    ("upgrade", 2, 8, False, 900, 3),
    ("reboot", 2, 8, True, 20, 3),
    ("render2", 2, 8, True, 600, 4),
    ("done", 2, 8, True, 60, 2),
)


def _n(x: float) -> str:
    """A figure as the prose prints it: one decimal at most, no trailing zero."""
    text = f"{x:,.1f}"
    return text[:-2] if text.endswith(".0") else text


def figures(build: Build) -> dict:
    """Every number a scenario's steps and prose use, from ``app/memory.py``."""
    mts = build.speed_mts
    w = build.workload_flop_per_byte
    peak = memory.peak_gflops(
        INTEL["execution_units"], ESTIMATE["flop_per_unit_cycle"], INTEL["graphics_max_ghz"],
    )
    one = memory.peak_gbps(1, mts)
    two = memory.peak_gbps(2, mts)
    width, height, hz = DELL["panel"]
    scan = memory.scanout_gbps(width, height, ESTIMATE["bytes_per_pixel"], hz)
    return {
        "mts": mts, "w": w, "peak": peak, "one": one, "two": two,
        "ridge1": memory.ridge_flop_per_byte(peak, one),
        "ridge2": memory.ridge_flop_per_byte(peak, two),
        "a1": memory.attainable(w, peak, one),
        "a2": memory.attainable(w, peak, two),
        "bound1": memory.bound(w, peak, one),
        "bound2": memory.bound(w, peak, two),
        "scan": scan,
        "share1": memory.scanout_share(scan, one) * 100,
        "share2": memory.scanout_share(scan, two) * 100,
        "left": memory.left_on_the_table_gbps(1, mts),
    }


def _labels(f: dict) -> dict[str, str]:
    return {
        "boxed": "As sold: one 16 GB module, one slot empty",
        "boot": "Power on: one module found",
        "enumerate": f"One channel: {_n(f['one'])} GB/s at {f['mts']} MT/s",
        "brand": "The driver names it Intel UHD Graphics",
        "render": f"The pass on one channel: {_n(f['a1'])} GFLOP/s",
        "upgrade": "Two 8 GB modules go in",
        "reboot": f"Two channels: {_n(f['two'])} GB/s, Intel Iris Xe Graphics",
        "render2": f"The same pass on two channels: {_n(f['a2'])} GFLOP/s",
        "done": (
            "The second stick is the graphics card" if f["a2"] > f["a1"]
            else "A new name, and the same rate for this pass"
        ),
    }


def _descriptions(build: Build, f: dict) -> dict[str, str]:
    """The nine paragraphs at five levels. They are built per scenario, so
    every level interpolates the same figures as the standard text."""
    mts, w = f["mts"], _n(f["w"])
    one, two, left = _n(f["one"]), _n(f["two"]), _n(f["left"])
    peak, a1, a2 = _n(f["peak"]), _n(f["a1"]), _n(f["a2"])
    r1, r2 = _n(f["ridge1"]), _n(f["ridge2"])
    scan, s1, s2 = f"{f['scan']:.1f}", _n(f["share1"]), _n(f["share2"])
    gained = f["a2"] > f["a1"]
    moved_standard = (
        f"A pass of {w} operations a byte went from {a1} to {a2} GFLOP/s."
        if gained else
        f"A pass of {w} operations a byte stayed at {a1} GFLOP/s, the "
        f"graphics' own ceiling."
    )
    moved_novice = (
        f"The job that does {w} sums for each byte went from {a1} to {a2} "
        f"billion sums a second."
        if gained else
        f"The job that does {w} sums for each byte stayed at {a1} billion "
        f"sums a second, because the chip itself was the limit."
    )
    moved_plain = (
        f"The job at {w} operations a byte went from {a1} to {a2} GFLOP/s."
        if gained else
        f"The job at {w} operations a byte stayed at {a1} GFLOP/s."
    )
    moved_technical = (
        f"Attainable rate at {w} FLOP/byte: {a1} to {a2} GFLOP/s."
        if gained else
        f"Attainable rate at {w} FLOP/byte: unchanged at {a1} GFLOP/s."
    )
    moved_expert = (
        f"{a1} to {a2} GFLOP/s at {w} FLOP/B" if gained
        else f"{a1} GFLOP/s unchanged at {w} FLOP/B"
    )
    out = {
        "boxed": L(
            standard=(
                f"The build dell.com lists: a Core i7-1355U, one 16 GB DDR5 "
                f"module and a 120 Hz FHD panel. Dell's manual gives the "
                f"laptop two SODIMM slots, so one is empty. The page's title "
                f"says Iris Xe graphics; its specification list says Intel "
                f"UHD Graphics. This run takes the memory at {mts} MT/s."
            ),
            novice=(
                f"This is the laptop as Dell's shop lists it. It has an "
                f"Intel Core i7 processor, a 15.6-inch screen and one stick "
                f"of memory holding 16 gigabytes. Dell's manual says there "
                f"are two sockets for memory sticks, so one socket is empty. "
                f"The top of the shop page says the graphics are called Iris "
                f"Xe. Further down, the same page says Intel UHD Graphics. "
                f"This run assumes the memory works at a speed of {mts}."
            ),
            plain=(
                f"The laptop as listed on dell.com: Core i7-1355U, one 16 GB "
                f"memory module, a 120 Hz screen. The manual says there are "
                f"two memory slots, so one is empty. The page calls the "
                f"graphics Iris Xe in its title and Intel UHD in its list. "
                f"Memory speed in this run: {mts} MT/s."
            ),
            technical=(
                f"Listed build: i7-1355U, 1 x 16 GB DDR5 SODIMM, FHD 120 Hz. "
                f"Two SODIMM slots per the Owner's Manual, one populated. "
                f"Page title: Iris Xe; specification list: Intel UHD "
                f"Graphics. Transfer rate in this run: {mts} MT/s."
            ),
            expert=f"1 x 16 GB DDR5 in 2 slots; title Iris Xe, list UHD; {mts} MT/s.",
        ),
        "boot": L(
            standard=(
                f"Power on. Firmware trains the memory it finds: one module "
                f"in one slot, at {mts} MT/s. Dell's BIOS setup has a Memory "
                f"Channel Mode line that reads single or dual, and one "
                f"module gives it one channel to report."
            ),
            novice=(
                f"The laptop is switched on. Before Windows starts, built-in "
                f"software checks the memory. It finds one stick in one of "
                f"the two sockets, working at a speed of {mts}. Dell's setup "
                f"screen has a line called Memory Channel Mode that says "
                f"either single or dual. One stick is one channel."
            ),
            plain=(
                f"Switch on. The firmware tests the memory and finds one "
                f"module in one of two slots, at {mts} MT/s. Dell's setup "
                f"screen shows a Memory Channel Mode of single or dual. One "
                f"module is one channel."
            ),
            technical=(
                f"POST and memory training on one populated SODIMM slot at "
                f"{mts} MT/s. Dell's BIOS setup exposes Memory Channel Mode "
                f"(single or dual); one module populates one channel."
            ),
            expert=f"POST; one SODIMM trained at {mts} MT/s; one channel.",
        ),
        "enumerate": L(
            standard=(
                f"One channel is 64 bits wide, so each transfer moves 8 "
                f"bytes: {mts} million transfers a second is {one} GB/s at "
                f"most. The processor has two channels, so {left} GB/s of "
                f"what it could read is not connected. "
                f"{build.speed_standard}"
            ),
            novice=(
                f"Memory hands data to the processor in small parcels of 8 "
                f"bytes. One stick delivers {mts} million parcels a second, "
                f"which is {one} gigabytes a second at the very most. The "
                f"processor has two such delivery lanes and only one is in "
                f"use, so another {left} gigabytes a second it could take "
                f"never arrives. {build.speed_novice}"
            ),
            plain=(
                f"One module is one 64-bit channel. At {mts} MT/s that is "
                f"at most {one} GB/s. The processor can use two channels, so "
                f"{left} GB/s goes unused. {build.speed_novice}"
            ),
            technical=(
                f"Single channel: 64 bits x {mts} MT/s = {one} GB/s peak. "
                f"The processor supports two channels; {left} GB/s is "
                f"unpopulated. {build.speed_standard}"
            ),
            expert=(
                f"64 bit x {mts} MT/s = {one} GB/s; {left} GB/s unpopulated. "
                f"{build.speed_expert}"
            ),
        ),
        "brand": L(
            standard=(
                f"The driver names the graphics Intel UHD Graphics. Intel's "
                f"rule for this processor: the Iris Xe name needs 128-bit, "
                f"dual-channel memory, and otherwise the UHD name is used. "
                f"The 96 execution units and the 1.3 GHz ceiling are the "
                f"same under either name. What differs is the {one} GB/s of "
                f"memory behind them."
            ),
            novice=(
                f"Windows shows the graphics as Intel UHD Graphics, although "
                f"the title of the shop page said Iris Xe. It is the same "
                f"graphics chip either way, with the same 96 working units. "
                f"Intel only allows the Iris Xe name when memory is fitted "
                f"on both lanes. With one stick the name is UHD, and the "
                f"graphics have {one} gigabytes a second of memory supply "
                f"to work with."
            ),
            plain=(
                f"The graphics show up as Intel UHD Graphics. Intel's rule: "
                f"the Iris Xe name is for machines using both memory "
                f"channels, and this one uses one. Nothing in the graphics "
                f"is switched off. They are fed {one} GB/s."
            ),
            technical=(
                f"The driver reports Intel UHD Graphics. Per Intel's "
                f"specification footnote, Iris Xe branding requires 128-bit "
                f"(dual-channel) memory; 64-bit falls back to UHD. EU count "
                f"(96) and maximum dynamic frequency (1.3 GHz) are "
                f"unchanged; memory bandwidth is {one} GB/s."
            ),
            expert=f"Brand: UHD (64-bit). 96 EU, 1.3 GHz unchanged; {one} GB/s.",
        ),
        "upgrade": L(
            standard=(
                f"Power off, base cover off. The 16 GB module comes out and "
                f"two 8 GB DDR5 modules go in, one in each slot. The total "
                f"stays at 16 GB, the maximum the manual gives, and 8 GB is "
                f"a size it lists for a slot. Dell's manual lists no "
                f"two-module DDR5 build; its only two-module builds are DDR4 "
                f"and marked for Brazil. This step is the twin's what-if, at "
                f"{mts} MT/s as before."
            ),
            novice=(
                f"The laptop is switched off and its bottom cover removed. "
                f"The one 16-gigabyte stick is taken out and two 8-gigabyte "
                f"sticks are put in, one in each socket. That is still 16 "
                f"gigabytes, which is the most the manual says the laptop "
                f"takes. Dell does not list this pair of sticks as something "
                f"it sells for this kind of memory, so this step is a "
                f"what-if. The memory speed stays at {mts}."
            ),
            plain=(
                f"Power off and open the base. Swap the 16 GB module for two "
                f"8 GB modules, one in each slot. Still 16 GB, the manual's "
                f"maximum. Dell does not list a two-module DDR5 build, so "
                f"this is a what-if. Speed stays {mts} MT/s."
            ),
            technical=(
                f"Powered off. 1 x 16 GB replaced by 2 x 8 GB DDR5, one per "
                f"slot: within the manual's 16 GB maximum and its 8 GB "
                f"per-slot size, and absent from its configuration list "
                f"(two-module builds are DDR4, Brazil only). A what-if, at "
                f"{mts} MT/s."
            ),
            expert=f"Swap to 2 x 8 GB DDR5 at {mts} MT/s. Unlisted by Dell; what-if.",
        ),
        "reboot": L(
            standard=(
                f"Power on again. Firmware trains two modules, one on each "
                f"channel: 128 bits wide and {two} GB/s at {mts} MT/s, twice "
                f"{one}. The driver now names the same graphics Intel Iris "
                f"Xe Graphics. Nothing is left on the table."
            ),
            novice=(
                f"The laptop is switched on again. This time it finds two "
                f"sticks, one on each lane. Together they can deliver {two} "
                f"gigabytes a second, exactly twice the {one} from before, "
                f"at the same speed of {mts}. Windows now shows the very "
                f"same graphics chip as Intel Iris Xe Graphics. No memory "
                f"lane is left unused."
            ),
            plain=(
                f"Switch on again. Two modules, two channels: {two} GB/s at "
                f"{mts} MT/s, double the {one} from before. The graphics are "
                f"now named Intel Iris Xe Graphics. No channel is empty."
            ),
            technical=(
                f"Reboot. Both channels populated: 128-bit, {two} GB/s peak "
                f"at {mts} MT/s (2 x {one}). Brand condition met; the driver "
                f"reports Intel Iris Xe Graphics. Unpopulated bandwidth: 0."
            ),
            expert=f"128-bit, {two} GB/s at {mts} MT/s; Iris Xe; 0 left.",
        ),
        "done": L(
            standard=(
                f"One module: {one} GB/s and Intel UHD Graphics. Two "
                f"modules: {two} GB/s and Intel Iris Xe Graphics, on the "
                f"same 96 units. {moved_standard} Past Intel's and Dell's "
                f"figures, everything here is arithmetic or a labelled "
                f"estimate."
            ),
            novice=(
                f"With one stick the laptop had {one} gigabytes a second of "
                f"memory supply and graphics named Intel UHD. With two "
                f"sticks it has {two} and graphics named Intel Iris Xe. The "
                f"graphics chip never changed. {moved_novice} Apart from "
                f"Intel's and Dell's own numbers, these figures are this "
                f"twin's sums and guesses."
            ),
            plain=(
                f"One module: {one} GB/s, Intel UHD. Two modules: {two} "
                f"GB/s, Intel Iris Xe. Same graphics. {moved_plain} Beyond "
                f"Intel's and Dell's figures, the numbers are the twin's."
            ),
            technical=(
                f"Single channel: {one} GB/s, UHD brand. Dual channel: {two} "
                f"GB/s, Iris Xe brand, identical EU count. "
                f"{moved_technical} Derived figures are arithmetic on "
                f"Intel's and Dell's or labelled estimates."
            ),
            expert=f"{one} to {two} GB/s; UHD to Iris Xe; {moved_expert}.",
        ),
    }
    if f["bound1"] == "memory":
        out["render"] = L(
            standard=(
                f"A game pass that does {w} floating-point operations for "
                f"each byte it reads, an illustrative workload. The graphics "
                f"could do {peak} GFLOP/s at most (the twin's estimate: 96 "
                f"units x 16 x 1.3 GHz), but {one} GB/s of memory feeds only "
                f"{a1} GFLOP/s. The pass is memory-bound: the ridge point on "
                f"this layout is {r1} operations a byte. Scanning out the "
                f"120 Hz panel reads about {scan} GB/s, {s1}% of the channel."
            ),
            novice=(
                f"Now a game draws a picture. For this example, the game "
                f"does {w} sums on every byte of data it reads from memory. "
                f"The graphics chip could manage {peak} billion sums a "
                f"second (this twin's guess), but memory can only bring it "
                f"enough data for {a1} billion. The chip spends most of its "
                f"time waiting for memory. A job would need to do {r1} sums "
                f"a byte before the chip, not the memory, became the limit. "
                f"Keeping the screen lit takes about another {scan} gigabytes a "
                f"second, {s1}% of the supply."
            ),
            plain=(
                f"A game pass doing {w} operations for each byte it reads "
                f"(an example workload). The graphics could reach {peak} "
                f"GFLOP/s, an estimate, but {one} GB/s of memory only "
                f"supports {a1}. Memory is the limit until a job does {r1} "
                f"operations a byte. The screen itself reads about {scan} GB/s, "
                f"{s1}% of the channel."
            ),
            technical=(
                f"Illustrative pass at {w} FLOP/byte. Compute ceiling {peak} "
                f"GFLOP/s (estimate: 96 EU x 16 FLOP x 1.3 GHz); memory "
                f"ceiling {w} x {one} GB/s = {a1} GFLOP/s. Memory-bound, "
                f"below the ridge at {r1} FLOP/byte. Scan-out at 1920 x 1080 "
                f"x 4 B x 120 Hz reads about {scan} GB/s, {s1}% of peak."
            ),
            expert=(
                f"{w} FLOP/B x {one} GB/s = {a1} GFLOP/s of {peak}; ridge "
                f"{r1}; scan-out {s1}%."
            ),
        )
    else:
        out["render"] = L(
            standard=(
                f"A pass that does {w} floating-point operations for each "
                f"byte it reads, an illustrative workload. That is above "
                f"this layout's ridge point of {r1} operations a byte, so "
                f"{one} GB/s of memory can feed more than the graphics can "
                f"compute. The pass runs at the graphics' own ceiling, "
                f"{peak} GFLOP/s (the twin's estimate: 96 units x 16 x 1.3 "
                f"GHz). Scanning out the 120 Hz panel reads about {scan} GB/s, "
                f"{s1}% of the channel."
            ),
            novice=(
                f"Now a different kind of job runs. For this example, it "
                f"does {w} sums on every byte of data it reads, so it needs "
                f"little from memory and a lot from the graphics chip. Even "
                f"one stick, at {one} gigabytes a second, brings data faster "
                f"than the chip can work through it. The job runs at the "
                f"chip's own limit of {peak} billion sums a second, which is "
                f"this twin's guess. The limit would be memory only below "
                f"{r1} sums a byte. Keeping the screen lit takes about {scan} "
                f"gigabytes a second, {s1}% of the supply."
            ),
            plain=(
                f"A job doing {w} operations for each byte it reads (an "
                f"example workload). That is more than {r1}, the point "
                f"where memory stops being the limit on {one} GB/s. So the "
                f"graphics are the limit, at {peak} GFLOP/s, an estimate. "
                f"The screen itself reads about {scan} GB/s, {s1}% of the channel."
            ),
            technical=(
                f"Illustrative pass at {w} FLOP/byte, above the "
                f"single-channel ridge at {r1}. Memory ceiling {w} x {one} "
                f"GB/s exceeds the compute ceiling of {peak} GFLOP/s "
                f"(estimate: 96 EU x 16 FLOP x 1.3 GHz): compute-bound. "
                f"Scan-out reads about {scan} GB/s, {s1}% of peak."
            ),
            expert=f"{w} FLOP/B > ridge {r1} on {one} GB/s: compute-bound at {peak} GFLOP/s; scan-out {s1}%.",
        )
    if f["bound1"] == "memory" and f["bound2"] == "memory":
        out["render2"] = L(
            standard=(
                f"The same pass again. Memory now feeds {w} x {two} = {a2} "
                f"GFLOP/s, exactly twice the first run's {a1}, and the ridge "
                f"point has moved from {r1} to {r2} operations a byte. The "
                f"graphics' own ceiling of {peak} GFLOP/s did not move. "
                f"Scan-out takes {s2}% of the memory bandwidth."
            ),
            novice=(
                f"The same game runs again. With two sticks, memory brings "
                f"enough data for {a2} billion sums a second, exactly double "
                f"the {a1} from the first run. The graphics chip is the same "
                f"chip with the same limit of {peak} billion; it simply "
                f"waits less. The point where the chip becomes the limit has "
                f"dropped from {r1} sums a byte to {r2}. Keeping the screen "
                f"lit now takes {s2}% of the supply."
            ),
            plain=(
                f"The same job again. Two channels support {a2} GFLOP/s, "
                f"exactly double the {a1} from before. The graphics limit "
                f"is still {peak}. Memory now stops being the limit at {r2} "
                f"operations a byte, down from {r1}. The screen takes {s2}% "
                f"of the bandwidth."
            ),
            technical=(
                f"Same pass, dual channel: {w} x {two} GB/s = {a2} GFLOP/s, "
                f"2.00 x the single-channel {a1}. Ridge moves from {r1} to "
                f"{r2} FLOP/byte; compute ceiling unchanged at {peak} "
                f"GFLOP/s. Scan-out is {s2}% of peak bandwidth."
            ),
            expert=f"{w} x {two} = {a2} GFLOP/s (2 x {a1}); ridge {r1} to {r2}; scan-out {s2}%.",
        )
    else:
        out["render2"] = L(
            standard=(
                f"The same pass again, and {a2} GFLOP/s where the first run "
                f"got {a1}. The pass was at the graphics' ceiling of {peak} "
                f"GFLOP/s, or reaches it now, so twice the memory bandwidth "
                f"cannot double it. The ridge point moved from {r1} to {r2} "
                f"operations a byte and this pass, at {w}, is above it. The "
                f"name changed to Iris Xe. Scan-out takes {s2}% of the "
                f"memory bandwidth."
            ),
            novice=(
                f"The same job runs again and gets {a2} billion sums a "
                f"second, against {a1} the first time. The graphics chip "
                f"cannot do more than {peak} billion whatever memory "
                f"brings, so doubling the memory supply does not double "
                f"this job. It does {w} sums a byte, and memory only "
                f"matters below {r2} now, where before it was {r1}. The "
                f"name on the screen changed to Iris Xe. Keeping the screen "
                f"lit takes {s2}% of the supply."
            ),
            plain=(
                f"The same job again: {a2} GFLOP/s, against {a1} before. "
                f"The graphics limit is {peak}, so more memory bandwidth "
                f"cannot double it. The job does {w} operations a byte and "
                f"memory stops mattering at {r2}, down from {r1}. The name "
                f"is now Iris Xe. The screen takes {s2}% of the bandwidth."
            ),
            technical=(
                f"Same pass, dual channel: attainable {a2} GFLOP/s against "
                f"{a1} single-channel, capped by the compute ceiling of "
                f"{peak} GFLOP/s. Ridge moved from {r1} to {r2} FLOP/byte; "
                f"the pass at {w} is compute-bound. Brand is now Iris Xe. "
                f"Scan-out is {s2}% of peak bandwidth."
            ),
            expert=f"{a1} to {a2} GFLOP/s, cap {peak}; ridge {r1} to {r2} < {w}; scan-out {s2}%.",
        )
    return out


def simulate(scenario: str = AS_SOLD) -> list[ChannelState]:
    """The nine steps on one scenario. Raises ``KeyError`` for an unknown id."""
    build = BUILDS[scenario]
    f = figures(build)
    labels = _labels(f)
    descriptions = _descriptions(build, f)
    mts, w, peak, scan = f["mts"], f["w"], f["peak"], f["scan"]
    states: list[ChannelState] = []
    elapsed = 0
    for i, (phase, modules, each, powered, seconds, dwell) in enumerate(_STEPS):
        ch = memory.channels(modules)
        gbps = memory.peak_gbps(ch, mts)
        states.append(ChannelState(
            step=i,
            phase=phase,
            label=labels[phase],
            description=descriptions[phase],
            active_regions=_ACTIVE[phase],
            modules=modules,
            module_gb=each,
            module_layout=f"{modules} x {each} GB",
            channels=ch,
            memory_width_bits=memory.width_bits(ch),
            speed_mts=mts,
            peak_gbps=round(gbps, 4),
            max_gbps=round(memory.peak_gbps(memory.MAX_CHANNELS, mts), 4),
            bandwidth_left_on_the_table_gbps=round(
                memory.left_on_the_table_gbps(modules, mts), 4),
            graphics_brand=memory.graphics_brand(ch),
            peak_gflops=round(peak, 4),
            ridge_flop_per_byte=round(memory.ridge_flop_per_byte(peak, gbps), 4),
            workload_flop_per_byte=w,
            attainable_gflops=round(memory.attainable(w, peak, gbps), 4),
            bound=memory.bound(w, peak, gbps),
            rendering=phase in ("render", "render2"),
            scanout_gbps=round(scan, 6),
            scanout_share=round(memory.scanout_share(scan, gbps), 6),
            powered=powered,
            elapsed_seconds=elapsed,
            duration_seconds=seconds,
            cycle_cost=dwell,
        ))
        elapsed += seconds
    return states


#: Workload intensities the roofline is drawn through, in FLOP per byte.
_ROOFLINE_X = (1, 2, 4, 8, 16, 32, 64, 128, 256)


def roofline(scenario: str = AS_SOLD) -> Roofline:
    """Both rooflines for a scenario, as points, with the two ridge points
    added so the corners are drawn where they are."""
    build = BUILDS[scenario]
    f = figures(build)
    xs = sorted({float(x) for x in _ROOFLINE_X} | {f["ridge1"], f["ridge2"]})
    return Roofline(
        points=[
            RooflinePoint(
                flop_per_byte=round(x, 4),
                one_channel_gflops=round(memory.attainable(x, f["peak"], f["one"]), 4),
                two_channel_gflops=round(memory.attainable(x, f["peak"], f["two"]), 4),
            )
            for x in xs
        ],
        peak_gflops=round(f["peak"], 4),
        ridge_one=round(f["ridge1"], 4),
        ridge_two=round(f["ridge2"], 4),
        workload_flop_per_byte=f["w"],
        note=(
            "Attainable rate against work per byte, for one channel and for "
            "two. The flat part is the twin's estimate of the graphics' "
            "ceiling; the slopes are peak memory bandwidth."
        ),
    )
