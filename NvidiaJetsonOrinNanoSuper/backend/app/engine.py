"""Pure power-mode engine for the Jetson Orin Nano Super Developer Kit twin.

``simulate()`` returns the deterministic trace of one session on the kit:
unpowered, booted into the stored 15 W mode, a small language model loaded
into the shared 8 GB, generation at 15 W, one ``nvpmodel`` command to the
25 W mode, the same model generating faster, ten minutes on at thermal
steady state, and one command back. Same purity rule as every twin in this
repo: no FastAPI, no IO, no timers, no randomness — the frontend owns the
playback clock.

The one idea is that the Super upgrade is a different row of a table, on the
same silicon. Neither hero counter is a constant:

* ``hardware_changed`` comes from :func:`hardware_changed`, which compares
  two parts lists. The parts list is read from the anatomy by
  :func:`parts_list` (every region outside the software zone), and the kit
  is threaded through the trace by :func:`set_power_mode`, which returns a
  kit with new settings and the parts it was given. The tests check that
  :func:`swap_module`, a real hardware change, moves the counter.
* ``watts_over_mode_budget`` comes from :func:`power_ledger`, which sums a
  step's four module loads and returns ``max(0, total - budget)``. The tests
  check that the 25 W step's loads read over against the 15 W budget.

The counter that is allowed to move is ``settings_changed``: four of a
row's five settings differ between the 15 W and 25 W rows.

The honest cost is energy and heat. The higher mode produces fewer tokens
per joule, and the thermal steady state, which holds the unique longest
dwell, is where that heat has to be carried away by the same heatsink.

Sourced: every clock cap, core count and budget in :data:`MODES` (Jetson
Linux Developer Guide r36.4.3, read in full and unchanged in r36.5.2 and
r39.2.2; the caps also match NVIDIA's shipped nvpmodel_p3767_0003_super.conf),
the 99 C software-throttling trip point (same guide), the 8 GB of unified
memory, and the two ends of the token-rate interpolation (NVIDIA's JetPack
6.2 benchmark of Llama 3.2 3B). Illustrative:
every per-component watt, the 25 W token rate (an interpolation on GPU
clock; :func:`token_ceiling` is the competing memory-ruled view), the memory uses, the thermal resistance and time constant, and the
fan duty.
"""

from __future__ import annotations

from math import exp, log

from .anatomy import ANATOMY
from .leveling import L
from .models import ModeState, PowerMode, RateRoof, RateRow

# ---- The power-mode table (sourced) ---------------------------------------

#: Rows for the Jetson Orin Nano 8GB, from NVIDIA's Jetson Linux Developer
#: Guide r36.4.3. ``original`` rows shipped before the Super update;
#: ``super`` rows are what the Super flashing configuration installs
#: (JetPack 6.1 rev. 1 on the developer kit, JetPack 6.2 onward). In
#: NVIDIA's file the MAXN_SUPER caps are -1 (uncapped); the megahertz
#: figures are the maxima the guide's table lists.
MODES: list[PowerMode] = [
    PowerMode(id="original-15w", name="15W", nvpmodel_id=0, config="original",
              budget_watts=15.0, cpu_cores_online=6,
              cpu_max_mhz=1510.4, gpu_max_mhz=624.75, memory_max_mhz=2133.0),
    PowerMode(id="original-7w", name="7W", nvpmodel_id=1, config="original",
              budget_watts=7.0, cpu_cores_online=4,
              cpu_max_mhz=960.0, gpu_max_mhz=408.0, memory_max_mhz=2133.0),
    PowerMode(id="super-15w", name="15W", nvpmodel_id=0, config="super",
              budget_watts=15.0, cpu_cores_online=6,
              cpu_max_mhz=1497.6, gpu_max_mhz=612.0, memory_max_mhz=2133.0,
              region_id="mode-15w"),
    PowerMode(id="super-25w", name="25W", nvpmodel_id=1, config="super",
              budget_watts=25.0, cpu_cores_online=6,
              cpu_max_mhz=1344.0, gpu_max_mhz=918.0, memory_max_mhz=3199.0,
              region_id="mode-25w"),
    PowerMode(id="super-maxn", name="MAXN_SUPER", nvpmodel_id=2, config="super",
              budget_watts=None, cpu_cores_online=6,
              cpu_max_mhz=1728.0, gpu_max_mhz=1020.0, memory_max_mhz=3199.0,
              region_id="mode-maxn"),
]
MODE = {m.id: m for m in MODES}

#: The properties NVIDIA's table lists for a row. nvpmodel writes the core
#: count and the three caps; the budget is the figure the caps were
#: qualified to keep, and appears in the file nvpmodel reads only as the
#: row's name.
SETTING_KEYS = (
    "budget_watts", "cpu_cores_online", "cpu_max_mhz", "gpu_max_mhz",
    "memory_max_mhz",
)

# ---- Sourced constants ----------------------------------------------------

#: Unified memory on the module, in GB (NVIDIA).
MEMORY_TOTAL_GB = 8.0

#: Software-throttling trip point for every on-chip thermal zone, in C
#: (Jetson Linux Developer Guide, Orin NX / Nano series).
THROTTLE_TRIP_C = 99.0

#: NVIDIA's JetPack 6.2 benchmark of Llama 3.2 3B (INT4, MLC) on the Orin
#: Nano 8GB, tokens per second: the original configuration, and Super.
RATE_ORIGINAL_TOK_S = 27.7
RATE_SUPER_TOK_S = 43.1

# ---- Illustrative constants -----------------------------------------------

#: Junction-to-ambient thermal resistance of the module under the kit's
#: heatsink with the fan running, and with the fan stopped. C per watt.
R_TH_FAN_C_PER_W = 1.9
R_TH_NO_FAN_C_PER_W = 3.4

#: Thermal time constant of the heatsink, in minutes.
TAU_MINUTES = 3.0

#: Room temperature, in C.
AMBIENT_C = 25.0

#: The memory ledger's uses for the model in the trace, in GB: Llama 3.2 3B
#: at four bits per weight is about 1.6 GB of weights before overhead.
SYSTEM_GB = 1.6
WEIGHTS_GB = 2.0
RUNTIME_GB = 0.6

#: The weights figure the comment above gives, shown beside ``WEIGHTS_GB``
#: because fewer bytes per token raise every ceiling.
SMALL_WEIGHTS_GB = 1.6

#: Width of the module's LPDDR5 interface in bytes (128 bit, NVIDIA's
#: datasheet). Two transfers per memory clock: 2,133 MHz gives 68 GB/s and
#: 3,199 MHz gives 102 GB/s, NVIDIA's two bandwidth figures.
MEMORY_BUS_BYTES = 16

#: The ledger's columns, in the order the UI lists them.
LOAD_COLUMNS = ("cpu", "gpu", "memory", "soc")

#: Hardware regions lit whenever the kit is powered.
POWER_PATH = ["dc-jack", "pmic"]


# ---- The parts ledger -----------------------------------------------------


def parts_list(anatomy=ANATOMY) -> frozenset[str]:
    """The kit's hardware, read from the map: every region that is not in
    the software zone."""
    return frozenset(r.id for r in anatomy.regions if r.zone != "software")


def settings_of(mode: PowerMode) -> dict[str, float | int | None]:
    """The five settings a row holds."""
    return {key: getattr(mode, key) for key in SETTING_KEYS}


def new_kit(mode: PowerMode, anatomy=ANATOMY) -> dict:
    """A kit: its parts and the mode in force."""
    return {"parts": parts_list(anatomy), "mode": mode}


def set_power_mode(kit: dict, mode: PowerMode) -> dict:
    """What ``nvpmodel -m`` does: new settings, the parts it was given."""
    return {"parts": kit["parts"], "mode": mode}


def swap_module(kit: dict, old: str, new: str) -> dict:
    """A real hardware change, for the counterfactual: one part out, one in."""
    return {"parts": (kit["parts"] - {old}) | {new}, "mode": kit["mode"]}


def hardware_changed(before: frozenset[str], after: frozenset[str]) -> int:
    """Parts added or removed between two parts lists."""
    return len(before ^ after)


def settings_changed(before: PowerMode, after: PowerMode) -> int:
    """Settings that differ between two rows."""
    a, b = settings_of(before), settings_of(after)
    return sum(1 for key in SETTING_KEYS if a[key] != b[key])


def needs_reboot(before: PowerMode, after: PowerMode) -> bool:
    """NVIDIA: a reboot is required when the new row needs a different GPU
    power-gating mask (tpc_pg_mask). NVIDIA's shipped file for this module
    sets the mask to 240 in all three Super rows, so within that table no
    switch needs one; moving between tables means reflashing."""
    return before.config != after.config


# ---- The power ledger -----------------------------------------------------


def power_ledger(loads: dict[str, float], budget: float, carrier: float = 0.0) -> dict[str, float]:
    """Sum a step's module loads against the mode's budget.

    ``loads`` maps a column name to watts drawn inside the module. Returns
    the module total, the headroom left, the watts over budget, and the
    kit total with the carrier board's own draw added.
    """
    total = round(sum(loads.values()), 1)
    return {
        "module": total,
        "headroom": round(budget - total, 1),
        "over": round(max(0.0, total - budget), 1),
        "kit": round(total + carrier, 1),
    }


# ---- The memory ledger ----------------------------------------------------


def memory_ledger(uses: dict[str, float], total: float = MEMORY_TOTAL_GB) -> dict[str, float]:
    """Sum what is resident in the shared pool against its size."""
    used = round(sum(uses.values()), 1)
    return {
        "used": used,
        "free": round(total - used, 1),
        "over": round(max(0.0, used - total), 1),
    }


def model_fits(weights_gb: float, runtime_gb: float = RUNTIME_GB) -> bool:
    """Whether a model fits beside the system in the shared pool. The power
    mode is not an argument, because it has no bearing on the answer."""
    uses = {"system": SYSTEM_GB, "weights": weights_gb, "runtime": runtime_gb}
    return memory_ledger(uses)["over"] == 0


# ---- Rate and temperature -------------------------------------------------


def token_rate(mode: PowerMode) -> float:
    """Tokens per second for Llama 3.2 3B in a Super-table row.

    A straight line on the GPU clock cap between NVIDIA's two published
    figures: 27.7 at the 15 W row and 43.1 at MAXN SUPER. The 15 W end
    uses NVIDIA's original-configuration figure, whose clocks are within
    2% of the Super table's 15 W row. Anything between the ends is this
    twin's interpolation, not a measurement.

    The competing model is a memory-ruled one (:func:`token_ceiling`):
    decode reads the weights once per token, so it follows the memory
    clock, which the 25 W and MAXN SUPER rows share. That model puts 25 W
    near MAXN SUPER's 43.1; this line puts it at 39.2. NVIDIA publishes
    neither, so the line stays until a 25 W figure for this model is found.
    """
    low, high = MODE["super-15w"], MODE["super-maxn"]
    span = (mode.gpu_max_mhz - low.gpu_max_mhz) / (high.gpu_max_mhz - low.gpu_max_mhz)
    return round(RATE_ORIGINAL_TOK_S + (RATE_SUPER_TOK_S - RATE_ORIGINAL_TOK_S) * span, 1)


def memory_bandwidth_gb_s(mode: PowerMode) -> float:
    """Peak bandwidth at the row's memory clock cap, in GB per second."""
    return mode.memory_max_mhz * 2 * MEMORY_BUS_BYTES / 1000


def token_ceiling(mode: PowerMode, weights_gb: float = WEIGHTS_GB) -> float:
    """The most tokens per second the memory allows: bandwidth over the
    bytes read per token, taken here as all the weights. An approximation
    (the embedding table is not all read, and the KV cache adds to it). A
    bound, not a prediction. The GPU clock is not an input."""
    return round(memory_bandwidth_gb_s(mode) / weights_gb, 1)


def mode_table() -> list[PowerMode]:
    """:data:`MODES` with each row's memory ceiling filled in."""
    return [m.model_copy(update={"ceiling_tok_s": token_ceiling(m)}) for m in MODES]


def rate_roof() -> RateRoof:
    """The Super rows with the memory ceiling and the GPU-clock line, and
    NVIDIA's two published figures where they sit."""
    measured = {"super-15w": RATE_ORIGINAL_TOK_S, "super-maxn": RATE_SUPER_TOK_S}
    # What was read about 25 W (2026-12-12), both as raw page text. NVIDIA's
    # post gives Llama 3.2 3B as 27.7 and 43.07 and no 25 W figure:
    # https://developer.nvidia.com/blog/nvidia-jetson-orin-nano-developer-kit-gets-a-super-boost/
    # A third party's llama.cpp run of smaller models (not Llama 3.2 3B):
    # https://yuvrajsingh.io/posts/jetson-nano-super-benchmark-non-reasoning/
    by_memory_clock = {MODE[i].memory_max_mhz: v for i, v in measured.items()}
    rows = [
        RateRow(
            mode_id=m.id, name=m.name,
            gpu_max_mhz=m.gpu_max_mhz, memory_max_mhz=m.memory_max_mhz,
            bandwidth_gb_s=round(memory_bandwidth_gb_s(m), 1),
            ceiling_tok_s=token_ceiling(m),
            ceiling_small_tok_s=token_ceiling(m, SMALL_WEIGHTS_GB),
            gpu_line_tok_s=token_rate(m),
            measured_tok_s=measured.get(m.id),
            memory_ruled_tok_s=(
                None if m.id in measured
                else by_memory_clock.get(m.memory_max_mhz)
            ),
        )
        for m in MODES if m.config == "super"
    ]
    return RateRoof(
        weights_gb=WEIGHTS_GB,
        smaller_weights_gb=SMALL_WEIGHTS_GB,
        rows=rows,
        title=L(
            novice="Two ways to guess the 25 W speed",
            standard="Memory ceiling against GPU-clock line",
            expert="Decode roof: EMC against GPC",
        ),
        caption=L(
            novice=(
                "To write one token, a small piece of a word, the kit reads "
                "through the model's weights in memory. So memory sets a "
                "limit: its speed in gigabytes a second divided by the "
                "model's 2 gigabytes. That limit is the flat bar in each "
                "column: about 34 tokens a second in the 15-watt mode and 51 "
                "in the other two. NVIDIA's two measured speeds, the solid "
                "dots, sit under their bars. The 25-watt mode has no "
                "published speed. Drawing a straight line by the graphics "
                "processor's top speed gives about 39. Going by the memory, "
                "which runs as fast as in the top mode, gives about 43. "
                "These are two guesses, not measurements. The dashed bars "
                "show the limit if the weights are 1.6 gigabytes instead. "
                "Someone else's test of smaller models, about 1 billion "
                "numbers, found the 25-watt mode about 9 percent slower "
                "than the top mode, so memory is not the only thing that "
                "counts."
            ),
            standard=(
                "Each token reads the weights from memory, so bandwidth "
                "divided by 2.0 GB bounds the rate: 34 tokens/s at 68 GB/s "
                "(15 W) and 51 at 102 GB/s (25 W and MAXN SUPER, the same "
                "memory clock). NVIDIA's 27.7 and 43.1 are 81% and 84% of "
                "those ceilings. No 25 W figure is published. The line on "
                "GPU clock gives 39.2; taking the memory clock as the ruler "
                "gives about 43. The trace uses the line. A third-party run "
                "of two 1B models put 25 W about 9% below MAXN SUPER, so the "
                "ceiling is a bound and not a prediction. Reading all 2.0 GB "
                "per token is an approximation; with 1.6 GB (dashed) the "
                "ceilings are 43 and 64."
            ),
            expert=(
                "Roof = BW / weights: 34.1 and 51.2 tok/s (2.0 GB), 42.7 and "
                "64.0 (1.6 GB). NVIDIA's points at 81% and 84%. 25 W: 39.2 "
                "(GPC line) or 43.1 (EMC-ruled), both unmeasured; 1B "
                "third-party data show 25 W about 9% under MAXN."
            ),
        ),
    )


def steady_temp(module_watts: float, r_th: float = R_TH_FAN_C_PER_W,
                ambient_c: float = AMBIENT_C) -> float:
    """The junction temperature a constant load settles at."""
    return ambient_c + r_th * module_watts


def next_temp(previous: float, module_watts: float, minutes: float,
              r_th: float = R_TH_FAN_C_PER_W, ambient_c: float = AMBIENT_C) -> float:
    """First-order approach to the steady temperature over ``minutes``."""
    target = steady_temp(module_watts, r_th, ambient_c)
    return target + (previous - target) * exp(-minutes / TAU_MINUTES)


def is_throttled(temp_c: float) -> bool:
    return temp_c >= THROTTLE_TRIP_C


def minutes_to_trip(start_c: float, module_watts: float, r_th: float,
                    ambient_c: float = AMBIENT_C) -> float | None:
    """Minutes for a constant load to carry the junction from ``start_c``
    to the trip point, by the same first-order curve as :func:`next_temp`.
    Zero if it starts there; ``None`` if the load settles below the trip."""
    target = steady_temp(module_watts, r_th, ambient_c)
    if start_c >= THROTTLE_TRIP_C:
        return 0.0
    if target <= THROTTLE_TRIP_C:
        return None
    return TAU_MINUTES * log((target - start_c) / (target - THROTTLE_TRIP_C))


def hold_watts(r_th: float, ambient_c: float = AMBIENT_C) -> float:
    """The module watts that settle exactly at the trip point: what a
    heatsink of this resistance can carry in this room."""
    return (THROTTLE_TRIP_C - ambient_c) / r_th


def max_ambient_c(module_watts: float, r_th: float = R_TH_FAN_C_PER_W) -> float:
    """The warmest room in which a constant load settles at the trip."""
    return THROTTLE_TRIP_C - r_th * module_watts


# ---- The session ----------------------------------------------------------


def _loads(cpu=0.0, gpu=0.0, memory=0.0, soc=0.0) -> dict[str, float]:
    return dict(cpu=cpu, gpu=gpu, memory=memory, soc=soc)


def _steps() -> list[dict]:
    """The session as a list of stretches, before the ledgers are run."""
    return [
        dict(
            phase="off",
            label="Unpowered — the parts list is read",
            description=L(
                novice=(
                    "The kit is on the bench with nothing plugged in. "
                    "Before anything happens, look at the two halves of "
                    "the map. On the right is everything you could touch: "
                    "the processor cores, the graphics processor, the "
                    "memory, the heatsink and fan, the sockets. The twin "
                    "writes these down as a parts list, eleven entries "
                    "long, read straight from the drawing. On the left is "
                    "everything you could not touch because it is "
                    "software: the system called JetPack, a table with "
                    "three rows called power modes, and a small tool "
                    "called nvpmodel. The counter called hardware changed "
                    "compares the parts list now with the parts list at "
                    "this first step. It reads zero, and the question for "
                    "the rest of the session is whether it ever moves. The "
                    "last mode chosen is remembered on the storage card, "
                    "and it is the 15-watt one."
                ),
                plain=(
                    "Nothing is powered. The right half of the map is "
                    "hardware: the module with its processor cores, "
                    "graphics processor and 8 GB of memory, and the "
                    "carrier board with the heatsink, fan and sockets. The "
                    "twin reads those eleven regions as the parts list. "
                    "The left half is software: JetPack, the three-row "
                    "power-mode table, and nvpmodel, the tool that applies "
                    "a row. Hardware changed compares each step's parts "
                    "list with this one and starts at zero. The stored "
                    "mode is 15 W."
                ),
                standard=(
                    "The kit is unpowered. Its hardware is a Jetson Orin "
                    "Nano 8GB module on the reference carrier board: six "
                    "Cortex-A78AE cores, an Ampere-architecture GPU, 8 GB "
                    "of LPDDR5 shared by both, a heatsink and fan, and the "
                    "carrier's sockets. The engine reads every region "
                    "outside the software zone into a parts list of eleven "
                    "entries, and the counter hardware changed is the "
                    "number of entries by which a later parts list "
                    "differs from this one. It is zero here by "
                    "definition; the claim is that it stays zero. The "
                    "software zone holds JetPack, the power-mode table "
                    "that the Super update installed, and nvpmodel. The "
                    "mode chosen last is stored and survives a power "
                    "cycle (NVIDIA); in this session it is the 15 W row."
                ),
                technical=(
                    "Unpowered. BOM = 11 non-software regions (module: "
                    "CPU, GPU, LPDDR5, PMIC, microSD; carrier: jack, "
                    "ports, heatsink and fan, M.2, CSI, header). "
                    "hardwareChanged = |BOM(step) XOR BOM(0)| = 0. Stored "
                    "nvpmodel mode: id 0, 15 W. All ledger columns 0."
                ),
                expert=(
                    "Off. BOM of 11 read from the map; stored mode id 0 "
                    "(15 W)."
                ),
            ),
            active_regions=[],
            powered=False, mode="super-15w", loads=_loads(), carrier=0.0,
            generating=False, resident=[], fan=0, minutes=0.0, cost=1,
        ),
        dict(
            phase="boot",
            label="Boot — the stored 15 W mode is applied",
            description=L(
                novice=(
                    "The power plug goes in and the kit starts. It reads "
                    "its system, JetPack, from the small storage card on "
                    "the module. Early on, the nvpmodel tool looks up the "
                    "mode that was chosen last time, the 15-watt one, and "
                    "applies that row of the table. A row is a short list "
                    "of limits: how many processor cores may run, and the "
                    "top speed allowed for the processor, the graphics "
                    "processor and the memory. Together they keep the "
                    "module, the small board that holds the main chip, "
                    "from using more than 15 watts. During startup it "
                    "uses about 8, which is our estimate, because NVIDIA "
                    "publishes the allowance and not what each part "
                    "draws. The system now occupies about 1.6 of the 8 "
                    "gigabytes of memory."
                ),
                plain=(
                    "Power on. The kit boots JetPack from the microSD "
                    "card, and the nvpmodel service applies the stored "
                    "15 W mode: six cores online, the processor capped at "
                    "1,497.6 MHz, the graphics processor at 612 MHz and "
                    "the memory controller at 2,133 MHz. The module draws "
                    "about 8 W while booting (illustrative), well inside "
                    "the 15 W budget. The system takes about 1.6 GB of the "
                    "8 GB."
                ),
                standard=(
                    "Power on. The kit boots JetPack from the module's "
                    "microSD card, and the nvpmodel service applies the "
                    "stored row: id 0 of the Super table, the 15 W mode, "
                    "with six cores online, the CPU capped at 1,497.6 MHz, "
                    "the GPU at 612 MHz and the memory controller at "
                    "2,133 MHz (Jetson Linux Developer Guide). Those caps "
                    "are how a budget is kept: the regulators deliver "
                    "whatever the silicon asks for, so the software limits "
                    "what it can ask. The 15 W is the row's name in "
                    "NVIDIA's file, not a limit the tool writes; it is "
                    "the budget NVIDIA qualified these caps to keep. The "
                    "module ledger reads 8 W during "
                    "boot, 5 W of it in the CPU, with the carrier adding "
                    "2 W for the fan and the card; these are illustrative "
                    "figures, and the sum is exact. Headroom is 7 W. The "
                    "system occupies about 1.6 GB of the 8 GB pool. The "
                    "DellPro5Micro twin keeps the same kind of ledger "
                    "against a budget fixed by a power adapter; here the "
                    "budget is a line in a configuration file."
                ),
                technical=(
                    "Cold boot from microSD; nvpmodel service applies id "
                    "0: 15 W, 6 cores, CPU 1,497.6 MHz, GPU 612 MHz, EMC "
                    "2,133 MHz. Ledger (illustrative): cpu 5.0, gpu 0.5, "
                    "memory 1.0, soc 1.5 = 8.0 W; carrier 2.0 W. Headroom "
                    "7.0 W, wattsOverModeBudget 0. Resident 1.6 of 8 GB."
                ),
                expert=(
                    "Boot into id 0 (15 W). Module 8 W (illustr.), "
                    "over budget 0, 1.6 GB resident."
                ),
            ),
            active_regions=POWER_PATH + [
                "jetpack", "nvpmodel", "mode-15w", "cpu", "memory",
                "sd-card", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=5.0, gpu=0.5, memory=1.0, soc=1.5), carrier=2.0,
            generating=False, resident=["system"], fan=30, minutes=1.0, cost=2,
        ),
        dict(
            phase="load",
            label="Load — a 3-billion-parameter model into the shared 8 GB",
            description=L(
                novice=(
                    "Now a language model is loaded: Llama 3.2 3B, a small "
                    "one, with about three billion numbers called weights "
                    "that it uses to predict the next word. They are read "
                    "from the solid-state drive into memory. This kit has "
                    "one pool of memory, 8 gigabytes, and the processor "
                    "and the graphics processor both use it. Many "
                    "computers give the graphics processor its own "
                    "separate memory and copy the model across; here "
                    "there is nothing to copy to. The weights have been "
                    "squeezed to four bits each, so they take about 2 "
                    "gigabytes, and the working space the model needs "
                    "takes a little more. With the system's share the "
                    "pool holds about 4.2 of 8. These sizes are our "
                    "estimates. The point to keep is that no power mode "
                    "makes the pool bigger. A model four times this size "
                    "would not fit, at 15 watts or at 25."
                ),
                plain=(
                    "The model is loaded: Llama 3.2 3B with its weights "
                    "quantized to four bits each, read from the NVMe "
                    "drive into memory. The 8 GB is one pool shared by "
                    "the processor and the graphics processor, so the "
                    "weights are not copied to a separate graphics "
                    "memory. They take about 2 GB and the runtime about "
                    "0.6 GB, for 4.2 GB resident with the system "
                    "(illustrative sizes). The pool is 8 GB in every "
                    "power mode, so capacity, not the mode, decides "
                    "which models fit."
                ),
                standard=(
                    "The model is loaded: Llama 3.2 3B, quantized to four "
                    "bits per weight (INT4), read from the NVMe drive. "
                    "The module has unified memory, one 8 GB pool of "
                    "LPDDR5 that the CPU and the GPU both address, so "
                    "there is no host-to-device copy; the weights are "
                    "resident once. The memory ledger reads 1.6 GB for the "
                    "system, 2.0 GB of weights and 0.6 GB of runtime "
                    "state, 4.2 GB of 8, with 3.8 GB free. The 8 GB is "
                    "NVIDIA's figure and the uses are illustrative. This "
                    "is the twin's second lesson, and it is independent "
                    "of the first: a power mode sets clocks, and no row "
                    "of the table changes the capacity. NVIDIA benchmarks "
                    "models up to Gemma 2 9B on this module; a model whose "
                    "weights need 7 GB does not fit beside the system in "
                    "any mode. The DellProMaxPlus and DellProMaxGB10 twins "
                    "make the same argument at 64 GB and 128 GB."
                ),
                technical=(
                    "Llama 3.2 3B INT4 read from NVMe into unified LPDDR5; "
                    "no host-to-device copy. Memory ledger (uses "
                    "illustrative): system 1.6 + weights 2.0 + runtime "
                    "0.6 = 4.2 of 8 GB, free 3.8. Capacity is "
                    "mode-invariant. Module 7.0 W (illustrative), carrier "
                    "3.0 W with the drive reading."
                ),
                expert=(
                    "Load Llama 3.2 3B INT4: 4.2 of 8 GB unified resident "
                    "(illustr.). Capacity mode-invariant."
                ),
            ),
            active_regions=POWER_PATH + [
                "jetpack", "mode-15w", "cpu", "memory", "m2-nvme", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=3.5, gpu=0.5, memory=1.5, soc=1.5), carrier=3.0,
            generating=False, resident=["system", "weights", "runtime"],
            fan=30, minutes=1.0, cost=2,
        ),
        dict(
            phase="low",
            label="15 W mode — 27.7 tokens per second",
            description=L(
                novice=(
                    "The model is asked a question and starts writing its "
                    "answer, one small piece of a word at a time. Each "
                    "piece is called a token. To write one token the "
                    "graphics processor has to read through all of the "
                    "model's weights, so the speed depends on how fast "
                    "the graphics processor runs and how fast the memory "
                    "can be read. In the 15-watt mode both are held back. "
                    "The kit writes 27.7 tokens every second, which is "
                    "the figure NVIDIA measured for this model before the "
                    "Super update. The module is using about 14.5 watts "
                    "of its 15, by our estimate, so the allowance is "
                    "nearly spent and the counter for watts over the "
                    "budget reads zero. After ten minutes the chip has "
                    "settled at about 52 degrees."
                ),
                plain=(
                    "Generation in the 15 W mode. Each token needs a pass "
                    "over the model's weights, so the rate follows the "
                    "graphics processor's clock and the memory's speed, "
                    "both capped by the mode. The rate is 27.7 tokens per "
                    "second, NVIDIA's benchmark figure for the kit before "
                    "the Super update. The module draws 14.5 W of 15 "
                    "(illustrative), over-budget watts is zero, and the "
                    "chip settles near 52 C after ten minutes."
                ),
                standard=(
                    "Generation in the 15 W row. Producing a token means "
                    "the GPU reads the model's weights from memory once, "
                    "so the rate is set by the GPU clock and the memory "
                    "bandwidth, the two things this row caps at 612 MHz "
                    "and 2,133 MHz. The rate is 27.7 tokens per second. "
                    "That is NVIDIA's published figure for Llama 3.2 3B on "
                    "the original configuration, whose 15 W row "
                    "(624.75 MHz) is within 2% of this one; using it here "
                    "is this twin's reading. The module ledger: CPU 3.0, "
                    "GPU 7.5, memory 2.0, the rest of the chip and its "
                    "regulators 2.0, a total of 14.5 W against a 15 W "
                    "budget. The watts are illustrative; the sum and the "
                    "comparison are computed. Headroom is 0.5 W and watts "
                    "over the mode's budget is zero. That works out to "
                    "about 1.9 tokens per joule. After ten minutes the "
                    "junction temperature has settled near 52 C, far "
                    "below the 99 C software-throttling trip point."
                ),
                technical=(
                    "Decode in id 0. Rate 27.7 tok/s (NVIDIA, Llama 3.2 3B "
                    "INT4 MLC, original configuration; used for the Super "
                    "15 W row). Ledger (illustrative): cpu 3.0, gpu 7.5, "
                    "memory 2.0, soc 2.0 = 14.5 W of 15. Headroom 0.5 W, "
                    "wattsOverModeBudget 0, 1.91 tok/J. Tj about 52 C at "
                    "t = 12 min; SW throttle trip 99 C."
                ),
                expert=(
                    "15 W row: 27.7 tok/s (NVIDIA), 14.5 of 15 W "
                    "(illustr.), 1.91 tok/J, Tj about 52 C."
                ),
            ),
            active_regions=POWER_PATH + [
                "mode-15w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=3.0, gpu=7.5, memory=2.0, soc=2.0), carrier=2.5,
            generating=True, resident=["system", "weights", "runtime"],
            fan=45, minutes=10.0, cost=3,
        ),
        dict(
            phase="switch",
            label="One command — nvpmodel selects the 25 W row",
            description=L(
                novice=(
                    "Generation is paused for a moment, and one command "
                    "is typed: sudo nvpmodel -m 1. That is the whole "
                    "upgrade. The tool reads row 1 of the table, the "
                    "25-watt mode, and writes its limits into the running "
                    "system. The kit does not restart. The model stays in "
                    "memory. Nothing is unplugged or unscrewed. Look at "
                    "what the new row says. The graphics processor may now "
                    "run half as fast again, 918 instead of 612. The "
                    "memory may be read half as fast again as well. The "
                    "allowance goes from 15 watts to 25. And the "
                    "processor's top speed goes down a little, from about "
                    "1,498 to 1,344, because a row shares out an allowance "
                    "and this one gives more of it to the parts a model "
                    "leans on. Four settings have changed. Hardware "
                    "changed still reads zero. This 25-watt row is what "
                    "the Super update added: before it, the table "
                    "stopped at 15."
                ),
                plain=(
                    "One command, sudo nvpmodel -m 1, selects the 25 W "
                    "mode. There is no reboot and the model stays "
                    "resident. The new row raises the budget from 15 W to "
                    "25 W, the graphics processor's cap from 612 to "
                    "918 MHz and the memory controller's from 2,133 to "
                    "3,199 MHz, and lowers the processor's cap from "
                    "1,497.6 to 1,344 MHz. Settings changed reads four; "
                    "hardware changed reads zero. The 25 W row is the one "
                    "the Super update added to the table."
                ),
                standard=(
                    "Generation pauses and one command is run: sudo "
                    "nvpmodel -m 1. The tool applies row 1 of the Super "
                    "table, the 25 W mode. NVIDIA documents that a reboot "
                    "is required when the new row needs a different GPU "
                    "power-gating mask; the file NVIDIA ships for this "
                    "module gives both rows the same mask (240), so the "
                    "switch is live and the weights stay resident. That "
                    "conclusion is NVIDIA's rule applied to NVIDIA's file; "
                    "this twin has not timed it on a kit. Four of the "
                    "five properties NVIDIA lists for a row differ. The "
                    "budget goes from 15 W to 25 W, the GPU cap from 612 "
                    "to 918 MHz, and the memory controller from 2,133 to "
                    "3,199 MHz, the step NVIDIA quotes as 68 to 102 GB/s "
                    "of bandwidth. The CPU cap goes down, from 1,497.6 to "
                    "1,344 MHz, and the core count stays at six. A row "
                    "divides a budget, and this one is divided in favour "
                    "of the GPU and the memory. Settings changed reads 4. "
                    "Hardware changed reads 0: the engine's mode switch "
                    "returns the parts list it was given. This row is the "
                    "Super update itself. Before it the table for this "
                    "module held a 15 W and a 7 W row, and the same "
                    "silicon had no way to be asked for more. The kit got "
                    "the new table with JetPack 6.1 (revision 1) in "
                    "December 2024, and production modules with JetPack "
                    "6.2 a month later."
                ),
                technical=(
                    "nvpmodel -m 1, live (tpc_pg_mask 240 in both rows of "
                    "NVIDIA's file, so NVIDIA's reboot rule does not "
                    "fire; not timed on a kit). "
                    "Delta: budget 15 to 25 W, GPU 612 to 918 MHz, EMC "
                    "2,133 to 3,199 MHz (68 to 102 GB/s, NVIDIA), CPU "
                    "1,497.6 to 1,344 MHz; cores 6. settingsChanged 4, "
                    "hardwareChanged 0. Module 4.5 W while paused "
                    "(illustrative)."
                ),
                expert=(
                    "nvpmodel -m 1, no reboot. GPU 918 MHz, EMC "
                    "3,199 MHz, CPU 1,344 MHz, budget 25 W. Settings 4, "
                    "BOM delta 0."
                ),
            ),
            active_regions=POWER_PATH + [
                "nvpmodel", "mode-25w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-25w",
            loads=_loads(cpu=1.5, gpu=0.5, memory=1.0, soc=1.5), carrier=2.0,
            generating=False, resident=["system", "weights", "runtime"],
            fan=45, minutes=0.1, cost=1,
        ),
        dict(
            phase="high",
            label="25 W mode — the same model on the same parts, 1.4 times the rate",
            description=L(
                novice=(
                    "The same question is asked again. The same model "
                    "answers, from the same weights, sitting in the same "
                    "memory, read by the same graphics processor. On the "
                    "map the lit blocks on the right are exactly the ones "
                    "that were lit before; only the row on the left is "
                    "different. The kit now writes about 39 tokens a "
                    "second where it wrote 27.7, which is 1.4 times as "
                    "fast. Be clear about where that number comes from. "
                    "NVIDIA published 27.7 for the old setup and 43.1 for "
                    "the fastest Super mode. It did not publish a figure "
                    "for the 25-watt mode, so ours is drawn on a straight "
                    "line between the two. The module uses about 24 watts "
                    "of its 25. Hardware changed reads zero, and watts "
                    "over the budget reads zero. The chip was always able "
                    "to do this. Until the update, the table had no row "
                    "that let it."
                ),
                plain=(
                    "The same prompt, the same weights, the same parts, "
                    "in the 25 W mode. The rate is about 39 tokens per "
                    "second, 1.4 times the 15 W rate. NVIDIA publishes "
                    "27.7 for the original setup and 43.1 for Super at its "
                    "top mode; the 25 W figure is an interpolation "
                    "between them, not a measurement. The module draws "
                    "24 W of 25 (illustrative). Hardware changed is zero "
                    "and watts over the mode's budget is zero. The lit "
                    "hardware is identical to the 15 W step."
                ),
                standard=(
                    "The same prompt, in the 25 W row. The weights are the "
                    "ones loaded earlier, resident in the same 8 GB, read "
                    "by the same GPU; the set of hardware regions lit is "
                    "identical to the 15 W step, and the tests pin that. "
                    "The rate is about 39 tokens per second, 1.4 times "
                    "the 15 W rate. That figure is this twin's "
                    "interpolation on GPU clock between NVIDIA's two "
                    "published numbers for Llama 3.2 3B, 27.7 before the "
                    "update and 43.1 after at the top of the table; "
                    "NVIDIA does not publish a 25 W result, and its own "
                    "headline is up to 1.7 times in generative AI. The "
                    "module ledger: CPU 3.5, GPU 14.0, memory 3.5, the "
                    "rest 3.0, a total of 24 W against a 25 W budget, "
                    "illustrative watts and a computed sum. Watts over "
                    "the mode's budget is zero. Run those same loads "
                    "against the 15 W row and the ledger reads 9 W over, "
                    "which is why the old table could not reach this "
                    "speed. Hardware changed is zero, computed from the "
                    "parts list; replace the 8 GB memory with a 16 GB "
                    "part, as a different module would, and it reads "
                    "two. The memory ledger has not moved: 4.2 of 8 GB."
                ),
                technical=(
                    "Decode in id 1. Rate 39.2 tok/s: linear in GPU cap "
                    "between 27.7 (612 MHz) and NVIDIA's 43.1 (MAXN "
                    "SUPER, 1,020 MHz); not a measurement. Ledger "
                    "(illustrative): cpu 3.5, gpu 14.0, memory 3.5, soc "
                    "3.0 = 24.0 W of 25. Headroom 1.0 W, "
                    "wattsOverModeBudget 0 (9.0 against the 15 W row). "
                    "hardwareChanged 0, settingsChanged 4. Lit hardware "
                    "equals the 15 W step. Memory 4.2 of 8 GB, unchanged."
                ),
                expert=(
                    "25 W row: about 39 tok/s (interpolated), 24 of 25 W "
                    "(illustr.), BOM delta 0, over budget 0."
                ),
            ),
            active_regions=POWER_PATH + [
                "mode-25w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-25w",
            loads=_loads(cpu=3.5, gpu=14.0, memory=3.5, soc=3.0), carrier=3.0,
            generating=True, resident=["system", "weights", "runtime"],
            fan=70, minutes=1.0, cost=3,
        ),
        dict(
            phase="steady",
            label="Thermal steady state — ten minutes on, 70 C, no throttling",
            description=L(
                novice=(
                    "Ten minutes later the model is still writing at the "
                    "same speed. This step stays on screen longest "
                    "because it is where the faster mode has to be paid "
                    "for. Every watt the module uses turns into heat, and "
                    "the heat leaves through the same metal heatsink and "
                    "the same fan as before. With 24 watts going in "
                    "instead of 14.5, the chip settles at about 70 "
                    "degrees where it sat near 52, and the fan runs "
                    "harder. That is still a long way under 99 degrees, "
                    "the temperature at which the system starts slowing "
                    "itself down to stay safe, so the speed holds. The "
                    "temperatures are our estimates; the 99 is NVIDIA's. "
                    "Take the fan away and our estimate goes past 99, and "
                    "the kit would slow itself. There is a second price. "
                    "At 15 watts each joule of energy bought about 1.9 "
                    "tokens. Now it buys about 1.6. Faster, and less "
                    "thrifty. On a robot running from a battery that "
                    "matters, which is why the 15-watt row is still in "
                    "the table."
                ),
                plain=(
                    "Ten minutes into generation at 25 W. The same "
                    "heatsink and fan now carry 24 W where they carried "
                    "14.5 W, so the chip settles near 70 C, up from 52 C, "
                    "with the fan at higher duty (illustrative). Software "
                    "throttling starts at 99 C (NVIDIA), so the rate "
                    "holds. Without the fan the estimate passes 99 C and "
                    "the kit would throttle. The other cost is "
                    "efficiency: about 1.6 tokens per joule against 1.9 "
                    "in the 15 W mode. This is the longest step because "
                    "it is where the higher mode costs something."
                ),
                standard=(
                    "Ten minutes into the same generation. The rate has "
                    "not moved, and the module still draws 24 W. What has "
                    "changed is the temperature. The heat leaves through "
                    "the heatsink and fan the kit had before the update, "
                    "and at 24 W the junction settles near 70 C where it "
                    "settled near 52 C at 14.5 W. These temperatures come "
                    "from an illustrative thermal resistance of 1.9 C per "
                    "watt; the trip point they are compared with is "
                    "NVIDIA's, 99 C for software throttling, with "
                    "hardware throttling at 103 C. The margin is about "
                    "29 C, so the counter throttled reads false. The same "
                    "model with the fan stopped settles above 99 C and "
                    "throttles, which is NVIDIA's own caution: confirm "
                    "the thermal design before using the new modes, and "
                    "expect MAXN SUPER, the row with no budget, to be "
                    "throttled if the module exceeds its thermal design "
                    "power. The second cost is energy. Tokens per joule "
                    "falls from about 1.9 to about 1.6: 1.4 times the "
                    "rate for 1.66 times the power. This step holds the "
                    "longest dwell because sustained heat is the price of "
                    "the higher row, and it is why the 15 W row is still "
                    "in the table. The PhysicsClient simulator runs the "
                    "tokens-per-joule comparison as an experiment."
                ),
                technical=(
                    "t = 23 min, steady. Module 24.0 W, rate unchanged. "
                    "Tj about 70 C = 25 + 1.9 C/W x 24 W (illustrative "
                    "R_th), first-order, tau 3 min. SW throttle 99 C, HW "
                    "throttle 103 C (NVIDIA): margin about 29 C, "
                    "throttled false. Counterfactual with the fan "
                    "stopped (3.4 C/W): 106.6 C, throttled. 1.63 tok/J "
                    "against 1.91 at 15 W."
                ),
                expert=(
                    "Steady at 25 W: Tj about 70 C (illustr.) against a "
                    "99 C trip; 1.63 tok/J against 1.91."
                ),
            ),
            active_regions=POWER_PATH + [
                "mode-25w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-25w",
            loads=_loads(cpu=3.5, gpu=14.0, memory=3.5, soc=3.0), carrier=3.0,
            generating=True, resident=["system", "weights", "runtime"],
            fan=80, minutes=10.0, cost=5,
        ),
        dict(
            phase="restore",
            label="One command back — the 15 W row, and the kit is as it was",
            description=L(
                novice=(
                    "To finish, the other command is typed: sudo nvpmodel "
                    "-m 0. The 15-watt row is back. The model is still in "
                    "memory and goes on writing at 27.7 tokens a second, "
                    "the module uses about 14.5 watts again, and over the "
                    "next five minutes the chip cools toward where it was. "
                    "Settings changed returns to zero, because every "
                    "limit is back at its starting value. Hardware "
                    "changed never left zero. That is the whole story of "
                    "the Super kit. NVIDIA did not sell a faster chip in "
                    "December 2024. It published a table with more "
                    "generous rows for a chip people already had, and cut "
                    "the price of the kit to $249 (it has been $399 since "
                    "July 2026). The power mode is a "
                    "budget that software chooses, and you can choose "
                    "again whenever you like. What you cannot choose is "
                    "the memory: it was 8 gigabytes at every step."
                ),
                plain=(
                    "One more command, sudo nvpmodel -m 0, puts the 15 W "
                    "mode back. Generation continues at 27.7 tokens per "
                    "second on 14.5 W, and the chip cools toward its "
                    "earlier temperature. Settings changed returns to "
                    "zero and hardware changed has been zero throughout. "
                    "The Super kit is a new power-mode table for existing "
                    "silicon: a budget that software chooses and can "
                    "choose again. The memory was 8 GB at every step."
                ),
                standard=(
                    "A second command, sudo nvpmodel -m 0, restores the "
                    "15 W row. Generation continues at 27.7 tokens per "
                    "second, the module ledger returns to 14.5 W, and "
                    "five minutes later the junction has cooled to about "
                    "56 C on its way back to 52 C. Settings changed "
                    "returns to zero: every cap equals its value at boot. "
                    "Hardware changed read zero on every step, compared "
                    "each time against the first step's parts list, and "
                    "watts over the mode's budget read zero on every "
                    "step, against whichever budget was in force. That is "
                    "the Super kit stated in full. The power mode is a "
                    "budget that software chooses, the update added "
                    "larger budgets for silicon that was already in the "
                    "field, and the choice is reversible. The costs are "
                    "heat and tokens per joule. The limit no row touches "
                    "is the 8 GB of unified memory, which read 4.2 GB "
                    "used at 15 W and at 25 W alike. All watts and "
                    "temperatures here are illustrative."
                ),
                technical=(
                    "nvpmodel -m 0, live. Rate 27.7 tok/s, module 14.5 W "
                    "(illustrative), Tj about 56 C after 5 min, falling "
                    "toward 52 C. settingsChanged 0, hardwareChanged 0 on "
                    "every step, wattsOverModeBudget 0 on every step. "
                    "Memory 4.2 of 8 GB throughout."
                ),
                expert=(
                    "Back to id 0: 27.7 tok/s, 14.5 W. Settings 0, BOM "
                    "delta 0, over budget 0 throughout."
                ),
            ),
            active_regions=POWER_PATH + [
                "nvpmodel", "mode-15w", "cpu", "gpu", "memory", "cooling",
            ],
            powered=True, mode="super-15w",
            loads=_loads(cpu=3.0, gpu=7.5, memory=2.0, soc=2.0), carrier=2.5,
            generating=True, resident=["system", "weights", "runtime"],
            fan=50, minutes=5.0, cost=2,
        ),
    ]


_USES_GB = {"system": SYSTEM_GB, "weights": WEIGHTS_GB, "runtime": RUNTIME_GB}


def simulate() -> list[ModeState]:
    """The session as pure data, with every ledger run over each step."""
    raw = _steps()
    boot_mode = MODE[raw[0]["mode"]]
    kit = new_kit(boot_mode)
    first_parts = kit["parts"]
    temp = AMBIENT_C
    elapsed = 0.0
    states: list[ModeState] = []
    for i, s in enumerate(raw):
        mode = MODE[s["mode"]]
        kit = set_power_mode(kit, mode)
        loads = s["loads"]
        ledger = power_ledger(loads, mode.budget_watts, s["carrier"])
        memory = memory_ledger({name: _USES_GB[name] for name in s["resident"]})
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
            )
        )
    return states
