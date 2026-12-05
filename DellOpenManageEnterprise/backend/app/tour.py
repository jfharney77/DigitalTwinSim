"""The narrated tour of OpenManage Enterprise — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on the whole map, go down from the console to the fleet it manages,
follow one firmware baseline from declaration to proof, and come back out.
The frontend player owns the clock; nothing here knows about time, IO or the
web (AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``drift-closed-at-the-window``: the second wave of
planned reboots applies the last staged updates, the firmware on every
server matches the baseline, and no host has restarted outside the window.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ConsoleAnatomy`` is unchanged:

    0  the management side: catalogs, the console and its services
    1  the fleet: iDRACs, hosts, groups and the workloads they carry
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ConsoleAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "drift-closed-at-the-window"

_MANAGEMENT = 0
_FLEET = 1

_MANAGEMENT_KINDS = {"catalog", "console", "inventory", "baseline", "report", "jobs", "config"}
_SERVICES = ["inventory-svc", "baseline-svc", "report-svc", "jobs-svc", "config-svc"]
_IDRACS = [f"idrac-{d}" for d in ("web-1", "web-2", "db-1", "db-2", "virt-1", "virt-2")]
_HOSTS = [i.replace("idrac-", "host-") for i in _IDRACS]
_GROUPS = ["group-web", "group-db", "group-virt"]
_WORKLOADS = ["workload-web", "workload-db", "workload-virt"]
_DRIFTED = [f"idrac-{d}" for d in ("web-1", "web-2", "db-1", "db-2")]


def layer_map(anatomy: ConsoleAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_MANAGEMENT if r.kind in _MANAGEMENT_KINDS else _FLEET)
        for r in anatomy.regions
    }


def build_tour(anatomy: ConsoleAnatomy) -> Tour:
    """The OpenManage Enterprise tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-console-many-servers",
            title="One console over a fleet",
            script=L(
                novice=(
                    "This map shows six server computers and the program "
                    "that will manage them. The servers are the six boxes "
                    "in the lower half, in three pairs. Each has a smaller "
                    "box on top of it: a built-in management computer that "
                    "Dell calls iDRAC. At the very bottom are the jobs the "
                    "servers do: a website, a database, virtual machines. "
                    "Near the top is one long band. That is OpenManage "
                    "Enterprise, the management program. Notice that it "
                    "reaches across all three pairs, and that the servers' "
                    "real work sits at the opposite end of the map from it. "
                    "At this moment the program knows nothing about the "
                    "servers, and they are working anyway."
                ),
                standard=(
                    "OpenManage Enterprise and a small fleet on one map. "
                    "Six PowerEdge servers in three groups of two, each "
                    "host under its own iDRAC, the management controller "
                    "on its motherboard. The band near the top is the "
                    "console, a virtual appliance, and it is the only "
                    "shape that spans every group. Its services hang "
                    "beneath it; the catalogs sit above. The workloads are "
                    "at the bottom, on the far side of the servers from "
                    "everything that manages them. Nothing is managed yet, "
                    "and all six are serving."
                ),
                expert=(
                    "Console band over 3 groups x 2 hosts, iDRAC above each "
                    "host, workloads below. Unmanaged; 6/6 serving."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_MANAGEMENT,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="discover-and-inventory",
            title="What is installed, as the console was told",
            script=L(
                novice=(
                    "The program has now found all six servers and asked "
                    "each one what it has installed. See where the lit "
                    "lines go: from the program down to the small "
                    "management boxes, and no further. It never talks to "
                    "the website or the database. Each management box "
                    "answers with a list of version numbers, and the "
                    "program keeps a copy. Remember that it is a copy. If "
                    "a server changes later, the copy stays as it was "
                    "until the program asks again. Nothing has been "
                    "judged yet; there is only a list."
                ),
                standard=(
                    "Discovery has onboarded six iDRACs and an inventory "
                    "job has read each server's firmware versions. The "
                    "management network ends at the iDRACs: the console "
                    "reaches a host only through its controller. What the "
                    "console holds is a stored snapshot. Dell's knowledge "
                    "base says it does not poll devices for firmware "
                    "changes between inventory tasks. There is no baseline "
                    "yet, so no server can be called out of date."
                ),
                expert=(
                    "6 iDRACs onboarded, inventory stored. Snapshot, not a "
                    "poll. No baseline, so no drift number."
                ),
            ),
            camera=frame("console", *_SERVICES, *_IDRACS),
            region_ids=["console", "inventory-svc", *_IDRACS],
            layer_reveal=_FLEET,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="declare-the-baseline",
            title="One declaration for three groups",
            script=L(
                novice=(
                    "Here is the idea everything else depends on. The "
                    "administrator picks a list of firmware versions, "
                    "called a catalog. They choose their own tested list "
                    "over the one Dell updates online, so that it changes "
                    "only when they change it. Then they tie that list to "
                    "the three groups of servers. The result is called a "
                    "baseline: one statement of what all six servers "
                    "should be running. Nothing is sent to any server. But "
                    "the question has changed from checking six machines "
                    "one by one to asking one thing: which of them differ "
                    "from what we declared?"
                ),
                standard=(
                    "A catalog is chosen, a custom repository built with "
                    "Dell Repository Manager and held on a network share, "
                    "so the desired versions move only when the team moves "
                    "them. A baseline then binds that catalog to the three "
                    "groups. It is desired state for the fleet, declared "
                    "once, and creating it writes nothing to a server. "
                    "With an inventory and a baseline both in hand, drift "
                    "is now a computable number: four of six servers."
                ),
                expert=(
                    "Network Path catalog (DRM) x 3 groups = baseline. No "
                    "writes. Drift computable: 4 of 6."
                ),
            ),
            camera=frame("catalog-custom", "console", "baseline-svc", *_GROUPS),
            region_ids=["catalog-custom", "console", "baseline-svc", *_GROUPS],
            layer_reveal=_FLEET,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="report-finds-drift",
            title="The report, before anything is touched",
            script=L(
                novice=(
                    "The program compares its copy of what each server "
                    "runs with the baseline, and produces a report. Four "
                    "servers are behind, on eight parts in total, and the "
                    "report names each part and says whether installing "
                    "the update will need a restart. The two "
                    "virtualization servers match already. Look at the "
                    "lower half of the map: nothing there is lit. The "
                    "report was worked out entirely inside the program. "
                    "Up to and including this moment, not one thing has "
                    "been changed on any server."
                ),
                standard=(
                    "Check Compliance compares the stored inventory with "
                    "the baseline. The report lists each drifted component "
                    "with its current version, the baseline version, a "
                    "status and a Reboot Required value. Four servers are "
                    "behind on eight components; the virtualization pair "
                    "reads OK. No iDRAC is lit, because the comparison "
                    "runs on data the console already holds. Nothing is "
                    "written to a server before this report exists."
                ),
                expert=(
                    "Check Compliance on stored inventory: 4 devices, 8 "
                    "components. No device contact; zero writes so far."
                ),
            ),
            camera=frame("console", *_SERVICES),
            region_ids=["console", "inventory-svc", "baseline-svc", "report-svc"],
            layer_reveal=_FLEET,
            trace_cursor=5,
            duration_ms=22_000,
        ),
        TourStep(
            id="staged-not-applied",
            title="Delivered, and waiting",
            script=L(
                novice=(
                    "The administrator tells the program to fix the four "
                    "servers, and makes one careful choice: stage the "
                    "updates. The update files travel to each server's "
                    "management box and wait there. The green dots mark "
                    "the ones holding updates. Nothing is installed and "
                    "no server restarts. One exception proves the rule: "
                    "the management box on the first database server "
                    "updates itself straight away, because doing that "
                    "does not disturb the server it sits on. Had the "
                    "administrator chosen the other option, servers would "
                    "be restarting now, in the middle of the working day."
                ),
                standard=(
                    "Make Compliant, with Stage for next server reboot. "
                    "Eight packages go to the four iDRACs the report "
                    "named. Seven wait in the job queues until the host "
                    "next restarts. The eighth is iDRAC firmware for "
                    "db-1, which needs no host reboot: the controller "
                    "applies it and restarts itself while the database "
                    "keeps running. All six hosts are serving. The "
                    "compliant pair received nothing. Staging is what "
                    "keeps unplanned reboots at zero."
                ),
                expert=(
                    "Stage for next server reboot: 8 packages, 7 queued, "
                    "db-1 iDRAC applied in place. 0 host reboots."
                ),
            ),
            camera=frame("console", "report-svc", "jobs-svc", *_IDRACS, *_HOSTS),
            region_ids=["console", "report-svc", "jobs-svc", *_DRIFTED],
            layer_reveal=_FLEET,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-reboot-is-the-cost",
            title="The cost: a server that is off",
            script=L(
                novice=(
                    "Night has come, and with it the agreed time when "
                    "servers may be taken down. The first web server and "
                    "the first database server restart. They are drawn in "
                    "amber with a broken outline because, for about half "
                    "an hour, they do nothing useful. As each one starts "
                    "up it installs the updates that were waiting. This "
                    "is the price, and no management program takes it "
                    "away. What good planning buys is the timing, and the "
                    "fact that each pair still has one server working, so "
                    "the website and the database stay up."
                ),
                standard=(
                    "The maintenance window opens and the first wave "
                    "reboots: one server from each drifted pair. Each "
                    "applies its staged updates at start-up and is out of "
                    "service for roughly 26 minutes. This is the longest "
                    "stage of the trace and the honest cost of the whole "
                    "method: a baseline does not remove the reboot, it "
                    "moves it to a time the operator chose. Every group "
                    "still has a server up. The minutes and the rolling "
                    "order are illustrative."
                ),
                expert=(
                    "Wave 1: web-1, db-1 down ~26 min each, staged jobs "
                    "applied at boot. Longest stage. 4/6 serving."
                ),
            ),
            camera=frame("jobs-svc", *_IDRACS, *_HOSTS, *_GROUPS, *_WORKLOADS),
            region_ids=["jobs-svc", "idrac-web-1", "host-web-1", "idrac-db-1", "host-db-1", *_WORKLOADS],
            layer_reveal=_FLEET,
            trace_cursor=7,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The second group of servers is about to restart and "
                        "install the last waiting updates. After that, every "
                        "one of the six servers really will be running the "
                        "versions the baseline asks for. At that moment, how "
                        "many servers will the console say are out of line "
                        "with the baseline?"
                    ),
                    standard=(
                        "The second wave is about to reboot and apply the last "
                        "staged updates, after which the firmware on all six "
                        "servers matches the baseline. What will the console's "
                        "own count of servers out of baseline read at that "
                        "moment?"
                    ),
                    expert=(
                        "After the second wave applies the last staged "
                        "updates, what does the console's out-of-baseline "
                        "count read?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "None. The update jobs have finished and the "
                            "servers have restarted, so the console knows that "
                            "every server now matches."
                        ),
                        standard=(
                            "It reads 0: the jobs finished and the servers "
                            "rebooted, so the console knows they match."
                        ),
                        expert=(
                            "0: the jobs completed."
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Two. The console already counted the first group "
                            "as fixed when those servers restarted, so only "
                            "the second group is left."
                        ),
                        standard=(
                            "It reads 2: the first wave was counted as fixed "
                            "when it rebooted, and only the second wave "
                            "remains."
                        ),
                        expert=(
                            "2: first wave already cleared."
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Four, the same as before. The console is "
                            "comparing the baseline with a record of the "
                            "servers that it took before any of them "
                            "restarted."
                        ),
                        standard=(
                            "It still reads 4, because the console's inventory "
                            "predates the reboots."
                        ),
                        expert=(
                            "Still reads 4: stale inventory."
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The firmware on all six servers now matches the "
                        "baseline, after four planned restarts and no "
                        "unplanned ones. The console's count still says four, "
                        "and that is how it should behave. Its number comes "
                        "from comparing its last inventory with the baseline, "
                        "and that inventory was taken before the change. A "
                        "finished job is a claim and not a measurement, which "
                        "is why the next step takes a fresh inventory."
                    ),
                    standard=(
                        "The drift is closed on the servers themselves, with "
                        "four planned reboots and zero unplanned. The "
                        "console's count still reads 4, and it should: its "
                        "number is its last inventory compared with the "
                        "baseline, and that inventory predates the change. A "
                        "finished job is a claim, not a reading."
                    ),
                    expert=(
                        "Drift is closed on the servers; the console still "
                        "reads 4 because its number is last inventory against "
                        "baseline. A finished job is a claim."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Drift closed at the window",
            script=L(
                novice=(
                    "The first two servers are back at work, and now "
                    "their partners restart and install their updates. "
                    "When they return, every one of the six servers runs "
                    "exactly what the baseline asked for. The gap is "
                    "closed. It took four restarts, all of them planned, "
                    "all inside the window, and never both servers of a "
                    "pair at once. The count of restarts nobody planned is "
                    "still zero. One thing is left. The management "
                    "program still believes four servers are behind, "
                    "because it has not looked since before the work "
                    "began."
                ),
                standard=(
                    "The second wave reboots while the first carries the "
                    "load, and the last three staged updates apply. The "
                    "firmware on all six servers now matches the "
                    "baseline: the drift closed at the window and nowhere "
                    "else, with four planned reboots and zero unplanned. "
                    "The console's own count still reads four, and it "
                    "should. Its number is inventory compared with "
                    "baseline, and its inventory predates the change. A "
                    "finished job is a claim, not a reading."
                ),
                expert=(
                    "Wave 2 done. Installed = baseline on 6/6; 4 planned "
                    "reboots, 0 unplanned. Console still shows 4: "
                    "inventory is stale."
                ),
            ),
            camera=frame("console", *_SERVICES, *_IDRACS, *_HOSTS, *_GROUPS, *_WORKLOADS),
            region_ids=[
                "console", "jobs-svc", "idrac-web-2", "host-web-2",
                "idrac-db-2", "host-db-2", *_WORKLOADS,
            ],
            layer_reveal=_FLEET,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        TourStep(
            id="verify-do-not-assume",
            title="Read the servers again",
            script=L(
                novice=(
                    "So the program asks all six servers again what they "
                    "have installed, and replaces its old copy with the "
                    "fresh answers. Only now does its count of servers "
                    "that are behind fall to zero. This step matters more "
                    "than it looks. An update that reports success has "
                    "told you it ran, not what the server runs now. "
                    "Dell's own support pages describe times when servers "
                    "did something other than what the screen promised, "
                    "including a case in January 2026 where an update "
                    "marked as needing no restart restarted servers. The "
                    "safe habit is to look again afterwards."
                ),
                standard=(
                    "A fresh inventory reads all six iDRACs, and "
                    "devicesOutOfBaseline falls from four to zero on this "
                    "step and no earlier. For staged updates Dell's guide "
                    "leaves this to the operator: wait for the update to "
                    "finish on the device, collect inventory, then check "
                    "compliance. Verify after, do not assume. Dell KB "
                    "000412381 and KB 000270340 both describe cases where "
                    "what the console showed and what servers did came "
                    "apart."
                ),
                expert=(
                    "Re-inventory: console drift 4 -> 0. Manual after "
                    "staged updates. Cf. KB 000412381, 000270340."
                ),
            ),
            camera=frame("console", *_SERVICES, *_IDRACS),
            region_ids=["console", "inventory-svc", *_IDRACS],
            layer_reveal=_FLEET,
            trace_cursor=9,
            duration_ms=24_000,
        ),
        TourStep(
            id="compliant-and-still-declared",
            title="Compliant, on evidence",
            script=L(
                novice=(
                    "The program compares its fresh readings with the "
                    "baseline one more time, and reports that the whole "
                    "fleet matches. That word now rests on a reading "
                    "taken after the work, not on a hope. In total: one "
                    "declaration, one report, eight update files, four "
                    "planned restarts and no unplanned ones, while the "
                    "website, the database and the virtual machines "
                    "stayed available. The baseline stays in place. When "
                    "a new server arrives or the list of versions is "
                    "revised, the same check will show the difference. "
                    "The servers, versions and times in this tour are "
                    "illustrative."
                ),
                standard=(
                    "Check Compliance on the fresh inventory reports the "
                    "baseline compliant. Totals: eight packages, four "
                    "planned reboots, zero unplanned, about 95 "
                    "server-minutes of planned downtime, and no group "
                    "ever fully down. The console managed all of it "
                    "through the iDRACs and was never in the servers' "
                    "data path. The baseline persists, so the next "
                    "catalog revision or new server shows up as drift at "
                    "the next check. Fleet, versions and timings are "
                    "illustrative."
                ),
                expert=(
                    "Compliant on current inventory. 8 packages, 4 planned "
                    "reboots, 0 unplanned. Baseline persists."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["console", "baseline-svc", "report-svc", *_GROUPS, *_WORKLOADS],
            layer_reveal=_MANAGEMENT,
            trace_cursor=10,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="openmanage-enterprise-tour",
        title="A fleet managed against a baseline",
        intro=L(
            novice=(
                "A guided walk through the life of one firmware baseline "
                "on six servers, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one firmware baseline's life on "
                "OpenManage Enterprise. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated baseline-lifecycle walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ConsoleAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
