"""Pure trace engine for the PowerEdge C6600.

``simulate()`` returns the deterministic story of a 2U enclosure and its four
sleds: AC applied, four sleds booting on four separate schedules, four
workloads, one sled faulting, being pulled and being replaced. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock; each ``PowerOnState`` is
plain data. ``cycle_cost`` marks the long stage (the staggered boots) so the
UI dwells on it.

Nothing in a step is typed in twice. Each step is authored as four sled
phases; the lit regions, the per-sled watts, the fan speed, the plant watts,
the wall watts and both hero counters are computed from those four values
and from the anatomy:

* ``shared_beyond_plant`` is counted from the map (``count_shared_beyond_plant``):
  regions that are not power, cooling or their boards, and that either
  belong to no single sled or sit across another sled's lane.
* ``neighbours_disturbed`` is counted from the trace
  (``count_disturbed``): bystander sleds whose draw moved on a step where
  only some other sled changed state.

Both exist to be zero, and the tests feed each counter a doctored input to
show it would count if there were anything to count.

Watts, fan speeds and timings are illustrative. The sled and plant facts
(two supplies, four fans, one iDRAC per sled, drive bays cabled per sled)
are Dell's and StorageReview's. Taking the hottest sled's request for the
shared fans is this twin's reading; Dell's guide does not publish the
arbitration.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import PLANT_KINDS, PowerOnState, ScenarioState
from .scenarios import SCENARIO_ROWS

SLEDS = [1, 2, 3, 4]
#: The sled the story fails, pulls and replaces.
FAILED_SLED = 3

#: Illustrative draw of one sled, by what it is doing.
STANDBY_W = 12      # the iDRAC alone, on standby power
POST_W = 150        # power-on self-test and memory training
#: Each sled runs a different workload, so each draws differently.
OS_W = {1: 260, 2: 140, 3: 330, 4: 190}

#: Illustrative: the drawn enclosure carries two 2,400 W supplies.
PSU_WATTS = 2400
CM_BOARD_W = 8
FAN_MAX_W = 120     # four fans flat out
LOSS_FRACTION = 0.06


def sled_watts(sled: int, phase: str) -> int:
    """One sled's own draw. It depends on that sled's phase and on nothing
    else: no argument here describes a neighbour."""
    if phase in ("off", "removed"):
        return 0
    if phase in ("standby", "failed"):
        return STANDBY_W
    if phase == "post":
        return POST_W
    return OS_W[sled]


def fan_percent_for(watts: list[int]) -> int:
    """Shared fan speed: set by the hottest sled, whichever it is."""
    hottest = max(watts)
    if hottest == 0:
        return 0
    return min(100, 20 + round(hottest / 6))


def fan_watts_for(fan_percent: int) -> int:
    """What the four fans draw at a shared speed (cubic, illustrative)."""
    return round(FAN_MAX_W * (fan_percent / 100) ** 3)


def fan_requests_for(watts: list[int]) -> list[int]:
    """The speed each sled would ask for if it were alone, sled 1 first."""
    return [fan_percent_for([w]) for w in watts]


def fan_winner_of(requests: list[int]) -> int | None:
    """The sled whose request sets the shared fans (this twin's rule): the
    highest, the lowest-numbered sled on a tie, ``None`` with nothing on."""
    top = max(requests)
    return None if top == 0 else requests.index(top) + 1


def fan_watts_without(requests: list[int], winner: int | None) -> int:
    """Fan watts if the winning sled's request were not there: the fans at
    the next-highest request."""
    if winner is None:
        return 0
    return fan_watts_for(max(r for i, r in enumerate(requests) if i != winner - 1))


def supply_load_percent_for(power_watts: int) -> float:
    """Wall draw as a percentage of one supply (illustrative rating)."""
    # Integer half-up: 822 W of 2,400 is 34.25 %, shown as 34.3.
    return (2000 * power_watts + PSU_WATTS) // (2 * PSU_WATTS) / 10


def plant_watts_for(watts: list[int], fan_percent: int) -> int:
    """Fans (cubic in speed), the chassis board, and conversion loss."""
    if fan_percent == 0:
        return 0
    fans = fan_watts_for(fan_percent)
    return fans + CM_BOARD_W + round(LOSS_FRACTION * sum(watts))


def regions_for(phases: list[str]) -> list[str]:
    """The regions a set of sled phases lights. A sled lights only its own
    lane; the plant lights whenever anything is powered."""
    lit: list[str] = []
    if any(p not in ("off", "removed") for p in phases):
        lit += [r.id for r in ANATOMY.regions if r.kind in PLANT_KINDS]
    for sled, phase in zip(SLEDS, phases):
        if phase in ("off", "removed"):
            continue
        lit.append(f"idrac-s{sled}")
        if phase in ("post", "os"):
            lit.append(f"cpu-s{sled}")
        if phase == "os":
            lit += [f"drives-s{sled}", f"nic-s{sled}"]
    return lit


def _sled_of(region_id: str) -> int | None:
    base, _, suffix = region_id.rpartition("-")
    if base and suffix[:1] == "s" and suffix[1:].isdigit():
        return int(suffix[1:])
    return None


def count_shared_beyond_plant(regions) -> int:
    """Regions shared between sleds that are not the power-and-cooling plant.

    A region counts if it is not a plant kind and either carries no sled
    suffix (it belongs to no one sled) or overlaps, top to bottom, a region
    that belongs to a different sled (it sits across a lane boundary)."""
    owned = [r for r in regions if r.kind not in PLANT_KINDS]
    shared = 0
    for r in owned:
        sled = _sled_of(r.id)
        if sled is None:
            shared += 1
            continue
        for other in owned:
            other_sled = _sled_of(other.id)
            if other_sled is None or other_sled == sled:
                continue
            if r.y < other.y + other.h and other.y < r.y + r.h:
                shared += 1
                break
    return shared


def count_disturbed(
    before_phases: list[str], before_watts: list[int],
    after_phases: list[str], after_watts: list[int],
) -> int:
    """Bystanders disturbed across one transition: sleds whose own phase did
    not change, but whose draw did, while some other sled changed phase."""
    someone_changed = before_phases != after_phases
    if not someone_changed:
        return 0
    return sum(
        1
        for i in range(len(after_phases))
        if before_phases[i] == after_phases[i] and before_watts[i] != after_watts[i]
    )


def count_down(phases: list[str]) -> int:
    """Sleds that are not running an operating system."""
    return sum(1 for p in phases if p != "os")


#: The authored part of the trace: phase, the four sled phases, the clock,
#: the dwell, and the prose. Everything numeric is derived in simulate().
def _script() -> list[dict]:
    return [
        dict(
            phase="off",
            sleds=["off", "off", "off", "off"],
            elapsed=0,
            label="Racked, four sleds seated, no AC",
            description=L(
                novice=(
                    "The box sits in its rack with no power connected. It is "
                    "two rack units tall, about the height of two pizza "
                    "boxes, and four separate computers, called sleds, have "
                    "been slid into it from the back. Before anything "
                    "happens, look at the two counters at the side. One "
                    "counts things the four sleds share other than "
                    "electricity and cooling air. The other counts sleds that "
                    "were bothered by something that happened to a "
                    "neighbour. Both read zero now, and the simulation "
                    "exists to show that they stay at zero through "
                    "everything that follows."
                ),
                plain=(
                    "The C6600 enclosure is racked with four sleds seated and "
                    "no AC applied. The map gives each sled its own lane: "
                    "drive bays at the front, then its processor and memory, "
                    "its own iDRAC management controller, and its own network "
                    "ports. The tall strips crossing all four lanes are the "
                    "shared parts: four fans, two power supplies, and the "
                    "boards that distribute power. Both counters read zero: "
                    "nothing shared beyond power and cooling, and no "
                    "neighbour disturbed."
                ),
                standard=(
                    "The C6600 is racked, four C6615 sleds seated from the "
                    "rear, no AC. Read the map before it lights. Each sled "
                    "is a lane: the front drive bays cabled to it, its "
                    "processor and DIMMs, its own iDRAC9, its own network "
                    "ports. The strips that cross all four lanes are the "
                    "whole of what the sleds share: four fans, two power "
                    "supplies, and the midplanes and power distribution "
                    "board. The chassis management board sits above. The two "
                    "hero counters start at zero. One is counted from this "
                    "map: parts shared between sleds that are not power or "
                    "cooling. The other is counted from the trace: sleds "
                    "whose state or draw moved because of a neighbour."
                ),
                technical=(
                    "2U4N enclosure, 4x C6615 seated, no AC. Lanes are per "
                    "sled (bays, CPU and DIMMs, iDRAC9, ports); cross-lane "
                    "strips are the plant (4 fans, 2 PSUs, PDB and "
                    "midplanes). sharedBeyondPlant is derived from the map, "
                    "neighboursDisturbed from the trace; both 0."
                ),
                expert=(
                    "2U4N, four sleds seated, dark. Both isolation counters "
                    "at 0."
                ),
            ),
        ),
        dict(
            phase="standby",
            sleds=["standby", "standby", "standby", "standby"],
            elapsed=60,
            label=L(
                standard="AC applied: two supplies, four fans, four iDRACs",
                novice="Power arrives: two power supplies, four fans, and four management computers wake",
            ),
            description=L(
                novice=(
                    "The power cords go in. The two power supplies switch on "
                    "and the four fans start turning slowly. These are the "
                    "shared parts: all four sleds drink from the same two "
                    "supplies and breathe the same air. Then four small "
                    "management computers wake up, one inside each sled. "
                    "Dell calls this little computer an iDRAC. It stays on "
                    "whenever the box has power, and its job is to let an "
                    "administrator, from anywhere, switch its sled on and "
                    "watch its health. There are four of them because there "
                    "are four servers. There is no fifth one for the box as a "
                    "whole. The main processors are all still off, and the "
                    "box draws about as much as a bright light bulb "
                    "(an illustrative figure, like every watt shown here)."
                ),
                plain=(
                    "AC is applied. Both power supplies come up, the chassis "
                    "management board starts the four fans at low speed, and "
                    "each sled's iDRAC9 boots on standby power. An iDRAC is "
                    "a baseboard management controller: a small always-on "
                    "computer that powers its server on and off and reports "
                    "its health over its own network port. There are four, "
                    "one per sled, each with its own address and its own "
                    "log. There is no chassis-level console. No processor "
                    "is running, and the enclosure draws about 60 W "
                    "(illustrative)."
                ),
                standard=(
                    "AC is applied. The two hot-swap power supplies come up, "
                    "the chassis management board starts the four fans at "
                    "their floor, and four iDRAC9s boot on standby power, "
                    "one in each sled. The iDRAC (integrated Dell Remote "
                    "Access Controller) is the BMC: a small always-on "
                    "computer that powers one server on and off and reports "
                    "its health. This repo's DellIDRAC twin follows one "
                    "through its bring-up; here there are four, and they do "
                    "not coordinate. Each has its own rear network port, its "
                    "own address, its own event log and its own clock. The "
                    "enclosure has no console of its own to log into. This "
                    "step is the only one where the four sleds are in the "
                    "same state for the same reason: the cord went in. The "
                    "enclosure draws about 60 W (illustrative): four "
                    "management controllers and the plant."
                ),
                technical=(
                    "AC on: 2 PSUs up, CM board starts 4 fans at floor, "
                    "4x iDRAC9 boot on standby rail, one per sled, each with "
                    "its own port, address and SEL. No chassis console. All "
                    "sleds S5; ~60 W wall (illustrative). The last step on "
                    "which the four sleds share a state."
                ),
                expert=(
                    "AC on: 2 PSUs, 4 fans at floor, 4 iDRAC9s up. Sleds in "
                    "S5. ~60 W, illustrative."
                ),
            ),
        ),
        dict(
            phase="first",
            sleds=["post", "standby", "standby", "standby"],
            elapsed=90,
            label="Sled 1 is powered on, alone",
            description=L(
                novice=(
                    "Somebody asks sled 1 to start. Perhaps they pressed "
                    "its power button at the back of the box; more likely "
                    "they clicked a button on a web page served by sled 1's "
                    "own management computer. Sled 1's processor wakes and "
                    "runs its self-test, checking itself and tuning its "
                    "memory. The other three sleds do nothing at all. "
                    "Nobody asked them to start, and nothing in the box "
                    "starts them on sled 1's behalf. This is the first "
                    "sign of what the box is: four separate servers, each "
                    "with its own power button, sharing a case."
                ),
                plain=(
                    "Sled 1's owner powers it on through its iDRAC. Its "
                    "processor comes out of reset and runs POST, the "
                    "power-on self-test, including DDR5 memory training. "
                    "Sleds 2, 3 and 4 stay in standby with only their iDRACs "
                    "awake. Nothing sequences the four: the enclosure has no "
                    "controller that starts sleds, and each sled has its own "
                    "power button at the rear. Wall draw rises by sled 1's "
                    "share alone, and the fans speed up slightly because one "
                    "sled is now making heat."
                ),
                standard=(
                    "Sled 1 is powered on, through its own iDRAC or the "
                    "power button on its own rear panel. Its processor comes "
                    "out of reset and runs POST (power-on self-test): "
                    "firmware, DDR5 training across its six DIMMs, and a "
                    "roll call of its own devices. Sleds 2, 3 and 4 remain "
                    "in standby. Nothing in the enclosure sequences the "
                    "four, because nothing in the enclosure is in charge of "
                    "them. Compare the VxRail twin, where four nodes power "
                    "on in lockstep because a cluster is being built from "
                    "them, and the PowerStore twin, where two nodes mirror "
                    "each other step for step. Here the sled phases read "
                    "post, standby, standby, standby. The shared fans rise "
                    "to serve the one sled making heat."
                ),
                technical=(
                    "Sled 1 to S0 via its own iDRAC or rear power button: "
                    "POST, DDR5 training, device enumeration. Sleds 2 to 4 "
                    "stay S5. No chassis-level sequencing exists. Fans rise "
                    "to the one hot sled's request. Sled phases: post, "
                    "standby, standby, standby."
                ),
                expert=(
                    "Sled 1 POSTs alone; 2 to 4 stay in standby. No "
                    "sequencer. Fans follow sled 1."
                ),
            ),
        ),
        dict(
            phase="staggered",
            sleds=["os", "post", "post", "standby"],
            elapsed=240,
            cost=5,
            label=L(
                standard="Four boots on four clocks: sled 1 serves while 2 and 3 start",
                novice="Sled 1 is already working while sleds 2 and 3 are only starting",
            ),
            description=L(
                novice=(
                    "This is the longest stage, so the timeline lingers "
                    "here. Sled 1 has finished starting and is doing real "
                    "work: its drives and network sockets have lit up. "
                    "Meanwhile two different people have asked sleds 2 and 3 "
                    "to start, some seconds apart, and those two are each "
                    "somewhere in their own self-test. Sled 4 is still "
                    "waiting; nobody has asked for it yet. Look at the four "
                    "lanes: no two tell quite the same story. In many "
                    "machines with several parts, the parts are made to "
                    "start in step with one another. Here they cannot be, "
                    "because each sled only knows about itself. Starting "
                    "four servers takes four start-ups, and that is the "
                    "honest cost of having four."
                ),
                plain=(
                    "The longest stage. Sled 1 has booted its operating "
                    "system and is serving: its drive bays and network ports "
                    "are active. Sleds 2 and 3 were powered on by their own "
                    "owners some seconds apart and are each partway through "
                    "POST. Sled 4 is still in standby. The four are in three "
                    "different states, and that is normal for this "
                    "enclosure: each sled boots from its own boot drives, on "
                    "its own firmware, timed by its own iDRAC. Four servers "
                    "cost four boots. The fans are now set by whichever sled "
                    "is hottest, which is sled 1."
                ),
                standard=(
                    "The longest stage, so playback dwells here. Sled 1 is "
                    "in its operating system and serving: its four front "
                    "bays and its network ports are lit. Sleds 2 and 3 were "
                    "powered on by their own administrators some seconds "
                    "apart and are each somewhere in POST. Sled 4 has not "
                    "been asked. The sled phases read os, post, post, "
                    "standby, and at no step of this stage do all four "
                    "match. That is the opposite of lockstep, and it is not "
                    "sloppiness: each sled boots from its own BOSS boot "
                    "drives, runs its own firmware, and is timed by its own "
                    "iDRAC. No sled waits for a quorum, an election or a "
                    "shared datastore, because there is no cluster here "
                    "unless software on the sleds chooses to make one. The "
                    "honest cost is plain: four servers are four boots, "
                    "four firmware baselines and four things to patch."
                ),
                technical=(
                    "Max-dwell stage. Sled 1 in OS (bays and ports active); "
                    "sleds 2 and 3 in POST at different offsets; sled 4 "
                    "still S5. Phases: os, post, post, standby. Each sled "
                    "boots from its own BOSS-N1 under its own iDRAC; no "
                    "quorum, election or shared datastore. Cost: four "
                    "boots, four firmware baselines."
                ),
                expert=(
                    "Max dwell: os, post, post, standby. Unsequenced; four "
                    "boots, four baselines."
                ),
            ),
        ),
        dict(
            phase="staggered",
            sleds=["os", "os", "os", "post"],
            elapsed=420,
            cost=2,
            label="Sled 4 starts last; three are already serving",
            description=L(
                novice=(
                    "Sleds 2 and 3 have finished starting and joined sled 1 "
                    "in doing real work. Only now does someone ask for sled "
                    "4, and it begins its self-test several minutes after "
                    "the first sled began its own. The three that are "
                    "already working did not wait for it and do not slow "
                    "down for it. Each of the three is doing a different "
                    "job, so each uses a different amount of electricity. "
                    "Sled 3 is the busiest and the hottest, and the fans "
                    "everyone shares have sped up to keep it cool."
                ),
                plain=(
                    "Sleds 2 and 3 are now in their operating systems and "
                    "serving. Sled 4 is powered on last and runs POST while "
                    "the other three work. None of the three waited for it. "
                    "Each runs a different workload and draws a different "
                    "amount: about 260 W, 140 W and 330 W (illustrative). "
                    "Sled 3 is the hottest, so the shared fans now run at "
                    "the speed sled 3 needs."
                ),
                standard=(
                    "Sleds 2 and 3 reach their operating systems. Sled 4 is "
                    "powered on last and POSTs while the other three serve; "
                    "it started about five minutes after sled 1 did "
                    "(illustrative), and nothing was waiting for it. The "
                    "three running sleds carry three different workloads at "
                    "about 260 W, 140 W and 330 W (illustrative). Sled 3 is "
                    "now the hottest, and here the one real coupling in the "
                    "box shows itself: the four fans are shared, so they "
                    "run for the hottest sled, and sleds 1 and 2 get more "
                    "air than they asked for. That costs fan power on the "
                    "shared supply. It does not cost either neighbour any "
                    "compute."
                ),
                technical=(
                    "Phases: os, os, os, post. Sled 4 powered last, ~5 min "
                    "after sled 1 (illustrative). Loads ~260/140/330 W. "
                    "Shared fans now track sled 3; neighbours are "
                    "over-cooled, which costs plant watts and no compute."
                ),
                expert=(
                    "os, os, os, post. Fans track sled 3. Coupling is "
                    "airflow only."
                ),
            ),
        ),
        dict(
            phase="running",
            sleds=["os", "os", "os", "os"],
            elapsed=3600,
            label="Four servers, four workloads, one set of fans",
            description=L(
                novice=(
                    "All four sleds are working, an hour after power "
                    "arrived. They might belong to four different teams. "
                    "Each has its own processor, memory, drives and network "
                    "cables, and none can see inside another. Add up what "
                    "the four sleds use, add the fans and the small losses "
                    "in the power supplies, and you get exactly the figure "
                    "on the power meter: the simulation checks that sum on "
                    "every step. The total is small enough that one power "
                    "supply could carry it alone, which is why having two "
                    "means one can fail safely. The only thing the sleds do "
                    "to each other is this: the fans spin for the hottest "
                    "one, so the quiet sleds sit in more breeze than they "
                    "need."
                ),
                plain=(
                    "All four sleds are in their operating systems, an hour "
                    "in. Their draws differ because their workloads do: "
                    "about 260, 140, 330 and 190 W (illustrative). Wall "
                    "power is those four plus the plant (fans, chassis "
                    "board, conversion loss), and the trace holds that sum "
                    "exactly on every step. The total fits inside one "
                    "2,400 W supply, so the pair is redundant. Nothing is "
                    "pooled: no shared drives, no shared network, no shared "
                    "management. The fans follow sled 3, the hottest."
                ),
                standard=(
                    "All four sleds are in their operating systems, an hour "
                    "after AC. Four workloads, four draws: about 260, 140, "
                    "330 and 190 W (illustrative). The wall meter reads "
                    "those four plus the plant, meaning fans, chassis board "
                    "and conversion loss, and the identity holds exactly on "
                    "every step. The total sits well inside a single "
                    "2,400 W supply, which is what makes the pair "
                    "redundant; Dell's guide tells buyers to check this "
                    "with its planning tool, because four fully specified "
                    "sleds can outgrow one supply. Now take stock of what "
                    "is not here. There is no shared datastore: each sled "
                    "sees only the bays cabled to it. There is no switch "
                    "in the enclosure: each sled has its own uplinks. "
                    "There is no chassis console: four iDRACs, four "
                    "logins. The fans, set by sled 3, are the only way one "
                    "sled is felt by another."
                ),
                technical=(
                    "All sleds S0 in OS at ~260/140/330/190 W "
                    "(illustrative). powerWatts = sum(sledWatts) + "
                    "plantWatts, asserted exactly. Total < one 2,400 W PSU, "
                    "so 1+1 holds. No shared datastore, switch, uplink or "
                    "console. fanPercent = f(max sled watts): sled 3."
                ),
                expert=(
                    "Four sleds in OS. Wall = sleds + plant, exact. 1+1 "
                    "holds. Fans on sled 3."
                ),
            ),
        ),
        dict(
            phase="fault",
            sleds=["os", "os", "failed", "os"],
            elapsed=5400,
            cost=3,
            label="Sled 3 faults; three neighbours never notice",
            description=L(
                novice=(
                    "This is the moment the simulation is about. Sled 3 "
                    "breaks: a memory fault it cannot recover from stops its "
                    "processor dead. Its lane goes dark except for its small "
                    "management computer, which stays awake, writes down "
                    "what happened, and raises the alarm for sled 3's "
                    "owner. Now look at sleds 1, 2 and 4. Their lanes are "
                    "lit exactly as before. They use exactly the "
                    "electricity they used before. Their drives are theirs, "
                    "their network cables are theirs, and nothing they "
                    "depend on lived in sled 3. The counter of disturbed "
                    "neighbours still reads zero. One thing did change, and "
                    "for the better: sled 3 was the hottest, so with it "
                    "stopped the shared fans slow down."
                ),
                plain=(
                    "Sled 3 halts on a fatal hardware fault, here an "
                    "uncorrectable memory error. Its processor, drive bays "
                    "and network ports go dark. Its own iDRAC stays up, "
                    "logs the fault and alerts its owner. Sleds 1, 2 and 4 "
                    "do not change: same state, same watts, same lit "
                    "regions. They held no data on sled 3's drives and sent "
                    "no traffic through it, because the enclosure offers no "
                    "way to do either. Neighbours disturbed stays at zero. "
                    "The fans slow, because the hottest sled is now sled 1 "
                    "and it asks for less."
                ),
                standard=(
                    "Sled 3 halts on a fatal hardware fault; the trace uses "
                    "an uncorrectable memory error. Its processor stops, and "
                    "its bays and ports go dark with it. Its iDRAC does not: "
                    "a BMC runs on standby power, so sled 3's own controller "
                    "is the one that records the fault in its own log and "
                    "alerts its own administrator. No chassis-wide alarm "
                    "exists to raise. Now read the other three lanes. Sleds "
                    "1, 2 and 4 are in the same state, at the same watts, "
                    "lighting the same regions as one step ago, and the "
                    "neighbours-disturbed counter is zero, computed from "
                    "those values and not typed in. There was nothing of "
                    "theirs inside sled 3 to lose: no stripe of a shared "
                    "datastore, no cluster vote, no path through its ports. "
                    "A PowerFlex or VxRail cluster would now be rebuilding; "
                    "this box has nothing to rebuild. The shared fans slow "
                    "down, because the hottest sled left. In this twin's "
                    "fan rule that takes them from 75 to 63 percent, so "
                    "sleds 1, 2 and 4 get less air than a step ago, and "
                    "the counter still adds nothing: it counts draw, not "
                    "air."
                ),
                technical=(
                    "Sled 3: fatal MCE (uncorrectable memory, illustrative), "
                    "host down, bays and ports dark; its iDRAC9 stays up on "
                    "standby and logs to its own SEL. Sleds 1, 2, 4: phase, "
                    "watts and lit regions unchanged; neighboursDisturbed "
                    "0, derived. No rebuild, no failover, no quorum change: "
                    "no shared state existed. fanPercent falls to sled 1's "
                    "request, 75 to 63: bystander airflow drops with it, "
                    "uncounted, because neighboursDisturbed is defined on "
                    "draw (this twin's fan rule)."
                ),
                expert=(
                    "Sled 3 down, its iDRAC up. Sleds 1, 2, 4 unchanged in "
                    "phase and watts. Nothing to rebuild. Fans fall."
                ),
            ),
        ),
        dict(
            phase="service",
            sleds=["os", "os", "removed", "os"],
            elapsed=6000,
            label="Sled 3 is pulled from the rear; its slot is blanked",
            description=L(
                novice=(
                    "A technician walks to the back of the rack, unplugs "
                    "sled 3's own network cables, squeezes its latch and "
                    "slides it out, while the other three sleds keep "
                    "working inches away. Sled 3's lane is now completely "
                    "dark, its management computer included, because that "
                    "left with the sled. Its drive bays at the front are "
                    "dark as well: the drives are still there, but they "
                    "were wired only to sled 3 and nothing else can read "
                    "them. The technician fits a blank cover over the empty "
                    "slot. That cover matters, because the fans are shared. "
                    "An open hole would let air rush through the empty "
                    "space and skip the sleds that need it."
                ),
                plain=(
                    "Sled 3 is pulled from the rear with the enclosure "
                    "running; resellers describe the sleds as "
                    "hot-swappable. Its iDRAC leaves with it, so three "
                    "management controllers answer now. Its four front bays "
                    "stay populated but dark: they were cabled to sled 3 "
                    "alone, so no other sled can take them over. The "
                    "technician fits a blank in the empty slot, which "
                    "Dell's guide requires, because shared fans need every "
                    "slot filled or blanked to keep air moving through the "
                    "sleds. Sleds 1, 2 and 4 are unchanged."
                ),
                standard=(
                    "Sled 3 is pulled from the rear while the enclosure "
                    "runs (resellers describe the sleds as hot-swappable; "
                    "the twin follows that). Its iDRAC goes with it, so the "
                    "controllers-answering counter reads three: management "
                    "here is a property of a sled, not of the box. Its four "
                    "front bays keep their drives and go dark all the same, "
                    "because the backplane wires them to sled 3's slot and "
                    "to nothing else. No neighbour adopts them. The empty "
                    "slot gets a blank. Dell's guide requires every sled "
                    "slot to be populated or blanked, and the reason is the "
                    "one resource the sleds do share: with a hole in the "
                    "back, the fans' air would take the easy path and "
                    "starve the three sleds still working. Their state and "
                    "draw have not moved."
                ),
                technical=(
                    "Hot pull of sled 3 from the rear (hot-swap per "
                    "resellers). bmcsUp 4 to 3: the iDRAC leaves with the "
                    "sled. Its bays stay populated and dark: direct-cabled "
                    "to slot 3, no takeover path. Slot blanked, as Dell's "
                    "guide requires, to preserve shared airflow. Sleds 1, "
                    "2, 4 unchanged."
                ),
                expert=(
                    "Sled 3 pulled; bmcsUp 3; its bays orphaned, not "
                    "adopted. Slot blanked for airflow. Others unchanged."
                ),
            ),
        ),
        dict(
            phase="rejoin",
            sleds=["os", "os", "post", "os"],
            elapsed=6200,
            cost=2,
            label="A replacement sled boots alone",
            description=L(
                novice=(
                    "A replacement sled slides into the empty slot. As soon "
                    "as it touches the connectors at the back of the box it "
                    "has power, and its own management computer wakes. The "
                    "technician asks it to start, and it runs its self-test "
                    "just as the others did long ago. It does not copy "
                    "anything from the other sleds or ask their permission "
                    "to join, because there is nothing to join. It finds "
                    "the four drive bays wired to its slot, with the old "
                    "drives still in them. The other three carry on, "
                    "unaware that the slot was ever empty."
                ),
                plain=(
                    "A replacement sled is seated in slot 3. Its iDRAC "
                    "boots on standby power, bringing the count back to "
                    "four, and the sled is powered on and runs POST. There "
                    "is no join procedure: no membership to request, no "
                    "data to resynchronize, no rebalance. The sled finds "
                    "the four bays cabled to its slot. Sleds 1, 2 and 4 "
                    "keep the state and draw they have had since they "
                    "booted."
                ),
                standard=(
                    "A replacement sled is seated in slot 3. Its iDRAC "
                    "boots as soon as the midplane connector mates, so four "
                    "controllers answer again, and the sled is powered on "
                    "and runs POST by itself. Nothing else happens, and "
                    "that absence is the point. There is no join: no "
                    "membership to request, no data to resynchronize, no "
                    "rebalance, no primary to consult. The PowerStoreElite "
                    "and PowerScale twins spend their longest stages on "
                    "exactly that work, and they have to, because their "
                    "nodes hold each other's data. This sled holds only its "
                    "own, in the four bays cabled to its slot. What the "
                    "administrator does owe it is the per-server work: its "
                    "own firmware baseline, its own iDRAC settings, its own "
                    "operating system. Sleds 1, 2 and 4 are unchanged."
                ),
                technical=(
                    "Replacement seated in slot 3: iDRAC9 up on mate "
                    "(bmcsUp 4), then POST. No join, resync, rebalance or "
                    "election; the sled inherits the four bays cabled to "
                    "the slot. Per-server work remains: firmware baseline, "
                    "iDRAC config, OS. Sleds 1, 2, 4 unchanged."
                ),
                expert=(
                    "Replacement POSTs alone. No join or resync. bmcsUp 4. "
                    "Others unchanged."
                ),
            ),
        ),
        dict(
            phase="steady",
            sleds=["os", "os", "os", "os"],
            elapsed=6500,
            label="Four independent servers again",
            description=L(
                novice=(
                    "The new sled finishes starting and takes up sled 3's "
                    "old work. The box is back to four working servers. "
                    "Read the two counters one last time. Things shared "
                    "beyond power and cooling: zero. Neighbours disturbed: "
                    "zero, through a breakdown, a removal and a "
                    "replacement. That is the whole idea of this box. It "
                    "saves rack space and shares power supplies and fans, "
                    "and it stops there. If you want four machines that "
                    "protect each other's data or work as one, software on "
                    "the sleds has to do that, over ordinary network "
                    "cables. The box itself will not."
                ),
                plain=(
                    "The replacement reaches its operating system and takes "
                    "up sled 3's workload. Four sleds run again at about "
                    "260, 140, 330 and 190 W (illustrative), and the fans "
                    "return to sled 3's speed. Both counters are still "
                    "zero. The enclosure's offer is density and shared "
                    "power and cooling. Anything more, such as a cluster or "
                    "shared storage, is built in software over each sled's "
                    "own network ports."
                ),
                standard=(
                    "The replacement reaches its operating system and takes "
                    "up the workload. Four sleds, four draws, the fans back "
                    "at sled 3's request, and the wall meter back where it "
                    "was at the running step. Both hero counters read zero, "
                    "as they have on every step: nothing shared beyond the "
                    "plant, and no neighbour disturbed by a fault, a pull "
                    "or a rejoin. That is the C6600's whole offer and its "
                    "limit. It gives four servers the rack space, power "
                    "supplies and fans of two, and nothing that would make "
                    "them one system. A cluster can be built on it, and "
                    "often is, for high-performance computing or scale-out "
                    "software; the cluster then lives in software and in "
                    "the rack's network, and the enclosure neither helps "
                    "nor knows. The PhysicsMX7000 app is the other design: "
                    "there, nothing in the chassis belongs to a sled."
                ),
                technical=(
                    "Replacement in OS; ~260/140/330/190 W, fans back on "
                    "sled 3, wall watts equal to the running step. "
                    "sharedBeyondPlant 0 and neighboursDisturbed 0 on every "
                    "step. Any clustering is software over per-sled NICs; "
                    "the enclosure contributes density, PSUs and fans only."
                ),
                expert=(
                    "Four sleds in OS, wall watts as at running. Both "
                    "counters 0 throughout."
                ),
            ),
        ),
    ]


def simulate(scenario: str | None = None) -> list[PowerOnState]:
    """The enclosure's story as pure data; every number is derived.

    With no ``scenario`` this is the default story. A scenario id (see
    ``scenarios.SCENARIO_ROWS``; ``KeyError`` for any other) plays a failure
    instead, as ``ScenarioState`` steps that also say what has failed and
    count the servers one repair stops."""
    rows = _script() if scenario is None else SCENARIO_ROWS[scenario]()
    shared = count_shared_beyond_plant(ANATOMY.regions)
    trace: list[PowerOnState] = []
    disturbed = 0
    repair: str | None = None
    down = 0
    prev_phases: list[str] | None = None
    prev_watts: list[int] | None = None
    for step, row in enumerate(rows):
        phases = row["sleds"]
        watts = [sled_watts(s, p) for s, p in zip(SLEDS, phases)]
        fan = fan_percent_for(watts)
        plant = plant_watts_for(watts, fan)
        if prev_phases is not None and prev_watts is not None:
            disturbed += count_disturbed(prev_phases, prev_watts, phases, watts)
        powered = any(p not in ("off", "removed") for p in phases)
        requests = fan_requests_for(watts)
        winner = fan_winner_of(requests)
        failed = row.get("failed", [])
        fields = dict(
            step=step,
            phase=row["phase"],
            label=row["label"],
            description=row["description"],
            active_regions=[r for r in regions_for(phases) if r not in failed],
            sled_phases=phases,
            sled_watts=watts,
            plant_watts=plant,
            power_watts=sum(watts) + plant,
            fan_percent=fan,
            fan_requests=requests,
            fan_watts=fan_watts_for(fan),
            supply_watts=PSU_WATTS,
            fan_winner=winner,
            fan_watts_without_winner=fan_watts_without(requests, winner),
            supply_load_percent=supply_load_percent_for(sum(watts) + plant),
            psus_online=row.get("psus", 2 if powered else 0),
            bmcs_up=sum(1 for p in phases if p not in ("off", "removed")),
            sleds_in_os=sum(1 for p in phases if p == "os"),
            shared_beyond_plant=shared,
            neighbours_disturbed=disturbed,
            elapsed_seconds=row["elapsed"],
            cycle_cost=row.get("cost", 1),
        )
        if scenario is None:
            trace.append(PowerOnState(**fields))
        else:
            # The most sleds out of service at once since this repair began.
            if row["repair"] != repair:
                repair, down = row["repair"], 0
            if repair is not None:
                down = max(down, count_down(phases))
            trace.append(ScenarioState(
                **fields,
                failed_regions=failed,
                servers_down_for_one_repair=down,
            ))
        prev_phases, prev_watts = phases, watts
    return trace
