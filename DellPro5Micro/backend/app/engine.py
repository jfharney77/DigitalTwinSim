"""Pure power-ledger engine for the Dell Pro 5 Micro twin.

``simulate()`` returns the deterministic trace of one working day on a Dell
Pro 5 Micro (P5M1260, Core Ultra 7 366H) fed by its external 90 W adapter:
unplugged, adapter connected, boot, idle, an all-core burst, the same job
half an hour later, the same job with the USB ports feeding bus-powered
devices, and sleep. Same purity rule as every twin in this repo: no FastAPI,
no IO, no timers, no randomness — the frontend owns the playback clock.

The one idea is that the brick is the budget. The machine has no AC-to-DC
supply inside it, so the adapter's rating bounds everything the box draws,
including what its ports hand on to other devices. Neither hero counter is
a constant:

* ``over_budget_watts`` comes from :func:`power_ledger`, which sums each
  step's declared loads and returns ``max(0, total - rating)``. The tests
  check that the sum is recomputed from the loads, and that a desktop-class
  load really would read over budget.
* ``internal_power_supplies`` is counted from the anatomy by
  :func:`internal_power_supplies`: regions of kind ``adapter`` whose zone is
  ``chassis``. The drawing has none.

The honest cost is the ceiling. Headroom falls to 5 W with the ports loaded,
and the sustained run, which holds the unique longest dwell, settles at
:data:`SUSTAINED_RATIO` of the burst: the one figure here that is measured
(StorageReview's 30-minute Cinebench loop, 3,352 against a first pass of
3,513). The adapter ratings are sourced too. Every per-component watt, the
adapter efficiency and the fan duty are illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import PowerState, SourceStep

#: The shipped adapter's DC rating, in watts (StorageReview: 4.5 mm barrel,
#: 19.5 V, 4.62 A, sold as 90 W).
ADAPTER_RATING_W = 90.0

#: The alternative adapter: USB Type-C Power Delivery (StorageReview).
USB_C_ADAPTER_RATING_W = 100.0

#: USB-C source ratings the same day is put against (TI-010). Ratings of
#: monitors and chargers on sale, not figures Dell states for this machine.
USB_C_SOURCE_RATINGS_W = (45.0, 65.0, 90.0, 100.0)

#: Adapter conversion efficiency. Illustrative, and held flat for simplicity;
#: real adapters are less efficient at very light load.
ADAPTER_EFFICIENCY = 0.89

#: StorageReview's 30-minute Cinebench loop: the settled score over the
#: first pass.
FIRST_PASS_SCORE = 3513
SETTLED_SCORE = 3352
SUSTAINED_RATIO = SETTLED_SCORE / FIRST_PASS_SCORE

#: The ledger's columns, in the order the UI lists them.
LOAD_COLUMNS = ("package", "memory", "storage", "platform", "ports")

#: Regions that carry power from the wall to the board, in order.
POWER_PATH = ["mains", "adapter", "dc-in"]


def internal_power_supplies(anatomy=ANATOMY) -> int:
    """AC-to-DC supplies drawn inside the chassis. Counted, not declared."""
    return sum(1 for r in anatomy.regions if r.kind == "adapter" and r.zone == "chassis")


def power_ledger(loads: dict[str, float], rating: float) -> dict[str, float]:
    """Sum a step's loads against the adapter's rating.

    ``loads`` maps a column name to watts drawn from the adapter's DC
    output. Returns the total, the headroom left, the watts over budget,
    what the wall supplies, the adapter's own loss, and the heat left inside
    the chassis (the total less what the ports delivered to other devices).
    """
    total = round(sum(loads.values()), 1)
    wall = round(total / ADAPTER_EFFICIENCY, 1)
    return {
        "system": total,
        "headroom": round(rating - total, 1),
        "over": round(max(0.0, total - rating), 1),
        "wall": wall,
        "loss": round(wall - total, 1),
        "heat": round(total - loads.get("ports", 0.0), 1),
    }


def source_table(source_watts: float) -> list[SourceStep]:
    """The day's loads put against a source of another rating (TI-010).

    The loads are the trace's own, unchanged: nothing here lowers the
    processor's limit or models what the firmware does when the sum exceeds
    the source. ``ports_allowed_watts`` is what the source has left after
    every load except the ports, and is negative when the machine alone asks
    more than the source offers.
    """
    rows: list[SourceStep] = []
    for i, s in enumerate(_steps()):
        loads = s["loads"]
        ledger = power_ledger(loads, source_watts)
        rows.append(
            SourceStep(
                step=i,
                phase=s["phase"],
                label=s["label"],
                system_watts=ledger["system"],
                headroom_watts=ledger["headroom"],
                over_watts=ledger["over"],
                ports_allowed_watts=round(source_watts - (ledger["system"] - loads["ports"]), 1),
            )
        )
    return rows


def performance_percent(phase: str) -> int:
    """All-core throughput relative to the first pass; 0 with no job."""
    if phase == "burst":
        return 100
    if phase in ("sustained", "loaded"):
        return round(100 * SUSTAINED_RATIO)
    return 0


def _loads(package=0.0, memory=0.0, storage=0.0, platform=0.0, ports=0.0) -> dict[str, float]:
    return dict(package=package, memory=memory, storage=storage, platform=platform, ports=ports)


def _steps() -> list[dict]:
    """The day as a list of stretches, before the ledger is run over it."""
    return [
        dict(
            phase="off",
            label="Unplugged — a litre of laptop parts and no power supply",
            description=L(
                novice=(
                    "The computer is on the desk with nothing plugged in. "
                    "Before anything happens, look at what is inside the "
                    "box, on the right of the map. There is a processor of "
                    "the kind laptops use, two short memory sticks, two "
                    "small drives, a Wi-Fi card, and a metal heatsink with "
                    "one fan. What is missing is a power supply. An "
                    "ordinary desktop has a metal box inside it that turns "
                    "the wall's electricity into the low voltage a computer "
                    "runs on. This one has none. That job is done by the "
                    "brick on the left of the map, outside the case, and "
                    "the brick can deliver 90 watts. Leaving the power "
                    "supply out is a large part of how a whole desktop fits "
                    "in about a litre. It also means 90 watts is all there "
                    "is. The counter for power supplies inside the case "
                    "reads zero, and it is counted from the drawing."
                ),
                plain=(
                    "Nothing is plugged in. The chassis holds a mobile "
                    "processor, two SO-DIMM memory modules, two M.2 drives, "
                    "a Wi-Fi card, and a heatsink with one blower. It does "
                    "not hold a power supply: the conversion from mains to "
                    "low-voltage DC is done by the external adapter, which "
                    "is rated at 90 W. That is how a desktop fits in 1.17 "
                    "litres, and it is why 90 W is the limit for everything "
                    "that follows. Internal power supplies reads zero, "
                    "counted from the map."
                ),
                standard=(
                    "The Dell Pro 5 Micro is unplugged. Its 1.17-litre "
                    "chassis holds laptop parts: a Core Ultra 7 366H "
                    "soldered to the board, two DDR5 SO-DIMMs, two M.2 "
                    "SSDs, an M.2 Wi-Fi card, and a heatsink with one "
                    "blower. It holds no AC-to-DC supply. That stage is the "
                    "external adapter on the left of the map, rated at "
                    "90 W on a 19.5 V barrel plug, and the counter internal "
                    "power supplies is computed by counting adapter-kind "
                    "regions inside the chassis outline: zero. Compare the "
                    "DellProMaxTowerT2 twin, where the supply is inside the "
                    "case and its rating decides which graphics card fits. "
                    "Here there is no card slot to decide about. The 90 W "
                    "is the budget for the day that follows."
                ),
                technical=(
                    "Unplugged. Chassis: soldered 366H, 2 x DDR5 SO-DIMM, "
                    "2 x M.2 SSD, M.2 WLAN, heatsink and one blower. No "
                    "internal AC-DC stage: internalPowerSupplies = 0, "
                    "counted from the anatomy. External adapter 90 W at "
                    "19.5 V is the day's budget. All ledger columns 0."
                ),
                expert=(
                    "Unplugged. No internal AC-DC stage (counted: 0). "
                    "Budget = 90 W external."
                ),
            ),
            active_regions=["mains"],
            connected=False, loads=_loads(), fan=0, cost=1,
        ),
        dict(
            phase="plug",
            label="Adapter connected — standby power, management awake",
            description=L(
                novice=(
                    "The brick is plugged into the wall and its cable into "
                    "the back of the computer. Nobody has pressed the power "
                    "button, but the machine is not completely off. A tiny "
                    "controller chip stays awake to watch for the button, "
                    "and a management feature called Intel vPro keeps "
                    "listening on the network cable so that an IT "
                    "department can switch the machine on or repair it from "
                    "far away, even when Windows is not running. Together "
                    "they use about one watt, which is our estimate, "
                    "because Dell does not publish the figure. Notice where "
                    "the electricity is being converted: in the brick, on "
                    "the floor. The little heat that conversion makes stays "
                    "outside the case."
                ),
                plain=(
                    "The adapter is connected and the machine is still "
                    "off. The embedded controller, the small chip that "
                    "watches the power button, is awake, and so is Intel "
                    "vPro's remote management, which listens on the wired "
                    "network so an administrator can reach the machine "
                    "while the operating system is down. The draw is about "
                    "1.2 W (illustrative). The AC-to-DC conversion happens "
                    "in the adapter, so its loss is heat outside the box."
                ),
                standard=(
                    "The adapter is connected; the power button has not "
                    "been pressed. Standby rails are live, which wakes two "
                    "things: the embedded controller (EC), which watches "
                    "the button and will sequence the main rails, and Intel "
                    "vPro Enterprise with Active Management Technology "
                    "(AMT), which answers on the wired Ethernet port so an "
                    "administrator can power the machine on or reach its "
                    "firmware with the operating system down. The ledger "
                    "shows 1.2 W in the platform column, an illustrative "
                    "figure; Dell does not publish the standby draw. The "
                    "conversion from mains happens in the adapter, so its "
                    "loss is shed outside the chassis from this step on."
                ),
                technical=(
                    "Adapter connected, S5. Standby rail up: EC, and vPro "
                    "AMT listening on the i219-LM port. Platform 1.2 W "
                    "(illustrative; unpublished). Headroom 88.8 W. Adapter "
                    "loss is outside the chassis."
                ),
                expert=(
                    "S5 on standby rail: EC + AMT, 1.2 W (illustr.). "
                    "Conversion loss external."
                ),
            ),
            active_regions=POWER_PATH + ["regulators", "management", "ethernet"],
            connected=True, loads=_loads(platform=1.2), fan=0, cost=1,
        ),
        dict(
            phase="boot",
            label="Boot — power button to desktop",
            description=L(
                novice=(
                    "Someone presses the power button. The controller chip "
                    "turns on the main supply lines inside the box. The "
                    "voltage regulators, the small converters on the main "
                    "board, start turning the brick's 19.5 volts into the "
                    "much lower voltages each part needs. The processor "
                    "wakes up, checks the memory, reads Windows from the "
                    "first drive, and for a few seconds works quite hard. "
                    "The fan starts. The machine is drawing about 45 "
                    "watts, half of what the brick can give. Each part's "
                    "share is listed in the panel on the right, and the "
                    "total is simply those shares added up. The watts-"
                    "over-budget counter stays at zero."
                ),
                plain=(
                    "Power on. The embedded controller brings up the main "
                    "rails, the voltage regulators convert 19.5 V to what "
                    "each part needs, and the processor runs the firmware "
                    "and loads the operating system from the first M.2 "
                    "drive. Boot is a short burst of work: about 45 W in "
                    "total, 30 W of it in the processor (illustrative). The "
                    "blower starts. That is half the adapter's rating, and "
                    "over-budget watts reads zero."
                ),
                standard=(
                    "Power on. The EC sequences the main rails, the "
                    "on-board regulators step 19.5 V down for each "
                    "consumer, and the processor runs firmware, trains "
                    "memory and loads the operating system from the first "
                    "M.2 SSD. Boot is bursty, so the processor package "
                    "draws about 30 W of a 45 W total, with memory at 3 W, "
                    "storage at 4 W, the platform (blower, regulator "
                    "losses, network, controller) at 6 W and the ports at "
                    "2 W for a keyboard and mouse. Those are illustrative "
                    "figures; the sum is exact. Headroom is 45 W, and "
                    "over-budget watts, which the ledger computes as the "
                    "excess of that sum over the rating, is zero."
                ),
                technical=(
                    "S5 to S0. EC sequences rails; VRs convert 19.5 V. "
                    "Firmware, memory training, OS load from M.2 slot 1. "
                    "Ledger (illustrative): package 30, memory 3, storage "
                    "4, platform 6, ports 2 = 45 W. Headroom 45 W, "
                    "overBudgetWatts 0. Blower on."
                ),
                expert=(
                    "Boot: 45 W (pkg 30), headroom 45 W, over budget 0. "
                    "Illustrative."
                ),
            ),
            active_regions=POWER_PATH + [
                "regulators", "management", "soc", "cooling",
                "sodimm-a", "sodimm-b", "m2-a",
            ],
            connected=True,
            loads=_loads(package=30, memory=3, storage=4, platform=6, ports=2),
            fan=40, cost=2,
        ),
        dict(
            phase="idle",
            label="Idle — 12 of 90 watts",
            description=L(
                novice=(
                    "Windows is on the screen and nobody is doing "
                    "anything. This is how an office computer spends most "
                    "of its day, and it is where the laptop parts pay off. "
                    "A laptop processor is designed to sip power when "
                    "there is nothing to do, because in a laptop every "
                    "watt comes out of a battery. Here there is no battery "
                    "to protect, but the habit carries over: the whole "
                    "machine draws about 12 watts, less than many light "
                    "bulbs. The fan slows to a murmur. Seventy-eight of "
                    "the brick's ninety watts are unused. If the day were "
                    "only this, the 90-watt allowance would never matter. "
                    "It matters in the next step."
                ),
                plain=(
                    "The desktop is idle. A mobile processor is built to "
                    "draw very little when it has nothing to do, and that "
                    "carries over to this desktop: about 12 W for the "
                    "whole machine (illustrative), with the processor "
                    "under 4 W. The blower slows right down. Headroom is "
                    "78 W. Most of an office day is spent here, well "
                    "inside the budget."
                ),
                standard=(
                    "An idle desktop. This is where a mobile processor "
                    "earns its place in a desktop: the Core Ultra 7 366H "
                    "parks most of its cores and the package falls to "
                    "about 3.5 W, with the whole machine at 12 W. The "
                    "DellXPS14 twin tells this part of the story at "
                    "length for the same processor family, where the "
                    "saving buys battery life; here it buys a quiet blower "
                    "and a small electricity bill. The integrated graphics "
                    "drive the monitors and the Wi-Fi card keeps its link. "
                    "Headroom is 78 W. Most of an office machine's hours "
                    "look like this, which is why a 90 W budget is "
                    "workable at all. The figures are illustrative."
                ),
                technical=(
                    "S0 idle. Package about 3.5 W, memory 1.5, storage "
                    "0.5, platform 4.5, ports 2 = 12 W (illustrative). "
                    "Headroom 78 W. Blower at minimum duty. iGPU driving "
                    "displays; WLAN associated."
                ),
                expert=(
                    "Idle: 12 W (pkg 3.5), headroom 78 W. Illustrative."
                ),
            ),
            active_regions=POWER_PATH + [
                "regulators", "management", "soc",
                "sodimm-a", "sodimm-b", "video-out", "wifi",
            ],
            connected=True,
            loads=_loads(package=3.5, memory=1.5, storage=0.5, platform=4.5, ports=2),
            fan=20, cost=2,
        ),
        dict(
            phase="burst",
            label="Burst — all cores, 78 of 90 watts",
            description=L(
                novice=(
                    "Now someone starts a heavy job, the kind that uses "
                    "every part of the processor at once: building "
                    "software, say, or exporting a video. For the first "
                    "stretch the processor is allowed to run flat out. In "
                    "this twin it draws 60 watts by itself, and the whole "
                    "machine draws 78. Twelve watts of the brick's ninety "
                    "are left. The fan goes to full speed, because 76 of "
                    "those watts turn into heat inside a box the size of a "
                    "paperback. We call this pace 100. It is the fastest "
                    "the machine will go today. Dell does not publish the "
                    "exact power limits it gives the processor, so the 60 "
                    "watts is our stand-in. What is certain is the "
                    "arithmetic: the parts' shares add up to 78, and 78 is "
                    "less than 90."
                ),
                plain=(
                    "An all-core job starts. For the opening stretch the "
                    "processor runs at its burst power limit: 60 W in this "
                    "twin (illustrative; Dell does not publish its "
                    "limits). With memory, storage, platform and ports "
                    "the total is 78 W, leaving 12 W of headroom. The "
                    "blower runs at full duty to remove 76 W of heat. "
                    "This first pass is the reference for performance: "
                    "100."
                ),
                standard=(
                    "An all-core job starts: a compile, a render, a batch "
                    "of local AI inference. Processors have two power "
                    "limits, a higher one for a short burst and a lower "
                    "one that can be held indefinitely, and for the "
                    "opening stretch the package runs at the higher: 60 W "
                    "in this twin. The 366H has a listed base power of 25 W "
                    "(StorageReview); the limits Dell sets in this chassis "
                    "are not published, so 60 W is illustrative. With "
                    "memory at 5 W, storage at 3 W, the platform at 8 W "
                    "(the blower is now at full duty) and the ports at "
                    "2 W, the ledger totals 78 W. Headroom is 12 W and "
                    "over-budget watts is zero. This first pass sets "
                    "performance at 100. A desktop-class processor at "
                    "125 W would not fit this ledger at all, which is why "
                    "the part is a mobile one."
                ),
                technical=(
                    "All-core load at the short-term limit. Ledger "
                    "(illustrative): package 60, memory 5, storage 3, "
                    "platform 8, ports 2 = 78 W. Headroom 12 W, "
                    "overBudgetWatts 0, chassis heat 76 W, blower 100%. "
                    "Intel base power 25 W; Dell's PL1/PL2 unpublished. "
                    "Performance reference = 100."
                ),
                expert=(
                    "Burst: pkg 60, system 78 W, headroom 12 W, over "
                    "budget 0. Perf 100. Limits unpublished; illustrative."
                ),
            ),
            active_regions=POWER_PATH + [
                "regulators", "soc", "cooling", "sodimm-a", "sodimm-b",
            ],
            connected=True,
            loads=_loads(package=60, memory=5, storage=3, platform=8, ports=2),
            fan=100, cost=2,
        ),
        dict(
            phase="sustained",
            label="Sustained — half an hour on, 95% of the opening pace",
            description=L(
                novice=(
                    "Half an hour later the same job is still running. "
                    "The metal heatsink has soaked up all the heat it can "
                    "hold, and from here on the machine can only use as "
                    "much power as its one fan can blow away. So the "
                    "processor eases back, to 52 watts in this twin, and "
                    "the work goes a little slower. How much slower is "
                    "the one number on this page that somebody measured: "
                    "the reviewers at StorageReview ran a processor test "
                    "in a loop for 30 minutes, and the score settled at "
                    "3,352 against 3,513 on the first pass. That is 95 "
                    "percent. This step stays on screen longest because "
                    "it is where a machine like this spends its working "
                    "life, and because it is the honest price of the "
                    "size. A big tower with big fans would hold its "
                    "opening pace. This box gives up about a twentieth."
                ),
                plain=(
                    "Thirty minutes into the same job. The heatsink is "
                    "heat-soaked, so the processor is held to what one "
                    "blower can remove continuously: 52 W in this twin "
                    "(illustrative), for a total of 70 W and 20 W of "
                    "headroom. Performance settles at 95% of the first "
                    "pass. That ratio is measured: StorageReview's "
                    "30-minute Cinebench loop scored 3,513 on its first "
                    "pass and settled at 3,352. This is the longest step "
                    "because it is where the small chassis costs "
                    "something."
                ),
                standard=(
                    "Thirty minutes into the same job. The heatsink's "
                    "thermal mass is spent, and the package is held to "
                    "the power one blower can remove continuously: 52 W "
                    "in this twin, for a ledger total of 70 W and 20 W of "
                    "headroom. Performance settles at 95% of the first "
                    "pass. That ratio is the sourced figure in this "
                    "trace: StorageReview looped Cinebench for 30 minutes "
                    "and saw 3,513 on the first pass settle to 3,352, "
                    "0.954 of it, describing the curve as well behaved, "
                    "with the all-core clock set low from the first "
                    "minute. So the limit here is heat, and the adapter "
                    "is not the constraint: 20 W of the budget is unused. "
                    "This step holds the longest dwell because sustained "
                    "work is what the ceiling applies to. The "
                    "PhysicsClient simulator models the same burst-then-"
                    "settle behaviour on laptops as an experiment."
                ),
                technical=(
                    "t = 30 min, heatsink saturated, package at the "
                    "long-term limit. Ledger (illustrative): package 52, "
                    "memory 5, storage 3, platform 8, ports 2 = 70 W; "
                    "headroom 20 W. Performance 95% of first pass "
                    "(StorageReview: 3,352 / 3,513 = 0.954). The binding "
                    "constraint is thermal; the adapter has margin."
                ),
                expert=(
                    "Sustained: pkg 52, system 70 W, headroom 20 W. Perf "
                    "0.954 of first pass (StorageReview). Thermally bound."
                ),
            ),
            active_regions=POWER_PATH + [
                "regulators", "soc", "cooling", "sodimm-a", "sodimm-b", "m2-a",
            ],
            connected=True,
            loads=_loads(package=52, memory=5, storage=3, platform=8, ports=2),
            fan=85, cost=5,
        ),
        dict(
            phase="loaded",
            label="Ports loaded — 85 of 90 watts, nothing over",
            description=L(
                novice=(
                    "The job is still running, and now the USB ports are "
                    "put to work too. Two portable drives are plugged in "
                    "for a backup and a phone is left to charge. None of "
                    "these has its own power cord. They take their "
                    "electricity from the computer, and the computer "
                    "takes it from the same brick. In this twin they use "
                    "15 watts between them, and copying to the drives "
                    "makes the internal drives work harder as well. Add "
                    "everything up and the machine is drawing 85 watts. "
                    "Five are left. This is the tightest moment of the "
                    "day, and the counter for watts over budget still "
                    "reads zero. That zero is worked out, not assumed: "
                    "the engine adds up the five shares and compares the "
                    "total with 90. If the processor were a desktop one, "
                    "the same sum would come out well over. Notice also "
                    "that the 15 watts leave the box through the ports, "
                    "so the fan has no more heat to deal with than "
                    "before."
                ),
                plain=(
                    "The job continues, and the USB ports now feed "
                    "bus-powered devices: two portable drives and a "
                    "charging phone, 15 W between them (illustrative). "
                    "That power comes from the same adapter. With the "
                    "internal drives busier too, the total is 85 W of 90, "
                    "the peak of the day, and headroom is 5 W. Over-budget "
                    "watts is still zero, computed from the sum of the "
                    "five columns. The 15 W leaves through the ports, so "
                    "the heat inside the chassis is 70 W, about what it "
                    "was."
                ),
                standard=(
                    "The sustained job continues, and the ports are now "
                    "loaded: two bus-powered portable drives taking a "
                    "backup and a phone charging, 15 W in total. A port is "
                    "a power outlet, and what it delivers is drawn from "
                    "the adapter like any internal load. Storage rises to "
                    "5 W as both M.2 drives are read. The ledger: package "
                    "52, memory 5, storage 5, platform 8, ports 15, a "
                    "total of 85 W against a 90 W rating. Headroom is 5 W, "
                    "the smallest of the day, and over-budget watts is "
                    "zero. The adapter's own loss puts the wall draw above "
                    "90 W, but the rating is on the DC side, where the "
                    "ledger is kept. Heat in the chassis is 70 W, because "
                    "the 15 W is dissipated in the devices outside. What "
                    "the firmware does if the sum would exceed the rating "
                    "is not published; a system of this kind would "
                    "normally lower the processor's limit, but that is "
                    "this twin's reading and it is not modelled. The "
                    "DellThunderboltDock twin is the same accounting from "
                    "the other end of the cable."
                ),
                technical=(
                    "Sustained load plus 15 W of downstream USB. Ledger "
                    "(illustrative): package 52, memory 5, storage 5, "
                    "platform 8, ports 15 = 85 W. Headroom 5 W, "
                    "overBudgetWatts = max(0, 85 - 90) = 0. Wall about "
                    "95.5 W at 89%; rating applies to DC output. Chassis "
                    "heat 70 W (port power dissipates externally). "
                    "Over-budget behaviour unpublished and not modelled."
                ),
                expert=(
                    "Peak: 85 of 90 W with 15 W USB. Headroom 5 W, over "
                    "budget 0. Chassis heat 70 W."
                ),
            ),
            active_regions=POWER_PATH + [
                "regulators", "soc", "cooling", "sodimm-a", "sodimm-b",
                "m2-a", "m2-b", "usb-ports", "usb-devices",
            ],
            connected=True,
            loads=_loads(package=52, memory=5, storage=5, platform=8, ports=15),
            fan=85, cost=3,
        ),
        dict(
            phase="standby",
            label="Sleep — two watts until morning",
            description=L(
                novice=(
                    "The job is finished, the drives are unplugged, and "
                    "the computer is put to sleep. The processor stops. "
                    "The memory keeps a trickle of power so that "
                    "everything is still open in the morning, and the "
                    "management chip keeps listening on the network. The "
                    "fan stops. The whole machine draws about 2 watts. "
                    "Look back over the day. The most it ever asked of "
                    "the brick was 85 watts, and it never asked for more "
                    "than the brick could give. The most it ever did was "
                    "the first pass of the heavy job, and it held 95 "
                    "percent of that for as long as it was asked. Those "
                    "two ceilings bought a desktop that keeps its work on "
                    "its own drives, takes ordinary replaceable memory, "
                    "and is small enough to fix to the back of a monitor."
                ),
                plain=(
                    "The day ends in sleep. The processor is off, memory "
                    "is held in self-refresh, and the embedded controller "
                    "and vPro management stay awake on the network: about "
                    "2 W (illustrative). The blower stops. Over the whole "
                    "day the peak was 85 W against a 90 W rating, "
                    "over-budget watts never left zero, and sustained "
                    "performance was 95% of burst. Those are the two "
                    "ceilings a litre-sized desktop accepts."
                ),
                standard=(
                    "The job is done and the machine sleeps. Memory is in "
                    "self-refresh, the EC and vPro's management engine "
                    "stay reachable on the wired port, and the ledger "
                    "reads 2 W, an illustrative figure. The blower is "
                    "off. The day's accounts: the peak was 85 W against a "
                    "90 W rating; over-budget watts was zero on every "
                    "step, computed each time from the five columns; no "
                    "AC-to-DC stage ever sat inside the chassis; and the "
                    "sustained run held 95% of the burst. That is the "
                    "trade stated in full. Laptop parts and an outside "
                    "supply give a 1.17-litre desktop that keeps its work "
                    "locally, unlike the DellThinClient twin, which uses "
                    "the same chassis size to keep nothing; the price is "
                    "a ceiling on power and on heat, and no slot for "
                    "anything larger."
                ),
                technical=(
                    "Sleep. DRAM self-refresh, EC and AMT on standby "
                    "rail: 2 W (illustrative). Blower off. Day summary: "
                    "peak 85 / 90 W, overBudgetWatts 0 on every step, "
                    "internalPowerSupplies 0, sustained 95% of burst."
                ),
                expert=(
                    "Sleep: 2 W. Day: peak 85 / 90 W, over budget 0, "
                    "sustained 0.954."
                ),
            ),
            active_regions=POWER_PATH + [
                "management", "sodimm-a", "sodimm-b", "ethernet",
            ],
            connected=True, loads=_loads(memory=0.5, platform=1.5), fan=0, cost=1,
        ),
    ]


def simulate() -> list[PowerState]:
    """The day as pure data, with the power ledger run over each step."""
    supplies = internal_power_supplies()
    states: list[PowerState] = []
    for i, s in enumerate(_steps()):
        loads = s["loads"]
        ledger = power_ledger(loads, ADAPTER_RATING_W)
        states.append(
            PowerState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                adapter_connected=s["connected"],
                adapter_rating_watts=ADAPTER_RATING_W,
                package_watts=loads["package"],
                memory_watts=loads["memory"],
                storage_watts=loads["storage"],
                platform_watts=loads["platform"],
                ports_watts=loads["ports"],
                system_watts=ledger["system"],
                headroom_watts=ledger["headroom"],
                over_budget_watts=ledger["over"],
                internal_power_supplies=supplies,
                wall_watts=ledger["wall"],
                adapter_loss_watts=ledger["loss"],
                chassis_heat_watts=ledger["heat"],
                fan_percent=s["fan"],
                performance_percent=performance_percent(s["phase"]),
                cycle_cost=s["cost"],
            )
        )
    return states
