"""The narrated tour of one PowerProtect DM5500 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
from the dark box, through a 24 TB licence that fills, the cache SSD that has
to come before the 25th terabyte (the signature beat), the moment one box has
three different sizes, the enclosures, and the uneven last licence step. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``).

Every claim the scripts make is one the engine or the anatomy already makes;
the trace index named in each beat is the step whose description says the
same thing. The numbers are read from ``app.capacity``.

Layers (region id -> layer):

    0  what is bought and counted: software, licence, Cloud Tier, backup
       drives, enclosures
    1  what no capacity figure counts: boot, cache and internal drives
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

from .capacity import (
    BASE,
    BASE_HDDS,
    BASE_USABLE_TB,
    CACHE_RULE_TB,
    CLOUD_PER_ACTIVE,
    DEFAULT_LICENCE_DAYS,
    DEFAULT_LICENCE_TB,
    ENCLOSURE_HDDS,
    ENCLOSURE_HDD_TB,
    FULL_HDDS,
    FULL_SERVER,
    LICENCE_STEP_TB,
    MAX_LICENCE_TB,
    MAX_USABLE_TB,
    SERVER_HDD_TB,
    Fitted,
    cache_tb,
    last_step_tb,
    raw_tb,
)
from .leveling import L
from .models import ApplianceAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "cache-before-the-25th-terabyte"

_COUNTED = 0
_UNCOUNTED = 1
_UNCOUNTED_KINDS = {"boot", "cache", "hostdrive"}

_RAW0, _RAW1 = raw_tb(BASE), raw_tb(FULL_SERVER)
_F1, _F3 = Fitted(FULL_HDDS, True, 1), Fitted(FULL_HDDS, True, 3)
_FULL, _ONE, _TWO, _TOP = MAX_USABLE_TB
_ENC_TB = ENCLOSURE_HDDS * ENCLOSURE_HDD_TB
_LAST = last_step_tb(MAX_LICENCE_TB)


def layer_map(anatomy: ApplianceAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_UNCOUNTED if r.kind in _UNCOUNTED_KINDS else _COUNTED)
        for r in anatomy.regions
    }


def build_tour(anatomy: ApplianceAnatomy) -> Tour:
    """The DM5500 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="how-big-is-it",
            title="How big is it?",
            script=L(
                novice=(
                    "This picture is one backup box, a Dell PowerProtect "
                    "DM5500. The row in the middle is its 24 drive slots. "
                    "Above them are the backup program, the licence and "
                    "storage in the cloud. Below are three extra boxes that "
                    "can be added later. Ask how big it is and you can get "
                    "three different answers: how much disk is inside, how "
                    "much of it Dell lets you use, and how much you have "
                    "paid for. This tour follows all three as the box grows "
                    "from its smallest size to its largest."
                ),
                standard=(
                    "A PowerProtect DM5500: Data Manager and the storage it "
                    "backs up to, in one 2U server of 24 slots, with room "
                    "for three enclosures. It has three capacities. Fitted is "
                    "the raw disk in it. Allowed is what Dell's table gives "
                    "that hardware. Licensed is what has been bought. The "
                    "tour follows all three from 24 to 256 terabytes."
                ),
                expert="DM5500: 24 bays, 0 to 3 enclosures. Track fitted, allowed, licensed from 24 to 256 TB.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_COUNTED,
            trace_cursor=0,
            duration_ms=27_000,
        ),
        TourStep(
            id="twelve-for-ninety-days",
            title="Twelve terabytes for ninety days",
            script=L(
                novice=(
                    "The box is switched on, and the backup program and its "
                    "storage start together. It arrives with permission to "
                    f"use {DEFAULT_LICENCE_TB} terabytes, and that runs out "
                    f"after {DEFAULT_LICENCE_DAYS} days. So the three answers "
                    f"on the first day are already different. There are "
                    f"{_RAW0} terabytes of disk for backups. Dell allows "
                    f"{BASE_USABLE_TB} of them on this build. And you may "
                    f"use {DEFAULT_LICENCE_TB}."
                ),
                standard=(
                    "First boot brings up the software and the storage as one "
                    f"system, with a default licence of {DEFAULT_LICENCE_TB} "
                    f"TB that is valid for {DEFAULT_LICENCE_DAYS} days. The "
                    f"three capacities on day one: {_RAW0} TB fitted, "
                    f"{BASE_USABLE_TB} allowed, {DEFAULT_LICENCE_TB} licensed."
                ),
                expert=f"Day one: {_RAW0} fitted, {BASE_USABLE_TB} allowed, {DEFAULT_LICENCE_TB} licensed ({DEFAULT_LICENCE_DAYS} days).",
            ),
            camera=frame("data-manager", "licence", "customer-base"),
            region_ids=["data-manager", "licence", "customer-base"],
            layer_reveal=_COUNTED,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="full-at-a-quarter",
            title="Full, with ninety-six terabytes of disk inside",
            script=L(
                novice=(
                    f"The licence was raised to {BASE_USABLE_TB} terabytes, "
                    "the most this build may use, and backups have now "
                    f"filled it. There are {BASE_HDDS} backup drives of "
                    f"{SERVER_HDD_TB} terabytes in there, {_RAW0} in all, so "
                    "it looks odd that the box is full. A bigger licence "
                    "will not help, because Dell does not allow more on "
                    "these drives. Something has to go into the box. Before "
                    "the next step, guess what goes in first."
                ),
                standard=(
                    f"Stored, licensed and allowed have met at "
                    f"{BASE_USABLE_TB} TB, on {_RAW0} TB of customer drives. "
                    "The next licence step exists but this hardware does not "
                    "allow it. Growth now needs parts, and the order of the "
                    "parts matters."
                ),
                expert=f"{BASE_USABLE_TB} of {BASE_USABLE_TB} TB used on {_RAW0} raw. Licence alone cannot help.",
            ),
            camera=frame("customer-base", "licence"),
            region_ids=["customer-base", "licence"],
            layer_reveal=_COUNTED,
            trace_cursor=3,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        f"The site needs more than {BASE_USABLE_TB} terabytes. "
                        "What has to be in the box before the twenty-fifth "
                        "one can be used?"
                    ),
                    standard=(
                        f"What does Dell require before this appliance may "
                        f"pass {CACHE_RULE_TB} TB?"
                    ),
                    expert=f"Gate above {CACHE_RULE_TB} TB?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice="A fast drive in slot 3 that adds no backup space at all",
                        standard="A 3.84 TB cache SSD in slot 3, which adds no capacity",
                        expert="Slot 3 cache SSD",
                    )),
                    TourChoice(text=L(
                        novice="Enough extra hard drives, since the space is what ran out",
                        standard="Ten more 12 TB hard drives, and nothing else",
                        expert="+10 HDDs only",
                    )),
                    TourChoice(text=L(
                        novice="Only a bigger licence, because the disk is already there",
                        standard="A larger licence: 96 TB of drives is already fitted",
                        expert="Licence only",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The fast drive holds the appliance's notes on where "
                        "every piece of every backup is. More backups mean "
                        "more notes, and Dell sets the line at "
                        f"{CACHE_RULE_TB} terabytes. The ten hard drives are "
                        "needed as well, but they do not count until that "
                        "drive is in."
                    ),
                    standard=(
                        "The cache holds protection-storage metadata. Dell's "
                        "installation guide requires the second SSD above "
                        f"{CACHE_RULE_TB} TB usable. The ten drives are needed "
                        "too, but without slot 3 they leave the allowance "
                        "where it was."
                    ),
                    expert=f"Metadata cache must grow first; HDDs without slot 3 leave the allowance at {CACHE_RULE_TB} TB.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The 25th terabyte waits for a drive that holds none of it",
            script=L(
                novice=(
                    "The first thing to go in is this: one fast drive, in "
                    "slot 3. Look at the three numbers when it arrives. None "
                    "of them moves. It holds no backups. What it holds is "
                    "the appliance's notes on where every piece of every "
                    "backup is kept, and those notes grow as the backups do. "
                    "Dell's guide says that above "
                    f"{CACHE_RULE_TB} terabytes the appliance must have this "
                    "drive. So the twenty-fifth terabyte depends on a part "
                    "that adds no terabytes. Fit the hard drives without it, "
                    f"and the appliance may still use only {CACHE_RULE_TB}. "
                    "There is a button beside the trace that shows exactly "
                    "that."
                ),
                standard=(
                    "A 3.84 TB SSD goes into slot 3, beside the 1.92 TB one "
                    "in slot 2. Both cache metadata, the index of where "
                    "backup data sits. Fitted stays at "
                    f"{_RAW0} TB, allowed at {BASE_USABLE_TB}, licensed at "
                    f"{BASE_USABLE_TB}: nothing moved. But Dell's installation "
                    f"guide requires this drive above {CACHE_RULE_TB} TB "
                    "usable, so every terabyte from the 25th on waits for it. "
                    "The other scenario fits the hard drives first and shows "
                    "them idle."
                ),
                expert=(
                    f"Slot 3: 3.84 TB metadata cache, required above "
                    f"{CACHE_RULE_TB} TB. {_RAW0}/{BASE_USABLE_TB}/"
                    f"{BASE_USABLE_TB}: unchanged, and everything after "
                    "depends on it."
                ),
            ),
            camera=frame("cache-slot-2", "cache-slot-3", pad=7.0),
            region_ids=["cache-slot-3", "cache-slot-2"],
            layer_reveal=_UNCOUNTED,
            trace_cursor=4,
            duration_ms=36_000,
        ),
        TourStep(
            id="three-sizes-on-one-day",
            title="Three sizes on one day",
            script=L(
                novice=(
                    "Now the ten hard drives go in, and every slot is full. "
                    f"The disk adds up to {_RAW1} terabytes. Dell allows "
                    f"{_FULL}. The licence still says {BASE_USABLE_TB}. Same "
                    "box, same day, three sizes. If a supplier quotes the "
                    "first number and you have paid for the last, you have "
                    "about a ninth of what you expected. Dell's pages do not "
                    f"explain how {_RAW1} turns into {_FULL}, so this twin "
                    "does not guess."
                ),
                standard=(
                    f"Ten more drives fill the server: {FULL_HDDS} x "
                    f"{SERVER_HDD_TB} = {_RAW1} TB fitted, {_FULL} TB "
                    f"allowed, {BASE_USABLE_TB} TB licensed. Only the "
                    "smallest can be used today. Licences then climb in "
                    f"{LICENCE_STEP_TB} TB steps to {_FULL} without opening "
                    "the box. No page read explains the step from fitted to "
                    "allowed."
                ),
                expert=f"{_RAW1} fitted, {_FULL} allowed, {BASE_USABLE_TB} licensed. Rungs of {LICENCE_STEP_TB} close the last gap.",
            ),
            camera=frame("customer-expansion", "customer-base", "licence"),
            region_ids=["customer-expansion", "customer-base", "licence"],
            layer_reveal=_UNCOUNTED,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-full-enclosure-or-none",
            title="A full enclosure or none",
            script=L(
                novice=(
                    f"The licence climbed to {_FULL} terabytes and the server "
                    "has no slots left, so a second box goes underneath. It "
                    f"comes with {ENCLOSURE_HDDS} hard drives already in it. "
                    f"That is {_ENC_TB} terabytes of disk, and Dell allows "
                    f"{_ONE - _FULL} more to be used, {_ONE} in all. Every "
                    "place in the new box is taken by a hard drive, so no "
                    "fast drives arrive with it. The two in the server now "
                    "have more to keep track of."
                ),
                standard=(
                    f"Past {_FULL} TB the appliance grows by enclosures: "
                    f"{ENCLOSURE_HDDS} x {ENCLOSURE_HDD_TB} TB drives, shipped "
                    f"full, only on a full server. The first takes fitted to "
                    f"{raw_tb(_F1)} TB and allowed to {_ONE}. It has no bay "
                    f"for an SSD, so the {cache_tb(FULL_SERVER):.2f} TB of "
                    "cache in the server covers everything from here on."
                ),
                expert=f"Enc 1: {raw_tb(_F1)} fitted, {_ONE} allowed; cache stays {cache_tb(FULL_SERVER):.2f} TB.",
            ),
            camera=whole_map(anatomy),
            region_ids=["enclosure-1", "licence"],
            layer_reveal=_UNCOUNTED,
            trace_cursor=7,
            duration_ms=27_000,
        ),
        TourStep(
            id="a-last-step-of-sixteen",
            title="A last step of sixteen",
            script=L(
                novice=(
                    "The third and last box is on. Licences have been sold "
                    f"in twelves the whole way: 204, 216, 228, 240. The next "
                    f"should be 252, and it does not exist. The last one is "
                    f"{_TOP}, a step of {_LAST}. The reason is in the "
                    f"arithmetic. Dell's top size is {_TOP}, and no number of "
                    f"twelves adds up to {_TOP}, so one step had to be "
                    "different."
                ),
                standard=(
                    f"The third enclosure raises the allowance to {_TOP} TB. "
                    f"Licences go 204, 216, 228, 240 and then {_TOP}: a step "
                    f"of {_LAST}. Dell sells {LICENCE_STEP_TB} TB increments "
                    f"to a maximum of {_TOP}, and {_TOP} is not a multiple of "
                    f"{LICENCE_STEP_TB}, so one step has to be uneven."
                ),
                expert=f"240 -> {_TOP}: +{_LAST}, because {_TOP} mod {LICENCE_STEP_TB} is {_TOP % LICENCE_STEP_TB}.",
            ),
            camera=frame("enclosure-3", "licence"),
            region_ids=["enclosure-3", "licence"],
            layer_reveal=_UNCOUNTED,
            trace_cursor=9,
            duration_ms=25_000,
        ),
        TourStep(
            id="the-largest-it-gets",
            title="The largest it gets",
            script=L(
                novice=(
                    f"That is the whole range. {raw_tb(_F3)} terabytes of "
                    f"disk, and {_TOP} of them usable and paid for. Old "
                    f"copies can go out to the cloud, up to "
                    f"{CLOUD_PER_ACTIVE * _TOP} more. All the way up, the "
                    "licence never got ahead of the hardware and the space "
                    "never got ahead of the fast drives: both counters read "
                    "zero on every step. Next time someone says how big a "
                    "backup box is, ask which of the three they mean."
                ),
                standard=(
                    f"{raw_tb(_F3)} TB fitted, {_TOP} allowed, {_TOP} "
                    f"licensed, with a Cloud Tier of up to "
                    f"{CLOUD_PER_ACTIVE * _TOP} TB beside it. Licensed never "
                    "passed allowed, and capacity never passed what the "
                    "cache covers. A quoted terabyte means little until you "
                    "know which of the three it is."
                ),
                expert=f"{raw_tb(_F3)}/{_TOP}/{_TOP}, cloud {CLOUD_PER_ACTIVE * _TOP}. Both guards 0 throughout.",
            ),
            camera=whole_map(anatomy),
            region_ids=[r.id for r in anatomy.regions],
            layer_reveal=_COUNTED,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="dm5500-tour",
        title="Three capacities in one backup box",
        intro=L(
            novice=(
                "A guided walk through one backup appliance as it grows from "
                "its smallest size to its largest, and the small drive that "
                "has to go in before any of the growth counts. Watch, or "
                "pause and click anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from a 24 TB DM5500 to a 256 TB one, "
                "following what is fitted, what Dell allows and what is "
                "licensed. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated DM5500 growth path, 24 to 256 TB. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ApplianceAnatomy) -> TourResponse:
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
