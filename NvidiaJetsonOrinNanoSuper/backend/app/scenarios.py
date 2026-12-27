"""Failure scenarios for the Jetson Orin Nano Super twin: pure traces beside
the happy path.

``engine.simulate()`` is the session that works: a 3-billion-parameter model
in 4.2 of the 8 GB, faster in the 25 W row than in the 15 W row. This module
holds the session where the model is too big, under the same rules as the
engine: no FastAPI, no IO, no timers, no randomness, and the same
``ModeState`` model (extended only with fields that default to "nothing is
wrong"). ``tests/test_scenarios.py`` runs the engine's purity check against
this module too.

There are two. **fan-stops** (DCI-345, further down) is the thermal one: the
25 W row at its steady state, the fan stopped, the trip point reached with
the module under its budget, and the 15 W row as the way out. The first is
**model-does-not-fit**. The happy path's second lesson
is stated there in a sentence: a power mode sets clocks, and no row of the
table changes the capacity. Here it is played. A model whose weights need
7.0 GB is offered to the kit in the 15 W row, and the memory ledger reads
9.2 GB wanted against an 8 GB pool, 1.2 GB short. One ``nvpmodel`` command
moves the kit to the 25 W row, four settings change, and the same model is
offered again. The ledger reads 9.2 against 8, 1.2 short, to the digit. The
session ends by loading the model from the happy path, which fits.

What is sourced and what is not:

- Sourced (NVIDIA): the 8 GB of memory shared by the CPU and the GPU; every
  cap and budget in the two rows; that NVIDIA's own benchmarks on this
  module stop at Gemma 2 9B.
- This twin's arithmetic: 14 billion weights at four bits each are 7.0 GB.
  The 1.6 GB for the system and 0.6 GB of runtime state are the happy
  path's illustrative figures, unchanged.
- This twin's reading: that the load is *refused* by a check before any
  weight is read. The engine's ``memory_ledger`` is that check. No NVIDIA
  document read for this twin describes what a Jetson does when a model
  exceeds the pool. On a real kit it depends on the runtime: it may refuse,
  Linux may stop the process when memory runs out, or the kit may slow to a
  crawl on swap. None of those was observed here. The comparison the
  scenario exists for, the same shortfall in both rows, does not depend on
  which of them happens.
"""

from __future__ import annotations

from .engine import (
    AMBIENT_C,
    MEMORY_TOTAL_GB,
    MODE,
    POWER_PATH,
    R_TH_FAN_C_PER_W,
    R_TH_NO_FAN_C_PER_W,
    RUNTIME_GB,
    SYSTEM_GB,
    WEIGHTS_GB,
    _loads,
    _steps,
    hardware_changed,
    hold_watts,
    is_throttled,
    memory_ledger,
    minutes_to_trip,
    new_kit,
    next_temp,
    power_ledger,
    set_power_mode,
    settings_changed,
    simulate,
    steady_temp,
    token_rate,
)
from .leveling import L
from .models import ModeState, Scenario, SourceLink

HEALTHY = "healthy"
MODEL_DOES_NOT_FIT = "model-does-not-fit"

#: The model on offer: 14 billion weights at four bits each. 14e9 x 0.5 byte
#: is 7.0 GB. A stand-in size, not a named product.
BIG_PARAMS_BILLION = 14
BIG_BITS_PER_WEIGHT = 4
BIG_WEIGHTS_GB = BIG_PARAMS_BILLION * BIG_BITS_PER_WEIGHT / 8
BIG_MODEL_NAME = "14-billion-parameter model, 4-bit"
SMALL_MODEL_NAME = "Llama 3.2 3B, 4-bit"

MODEL_DOES_NOT_FIT_PHASES = [
    "off", "boot", "attempt", "switch", "retry", "fallback", "restore",
]

#: The two steps on which the big model is offered and refused.
REFUSED_PHASES = ("attempt", "retry")

_BIG_USES = {"system": SYSTEM_GB, "weights": BIG_WEIGHTS_GB, "runtime": RUNTIME_GB}
_SMALL_USES = {"system": SYSTEM_GB, "weights": WEIGHTS_GB, "runtime": RUNTIME_GB}

MODEL_DOES_NOT_FIT_SOURCES = [
    SourceLink(
        label=(
            "NVIDIA: Jetson Orin Nano Super Developer Kit datasheet "
            "(8 GB of LPDDR5 shared by the CPU and the GPU)"
        ),
        url="https://dam-cdn.nvd.orangelogic.com/AssetLink/2ug686w80406gxf6q8uv7r3l7265m2n8.pdf",
    ),
    SourceLink(
        label=(
            "NVIDIA Jetson Linux Developer Guide r36.4.3: the power-mode "
            "table for the Orin Nano 8GB (a row holds cores and clock caps, "
            "and no memory size)"
        ),
        url="https://docs.nvidia.com/jetson/archives/r36.4.3/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonOrinNanoSeriesJetsonOrinNxSeriesAndJetsonAgxOrinSeries.html",
    ),
    SourceLink(
        label=(
            "NVIDIA Technical Blog: JetPack 6.2 Super Mode (the largest "
            "language model NVIDIA benchmarks on this module is Gemma 2 9B)"
        ),
        url="https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules",
    ),
]


def _failure_steps() -> list[dict]:
    """The stretches after boot. The first two steps are the happy path's
    own, reused unchanged."""
    reading = ["system", "weights", "runtime"]
    return [
        dict(
            phase="attempt",
            label="15 W mode: a 7 GB model is offered, and it is 1.2 GB too big",
            description=L(
                novice=(
                    "Now a bigger language model is offered to the kit. It "
                    "has 14 billion numbers called weights, and each weight "
                    "has been squeezed to four bits, so the weights alone "
                    "take 7.0 gigabytes. The kit has one pool of memory, 8 "
                    "gigabytes, used by the processor and the graphics "
                    "processor together. The system already holds 1.6 of "
                    "it, and a model needs about 0.6 more as working space. "
                    "Add them up: 1.6 and 7.0 and 0.6 make 9.2 gigabytes. "
                    "The pool is 8. The model is 1.2 gigabytes too big, so "
                    "the load is refused and nothing is written. The row "
                    "called loads refused goes to one. In this twin a "
                    "check refuses the load before any weight is read. "
                    "That part is our reading. On a real kit the program "
                    "might refuse, or Linux might stop it when memory runs "
                    "out, or the kit might crawl while it borrows space "
                    "from the storage drive. We did not watch a kit do "
                    "this. The sizes other than the 8 are our estimates."
                ),
                standard=(
                    "A larger model is offered in the 15 W row: 14 billion "
                    "parameters at four bits per weight, 7.0 GB of weights. "
                    "The memory ledger adds the system's 1.6 GB and 0.6 GB "
                    "of runtime state and reads 9.2 GB requested against "
                    "the 8 GB pool, 1.2 GB short. The load is refused; "
                    "resident memory stays at the system's 1.6 GB and no "
                    "token is produced. Loads refused reads 1. The 8 GB is "
                    "NVIDIA's figure, the 7.0 GB is arithmetic, and the "
                    "other uses are the happy path's illustrative ones. "
                    "That the load is refused by a check before any weight "
                    "is read is this twin's reading. No NVIDIA document "
                    "read for this twin says what a Jetson does here; a "
                    "real runtime may refuse, be stopped by Linux when "
                    "memory runs out, or thrash on swap, and none of those "
                    "was observed. For scale, the largest language model "
                    "NVIDIA benchmarks on this module is Gemma 2 9B."
                ),
                expert=(
                    "Offer 14B at 4 bits (7.0 GB) in id 0: 1.6 + 7.0 + 0.6 "
                    "= 9.2 of 8 GB, short 1.2. Refused (twin's reading), "
                    "1.6 GB resident, 0 tok/s."
                ),
            ),
            active_regions=POWER_PATH + [
                "jetpack", "mode-15w", "cpu", "memory", "m2-nvme", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=3.5, gpu=0.5, memory=1.5, soc=1.5), carrier=3.0,
            generating=False, resident=["system"], request=_BIG_USES,
            refused=True, model=BIG_MODEL_NAME, fan=30, minutes=1.0, cost=3,
        ),
        dict(
            phase="switch",
            label="One command: the 25 W row, in case more power helps",
            description=L(
                novice=(
                    "Perhaps the kit only needs more power. One command is "
                    "typed, sudo nvpmodel -m 1, and the 25-watt row of the "
                    "table is applied. The kit does not restart. The "
                    "graphics processor may now run half as fast again, "
                    "the memory may be read half as fast again, and the "
                    "allowance of electricity goes from 15 watts to 25. "
                    "Four settings have changed, and the row called "
                    "settings changed says so. Now read the row itself on "
                    "the left of the map. It lists a number of cores and "
                    "three top speeds. It does not list a size for the "
                    "memory, because a setting cannot add memory chips. "
                    "The pool is still 8 gigabytes."
                ),
                standard=(
                    "One command, sudo nvpmodel -m 1, applies the 25 W row "
                    "with nothing but the system resident. Settings changed "
                    "reads 4: the budget goes from 15 W to 25 W, the GPU "
                    "cap from 612 to 918 MHz, the memory controller from "
                    "2,133 to 3,199 MHz, and the CPU cap down from 1,497.6 "
                    "to 1,344 MHz. The memory controller's clock is how "
                    "fast the pool is read, which NVIDIA quotes as 68 to "
                    "102 GB/s. A row holds cores and clock caps and has no "
                    "field for capacity. Memory total reads 8 GB, as it did "
                    "a step ago, and hardware changed reads 0."
                ),
                expert=(
                    "nvpmodel -m 1, live. Settings 4, BOM delta 0. A row "
                    "has no capacity field: pool 8 GB."
                ),
            ),
            active_regions=POWER_PATH + [
                "nvpmodel", "mode-25w", "cpu", "memory", "cooling",
            ],
            powered=True, mode="super-25w",
            loads=_loads(cpu=1.5, gpu=0.5, memory=1.0, soc=1.5), carrier=2.0,
            generating=False, resident=["system"], request=None,
            refused=False, model=BIG_MODEL_NAME, fan=30, minutes=0.1, cost=1,
        ),
        dict(
            phase="retry",
            label="25 W mode: the same model, the same 1.2 GB too big",
            description=L(
                novice=(
                    "The same model is offered again, now in the 25-watt "
                    "mode. Do the sum again. The system holds 1.6 "
                    "gigabytes, the weights are 7.0, the working space is "
                    "0.6, and together they make 9.2. The pool is 8. The "
                    "model is 1.2 gigabytes too big, exactly as it was at "
                    "15 watts, and the load is refused a second time. This "
                    "step stays on screen longest because it is the whole "
                    "lesson. A power mode decides how fast the parts may "
                    "run. It does not decide how much they can hold. Ten "
                    "more watts bought a faster graphics processor and "
                    "faster memory, and not one more gigabyte. To run this "
                    "model you need a different module with more memory, "
                    "which is a change of hardware, or a smaller model. "
                    "The refusal itself is our reading of what happens; "
                    "the 8 gigabytes is NVIDIA's."
                ),
                standard=(
                    "The same model is offered in the 25 W row. The memory "
                    "ledger reads 9.2 GB requested against 8 GB, 1.2 GB "
                    "short, the figures of the 15 W attempt to the digit, "
                    "and the load is refused again. Loads refused reads 2. "
                    "Between the two attempts settings changed went from 0 "
                    "to 4 and the shortfall did not move, because the "
                    "function that decides fit takes no power mode as an "
                    "argument. This step holds the longest dwell: it is "
                    "the claim. The higher row raised the rate at which "
                    "the pool is read by half and left its size alone. "
                    "The ways out are a model that fits, or more memory, "
                    "and more memory is a different module: hardware "
                    "changed would stop reading zero. MAXN SUPER, the row "
                    "above this one, has the same 8 GB. As before, the "
                    "refusal before any weight is read is this twin's "
                    "reading, not documented behaviour."
                ),
                expert=(
                    "Same offer in id 1: 9.2 of 8 GB, short 1.2, refused. "
                    "Settings 0 to 4 between attempts, shortfall "
                    "unchanged. Fit takes no mode."
                ),
            ),
            active_regions=POWER_PATH + [
                "jetpack", "mode-25w", "cpu", "memory", "m2-nvme", "cooling",
            ],
            powered=True, mode="super-25w",
            loads=_loads(cpu=3.5, gpu=0.5, memory=1.5, soc=1.5), carrier=3.0,
            generating=False, resident=["system"], request=_BIG_USES,
            refused=True, model=BIG_MODEL_NAME, fan=30, minutes=1.0, cost=5,
        ),
        dict(
            phase="fallback",
            label="A model that fits: 4.2 of 8 GB, and tokens flow",
            description=L(
                novice=(
                    "So a smaller model is loaded instead: Llama 3.2 3B, "
                    "the one from the healthy session, with about three "
                    "billion weights. Its sum is 1.6 and 2.0 and 0.6, "
                    "which makes 4.2 gigabytes. That is under 8, so it "
                    "fits, with 3.8 to spare, and the kit starts writing "
                    "about 39 tokens every second. A token is a small "
                    "piece of a word. The power mode is doing its real job "
                    "here: the same model wrote 27.7 tokens a second at 15 "
                    "watts. Loads refused stays at two, because that "
                    "counter only goes up. The 39 is drawn on a straight "
                    "line between two figures NVIDIA published, and the "
                    "sizes and watts are our estimates."
                ),
                standard=(
                    "The model from the happy path is loaded in its place: "
                    "Llama 3.2 3B at four bits per weight. The ledger "
                    "reads 1.6 + 2.0 + 0.6 = 4.2 GB requested against 8 "
                    "GB, nothing short, 3.8 GB free, and it generates at "
                    "about 39 tokens per second in the 25 W row. That rate "
                    "is the happy path's interpolation between NVIDIA's "
                    "two published figures, not a measurement. Here the "
                    "mode matters, as it did there: the row sets the "
                    "speed of a model that fits. It had no say in whether "
                    "the larger one fit. Loads refused stays at 2. The "
                    "module draws 24 W of 25 (illustrative) and watts over "
                    "the mode's budget is zero."
                ),
                expert=(
                    "Fallback to Llama 3.2 3B INT4: 4.2 of 8 GB, short 0, "
                    "about 39 tok/s (interpolated), 24 of 25 W (illustr.)."
                ),
            ),
            active_regions=POWER_PATH + [
                "mode-25w", "cpu", "gpu", "memory", "m2-nvme", "cooling",
            ],
            powered=True, mode="super-25w",
            loads=_loads(cpu=3.5, gpu=14.0, memory=3.5, soc=3.0), carrier=3.0,
            generating=True, resident=reading, request=_SMALL_USES,
            refused=False, model=SMALL_MODEL_NAME, fan=70, minutes=1.0, cost=2,
        ),
        dict(
            phase="restore",
            label="Back to 15 W: slower, still 8 GB, two loads refused",
            description=L(
                novice=(
                    "The other command is typed, sudo nvpmodel -m 0, and "
                    "the 15-watt row is back. The small model stays in "
                    "memory and goes on writing, now at 27.7 tokens a "
                    "second. Settings changed returns to zero. Look at "
                    "what the session leaves behind. The mode was changed "
                    "twice and the speed followed it both times. The "
                    "memory was 8 gigabytes at every step, the big model "
                    "was 1.2 gigabytes too large in both modes, and two "
                    "loads were refused. Hardware changed never left "
                    "zero, and that is the reason: fitting the bigger "
                    "model would have meant changing the hardware."
                ),
                standard=(
                    "A second command, sudo nvpmodel -m 0, restores the "
                    "15 W row. The small model stays resident and "
                    "generates at 27.7 tokens per second on 14.5 W "
                    "(illustrative). Settings changed returns to 0. The "
                    "session's record: memory total 8 GB on every step, "
                    "the larger model 1.2 GB short in the 15 W row and in "
                    "the 25 W row, 2 loads refused, hardware changed 0 "
                    "throughout. The power mode is a budget software can "
                    "choose again. The memory is a part, and only a "
                    "different part changes it."
                ),
                expert=(
                    "Back to id 0: 27.7 tok/s, 14.5 W. Pool 8 GB "
                    "throughout, short 1.2 in both rows, 2 refused, BOM "
                    "delta 0."
                ),
            ),
            active_regions=POWER_PATH + [
                "nvpmodel", "mode-15w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=3.0, gpu=7.5, memory=2.0, soc=2.0), carrier=2.5,
            generating=True, resident=reading, request=None,
            refused=False, model=SMALL_MODEL_NAME, fan=50, minutes=5.0, cost=2,
        ),
    ]


_USES_GB = dict(_SMALL_USES)


def simulate_model_does_not_fit() -> list[ModeState]:
    """A model larger than the pool is offered in both rows, then one that
    fits is loaded. Every ledger is the engine's own."""
    raw = [
        dict(s, request=None, refused=False, model="") for s in _steps()[:2]
    ] + _failure_steps()
    boot_mode = MODE[raw[0]["mode"]]
    kit = new_kit(boot_mode)
    first_parts = kit["parts"]
    temp = AMBIENT_C
    elapsed = 0.0
    refused = 0
    states: list[ModeState] = []
    for i, s in enumerate(raw):
        mode = MODE[s["mode"]]
        kit = set_power_mode(kit, mode)
        loads = s["loads"]
        ledger = power_ledger(loads, mode.budget_watts, s["carrier"])
        memory = memory_ledger({name: _USES_GB[name] for name in s["resident"]})
        request = memory_ledger(s["request"]) if s["request"] else None
        # The refusal is computed: a load is refused exactly when the
        # request's ledger reads over. The step's flag is checked against it.
        over = bool(request and request["over"] > 0)
        if over != s["refused"]:
            raise ValueError(f"step {i}: the ledger disagrees with the script")
        refused += 1 if over else 0
        if s["powered"]:
            temp = next_temp(temp, ledger["module"], s["minutes"])
            elapsed = round(elapsed + s["minutes"], 1)
        rate = token_rate(mode) if s["generating"] else 0.0
        states.append(
            ModeState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                powered=s["powered"],
                power_mode=mode.name,
                nvpmodel_id=mode.nvpmodel_id,
                mode_budget_watts=mode.budget_watts,
                cpu_cores_online=mode.cpu_cores_online,
                cpu_max_mhz=mode.cpu_max_mhz,
                gpu_max_mhz=mode.gpu_max_mhz,
                memory_max_mhz=mode.memory_max_mhz,
                cpu_watts=loads["cpu"],
                gpu_watts=loads["gpu"],
                memory_watts=loads["memory"],
                soc_watts=loads["soc"],
                module_watts=ledger["module"],
                headroom_watts=ledger["headroom"],
                watts_over_mode_budget=ledger["over"],
                hardware_changed=hardware_changed(first_parts, kit["parts"]),
                settings_changed=settings_changed(boot_mode, mode),
                parts_count=len(kit["parts"]),
                carrier_watts=s["carrier"],
                kit_watts=ledger["kit"],
                tokens_per_second=rate,
                tokens_per_joule=(
                    round(rate / ledger["module"], 2) if rate else 0.0
                ),
                memory_total_gb=MEMORY_TOTAL_GB,
                memory_used_gb=memory["used"],
                memory_free_gb=memory["free"],
                junction_temp_c=round(temp, 1),
                throttled=is_throttled(temp),
                fan_percent=s["fan"],
                elapsed_minutes=elapsed,
                cycle_cost=s["cost"],
                memory_requested_gb=request["used"] if request else 0.0,
                memory_short_gb=request["over"] if request else 0.0,
                loads_refused=refused,
                model_name=s["model"],
            )
        )
    return states


# ---- fan-stops (DCI-345) ---------------------------------------------------

FAN_STOPS = "fan-stops"

FAN_STOPS_PHASES = ["steady", "fan-stop", "climb", "trip", "retreat"]

#: Minutes of generation at 25 W before the fan stops: long enough that the
#: junction sits at its steady temperature.
FAN_STOPS_LEAD_MINUTES = 60.0
#: The step that shows the climb, in minutes after the fan stops.
FAN_STOPS_CLIMB_MINUTES = 2.0
#: Minutes in the 15 W row before the last step is read.
FAN_STOPS_RETREAT_MINUTES = 10.0

#: The 25 W generation loads of the happy path, and the same loads after
#: the kernel has stepped the CPU and GPU clocks down. Which clocks it
#: steps, and how far, is not published; the split is illustrative and the
#: sum is the largest tenth of a watt under :func:`engine.hold_watts`.
_FULL_LOADS = _loads(cpu=3.5, gpu=14.0, memory=3.5, soc=3.0)
_HELD_LOADS = _loads(cpu=3.2, gpu=12.0, memory=3.5, soc=3.0)

FAN_STOPS_SOURCES = [
    SourceLink(
        label=(
            "NVIDIA Jetson Linux Developer Guide r36.4.3: thermal "
            "specifications for the Orin Nano series (software throttling "
            "99.0 C, hardware throttling 103.0 C, software shutdown 104.5 C, "
            "hardware shutdown 105.0 C) and clock throttling at the passive "
            "trip point"
        ),
        url="https://docs.nvidia.com/jetson/archives/r36.4.3/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonOrinNanoSeriesJetsonOrinNxSeriesAndJetsonAgxOrinSeries.html",
    ),
    SourceLink(
        label=(
            "NVIDIA Technical Blog: JetPack 6.2 Super Mode (check the "
            "thermal design against the new modes; model performance is "
            "influenced by throttling)"
        ),
        url="https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules",
    ),
]


def throttled_rate(mode, full: dict[str, float], held: dict[str, float]) -> float:
    """The trace's rate line read at a GPU clock cut in proportion to the
    GPU's watts. That watts follow clock one for one is this twin's
    assumption; real silicon lowers voltage with clock and loses less."""
    scaled = mode.gpu_max_mhz * held["gpu"] / full["gpu"]
    return token_rate(mode.model_copy(update={"gpu_max_mhz": scaled}))


def _fan_steps() -> list[dict]:
    hot = ["mode-25w", "cpu", "gpu", "memory", "cooling"]
    to_trip = minutes_to_trip(
        steady_temp(sum(_FULL_LOADS.values())), sum(_FULL_LOADS.values()),
        R_TH_NO_FAN_C_PER_W,
    )
    return [
        dict(
            phase="steady",
            label="25 W mode, fan running: settled at 70.6 C",
            description=L(
                novice=(
                    "The kit has been writing in its 25-watt mode for an "
                    "hour. Every watt it uses turns into heat, and the heat "
                    "leaves through a metal heatsink with a small fan "
                    "blowing across it. With the fan running the chip has "
                    "settled at about 70.6 degrees. NVIDIA says the system "
                    "starts slowing itself down at 99 degrees, so there is "
                    "a wide margin and the row called throttled says no. "
                    "The temperature is our estimate. It comes from one "
                    "number we chose for how well the heatsink and fan "
                    "carry heat away. The 99 degrees is NVIDIA's."
                ),
                plain=(
                    "An hour into generation in the 25 W mode. The module "
                    "draws 24 W of 25 and the heatsink and fan carry it "
                    "away, so the chip has settled at 70.6 C. Software "
                    "throttling starts at 99 C (NVIDIA), about 28 C above "
                    "that, so the rate holds at about 39 tokens per second. "
                    "The temperature is an estimate from an assumed 1.9 C "
                    "of rise per watt with the fan running."
                ),
                standard=(
                    "The healthy session's steady state, an hour on. The "
                    "25 W row is in force, the module ledger reads 24.0 W "
                    "of 25, and with the fan running the junction has "
                    "settled at 25 + 1.9 x 24.0 = 70.6 C. The 1.9 C per "
                    "watt and the 25 C room are this twin's illustrative "
                    "figures; the trip point they are measured against is "
                    "NVIDIA's, 99.0 C for software throttling. The margin "
                    "is 28.4 C and throttled reads no. With the fan "
                    "running, the same 24 W would stay under the trip in "
                    "any room up to 53.4 C; in a 40 C enclosure it settles "
                    "at 85.6 C."
                ),
                technical=(
                    "t = 60 min in id 1, fan on. Module 24.0 of 25 W. Tj = "
                    "25 + 1.9 C/W x 24.0 W = 70.6 C (illustrative R_th and "
                    "ambient). SW throttle 99.0 C (NVIDIA): margin 28.4 C, "
                    "throttled false. Fan-on ceiling for 24 W: ambient "
                    "53.4 C; at 40 C ambient, 85.6 C."
                ),
                expert=(
                    "Steady in id 1, fan on: 24.0 W, Tj 70.6 C (illustr.), "
                    "28.4 C under the 99 C trip."
                ),
            ),
            active_regions=POWER_PATH + hot,
            powered=True, mode="super-25w", loads=_FULL_LOADS, carrier=3.0,
            r_th=R_TH_FAN_C_PER_W, minutes=FAN_STOPS_LEAD_MINUTES,
            rate_loads=None, fan=80, cost=2,
        ),
        dict(
            phase="fan-stop",
            label="The fan stops: the same 24 W, a heatsink with no air",
            description=L(
                novice=(
                    "The fan stops. Perhaps it has failed, or dust has "
                    "jammed it, or the kit has been shut in a box with no "
                    "air moving. Nothing else changes. The power mode is "
                    "still the 25-watt one, the model is still writing, "
                    "and the module still uses about 24 watts. The metal "
                    "heatsink is still there, but still air carries heat "
                    "away much more slowly than moving air. At this "
                    "instant the chip is still at 70.6 degrees, because "
                    "metal takes time to warm. Left alone it would head "
                    "for about 107 degrees, by our estimate. That is past "
                    "99, where the system slows itself, and past 105, "
                    "where NVIDIA says the hardware switches itself off. "
                    "Notice what the 25-watt mode promised. It promised "
                    "the module would not use more than 25 watts. It never "
                    "promised the heatsink could carry them."
                ),
                plain=(
                    "The fan stops; the reason does not matter here. The "
                    "mode is unchanged and the module still draws 24 W. "
                    "Without moving air the heatsink sheds heat far less "
                    "well, so the temperature the chip is heading for "
                    "jumps from 70.6 C to about 106.6 C (estimate). That "
                    "is above the 99 C at which software throttling "
                    "starts and above the 105 C hardware shutdown point "
                    "(both NVIDIA's). The chip is still at 70.6 C at this "
                    "instant. The 15 W mode on the same bare heatsink "
                    "would settle at 74.3 C."
                ),
                standard=(
                    "The fan stops. The row in force, the model and the "
                    "ledger are as they were: 24.0 W of a 25 W budget, "
                    "watts over the mode's budget zero. What changes is "
                    "the path the heat leaves by. This twin takes the "
                    "bare heatsink at 3.4 C per watt against 1.9 with the "
                    "fan, both illustrative, so the steady temperature "
                    "for 24.0 W moves from 70.6 C to 25 + 3.4 x 24.0 = "
                    "106.6 C. NVIDIA's guide lists four points for this "
                    "module: software throttling at 99.0 C, hardware "
                    "throttling at 103.0 C, software shutdown at 104.5 C "
                    "and hardware shutdown at 105.0 C. The target is "
                    "above all four. The junction is still at 70.6 C, "
                    "because the heatsink's resistance changed at once "
                    "and its stored heat did not. A power mode's budget "
                    "is a cap on what the module draws. Whether the "
                    "cooling can carry that draw is a separate question, "
                    "and the 15 W row answers it differently: 14.5 W on "
                    "the same bare heatsink settles at 74.3 C."
                ),
                technical=(
                    "Fan to 0%. R_th 1.9 to 3.4 C/W (illustrative). Load "
                    "unchanged: 24.0 of 25 W, wattsOverModeBudget 0. "
                    "Steady target 25 + 3.4 x 24.0 = 106.6 C, above SW "
                    "throttle 99.0, HW throttle 103.0, SW shutdown 104.5 "
                    "and HW shutdown 105.0 C (NVIDIA). Tj 70.6 C at t = 0. "
                    "Same heatsink at 14.5 W: 74.3 C."
                ),
                expert=(
                    "Fan 0%: R_th 3.4 C/W (illustr.), target 106.6 C at "
                    "24.0 W; Tj still 70.6 C. 15 W row would hold at "
                    "74.3 C."
                ),
            ),
            active_regions=POWER_PATH + hot,
            powered=True, mode="super-25w", loads=_FULL_LOADS, carrier=2.5,
            r_th=R_TH_NO_FAN_C_PER_W, minutes=0.0,
            rate_loads=None, fan=0, cost=3,
        ),
        dict(
            phase="climb",
            label="Two minutes on: 88.1 C and climbing, the rate unchanged",
            description=L(
                novice=(
                    "Two minutes after the fan stopped. Nothing looks "
                    "wrong from the outside. The model is still writing "
                    "about 39 tokens every second and the module still "
                    "uses 24 watts. But the chip has gone from 70.6 "
                    "degrees to about 88 and is still rising. Nothing in "
                    "the power mode notices this, because a power mode "
                    "only limits speeds. It does not read a thermometer. "
                    "A different part of the system does that, and it "
                    "acts at 99 degrees. The speed of the climb is our "
                    "estimate. We assumed the heatsink takes about three "
                    "minutes to respond."
                ),
                plain=(
                    "Two minutes after the fan stopped the chip is at "
                    "88.1 C and rising toward 106.6 C. The rate and the "
                    "24 W draw have not changed, and throttled still "
                    "reads no, because nothing acts until 99 C. The power "
                    "mode holds clock caps; it does not watch "
                    "temperature. The pace of the climb comes from an "
                    "assumed three-minute time constant for the heatsink."
                ),
                standard=(
                    "Two minutes after the fan stopped. The junction "
                    "follows a first-order curve toward 106.6 C with this "
                    "twin's three-minute time constant: 106.6 - 36.0 x "
                    "exp(-2/3) = 88.1 C. The module ledger still reads "
                    "24.0 W, the rate is still about 39 tokens per "
                    "second, and throttled reads no. nvpmodel applied "
                    "clock caps and has no part in what happens next; "
                    "the kernel's thermal zones watch the on-chip sensors "
                    "and act at the trip point. One time constant is "
                    "coarse for a fan stopping, since the resistance "
                    "rises at once and the metal's stored heat does not. "
                    "It is adequate for steps minutes apart, which these "
                    "are."
                ),
                technical=(
                    "t = +2.0 min. Tj = 106.6 - (106.6 - 70.6) x "
                    "exp(-2.0/3.0) = 88.1 C, tau 3 min (illustrative). "
                    "24.0 W, about 39 tok/s, throttled false. 10.9 C to "
                    "the 99.0 C trip."
                ),
                expert=(
                    "+2 min: Tj 88.1 C, rising to 106.6; 24.0 W, rate "
                    "unchanged."
                ),
            ),
            active_regions=POWER_PATH + hot,
            powered=True, mode="super-25w", loads=_FULL_LOADS, carrier=2.5,
            r_th=R_TH_NO_FAN_C_PER_W, minutes=FAN_STOPS_CLIMB_MINUTES,
            rate_loads=None, fan=0, cost=2,
        ),
        dict(
            phase="trip",
            label="4.7 minutes: 99 C, throttled, held to 21.7 W of a 25 W budget",
            description=L(
                novice=(
                    "About 4.7 minutes after the fan stopped, the chip "
                    "reaches 99 degrees. Now the system protects itself. "
                    "Linux, the system the kit runs, lowers the speed of "
                    "the processor and the graphics processor a step at a "
                    "time until the chip stops getting hotter. The row "
                    "called throttled says yes. This step stays on screen "
                    "longest because it holds the lesson. Look at the "
                    "watts. The module is using about 21.7, and its "
                    "allowance is 25. It is under its allowance and it is "
                    "still too hot. The bare heatsink can only carry "
                    "about 21.8 watts at 99 degrees, by our estimate, so "
                    "that is all the module gets, whatever the mode says. "
                    "The model writes more slowly, about 34 tokens a "
                    "second. That last figure is a rough guess: we "
                    "assumed the graphics processor's speed falls in step "
                    "with its watts, and NVIDIA does not publish which "
                    "speeds are cut."
                ),
                plain=(
                    "At 4.7 minutes the chip reaches 99 C and software "
                    "throttling starts: the kernel steps the processor's "
                    "and graphics processor's clocks down until the "
                    "temperature holds. The bare heatsink can carry about "
                    "21.8 W at 99 C (estimate), so the module is held to "
                    "21.7 W. The budget is still 25 W, and watts over the "
                    "mode's budget still reads zero. The module is under "
                    "its budget and throttled. The rate falls to roughly "
                    "34 tokens per second, on the assumption that the "
                    "graphics clock falls in step with its watts; NVIDIA "
                    "does not publish which clocks are cut or by how much."
                ),
                standard=(
                    "The junction reaches 99.0 C at 3 x ln(36.0 / 7.6) = "
                    "4.7 minutes after the fan stopped, and throttled "
                    "reads yes. NVIDIA's guide describes what acts here: "
                    "each on-chip thermal zone has a passive trip point, "
                    "and crossing it throttles clocks through the CPU and "
                    "GPU cooling devices under the kernel's step_wise "
                    "governor. It is a clock throttle, not a watt cap. "
                    "This twin turns it into watts: the bare heatsink "
                    "holds 99 C at (99 - 25) / 3.4 = 21.8 W, so the ledger "
                    "is held to 21.7 W, 2.3 W less than the row was "
                    "drawing and 3.3 W under its 25 W budget. Watts over "
                    "the mode's budget is zero, as on every step. The "
                    "module is inside its budget and cannot stay at it. "
                    "The rate shown, about 34 tokens per second, reads "
                    "the trace's rate line at a GPU clock cut in "
                    "proportion to the GPU's watts, which is an "
                    "assumption; which clocks the governor steps, and how "
                    "far, is not published. The guide's table gives the "
                    "software-throttling point as 99.0 C and its "
                    "device-tree example describes the GPU's passive trip "
                    "as crossed at 99.5 C; the twin uses the table. No "
                    "part has changed and the row in force has not "
                    "changed."
                ),
                technical=(
                    "t = +4.67 min = 3 x ln((106.6 - 70.6) / (106.6 - "
                    "99.0)). Tj 99.0 C, throttled true. Passive trip, "
                    "step_wise governor, cpufreq and devfreq cooling "
                    "devices (NVIDIA): clocks, not watts. Hold = (99 - "
                    "25) / 3.4 = 21.76 W; ledger cpu 3.2, gpu 12.0, "
                    "memory 3.5, soc 3.0 = 21.7 W of 25 (illustrative "
                    "split). wattsOverModeBudget 0, headroom 3.3 W. Rate "
                    "about 34 tok/s if GPU clock scales with GPU watts "
                    "(assumed). Guide: table 99.0 C, device-tree example "
                    "99.5 C."
                ),
                expert=(
                    "+4.67 min: Tj 99.0 C, SW throttle. Held to 21.7 of "
                    "25 W (hold 21.76 W at 3.4 C/W); over budget 0; about "
                    "34 tok/s (assumed scaling)."
                ),
            ),
            active_regions=POWER_PATH + ["jetpack"] + hot,
            powered=True, mode="super-25w", loads=_FULL_LOADS, carrier=2.5,
            r_th=R_TH_NO_FAN_C_PER_W,
            minutes=to_trip - FAN_STOPS_CLIMB_MINUTES,
            rate_loads=_HELD_LOADS, fan=0, cost=5,
        ),
        dict(
            phase="retreat",
            label="One command: the 15 W row, which the bare heatsink can carry",
            description=L(
                novice=(
                    "The fan cannot be fixed right now, so the operator "
                    "types one command, sudo nvpmodel -m 0, and the kit "
                    "is back in its 15-watt mode. The module now uses "
                    "about 14.5 watts, which the heatsink can carry "
                    "without a fan. Ten minutes later the chip has cooled "
                    "from 99 degrees to about 75, on its way to 74.3. "
                    "Throttled says no again. The model writes 27.7 "
                    "tokens a second, slower than before, but steadily, "
                    "and at a speed the kit can keep up all day. The fan "
                    "is still stopped. Hardware changed still reads zero: "
                    "no part was added or swapped, and a stopped fan is "
                    "still on the parts list. The power mode is a choice "
                    "you can make again when the cooling changes. The "
                    "temperatures here are our estimates."
                ),
                plain=(
                    "One command, sudo nvpmodel -m 0, selects the 15 W "
                    "mode. The module draws 14.5 W, which the heatsink "
                    "carries without the fan: ten minutes later the chip "
                    "is at 75.2 C, heading for 74.3 C, and throttling has "
                    "stopped. The rate is 27.7 tokens per second. The fan "
                    "is still stopped and hardware changed still reads "
                    "zero. The 15 W row is the mode this kit can hold "
                    "with no fan; the 25 W row is not."
                ),
                standard=(
                    "The operator's choice: sudo nvpmodel -m 0 restores "
                    "the 15 W row with the fan still stopped. The ledger "
                    "returns to 14.5 W, whose steady temperature on the "
                    "bare heatsink is 25 + 3.4 x 14.5 = 74.3 C, and ten "
                    "minutes on the junction has fallen from 99.0 C to "
                    "75.2 C. Throttled reads no, and the rate is the row's "
                    "own 27.7 tokens per second, not a throttled figure "
                    "that moves with the temperature. Settings changed "
                    "returns to 0. Hardware changed read 0 throughout: "
                    "the parts list did not change when the fan stopped, "
                    "which is why this counter cannot see the fault and "
                    "the temperature can. The session's record: the row's "
                    "budget was kept on every step, and the 25 W row "
                    "still could not be held, because the budget is what "
                    "software promises and the heatsink decides what can "
                    "be carried away. Every watt, resistance and "
                    "temperature here is illustrative; the trip point and "
                    "the two rows are NVIDIA's."
                ),
                technical=(
                    "nvpmodel -m 0, fan 0%. Module 14.5 of 15 W; steady "
                    "25 + 3.4 x 14.5 = 74.3 C. Tj 99.0 to 75.2 C in 10 "
                    "min. Throttled false, 27.7 tok/s, settingsChanged 0, "
                    "hardwareChanged 0, wattsOverModeBudget 0 on every "
                    "step."
                ),
                expert=(
                    "Back to id 0, fan still 0%: 14.5 W, Tj 75.2 C "
                    "falling to 74.3, unthrottled, 27.7 tok/s."
                ),
            ),
            active_regions=POWER_PATH + [
                "nvpmodel", "mode-15w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=3.0, gpu=7.5, memory=2.0, soc=2.0), carrier=2.0,
            r_th=R_TH_NO_FAN_C_PER_W, minutes=FAN_STOPS_RETREAT_MINUTES,
            rate_loads=None, fan=0, cost=2,
        ),
    ]


def simulate_fan_stops() -> list[ModeState]:
    """The 25 W row at its steady state, then the fan stops.

    Each step's temperature is the engine's ``next_temp`` over the step's
    minutes at the step's full loads and thermal resistance. On the trip
    step the ledger shown is the held one: the draw from that moment on.
    The script's hold is checked against :func:`engine.hold_watts`."""
    raw = _fan_steps()
    boot_mode = MODE["super-15w"]
    kit = new_kit(boot_mode)
    first_parts = kit["parts"]
    # The session opens at the 25 W row's own steady temperature.
    temp = steady_temp(sum(raw[0]["loads"].values()), raw[0]["r_th"])
    elapsed = 0.0
    states: list[ModeState] = []
    for i, s in enumerate(raw):
        mode = MODE[s["mode"]]
        kit = set_power_mode(kit, mode)
        climb = power_ledger(s["loads"], mode.budget_watts, s["carrier"])
        temp = next_temp(temp, climb["module"], s["minutes"], s["r_th"])
        elapsed += s["minutes"]
        # The trip is met to the rounding the trace reports.
        throttled = is_throttled(round(temp, 6))
        held = s["rate_loads"]
        if throttled != (held is not None):
            raise ValueError(f"step {i}: the temperature disagrees with the script")
        loads = held or s["loads"]
        ledger = power_ledger(loads, mode.budget_watts, s["carrier"])
        if held is not None:
            limit = hold_watts(s["r_th"])
            if not limit - 0.1 < ledger["module"] <= limit:
                raise ValueError(f"step {i}: the held ledger is not the hold watts")
            rate = throttled_rate(mode, s["loads"], held)
        else:
            rate = token_rate(mode)
        memory = memory_ledger(_SMALL_USES)
        states.append(
            ModeState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                powered=s["powered"],
                power_mode=mode.name,
                nvpmodel_id=mode.nvpmodel_id,
                mode_budget_watts=mode.budget_watts,
                cpu_cores_online=mode.cpu_cores_online,
                cpu_max_mhz=mode.cpu_max_mhz,
                gpu_max_mhz=mode.gpu_max_mhz,
                memory_max_mhz=mode.memory_max_mhz,
                cpu_watts=loads["cpu"],
                gpu_watts=loads["gpu"],
                memory_watts=loads["memory"],
                soc_watts=loads["soc"],
                module_watts=ledger["module"],
                headroom_watts=ledger["headroom"],
                watts_over_mode_budget=ledger["over"],
                hardware_changed=hardware_changed(first_parts, kit["parts"]),
                settings_changed=settings_changed(boot_mode, mode),
                parts_count=len(kit["parts"]),
                carrier_watts=s["carrier"],
                kit_watts=ledger["kit"],
                tokens_per_second=rate,
                tokens_per_joule=round(rate / ledger["module"], 2),
                memory_total_gb=MEMORY_TOTAL_GB,
                memory_used_gb=memory["used"],
                memory_free_gb=memory["free"],
                junction_temp_c=round(temp, 1),
                throttled=throttled,
                fan_percent=s["fan"],
                elapsed_minutes=round(elapsed, 1),
                cycle_cost=s["cost"],
                model_name=SMALL_MODEL_NAME,
            )
        )
    return states


FAN_STOPS_SCENARIO = Scenario(
    id=FAN_STOPS,
    name="The fan stops",
    summary=L(
        novice=(
            "The fan stops while the kit is in its 25-watt mode. The chip "
            "heats up, the kit slows itself down, and the 15-watt mode is "
            "the one it can keep."
        ),
        plain=(
            "The fan stops in the 25 W mode. The chip reaches 99 C in "
            "about 4.7 minutes and is throttled; the 15 W mode holds at "
            "about 74 C with no fan."
        ),
        standard=(
            "With the fan stopped the 25 W row's 24.0 W heads for 106.6 C, "
            "trips software throttling in 4.7 minutes and is held to "
            "21.7 W; the 15 W row settles at 74.3 C."
        ),
        technical=(
            "R_th 1.9 to 3.4 C/W: 24.0 W targets 106.6 C, trip at +4.67 "
            "min, hold 21.76 W; 14.5 W settles at 74.3 C. Illustrative "
            "thermal constants."
        ),
        expert="Fan 0%: trip at +4.67 min, held to 21.7 of 25 W; id 0 holds at 74.3 C.",
    ),
    intro_title=L(
        novice="When the fan stops, the mode keeps its promise and the kit still slows down",
        plain="The fan stops: inside the budget, and too hot",
        standard="The fan stops: a budget the module keeps and cannot stay at",
        technical="Fan failure in the 25 W row: budget kept, trip point reached",
        expert="Budget is a cap; the heatsink decides",
    ),
    intro=L(
        novice=(
            "This is the same kit on a day when its fan stops. The kit is "
            "in its 25-watt power mode, writing with a small language "
            "model, and has been for an hour. A power mode is a promise "
            "about electricity: the module will not use more than 25 "
            "watts. It says nothing about heat. Step through and watch "
            "the temperature row. With the fan running the chip sits at "
            "about 71 degrees. When the fan stops it climbs, and at 99 "
            "degrees the system slows itself down to stay safe. At that "
            "point the module is using less than its 25 watts and is "
            "still too hot. Then one command moves the kit to its "
            "15-watt mode, which the heatsink can carry with no fan. The "
            "99 degrees and the limits of the two modes are NVIDIA's "
            "figures. Every temperature, every time and every watt is "
            "our estimate, from numbers we chose for the heatsink."
        ),
        plain=(
            "The same kit, an hour into generation in the 25 W mode, "
            "when its fan stops. The mode caps what the module draws at "
            "25 W; it does not say the cooling can carry that. With the "
            "fan the chip sits at 70.6 C. Without it the chip climbs, "
            "reaches 99 C in about 4.7 minutes and is throttled to about "
            "21.7 W, under its budget and still at the limit. One "
            "command to the 15 W mode brings it down to about 74 C with "
            "the fan still stopped. The 99 C and the two modes' figures "
            "are NVIDIA's. The temperatures, times and watts are "
            "estimates from this twin's assumed heatsink figures."
        ),
        standard=(
            "The healthy session ends at a thermal steady state, 24 W "
            "and about 70 C with a wide margin. This trace takes the "
            "margin away. It opens at that steady state, stops the fan, "
            "and follows the junction with the engine's own first-order "
            "model: 1.9 C per watt with the fan and 3.4 without, a "
            "three-minute time constant and a 25 C room, all "
            "illustrative. The 25 W row's 24.0 W then heads for 106.6 C, "
            "crosses NVIDIA's 99.0 C software-throttling point 4.7 "
            "minutes after the fan stops, and is held to 21.7 W, the "
            "most the bare heatsink carries at 99 C. On that step watts "
            "over the mode's budget is zero and throttled is yes: the "
            "module is inside its row's budget and cannot stay at it. "
            "One command to the 15 W row settles it at 74.3 C with the "
            "fan still stopped. Documented: the trip points, that "
            "software throttling steps clocks, and every figure in the "
            "two rows. This twin's estimates: every temperature, time "
            "and watt, and the rate while throttled."
        ),
        technical=(
            "Opens at the 25 W steady state (24.0 W, 70.6 C at 1.9 C/W), "
            "then fan 0% (3.4 C/W): target 106.6 C, +2.0 min 88.1 C, trip "
            "99.0 C at +4.67 min, held to 21.7 W (hold 21.76 W), then id "
            "0 at 14.5 W settling to 74.3 C. wattsOverModeBudget 0 and "
            "hardwareChanged 0 throughout. Trip points and the passive "
            "clock throttle are NVIDIA's; R_th, tau, ambient, the watts "
            "and the throttled rate are this twin's."
        ),
        expert=(
            "25 W steady, then fan 0%: 106.6 C target, trip at +4.67 "
            "min, held at 21.7 of 25 W, id 0 holds at 74.3 C. Thermal "
            "constants illustrative."
        ),
    ),
    telemetry_note=L(
        novice=(
            "Watch three rows. Junction temperature climbs after the fan "
            "stops and throttled turns to yes at 99 degrees. Over the "
            "mode's budget stays at zero the whole time, even while the "
            "kit is too hot. Fan reads zero from the second step on. The "
            "99 degrees is NVIDIA's figure. The temperatures, the times "
            "and the watts are our estimates, and the speed while "
            "throttled is a rough guess."
        ),
        plain=(
            "Junction temperature and throttled are the rows that move. "
            "Over the mode's budget stays zero on every step, including "
            "the throttled one. The trip point is NVIDIA's; the "
            "temperatures, times, watts and the throttled rate are "
            "estimates."
        ),
        standard=(
            "The temperature is the engine's first-order model run at "
            "each step's loads and thermal resistance, and throttled is "
            "computed from it against NVIDIA's 99.0 C. Watts over the "
            "mode's budget is zero on every step and hardware changed is "
            "zero on every step: neither counter can see a stopped fan. "
            "Sourced: the trip points and the two rows (NVIDIA). "
            "Illustrative: both thermal resistances, the time constant, "
            "the room, every watt. This twin's assumption: the rate "
            "while throttled."
        ),
        technical=(
            "Tj by next_temp at each step's loads and R_th; throttled = "
            "Tj >= 99.0 C (NVIDIA). Over budget 0 and BOM delta 0 on "
            "every step. R_th, tau, ambient and watts illustrative; "
            "throttled rate assumes GPU clock scales with GPU watts."
        ),
        expert=(
            "Tj first-order; trip 99.0 C sourced; thermal constants and "
            "throttled rate are the twin's."
        ),
    ),
    phases=FAN_STOPS_PHASES,
    sources=FAN_STOPS_SOURCES,
)


SCENARIOS: list[Scenario] = [
    Scenario(
        id=HEALTHY,
        name="Two power modes",
        summary=L(
            novice=(
                "A small model fits in the memory, and one command makes "
                "it run faster on the same parts."
            ),
            standard=(
                "A 3-billion-parameter model in 4.2 of 8 GB, at 15 W and "
                "then at 25 W on the same silicon."
            ),
            expert="Llama 3.2 3B, 15 W then 25 W. BOM delta 0.",
        ),
        phases=[
            "off", "boot", "load", "low", "switch", "high", "steady",
            "restore",
        ],
    ),
    Scenario(
        id=MODEL_DOES_NOT_FIT,
        name="The model does not fit",
        summary=L(
            novice=(
                "A model too big for the 8 gigabytes of memory is tried at "
                "15 watts and again at 25. It is too big by the same "
                "amount both times."
            ),
            standard=(
                "A model that needs 9.2 GB is offered to the 8 GB pool in "
                "the 15 W row and in the 25 W row, and is 1.2 GB short in "
                "both."
            ),
            expert="9.2 GB against 8 GB in both rows. Short 1.2, twice.",
        ),
        intro_title=L(
            novice="When the model is too big, more watts do not help",
            standard="A model larger than the pool: the power mode changes nothing about fit",
            expert="Fit is mode-invariant",
        ),
        intro=L(
            novice=(
                "This is the same kit on a day when things go wrong. The "
                "kit has 8 gigabytes of memory, one pool that the "
                "processor and the graphics processor share. A language "
                "model has to sit in that pool before it can write a "
                "word. Here someone offers the kit a model that needs 9.2 "
                "gigabytes. It is refused. They switch the kit to its "
                "25-watt power mode, hoping more power helps, and offer "
                "the model again. Step through and compare the two "
                "attempts: the rows for memory wanted and memory short "
                "read the same both times, while settings changed goes "
                "from zero to four. The 8 gigabytes is NVIDIA's figure. "
                "The model's size is arithmetic and the other sizes are "
                "estimates. That the kit refuses the load cleanly is our "
                "reading; a real kit might instead stall or have Linux "
                "stop the program."
            ),
            standard=(
                "The same kit, with a model larger than its memory. The "
                "module has 8 GB of LPDDR5 shared by the CPU and the GPU "
                "(NVIDIA). A model with 14 billion parameters at four "
                "bits per weight has 7.0 GB of weights, and with the "
                "system and runtime state the ledger asks for 9.2 GB. The "
                "trace offers it in the 15 W row, switches to the 25 W "
                "row with one command, and offers it again. Compare the "
                "two attempts: memory requested and memory short are "
                "identical, and settings changed is the only counter that "
                "moved between them. Then a model that fits is loaded, "
                "and the mode does what it can do, which is set the "
                "speed. Documented: the 8 GB and every figure in the two "
                "rows. This twin's reading: that the load is refused by a "
                "check before any weight is read. No NVIDIA document read "
                "here describes that moment, and a real runtime may fail "
                "differently."
            ),
            expert=(
                "8 GB unified (NVIDIA). Offer 9.2 GB in id 0 and in id 1: "
                "short 1.2 both times, settings 0 then 4. The clean "
                "refusal is the twin's reading."
            ),
        ),
        telemetry_note=L(
            novice=(
                "Watch three rows. Memory wanted and memory short are the "
                "same at 15 watts and at 25. Settings changed is the one "
                "that moves between the two attempts. Loads refused only "
                "counts up. The 8 gigabytes and the limits in each power "
                "mode are NVIDIA's figures. The model sizes are arithmetic "
                "and estimates, and the clean refusal is our reading of "
                "what a kit would do, not something NVIDIA documents or "
                "we measured."
            ),
            standard=(
                "Memory requested and memory short are computed by the "
                "same ledger as the happy path and read 9.2 GB and 1.2 GB "
                "in both rows. Settings changed moves from 0 to 4 between "
                "the attempts; hardware changed stays 0. Sourced: the 8 GB "
                "and the two rows' caps and budgets (NVIDIA). Arithmetic: "
                "14 billion weights at four bits are 7.0 GB. Illustrative: "
                "the system and runtime sizes, every watt and temperature. "
                "This twin's reading: the refusal before any weight is "
                "read."
            ),
            expert=(
                "Requested 9.2, short 1.2 in both rows; settings 0 then "
                "4. 8 GB and row figures sourced; refusal is the twin's "
                "reading."
            ),
        ),
        phases=MODEL_DOES_NOT_FIT_PHASES,
        sources=MODEL_DOES_NOT_FIT_SOURCES,
    ),
    FAN_STOPS_SCENARIO,
]

TRACES = {
    HEALTHY: simulate,
    MODEL_DOES_NOT_FIT: simulate_model_does_not_fit,
    FAN_STOPS: simulate_fan_stops,
}
