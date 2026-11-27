"""Pure upgrade engine for the Dell Pro Precision 5 16.

``simulate()`` returns the deterministic trace of one memory upgrade: a
laptop working on a 16 GB LPCAMM2 module is shut down, opened, given a 64 GB
module, closed, and booted. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers, no randomness — the frontend owns the
playback clock, and each ``UpgradeState`` is plain data the renderer
consumes.

The one idea is **the memory comes out and the mainboard stays**. The
counters that say so are not typed in. ``repair_ledger()`` reads each part's
``attach`` field from the anatomy and answers one question: when this part
is replaced, what leaves the machine with it? For the LPCAMM2 module the
answer is the module alone, and no mainboard. ``soldered_counterfactual()``
returns the same anatomy with the memory soldered down, and the same
function then answers: the mainboard, and every part soldered to it.

The honest counterweights are in the trace too. The slot count is one, so
the old module leaves (``parts_retired`` is 1, not 0). The speed is the same
before and after, and it is 8533 MT/s, below the 9600 MT/s the XPS 14 twin's
soldered memory reaches. And the first boot on an unfamiliar module runs
full memory training: the unique longest stage.

Capacities and the speed are Dell's published figures. The working-set
size, step times, wattages and the training time are illustrative, and the
service steps are the twin's reading (Dell's service manual was not opened).
"""

from __future__ import annotations

from .anatomy import ANATOMY, MEMORY_SPEED_MTPS, MODULE_SIZES_GB
from .leveling import L
from .models import LaptopAnatomy, RepairLedger, UpgradeState

OLD_MODULE_GB = MODULE_SIZES_GB[0]    # 16
NEW_MODULE_GB = MODULE_SIZES_GB[-1]   # 64

# What the user's work needs resident (illustrative): a CAD assembly, a
# simulation and the usual background. More than 16 GB, well under 64 GB.
WORKING_SET_GB = 40

# The speed soldered LPDDR5X reaches in the XPS 14 twin's top configuration,
# for the honest comparison. The module here runs below it.
SOLDERED_PEER_MTPS = 9600


def memory_region_id(anatomy: LaptopAnatomy) -> str:
    """The id of the one main-memory region."""
    (region,) = [r for r in anatomy.regions if r.kind == "memory"]
    return region.id


def repair_ledger(anatomy: LaptopAnatomy, part_id: str) -> RepairLedger:
    """What leaves the machine when ``part_id`` is replaced.

    A part that is its own module, or a separate chassis part, leaves
    alone. A part soldered to the mainboard cannot leave without the
    mainboard, and the mainboard takes every other soldered part with it.
    (Reworking the solder joints on a bench is possible; it is not what a
    service call does, and the ledger models the service call.)"""
    by_id = {r.id: r for r in anatomy.regions}
    part = by_id[part_id]
    if part.attach == "soldered":
        retired = [r.id for r in anatomy.regions if r.attach == "soldered"]
        return RepairLedger(part_id=part_id, parts_retired=retired, mainboards_replaced=1)
    return RepairLedger(part_id=part_id, parts_retired=[part_id], mainboards_replaced=0)


def soldered_counterfactual(anatomy: LaptopAnatomy) -> LaptopAnatomy:
    """The same machine with its main memory soldered to the mainboard:
    one field flipped, nothing else changed."""
    regions = [
        r.model_copy(update={"attach": "soldered"}) if r.kind == "memory" else r
        for r in anatomy.regions
    ]
    return anatomy.model_copy(update={"regions": regions})


def paged_gb(usable_gb: int) -> int:
    """How much of the working set does not fit in memory and lives on the
    SSD instead. Pure arithmetic."""
    return max(0, WORKING_SET_GB - usable_gb)


MEMORY_ID = memory_region_id(ANATOMY)
LEDGER = repair_ledger(ANATOMY, MEMORY_ID)
SOLDERED_LEDGER = repair_ledger(soldered_counterfactual(ANATOMY), MEMORY_ID)

# The regions the user's work lights: processor, memory and the connector
# between them, the graphics chip and its memory, cooling, and power.
_WORKING = ["soc", "connector", "lpcamm2", "dgpu", "vram", "thermal", "charger"]


def simulate() -> list[UpgradeState]:
    """16 GB out, 64 GB in, trained and booted — as pure data."""
    retired = len(LEDGER.parts_retired)
    boards = LEDGER.mainboards_replaced
    cf_retired = len(SOLDERED_LEDGER.parts_retired)
    cf_boards = SOLDERED_LEDGER.mainboards_replaced

    def before(**kw) -> UpgradeState:
        """A step before the old module has left: both ledgers still empty."""
        return UpgradeState(
            parts_retired=0, mainboards_replaced=0,
            cf_parts_retired=0, cf_mainboards_replaced=0, **kw,
        )

    def after(**kw) -> UpgradeState:
        """A step from the removal on: the ledgers carry what was replaced."""
        return UpgradeState(
            parts_retired=retired, mainboards_replaced=boards,
            cf_parts_retired=cf_retired, cf_mainboards_replaced=cf_boards, **kw,
        )

    return [
        before(
            step=0,
            phase="running",
            label="At work on 16 GB, and short of it",
            description=L(
                novice=(
                    "The laptop is doing a real job: a large 3D design is "
                    "open and a simulation is running. Together they need "
                    "about 40 gigabytes of memory, the fast workspace where "
                    "a computer keeps what it is using right now. This "
                    "laptop has 16. Whatever does not fit is parked on the "
                    "storage drive and fetched back when needed, which works "
                    "but is far slower, so everything stutters. In many thin "
                    "laptops that would be the end of the story, because "
                    "the memory is permanently attached. In this one it is "
                    "a small card held by screws."
                ),
                plain=(
                    "The machine is working: a CAD assembly and a simulation "
                    "that together want about 40 GB of memory (illustrative) "
                    "on a laptop with a 16 GB module. The operating system "
                    "keeps the other 24 GB on the SSD and swaps pieces in "
                    "and out, which is why the drive is lit and the work is "
                    "slow. The memory itself is fast, LPDDR5X at 8533 MT/s. "
                    "There just is not enough of it."
                ),
                standard=(
                    "A Pro Precision 5 16 at work on its original 16 GB "
                    "LPCAMM2 module. The working set is about 40 GB "
                    "(illustrative: a CAD assembly plus a simulation), so "
                    "24 GB of it is paged to the SSD and the drive is busy "
                    "with memory the machine does not have. The memory that "
                    "is there runs at 8533 MT/s, dual-channel from the one "
                    "module. On a laptop with soldered LPDDR5X, such as the "
                    "XPS 14 twin, the capacity chosen at purchase is the "
                    "capacity for the life of the mainboard. Here both "
                    "ledgers start at zero and one of them will stay there."
                ),
                technical=(
                    "Baseline: 16 GB LPCAMM2, LPDDR5X-8533, 2ch. Working set "
                    "~40 GB (illustrative) so pagedToDiskGb = 24; SSD lit "
                    "for paging. partsRetired, mainboardsReplaced and both "
                    "cf counters are 0."
                ),
                expert="16 GB @ 8533, 40 GB working set, 24 GB paged. Ledgers zero.",
            ),
            active_regions=[*_WORKING, "ssd"],
            installed_memory_gb=OLD_MODULE_GB,
            usable_memory_gb=OLD_MODULE_GB,
            memory_speed_mtps=MEMORY_SPEED_MTPS,
            paged_to_disk_gb=paged_gb(OLD_MODULE_GB),
            power_watts=55,
            elapsed_minutes=0,
        ),
        before(
            step=1,
            phase="shutdown",
            label="Shut down, adapter out, battery isolated",
            description=L(
                novice=(
                    "Before anything is opened, the laptop has to be truly "
                    "off. Closing the lid or choosing sleep is not enough: "
                    "the work is saved, the laptop is shut down, and the "
                    "charger is unplugged. A laptop also carries its own "
                    "power, the battery, so that is cut off from the "
                    "circuit board as well. Memory removed while any power "
                    "is present can be damaged, and so can the board."
                ),
                plain=(
                    "The work is saved and the machine is shut down fully, "
                    "not put to sleep. The USB-C adapter is unplugged, and "
                    "the battery is isolated from the mainboard so that no "
                    "rail is live while the module is out. With no power, "
                    "nothing in memory survives; that is expected, and the "
                    "usable-memory counter reads zero until the next boot."
                ),
                standard=(
                    "Shut down fully, pull the USB-C adapter, and isolate "
                    "the battery: a laptop mainboard keeps standby rails "
                    "live while a pack is connected, and a memory module "
                    "must not be lifted off powered pads. How this model "
                    "isolates the pack (a firmware service mode, or the "
                    "battery cable once the cover is off) is the twin's "
                    "reading of common practice; Dell's service manual for "
                    "this model was not opened. Installed memory is still "
                    "16 GB. Usable memory is zero, because memory is only "
                    "usable once firmware has trained it on this power-up."
                ),
                technical=(
                    "S5, adapter removed, battery isolated (method "
                    "unconfirmed for this model). installedMemoryGb 16, "
                    "usableMemoryGb 0, memorySpeedMtps 0: untrained memory "
                    "is not usable memory."
                ),
                expert="Off, adapter out, pack isolated. Installed 16, usable 0.",
            ),
            active_regions=["battery", "charger"],
            installed_memory_gb=OLD_MODULE_GB,
            usable_memory_gb=0,
            memory_speed_mtps=0,
            paged_to_disk_gb=0,
            power_watts=0,
            elapsed_minutes=1,
        ),
        before(
            step=2,
            phase="open",
            label="Base cover off — the module is in reach",
            description=L(
                novice=(
                    "The laptop is turned over and its bottom cover is "
                    "unscrewed and lifted away. Underneath, the memory card "
                    "is in plain view next to the processor. Nothing else "
                    "needs to be taken out to get at it: the fans, the "
                    "cooling pipes and the storage drive all stay where "
                    "they are. So far no part of the laptop has been "
                    "replaced, and both counters still read zero."
                ),
                plain=(
                    "The base cover comes off. The LPCAMM2 module is visible "
                    "beside the processor and is not under the heat pipes "
                    "or any other assembly, so the cover is the only thing "
                    "removed to reach it. The cover's screw count is not in "
                    "the documents this twin read, so none is quoted."
                ),
                standard=(
                    "The base cover is unscrewed and lifted off, and that is "
                    "the whole of the disassembly: the module sits beside "
                    "the processor, clear of the cooling assembly (the "
                    "twin's reading of the layout). Compare what reaching "
                    "soldered memory would mean. There is nothing to reach. "
                    "The chips are reflowed onto the mainboard under the "
                    "same process that attached the processor, and the "
                    "serviceable unit is the board."
                ),
                technical=(
                    "Base cover removed; module accessible without lifting "
                    "the thermal assembly (twin's reading; screw count "
                    "unpublished in sources read). No part retired yet."
                ),
                expert="Cover off. Module exposed, cooling untouched.",
            ),
            active_regions=["base-cover"],
            installed_memory_gb=OLD_MODULE_GB,
            usable_memory_gb=0,
            memory_speed_mtps=0,
            paged_to_disk_gb=0,
            power_watts=0,
            elapsed_minutes=3,
            cycle_cost=2,
        ),
        after(
            step=3,
            phase="remove",
            label="The 16 GB module comes out — the mainboard stays",
            description=L(
                novice=(
                    "A few small screws hold the memory card flat against "
                    "the main circuit board. They are undone and the card "
                    "lifts straight off. For this moment the laptop has no "
                    "memory at all. Look at the two sets of counters. In "
                    "this laptop, one part has left: the old card, which "
                    "still works and can be used in another machine. In a "
                    "laptop with soldered memory, changing the memory means "
                    "changing the whole main board, and the processor, the "
                    "graphics chip and its memory all go with it. That is "
                    "six parts instead of one."
                ),
                plain=(
                    "The module's screws are removed and it lifts off the "
                    "compression connector. Installed memory is now zero. "
                    "The ledger records one part retired, the 16 GB module, "
                    "and zero mainboards. The soldered-design ledger, "
                    "computed for the same machine with its memory soldered "
                    "down, records one mainboard and six parts: the memory, "
                    "the processor, the graphics chip, the graphics memory, "
                    "the charging circuit and the connector pads. The old "
                    "module still works and can go into another LPCAMM2 "
                    "machine."
                ),
                standard=(
                    "The screws come out and the 16 GB module lifts off the "
                    "compression connector; the pads it was pressed against "
                    "belong to the mainboard and stay. Installed memory: "
                    "zero. This is the step the twin exists for. The repair "
                    "ledger asks what has to leave the machine for the "
                    "memory to be replaced, and reads the answer from how "
                    "each part is attached: one module, zero mainboards. "
                    "Flip one field, so the memory is soldered as it is in "
                    "the XPS 14 twin, and the same question returns one "
                    "mainboard and six parts, because the processor, the "
                    "graphics chip, its GDDR7 and the charging circuit are "
                    "on that board too. The honest half: this ledger reads "
                    "one, not zero. The machine has a single slot, so the "
                    "old module must leave to make room, though it leaves "
                    "intact and reusable."
                ),
                technical=(
                    "Module off the compression connector. installedMemoryGb "
                    "16 to 0. repair_ledger(anatomy, memory): partsRetired "
                    "1, mainboardsReplaced 0. Same call on "
                    "soldered_counterfactual(anatomy): cfPartsRetired 6 "
                    "(memory, SoC, dGPU, GDDR7, charger, connector), "
                    "cfMainboardsReplaced 1. Single slot, so the old module "
                    "is displaced, intact."
                ),
                expert=(
                    "Module out. Ledger 1 part / 0 boards; soldered cf 6 "
                    "parts / 1 board. Single slot."
                ),
            ),
            active_regions=["lpcamm2", "connector"],
            installed_memory_gb=0,
            usable_memory_gb=0,
            memory_speed_mtps=0,
            paged_to_disk_gb=0,
            power_watts=0,
            elapsed_minutes=4,
            cycle_cost=2,
        ),
        after(
            step=4,
            phase="fit",
            label="A 64 GB module is pressed onto the same pads",
            description=L(
                novice=(
                    "The new 64 GB card is laid in the same place and its "
                    "screws are tightened. The screws matter more than they "
                    "look: the card does not plug into a socket. Hundreds "
                    "of tiny contacts under it simply press against "
                    "matching contacts on the board, and the screws provide "
                    "the pressure. That is how the memory gets to sit so "
                    "close to the processor, which is what lets this "
                    "power-saving kind of memory run fast. The laptop now "
                    "holds 64 gigabytes but cannot use any of it yet."
                ),
                plain=(
                    "The 64 GB module is seated on the alignment features "
                    "and screwed down. There is no socket: the screws press "
                    "the module's pads onto the compression connector, and "
                    "even pressure is what makes the contact. That short, "
                    "direct path beside the processor is why LPDDR5X can "
                    "run on a removable part at all. Installed memory is "
                    "64 GB; usable memory is still zero until firmware "
                    "trains it."
                ),
                standard=(
                    "The 64 GB module goes onto the same pads and is "
                    "screwed down. LPCAMM2 has no edge socket. A thin "
                    "compression connector sits between pads under the "
                    "module and pads on the board, and the screws load it; "
                    "the signal path is millimetres long and has none of "
                    "the stub an SO-DIMM socket adds. That is the "
                    "engineering trade in one sentence: LPDDR5X was "
                    "soldered because its low-voltage signals needed that "
                    "path, and the compression mount gives it nearly the "
                    "same path on a part that unscrews. Nearly, not "
                    "exactly: this module runs at 8533 MT/s where the XPS "
                    "14 twin's soldered 64 GB runs at 9600. Installed is "
                    "now 64 GB and usable is still zero."
                ),
                technical=(
                    "64 GB module seated and torqued onto the compression "
                    "connector (screw count for Dell's module unconfirmed). "
                    "installedMemoryGb 0 to 64; usableMemoryGb 0 until "
                    "training. Ledgers unchanged. Module speed 8533 MT/s "
                    "vs 9600 for the soldered peer."
                ),
                expert="64 GB seated. Installed 64, usable 0. 8533 vs 9600 soldered.",
            ),
            active_regions=["lpcamm2", "connector"],
            installed_memory_gb=NEW_MODULE_GB,
            usable_memory_gb=0,
            memory_speed_mtps=0,
            paged_to_disk_gb=0,
            power_watts=0,
            elapsed_minutes=5,
            cycle_cost=2,
        ),
        after(
            step=5,
            phase="close",
            label="Cover on, power back",
            description=L(
                novice=(
                    "The bottom cover goes back on and its screws are "
                    "tightened. The battery is connected to the board "
                    "again and the charger is plugged in. Nothing has been "
                    "switched on yet. The storage drive was never touched, "
                    "so every file is exactly where it was."
                ),
                plain=(
                    "The base cover is refitted, the battery is reconnected "
                    "to the mainboard and the USB-C adapter goes back in. "
                    "The SSD was not disturbed, so the installed operating "
                    "system and all data are unchanged. The machine is "
                    "still off."
                ),
                standard=(
                    "Cover on, battery reconnected, adapter in. Nothing "
                    "else in the machine was moved: the SSD, the cooling "
                    "assembly and the mainboard are as they were, which "
                    "also means there is no thermal paste to renew and no "
                    "operating system to reinstall or reactivate. A "
                    "mainboard replacement would have meant both, plus "
                    "re-provisioning whatever keys the firmware held."
                ),
                technical=(
                    "Reassembled; pack and adapter reconnected. SSD and "
                    "thermal assembly undisturbed. Still S5: usable 0."
                ),
                expert="Closed, power restored, still off.",
            ),
            active_regions=["base-cover", "battery", "charger"],
            installed_memory_gb=NEW_MODULE_GB,
            usable_memory_gb=0,
            memory_speed_mtps=0,
            paged_to_disk_gb=0,
            power_watts=0,
            elapsed_minutes=7,
            cycle_cost=2,
        ),
        after(
            step=6,
            phase="train",
            label="First power-on — firmware trains the new module",
            description=L(
                novice=(
                    "The power button is pressed, and for a few minutes "
                    "nothing seems to happen. The screen stays dark. This "
                    "is the slowest part of the whole job, and it is the "
                    "laptop doing careful work, not a fault. Memory this "
                    "fast only works if the processor times its signals to "
                    "each wire very precisely, and those timings are "
                    "different for every card. The laptop had the old "
                    "card's timings saved. It has never seen this one, so "
                    "it measures everything from scratch. The right thing "
                    "to do is wait and not hold the power button."
                ),
                plain=(
                    "First power-on with the new module. Firmware finds a "
                    "module that does not match its saved settings and runs "
                    "full memory training: it adjusts signal timing and "
                    "voltage on every data line until 8533 MT/s is "
                    "reliable. On 64 GB that takes a few minutes "
                    "(illustrative; Dell publishes no figure) with a dark "
                    "screen. It is the longest stage in the trace and the "
                    "real cost of a module you can change. Interrupting it "
                    "only makes it start again."
                ),
                standard=(
                    "The first power-on after the swap. Firmware reads the "
                    "module's identity, finds it does not match the "
                    "training data saved for the old one, and runs full "
                    "memory training: per-lane timing and reference-voltage "
                    "calibration at 8533 MT/s across the whole 64 GB "
                    "module. It runs for minutes with the display dark "
                    "(three here, illustrative; Dell publishes no figure "
                    "for this model), and it is the unique longest stage of "
                    "the trace, as DDR5 training is in the R760 twin. This "
                    "is the honest cost of replaceable memory. A soldered "
                    "machine trains the same kind of memory at the factory "
                    "and thereafter mostly replays saved results; a "
                    "machine whose memory can change has to be ready to do "
                    "the whole measurement again. Until it finishes, "
                    "installed is 64 GB and usable is zero."
                ),
                technical=(
                    "Cold boot, module identity mismatch against saved "
                    "training data, full retrain at 8533 MT/s over 64 GB. "
                    "Display dark; ~3 min illustrative, unpublished. Unique "
                    "max cycleCost. usableMemoryGb still 0, memorySpeedMtps "
                    "0 until training completes."
                ),
                expert="Full retrain, 64 GB @ 8533, minutes, dark. Max dwell.",
            ),
            active_regions=["soc", "connector", "lpcamm2", "charger"],
            installed_memory_gb=NEW_MODULE_GB,
            usable_memory_gb=0,
            memory_speed_mtps=0,
            paged_to_disk_gb=0,
            power_watts=20,
            elapsed_minutes=10,
            cycle_cost=6,
        ),
        after(
            step=7,
            phase="boot",
            label="The operating system starts and counts 64 GB",
            description=L(
                novice=(
                    "The screen lights and the laptop starts up from the "
                    "same storage drive as always. Everything is where it "
                    "was left: the same programs, the same files, the same "
                    "sign-in. The one difference is in the settings page, "
                    "which now reports 64 gigabytes of memory instead of "
                    "16. The memory is exactly as fast as before; there is "
                    "simply four times as much of it."
                ),
                plain=(
                    "Training finishes, the result is saved, and the "
                    "operating system boots from the untouched SSD. It "
                    "reports 64 GB, running at 8533 MT/s in dual-channel "
                    "mode, the same speed the 16 GB module ran at. Nothing "
                    "was reinstalled. The next boot will reuse the saved "
                    "training and be quick."
                ),
                standard=(
                    "Training completes and its results are saved for the "
                    "next boot. The operating system starts from the same "
                    "SSD and enumerates 64 GB of LPDDR5X at 8533 MT/s, "
                    "dual-channel from the one module. Usable memory now "
                    "equals installed memory. The speed counter reads what "
                    "it read at the start: Dell lists every module size at "
                    "the same rate, so an upgrade changes capacity and "
                    "nothing else. An SO-DIMM laptop could have been "
                    "upgraded as easily, but with DDR5 on taller sockets "
                    "at lower speed and higher idle power, and with two "
                    "sticks needed for dual-channel."
                ),
                technical=(
                    "Training data saved; OS boots from the same SSD. "
                    "usableMemoryGb = installedMemoryGb = 64; "
                    "memorySpeedMtps = 8533, identical to the baseline. "
                    "Ledgers unchanged."
                ),
                expert="Boot. 64 GB usable @ 8533, same as before.",
            ),
            active_regions=["soc", "connector", "lpcamm2", "ssd", "thermal", "charger"],
            installed_memory_gb=NEW_MODULE_GB,
            usable_memory_gb=NEW_MODULE_GB,
            memory_speed_mtps=MEMORY_SPEED_MTPS,
            paged_to_disk_gb=0,
            power_watts=40,
            elapsed_minutes=11,
            cycle_cost=2,
        ),
        after(
            step=8,
            phase="upgraded",
            label="The same work, now in memory",
            description=L(
                novice=(
                    "The design and the simulation are opened again. They "
                    "still need about 40 gigabytes, and now all of it fits "
                    "in memory, so nothing is parked on the storage drive "
                    "and the stutter is gone. The whole job took about "
                    "twelve minutes and a screwdriver. One part left the "
                    "laptop, the old card, and it can be used again "
                    "elsewhere. The count of main boards replaced is still "
                    "zero. In a laptop with soldered memory the same result "
                    "would have needed a new main board, or a new laptop."
                ),
                plain=(
                    "The same 40 GB working set now fits in 64 GB of "
                    "memory: paged to disk is zero and the SSD is quiet. "
                    "Total time about twelve minutes (illustrative), most "
                    "of the machine's share spent in training. Final "
                    "ledger: one module retired and reusable, zero "
                    "mainboards. The soldered-design ledger for the same "
                    "result: one mainboard, six parts. The limits remain: "
                    "64 GB is the largest module Dell lists, and there is "
                    "only the one slot."
                ),
                standard=(
                    "The same work resumes and the 40 GB working set is "
                    "resident: paged-to-disk reads zero and the SSD is no "
                    "longer standing in for memory. The final ledger is one "
                    "part retired, the 16 GB module, intact and usable in "
                    "another LPCAMM2 machine, and zero mainboards replaced, "
                    "on every step. The soldered counterfactual for the "
                    "same outcome is one mainboard carrying the processor, "
                    "the graphics chip, its GDDR7 and the charging circuit, "
                    "which is the arithmetic behind the repairability "
                    "argument in the Circular Design spec. What the module "
                    "did not buy: a second slot, more than 64 GB, the last "
                    "step of speed that soldered LPDDR5X reaches, or "
                    "replaceable graphics memory. The next boot reuses "
                    "saved training and is fast."
                ),
                technical=(
                    "Steady: usable 64 GB @ 8533, pagedToDiskGb 0, SSD not "
                    "lit. Final: partsRetired 1, mainboardsReplaced 0 "
                    "(every step); cfPartsRetired 6, cfMainboardsReplaced "
                    "1. Limits: one slot, 64 GB max, 8533 < 9600 soldered, "
                    "GDDR7 still soldered."
                ),
                expert="40 GB resident, 0 paged. 1 module, 0 boards; cf 1 board.",
            ),
            active_regions=list(_WORKING),
            installed_memory_gb=NEW_MODULE_GB,
            usable_memory_gb=NEW_MODULE_GB,
            memory_speed_mtps=MEMORY_SPEED_MTPS,
            paged_to_disk_gb=paged_gb(NEW_MODULE_GB),
            power_watts=55,
            elapsed_minutes=12,
        ),
    ]
