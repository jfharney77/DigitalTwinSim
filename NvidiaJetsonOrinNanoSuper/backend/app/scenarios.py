"""Failure scenarios for the Jetson Orin Nano Super twin: pure traces beside
the happy path.

``engine.simulate()`` is the session that works: a 3-billion-parameter model
in 4.2 of the 8 GB, faster in the 25 W row than in the 15 W row. This module
holds the session where the model is too big, under the same rules as the
engine: no FastAPI, no IO, no timers, no randomness, and the same
``ModeState`` model (extended only with fields that default to "nothing is
wrong"). ``tests/test_scenarios.py`` runs the engine's purity check against
this module too.

The one scenario is **model-does-not-fit**. The happy path's second lesson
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
    RUNTIME_GB,
    SYSTEM_GB,
    WEIGHTS_GB,
    _loads,
    _steps,
    hardware_changed,
    is_throttled,
    memory_ledger,
    new_kit,
    next_temp,
    power_ledger,
    set_power_mode,
    settings_changed,
    simulate,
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
]

TRACES = {
    HEALTHY: simulate,
    MODEL_DOES_NOT_FIT: simulate_model_does_not_fit,
}
