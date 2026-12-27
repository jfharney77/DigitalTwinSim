"""Pure trace engine for NVIDIA DRIVE Hyperion.

``simulate()`` returns the deterministic story of one drive: two computers
boot and verify themselves, one takes authority while the other shadows it,
the one driving faults at 90 km/h, the other takes over after a short gap
and brings the vehicle to a stop. Same purity rule as every other twin in
this repo: no FastAPI, no IO, no timers, no randomness. The frontend owns
the playback clock; each ``DriveState`` is plain data. ``cycle_cost`` marks
the long stage (the minimal-risk manoeuvre) so the UI dwells on it.

Nothing numeric in a step is typed in twice. Each step is authored as a
duration, two channel states, an authority holder and a speed; the lit
regions, the clock, the four-way authority ledger, the handover gap and
both hero counters are computed from those and from the anatomy:

* ``seconds_without_a_safe_controller`` is counted from the ledger
  (``unsafe_ms``): automated-driving time during which no channel was
  healthy, verified and computing. The same function run on a cold-standby
  design and on a single-computer design returns 20 s and 47.12 s.
* ``single_points_of_failure`` is counted from the map
  (``count_single_points_of_failure``): regions whose loss alone leaves no
  channel able to drive.

Both exist to be zero, and the tests feed each a doctored input to show it
would count if there were anything to count.

The two computers, the sensor suite, DriveOS and the safety statements are
NVIDIA's. Every duration, the speed, the 120 ms command hold, the 200 ms
budget, and the handover itself (hot standby, cross-check, no arbiter,
actuators holding the last command, a stop on the surviving channel) are
this twin's reading: NVIDIA publishes none of them. NVIDIA does publish the
goal (its safety report: a level 3 or 4 system must continue to operate
safely and reach a minimal-risk condition; a September 2026 post: the
redundant design supports fail-operational driving), and no mechanism.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import CHANNEL_KINDS, LONG_RANGE_KINDS, SENSOR_KINDS, DriveState, Stat

CHANNELS = ["a", "b"]
#: The channel the story faults.
FAULTED_CHANNEL = "a"

#: Channel states in which a channel is healthy, verified and computing.
HOT = ("standby", "driving")

#: Illustrative: cruising speed at the moment of the fault.
CRUISE_KPH = 90
#: Illustrative: how long the actuators hold the last valid command before
#: the standby's commands are accepted (detection plus switch).
HANDOVER_GAP_MS = 120
#: Illustrative: the longest hold the twin's vehicle tolerates at this speed.
HANDOVER_BUDGET_MS = 200
#: Illustrative: boot and self-test time of one computer. The same figure is
#: what a cold standby would cost after a fault.
SELFTEST_MS = 20_000

#: Kinds left out of the single-point-of-failure count, and why: the
#: vehicle's actuators are the vehicle maker's to make redundant, and the
#: cross-check carries no command.
OUTSIDE_THE_COUNT = ("vehicle", "crosscheck")


def channel_of(region_id: str) -> str | None:
    """The channel a region belongs to, from its ``-a`` / ``-b`` suffix."""
    base, _, suffix = region_id.rpartition("-")
    return suffix if base and suffix in ("a", "b", "c", "d") else None


def can_drive(regions, failed: set[str]) -> bool:
    """Whether some channel can still drive with ``failed`` regions lost.

    Needs one long-range sensor group alive (ultrasonics alone cannot see
    far enough), and one channel all of whose own regions are alive. A
    channel-kind region with no channel suffix belongs to every channel, so
    its loss stops them all."""
    if not any(r.kind in LONG_RANGE_KINDS and r.id not in failed for r in regions):
        return False
    parts = [r for r in regions if r.kind in CHANNEL_KINDS]
    if any(channel_of(r.id) is None and r.id in failed for r in parts):
        return False
    channels = {channel_of(r.id) for r in parts} - {None}
    return any(
        all(r.id not in failed for r in parts if channel_of(r.id) == ch)
        for ch in channels
    )


def count_single_points_of_failure(regions) -> int:
    """Regions whose single failure leaves no channel able to drive."""
    return sum(
        1
        for r in regions
        if r.kind not in OUTSIDE_THE_COUNT and not can_drive(regions, {r.id})
    )


def count_safe(channels: list[str]) -> int:
    """Channels that are healthy, verified and computing."""
    return sum(1 for state in channels if state in HOT)


def unsafe_ms(rows: list[dict], standby: str = "hot") -> int:
    """Milliseconds of automated driving with no safe controller.

    ``standby`` selects the design the ledger is run on. ``hot`` is the
    script as written. ``cold`` keeps channel B switched off until channel A
    faults, then boots it for ``SELFTEST_MS``. ``single`` has no channel B
    at all. The rows, and so the drive, are the same in each."""
    total = 0
    t = 0
    fault_at: int | None = None
    for row in rows:
        start, end = t, t + row["dur"]
        t = end
        a, b = row["channels"]
        if a == "faulted" and fault_at is None:
            fault_at = start
        if not row["automated"] or a in HOT:
            continue
        if standby == "hot":
            covered = (end - start) if b in HOT else 0
        elif standby == "cold" and fault_at is not None:
            covered = max(0, end - max(start, fault_at + SELFTEST_MS))
        else:
            covered = 0
        total += (end - start) - covered
    return total


def gap_millimetres(speed_kph: int, gap_ms: int) -> int:
    """Distance covered at a constant speed during a command hold."""
    return speed_kph * 1_000_000 * gap_ms // 3_600_000


def regions_for(channels: list[str], authority: str) -> list[str]:
    """The regions a pair of channel states lights. A channel lights only
    its own lane; its command path lights only while it holds authority."""
    lit: list[str] = []
    if any(s in ("selftest", *HOT) for s in channels):
        lit += [r.id for r in ANATOMY.regions if r.kind in SENSOR_KINDS]
    for ch, state in zip(CHANNELS, channels):
        if state == "off":
            continue
        lit.append(f"feed-{ch}")
        if state == "faulted":
            continue
        lit += [f"thor-{ch}", f"os-{ch}"]
        if state == "driving":
            lit.append(f"link-{ch}")
    watching = "standby" in channels and all(s != "off" and s != "selftest" for s in channels)
    if watching:
        lit.append("crosscheck")
    if authority != "none":
        lit.append("actuation")
    return lit


def failed_for(channels: list[str]) -> list[str]:
    return [f"thor-{ch}" for ch, s in zip(CHANNELS, channels) if s == "faulted"]


#: The authored part of the trace: phase, duration, the two channel states,
#: who holds authority, the speed at the end of the stretch, and the prose.
#: Everything else is derived in simulate().
def _script() -> list[dict]:
    return [
        dict(
            phase="parked",
            dur=0,
            channels=["off", "off"],
            authority="none",
            automated=False,
            kph=0,
            label="Parked, both computers off",
            description=L(
                novice=(
                    "The car is parked and switched off. Before anything "
                    "happens, read the picture. On the left are the car's "
                    "senses: cameras, radars, a laser scanner and parking "
                    "sensors. On the right are the steering and brakes. In "
                    "between are two lanes, and each lane holds one "
                    "computer with its own power and its own wire to the "
                    "brakes. Now look at the two counters at the top of "
                    "the panel. One counts seconds during which the car "
                    "was driving itself with no working computer ready. The "
                    "other counts parts whose failure, on its own, would "
                    "leave the car with no way to drive. Both read zero, "
                    "and the rest of the timeline is there to show that "
                    "they stay at zero even when a computer breaks."
                ),
                plain=(
                    "The vehicle is parked with both DRIVE AGX Thor "
                    "computers off. The map reads left to right: four "
                    "sensor groups, then two control channels drawn as "
                    "lanes, then the vehicle's steering and brakes. Each "
                    "lane has its own power feed, computer, software and "
                    "command path. The small block between the lanes is "
                    "the cross-check by which the channels watch each "
                    "other. Both hero counters read zero: seconds without "
                    "a safe controller, and single points of failure."
                ),
                standard=(
                    "Parked, both DRIVE AGX Thor computers off. Read the "
                    "map before it lights. The four strips on the left are "
                    "Hyperion's sensor suite, 14 cameras, 9 radars, 1 lidar "
                    "and 12 ultrasonics, and each reaches both lanes. A "
                    "lane is one control channel: a power feed, a Thor "
                    "computer, DriveOS with the driving software, and a "
                    "command path to the vehicle. On the right are the "
                    "steering and brakes, which belong to the vehicle "
                    "maker. Nothing between the computers and the vehicle "
                    "is shared by both channels. The two hero counters "
                    "start at zero. One is counted from this map: regions "
                    "whose single failure would leave no channel able to "
                    "drive. The other is counted from the drive that "
                    "follows: seconds of automated driving with no "
                    "healthy, verified, computing channel aboard."
                ),
                technical=(
                    "Parked, both SoCs off. Map: four sensor groups fanned "
                    "out to both channels; two symmetric channels (feed, "
                    "Thor, DriveOS and stack, command path); cross-check "
                    "between; actuators at right, OEM scope. "
                    "singlePointsOfFailure is derived from the map, "
                    "secondsWithoutASafeController from the authority "
                    "ledger; both 0."
                ),
                expert="Parked. Two symmetric channels, no shared element in the command path. Both counters 0.",
            ),
        ),
        dict(
            phase="selftest",
            dur=SELFTEST_MS,
            channels=["selftest", "selftest"],
            authority="none",
            automated=False,
            kph=0,
            label="Both computers boot and test themselves",
            description=L(
                novice=(
                    "The car is switched on. Both computers start up and "
                    "each one checks itself: its memory, its processor, "
                    "its connection to every sensor. This takes about "
                    "twenty seconds in our example, and the car does not "
                    "move while it happens. Notice that the count of "
                    "computers ready to drive is still zero. A computer "
                    "that is half-way through starting up is not one you "
                    "can hand a car to, so it does not count yet. That "
                    "rule matters later. It is the reason the second "
                    "computer has to be started now, at the kerb, and not "
                    "in a hurry on the motorway."
                ),
                plain=(
                    "Power on. Both Thor computers boot DriveOS and run "
                    "their self-tests, and the sensors come up. The twin "
                    "allows 20 seconds (illustrative). The vehicle stays "
                    "still. Safe controllers reads 0 of 2, because a "
                    "channel that has not finished verifying itself cannot "
                    "be trusted with authority. The counter of seconds "
                    "without a safe controller does not move either: it "
                    "counts only while the vehicle is driving itself."
                ),
                standard=(
                    "Power on. Both Thor computers boot DriveOS and run "
                    "their start-up diagnostics, and all four sensor groups "
                    "come up; 20 seconds here, an illustrative figure. A "
                    "channel in self-test is powered but not yet a safe "
                    "controller, so the count reads 0 of 2 and the vehicle "
                    "may not move. NVIDIA states that DriveOS 6.0 is "
                    "certified ASIL D conformant and counts more than "
                    "22,000 platform safety monitors; what the start-up "
                    "sequence checks and how long it takes are not "
                    "published. Keep the 20 seconds in mind. It is what a "
                    "second computer would cost if it were started only "
                    "after the first had failed, and at 90 km/h it is half "
                    "a kilometre."
                ),
                technical=(
                    "Ignition. Both channels boot DriveOS and run power-on "
                    "self-test; sensors up. 20 s (illustrative). State "
                    "selftest is not HOT: safeControllers 0, authority "
                    "none, automated false, so the unsafe-time ledger does "
                    "not accrue. The same 20 s is the cold-standby "
                    "counterfactual's exposure."
                ),
                expert="Dual boot and self-test, 20 s (illustrative). safeControllers 0; not automated.",
            ),
        ),
        dict(
            phase="ready",
            dur=5_000,
            channels=["standby", "standby"],
            authority="none",
            automated=False,
            kph=0,
            label="Two verified channels; nobody driving yet",
            description=L(
                novice=(
                    "Both computers have passed their checks. The small "
                    "block between the two lanes lights up: the computers "
                    "have started watching each other, each sending the "
                    "other a steady signal that says it is alive and "
                    "well. The count of computers ready to drive now "
                    "reads two. Only now is the car allowed to start "
                    "driving itself. If one computer had failed its "
                    "checks, the car would stay parked. A car that sets "
                    "off with one working computer has already used up "
                    "its spare before the journey begins."
                ),
                plain=(
                    "Both channels have passed self-test and are hot: "
                    "booted, verified and computing. The cross-check "
                    "between them is established. Safe controllers reads "
                    "2 of 2. In the twin's model this is the condition for "
                    "engaging automated driving: two verified channels, "
                    "not one. Nobody holds authority yet and the vehicle "
                    "is still stationary."
                ),
                standard=(
                    "Both channels have passed self-test and are computing; "
                    "the cross-check lights, each computer now watching "
                    "the other. Safe controllers reads 2 of 2. The twin "
                    "gates engagement on this: automated driving may "
                    "begin only with two verified channels, because a "
                    "vehicle that departs on one has no redundancy left "
                    "to spend. That gate is the twin's reading of what "
                    "redundant compute requires; NVIDIA does not publish "
                    "an engagement rule. Neither command path is lit. "
                    "Nobody is driving."
                ),
                technical=(
                    "Both channels HOT (standby), cross-monitoring up, "
                    "safeControllers 2, authority none. Engagement is "
                    "gated on safeControllers == 2 (twin's rule; "
                    "unpublished). Command paths dark."
                ),
                expert="Both channels hot, cross-check up. Engage gate: two safe controllers.",
            ),
        ),
        dict(
            phase="engage",
            dur=60_000,
            channels=["driving", "standby"],
            authority="a",
            automated=True,
            kph=CRUISE_KPH,
            label="Channel A takes authority; channel B shadows it",
            description=L(
                novice=(
                    "The car pulls away, driving itself. Computer A is in "
                    "charge: its wire to the steering and brakes lights "
                    "up, and the car does what A says. Computer B is not "
                    "idle. It reads the same cameras and radars and works "
                    "out, moment by moment, what it would do if it were "
                    "driving. Nobody uses its answers. Its wire to the "
                    "brakes stays dark. That may look like waste, and in "
                    "one sense it is: a whole computer doing work that is "
                    "thrown away. A counter at the bottom of the panel "
                    "adds up that unused work, because it is the price "
                    "paid for what happens later."
                ),
                plain=(
                    "Automated driving engages. Channel A holds authority: "
                    "its command path lights and the actuators follow it. "
                    "Channel B runs as a hot standby, taking the same "
                    "sensor inputs and computing its own trajectory, with "
                    "its command path dark. Over this minute the vehicle "
                    "accelerates to 90 km/h. The standby-compute counter "
                    "starts to climb: that is time one computer spends on "
                    "work nobody uses."
                ),
                standard=(
                    "Automated driving engages and the vehicle accelerates "
                    "to 90 km/h over an illustrative minute. Channel A "
                    "holds authority: its command path lights and the "
                    "actuators follow it. Channel B is a hot standby. It "
                    "receives the same sensor data and computes its own "
                    "trajectory every cycle, and its command path stays "
                    "dark. The authority ledger begins to fill in A's "
                    "column, and the standby-compute counter begins to "
                    "count B's unused work. That counter is the standing "
                    "cost of the design: a second computer, powered and "
                    "busy for the whole trip, whose output is discarded "
                    "unless something goes wrong. Which Thor drives and "
                    "what the other runs are not published by NVIDIA."
                ),
                technical=(
                    "Engage. A driving (authority a, command path A lit), "
                    "B standby shadowing on the same sensor inputs, path B "
                    "dark. 0 to 90 km/h in 60 s (illustrative). "
                    "authorityMsA and shadowMs accrue; safeControllers 2. "
                    "Role assignment between the two SoCs is unpublished."
                ),
                expert="A in authority, B hot shadow. shadowMs accrues. safeControllers 2.",
            ),
        ),
        dict(
            phase="cruise",
            dur=600_000,
            channels=["driving", "standby"],
            authority="a",
            automated=True,
            kph=CRUISE_KPH,
            label="Cruising at 90 km/h on A, with B computing unused",
            description=L(
                novice=(
                    "Ten minutes of ordinary motorway driving at 90 km/h. "
                    "Nothing in the picture changes: A drives, B follows "
                    "along silently, and the two keep checking on each "
                    "other. This is what almost every minute of the car's "
                    "life looks like. The counter of unused work passes "
                    "eleven minutes. Every sensor is lit, and it is worth "
                    "noticing that there are four kinds. A camera can be "
                    "dazzled by low sun and a radar cannot. A radar sees a "
                    "blurry picture and a laser scanner a sharp one. "
                    "Mixing kinds means that one bad condition does not "
                    "blind the car."
                ),
                plain=(
                    "Ten minutes at 90 km/h. Channel A drives and channel "
                    "B shadows it. All four sensor groups feed both "
                    "computers. Two controllers are safe, the ledger "
                    "shows 660 seconds of authority for A, and B has "
                    "computed for the same 660 seconds with nothing to "
                    "show for it. The speed matters for the next step: 90 "
                    "km/h is 25 metres every second."
                ),
                standard=(
                    "Ten minutes of cruise at 90 km/h, which is 25 metres "
                    "per second. The picture is steady: A in authority, B "
                    "shadowing, the cross-check live, all four sensor "
                    "groups feeding both channels. Safe controllers reads "
                    "2 of 2. By the end of this stretch A has held "
                    "authority for 660 seconds and B has computed for 660 "
                    "seconds unused. The sensor suite is redundant in a "
                    "different way from the compute. There are not two of "
                    "everything; there is one lidar in NVIDIA's October "
                    "2025 count (a September 2026 NVIDIA post says three). "
                    "There are three "
                    "kinds of long-range sensor, so the loss of any one "
                    "kind leaves two. NVIDIA calls the sensors diverse, "
                    "and the single-points-of-failure counter, computed "
                    "from the map, agrees that no one group is "
                    "indispensable."
                ),
                technical=(
                    "Cruise, 600 s at 90 km/h (25 m/s). A driving, B "
                    "shadow, cross-check live, all sensor groups active. "
                    "authorityMsA 660,000; shadowMs 660,000; "
                    "safeControllers 2. Sensor redundancy is by diversity "
                    "(three long-range modalities, one lidar), not "
                    "duplication."
                ),
                expert="600 s at 25 m/s. A drives, B shadows. Ledger: A 660 s, shadow 660 s.",
            ),
        ),
        dict(
            phase="fault",
            dur=HANDOVER_GAP_MS,
            channels=["faulted", "standby"],
            authority="held",
            automated=True,
            kph=CRUISE_KPH,
            label="Channel A faults at speed; the actuators hold",
            description=L(
                novice=(
                    "Computer A breaks. Its block is drawn with a dashed "
                    "red outline, its software goes dark, and its wire to "
                    "the brakes goes dark. This is a real failure: for a "
                    "moment no new instructions reach the steering at "
                    "all, and the count of computers ready to drive drops "
                    "from two to one. The steering and brakes do the one "
                    "sensible thing, which is to keep doing what they "
                    "were last told. That lasts 120 thousandths of a "
                    "second in our example, during which the car travels "
                    "three metres. Now look at the top counter. It still "
                    "reads zero, and here is why. It counts time when no "
                    "working, checked, up-to-date computer was aboard. "
                    "Computer B was aboard the whole time, already "
                    "running, already watching the same road. The car was "
                    "briefly without fresh orders. It was never without "
                    "someone fit to give them."
                ),
                plain=(
                    "At 90 km/h channel A's computer faults. It is drawn "
                    "dashed in red; its software and command path go "
                    "dark. No new commands reach the actuators, which hold "
                    "the last valid one. Channel B's cross-check sees A go "
                    "silent. This stretch lasts 120 ms (illustrative), "
                    "and at 25 m/s the vehicle covers 3.0 metres in it. "
                    "Safe controllers falls from 2 to 1. The hero counter "
                    "stays at zero because channel B was hot throughout: "
                    "verified, computing and ready. The gap in commands is "
                    "real and is shown on its own line."
                ),
                standard=(
                    "At 90 km/h the Thor computer in channel A faults. "
                    "The fault is drawn, not implied: thor-a is dashed in "
                    "the error colour, A's software and command path are "
                    "dark, A's column in the authority ledger stops "
                    "growing, and safe controllers falls from 2 to 1. For "
                    "120 ms nobody's new command is accepted. The "
                    "actuators hold the last valid one while B's "
                    "cross-check registers A's silence, and that time goes "
                    "into the ledger's held column. At 25 m/s it is "
                    "exactly 3.0 metres of road, inside the 200 ms the "
                    "twin's vehicle tolerates. Seconds without a safe "
                    "controller still reads zero, and the distinction is "
                    "the whole design: the vehicle was without fresh "
                    "commands for 120 ms, and at no instant without a "
                    "healthy, verified channel already computing the "
                    "drive. Run the same ledger with the second computer "
                    "kept off until needed and it reads 20 seconds, half a "
                    "kilometre. Every figure here is illustrative; NVIDIA "
                    "publishes no detection or handover time."
                ),
                technical=(
                    "SoC fault on channel A at 25 m/s. thor-a in "
                    "failedRegions; os-a and link-a dark; authority held "
                    "for 120 ms (actuators hold last valid command), 3.0 m "
                    "travelled, within the 200 ms budget. safeControllers "
                    "2 to 1. B remains HOT, so unsafe_ms adds 0; "
                    "cold-standby run of the same rows adds 20,000 ms, "
                    "single-computer run 47,120 ms. All timings "
                    "illustrative; arbitration unpublished."
                ),
                expert="A faults at 25 m/s. 120 ms command hold, 3.0 m. safeControllers 1. Unsafe time 0: B was hot.",
            ),
        ),
        dict(
            phase="handover",
            dur=2_000,
            channels=["faulted", "driving"],
            authority="b",
            automated=True,
            kph=CRUISE_KPH,
            label="Channel B's commands are accepted",
            description=L(
                novice=(
                    "Computer B is now driving. Its wire to the steering "
                    "and brakes lights up, and the car follows its "
                    "instructions. Because B had been working out the "
                    "drive all along, it does not have to wake up, look "
                    "around and catch up. It simply carries on from where "
                    "A stopped. The block between the lanes goes dark, "
                    "because there is nobody left for B to compare notes "
                    "with. That is the important change. The car has one "
                    "working computer and no spare. If B failed now, "
                    "nothing would be left. So B does not keep going as "
                    "if nothing had happened. It spends two seconds "
                    "deciding where to stop."
                ),
                plain=(
                    "Channel B takes authority. Its command path lights "
                    "and the actuators follow it. Since B was already "
                    "computing a trajectory, there is no catch-up. The "
                    "cross-check goes dark: B has no partner. Safe "
                    "controllers stays at 1, which means the redundancy "
                    "is spent. Over two seconds, still at 90 km/h, B "
                    "plans a stop. The hero counter remains zero."
                ),
                standard=(
                    "Channel B's commands are accepted and it holds "
                    "authority: link-b lights for the first time in the "
                    "drive. B needs no warm-up, having computed a "
                    "trajectory on every cycle since the ready step, which "
                    "is what the standby-compute counter was paying for. "
                    "The cross-check goes dark, since there is nothing "
                    "healthy on the other end. Safe controllers reads 1 "
                    "of 2 and will not rise again on this trip. One "
                    "controller is enough to drive and not enough to keep "
                    "driving: a second fault now would leave none. So "
                    "over these two seconds B selects a minimal-risk "
                    "manoeuvre. NVIDIA's safety report sets the goal: "
                    "after a failure a level 3 or 4 system must continue "
                    "to operate safely and reach a minimal-risk condition, "
                    "and that condition varies with the type and extent of "
                    "the failure. Choosing a stop on the shoulder for this "
                    "fault is the twin's reading. A Fierce Sensors report, "
                    "read only from a search excerpt, has NVIDIA's "
                    "automotive lead saying a redundant system steps in so "
                    "the vehicle can reach a safe stop."
                ),
                technical=(
                    "Authority to B; link-b lit; cross-check dark (no "
                    "peer). No warm-up: B was shadowing. safeControllers "
                    "1, redundancy margin 0, so policy is a minimal-risk "
                    "manoeuvre, not trip continuation (twin's reading). "
                    "2 s at 25 m/s. authorityMsB accrues; held column "
                    "frozen at 120."
                ),
                expert="B in authority, no peer. Margin 0, so plan the stop. Held frozen at 120 ms.",
            ),
        ),
        dict(
            phase="mrm",
            dur=45_000,
            channels=["faulted", "driving"],
            authority="b",
            automated=True,
            kph=0,
            cost=5,
            label="Minimal-risk manoeuvre: slow, pull over, stop",
            description=L(
                novice=(
                    "Computer B brings the car to a safe stop. It puts "
                    "the hazard lights on, slows down gently, moves "
                    "across to the hard shoulder and stops there. This "
                    "takes about 45 seconds in our example and is the "
                    "longest part of the story, on purpose. It is the "
                    "honest answer to what the second computer is for. It "
                    "is not there so the passenger never notices a "
                    "fault. The passenger will notice: the trip ends at "
                    "the roadside and another car has to be sent. It is "
                    "there so that the ending is a calm stop in a chosen "
                    "place, controlled by a working computer the whole "
                    "way down, and not a car coasting along with nobody "
                    "steering."
                ),
                plain=(
                    "Channel B performs the minimal-risk manoeuvre: "
                    "hazard lights, a gentle deceleration from 90 km/h, a "
                    "move to the shoulder, and a stop. The twin allows 45 "
                    "seconds, the longest stage in the trace. This is the "
                    "cost of the idea. Redundant compute does not let the "
                    "trip continue after a fault; it lets the vehicle "
                    "stop under control. B holds authority throughout and "
                    "the hero counter stays at zero."
                ),
                standard=(
                    "Channel B executes the minimal-risk manoeuvre: "
                    "hazard lights on, a steady deceleration from 90 "
                    "km/h, a lane change to the shoulder, and a stop, 45 "
                    "seconds and roughly 560 metres in this illustrative "
                    "version. It is the longest stage of the trace and "
                    "the honest cost of the design. Fail-operational does "
                    "not mean the fault goes unnoticed. It means the "
                    "vehicle remains controlled for as long as it takes "
                    "to stop being a hazard, and no longer than that "
                    "pretends to have a spare it has already spent. "
                    "Minimal-risk manoeuvre is the regulators' and "
                    "standards bodies' term for this controlled stop, and "
                    "NVIDIA's safety report calls where it ends a "
                    "minimal-risk condition. NVIDIA says its redundant "
                    "design supports fail-operational driving if a compute "
                    "component fails. Whether its software would stop as "
                    "here or carry on in a degraded mode, and how long "
                    "either takes, are not published. Every "
                    "millisecond of this stretch goes into B's column of "
                    "the ledger. Compare the DellPowerStore twin's "
                    "node-loss failover, where the surviving node keeps "
                    "serving indefinitely: an array can run without a "
                    "spare, and a driverless car at speed may not."
                ),
                technical=(
                    "MRM on channel B: 90 to 0 km/h in 45 s (illustrative; "
                    "about 560 m at constant deceleration), to the "
                    "shoulder. Unique max cycleCost. safeControllers 1 "
                    "throughout; authorityMsB accrues; unsafe time 0. "
                    "Fallback behaviour and timing are unpublished."
                ),
                expert="MRM on B, 45 s to standstill. Longest stage. Unsafe time 0.",
            ),
        ),
        dict(
            phase="stopped",
            dur=10_000,
            channels=["faulted", "driving"],
            authority="b",
            automated=False,
            kph=0,
            label="Stopped and secured on one computer",
            description=L(
                novice=(
                    "The car is stopped on the shoulder with its hazard "
                    "lights on and its parking brake applied. Computer B "
                    "is still running. It holds the brakes, keeps the "
                    "record of what happened, and calls for help. "
                    "Computer A stays dashed in red until someone repairs "
                    "it. Read the counters one last time. Seconds "
                    "without a working computer ready: zero, through a "
                    "real failure at motorway speed. Parts whose failure "
                    "alone would have left the car unable to drive: "
                    "zero. The two numbers that are not zero are the "
                    "honest ones: 120 thousandths of a second with no "
                    "fresh orders, and eleven minutes of a second "
                    "computer's work that nobody used. That is what the "
                    "spare cost, and this is what it bought."
                ),
                plain=(
                    "The vehicle is stationary and secured: the "
                    "minimal-risk condition. Channel B still holds "
                    "authority, keeping the brakes applied and the logs "
                    "intact. Channel A stays faulted. The ledger closes: "
                    "A drove for 660 s, B for 57 s, the actuators held "
                    "for 0.12 s, and nobody held authority for the 25 s "
                    "before departure, 742.12 s in all. Seconds without a "
                    "safe controller: 0. Single points of failure: 0."
                ),
                standard=(
                    "Minimal-risk condition: stationary on the shoulder, "
                    "brakes held, hazards on. Channel B keeps authority "
                    "and the record; channel A stays faulted, and the "
                    "vehicle will not re-engage automated driving with "
                    "one safe controller, by the same gate that let it "
                    "leave. The ledger closes exactly: 660.00 s under A, "
                    "57.00 s under B, 0.12 s held, 25.00 s with nobody "
                    "in authority before departure, 742.12 s elapsed. "
                    "Seconds without a safe controller is zero, and it "
                    "is zero because of the 660.12 s channel B spent "
                    "computing unused. Single points of failure is zero "
                    "by the map. Those are the twin's two claims. The "
                    "parts are NVIDIA's, the handover is modelled, and "
                    "the vehicle's own redundant brakes, steering and "
                    "power are the vehicle maker's work. For an "
                    "architecture that assumes any single element may "
                    "already have failed, compare the DellFortZero twin."
                ),
                technical=(
                    "Minimal-risk condition. B holds brakes and logs; A "
                    "faulted; re-engagement blocked (safeControllers 1). "
                    "Ledger: A 660,000 ms, B 57,000 ms, held 120 ms, "
                    "nobody 25,000 ms, sum 742,120 ms = elapsed. "
                    "secondsWithoutASafeController 0; "
                    "singlePointsOfFailure 0; shadowMs 660,120."
                ),
                expert="Secured on B. Ledger 660,000 + 57,000 + 120 + 25,000 = 742,120 ms. Both counters 0.",
            ),
        ),
    ]


def counterfactuals() -> list[Stat]:
    """The same ledger on two designs Hyperion is not, for comparison."""
    rows = _script()
    cold = unsafe_ms(rows, "cold")
    single = unsafe_ms(rows, "single")
    cold_m = gap_millimetres(CRUISE_KPH, cold) // 1000
    return [
        Stat(
            label="This design (second computer already running)",
            value=f"{unsafe_ms(rows, 'hot') / 1000:g} s without a safe controller",
        ),
        Stat(
            label="Second computer switched on only after the fault",
            value=f"{cold / 1000:g} s, about {cold_m} m at {CRUISE_KPH} km/h",
        ),
        Stat(
            label="One computer only",
            value=f"{single / 1000:g} s: the rest of the modelled drive",
        ),
    ]


def simulate() -> list[DriveState]:
    """The drive as pure data; every number is derived."""
    spof = count_single_points_of_failure(ANATOMY.regions)
    trace: list[DriveState] = []
    elapsed = 0
    ledger = {"a": 0, "b": 0, "held": 0, "none": 0}
    unsafe = 0
    shadow = 0
    gap_ms = 0
    gap_mm = 0
    seen: list[dict] = []
    for step, row in enumerate(_script()):
        channels = row["channels"]
        dur = row["dur"]
        elapsed += dur
        ledger[row["authority"]] += dur
        seen.append(row)
        unsafe = unsafe_ms(seen, "hot")
        if row["automated"]:
            shadow += dur * sum(1 for s in channels if s == "standby")
        if row["authority"] == "held":
            gap_ms += dur
            gap_mm += gap_millimetres(row["kph"], dur)
        trace.append(
            DriveState(
                step=step,
                phase=row["phase"],
                label=row["label"],
                description=row["description"],
                active_regions=regions_for(channels, row["authority"]),
                failed_regions=failed_for(channels),
                channel_states=channels,
                authority=row["authority"],
                automated=row["automated"],
                speed_kph=row["kph"],
                safe_controllers=count_safe(channels),
                elapsed_ms=elapsed,
                duration_ms=dur,
                authority_ms_a=ledger["a"],
                authority_ms_b=ledger["b"],
                authority_ms_held=ledger["held"],
                authority_ms_nobody=ledger["none"],
                seconds_without_a_safe_controller=unsafe / 1000,
                single_points_of_failure=spof,
                handover_gap_ms=gap_ms,
                handover_gap_metres=gap_mm / 1000,
                shadow_ms=shadow,
                cycle_cost=row.get("cost", 1),
            )
        )
    return trace
