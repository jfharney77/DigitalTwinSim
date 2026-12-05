"""The narrated tour of the Dell PERC H975i — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one burst of writes through a power cut, pin the trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``acknowledged-means-kept``: the server is dark, the
controller is running on its energy pack alone, and the save has just
completed, so every write the host was told is done is either on the drives
or in flash. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ControllerAnatomy`` is unchanged. The peel goes inward, the way
the power cut does:

    0  outside the controller: the server, the link, the backplane, the drives
    1  the RAID-on-chip
    2  what keeps the promise: cache, flash, energy pack
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ControllerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "acknowledged-means-kept"

_OUTSIDE = 0
_CHIP = 1
_KEEPERS = 2

_DRIVES = ["drive-1", "drive-2", "drive-3", "drive-4"]
_CONTROLLER = ["cache", "flash", "roc", "energy-pack"]


def layer_map(anatomy: ControllerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cache", "flash", "energy"}:
            layers[region.id] = _KEEPERS
        elif region.kind == "roc":
            layers[region.id] = _CHIP
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "perc-4e-dc-bbu": ("roc", "cache", "energy-pack"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="perc-4e-dc-bbu",
            url="/photos/perc-4e-dc-bbu-1600.webp",
            caption="A Dell PERC 4e/DC from 2004, a distant ancestor of PERC 13 and not the card this twin models. The cache memory sits on the daughterboard across the top, with a battery backup unit to hold it through a power cut; current PERCs save the cache to flash on stored energy instead.",
            credit="© Raimond Spekking / CC BY-SA 4.0 (via Wikimedia Commons) · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: ControllerAnatomy) -> Tour:
    """The controller tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="between-the-host-and-the-drives",
            title="Between the host and the drives",
            script=L(
                novice=(
                    "This is a map of a RAID controller, a card inside a "
                    "server that stands between the computer and its "
                    "drives. The server is on the left and four drives are "
                    "on the right. When the computer saves something, the "
                    "data travels along the middle row from left to right. "
                    "The dashed outline in the centre is the controller "
                    "itself, a Dell PERC H975i. Inside it are four blocks. "
                    "The long one on the middle row is its processor. "
                    "Above that is its memory, called the cache, and "
                    "beside the cache a flash chip. Below is a small store "
                    "of energy called the energy pack. Those last three "
                    "are what this tour is about. The server has just been "
                    "switched on, the energy pack is empty, and the "
                    "counter of acknowledged writes lost reads zero."
                ),
                standard=(
                    "The Dell PERC H975i, drawn as a block diagram. A "
                    "write travels along the middle row: host, PCIe link, "
                    "RAID-on-chip, backplane, drives. Inside the "
                    "controller's outline and off that row are the three "
                    "blocks the tour is about: the cache above the chip, "
                    "the flash beside the cache, and the energy pack, a "
                    "supercapacitor, below. The server's power and iDRAC "
                    "are outside the outline. The server has just powered "
                    "on, the pack is empty, and the controller is in "
                    "write-through. Acknowledged writes lost: zero."
                ),
                expert=(
                    "H975i block map. Data path on the middle row; cache, "
                    "flash, pack inside the outline. Cold boot, pack 0 J."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="no-promise-without-the-energy",
            photo_id="perc-4e-dc-bbu",
            title="No promise without the energy",
            script=L(
                novice=(
                    "The controller has a fast way of working, in which it "
                    "tells the computer 'done' while the data is still "
                    "only in the controller's memory. It is not using it "
                    "yet. The energy pack, lit at the bottom, is still "
                    "filling, and until it holds enough to rescue the "
                    "memory in a power cut, the controller works the slow "
                    "way: it sends each piece of data to the drives first "
                    "and answers afterwards. Nobody set it to do that. It "
                    "decides for itself, and Dell's guide says so. The "
                    "wait is short, because a supercapacitor fills in "
                    "minutes. This is the step the twin lingers on "
                    "longest, because the wait is the price of the "
                    "promise. In the twin's made-up but plausible numbers, "
                    "the pack holds 365 joules and needs 384."
                ),
                standard=(
                    "The pack is charging and the controller is in "
                    "write-through, acknowledging only after the drives "
                    "have the data. Dell's guide states the rule: "
                    "write-back is used when the energy pack is present "
                    "and in good condition, and virtual disks move to "
                    "write-through while it is below its charge "
                    "threshold. In the twin a full save needs 307 J, "
                    "write-back is armed above 384 J, and the pack is at "
                    "365 J (illustrative). Dell says a supercapacitor "
                    "typically recharges within a few minutes. This is "
                    "the trace's longest dwell: the wait is the cost."
                ),
                expert=(
                    "Pack 365 J < 384 J threshold: write-through. Max "
                    "dwell. Joules illustrative."
                ),
            ),
            camera=frame("cache", "flash", "roc", "energy-pack"),
            region_ids=["roc", "energy-pack"],
            layer_reveal=_OUTSIDE,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="done-before-the-drives",
            title="Done, before the drives have it",
            script=L(
                novice=(
                    "The pack is full now, and the controller has switched "
                    "to its fast way. The computer has just saved a large "
                    "batch of data, 32,768 pieces, and the controller has "
                    "answered 'done' for every one. Look at where they "
                    "are. They crossed from the server on the left, "
                    "through the processor, up into the cache. None of "
                    "them has reached a drive. The computer believes the "
                    "data is saved, and the only copy is in memory that "
                    "forgets everything when the power goes. That sounds "
                    "reckless. It is not, for one reason: the controller "
                    "gave that answer knowing its energy pack already "
                    "held more than twice what a rescue would cost."
                ),
                standard=(
                    "Write-back is armed and a 2 GiB burst has been "
                    "acknowledged from cache: 32,768 writes, 30 "
                    "microseconds each against 240 in write-through "
                    "(illustrative). The ledger reads 34,816 acknowledged, "
                    "2,048 on the drives, 32,768 in cache only. The host "
                    "has been told the data is written and the only copy "
                    "is in volatile memory. The acknowledgement was given "
                    "against 800 J in the pack, 2.6 times the energy of a "
                    "full save, and the engine will not give it "
                    "otherwise."
                ),
                expert=(
                    "Acked 34,816 = 2,048 drives + 32,768 cache. Pack "
                    "800 J vs 307 J save."
                ),
            ),
            camera=frame("host", "host-link", "roc", "cache", "flash"),
            region_ids=["host", "host-link", "roc", "cache"],
            layer_reveal=_OUTSIDE,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-server-goes-dark",
            title="The server goes dark",
            script=L(
                novice=(
                    "The controller had started writing the data out to "
                    "the drives, and 12,288 pieces had made it, when the "
                    "power to the server failed. The server, the drives "
                    "and everything else outside the outline have faded "
                    "from the picture, because they are off. The "
                    "controller is still alive, running on its energy "
                    "pack and nothing else. A few hundred pieces of data "
                    "that were on their way and had not been answered are "
                    "dropped, and that is allowed, because the computer "
                    "was never told they were done. But 20,480 pieces had "
                    "been answered 'done' and are still only in the "
                    "cache. Those are the ones the controller owes."
                ),
                standard=(
                    "Server power fails with the flush half done. "
                    "Everything outside the controller's outline is dark; "
                    "the chip, the cache and the flash run on the pack "
                    "alone. 384 in-flight writes that had not been "
                    "acknowledged are dropped, which breaks no promise. "
                    "20,480 acknowledged writes, 1.25 GiB, are in cache "
                    "only, and 14,336 are on the drives. Stripes torn by "
                    "the cut were never counted as written."
                ),
                expert=(
                    "Cut mid-flush. 384 unacked dropped; 20,480 acked in "
                    "cache; controller on pack."
                ),
            ),
            camera=frame(*_CONTROLLER, pad=3.0),
            region_ids=["roc", "cache", "energy-pack"],
            layer_reveal=_CHIP,
            trace_cursor=7,
            duration_ms=26_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The server's power has gone. 20,480 writes that the controller "
                        "already told the server were saved exist only in its fast "
                        "memory, which forgets everything without power. The drives are "
                        "dark too. All the controller has left is its small energy "
                        "pack. What do you think it does with those writes?"
                    ),
                    standard=(
                        "The host and the drives are dark, and 20,480 acknowledged "
                        "writes are in volatile cache only. The controller has its "
                        "energy pack and nothing else. Where do those writes go?"
                    ),
                    expert=(
                        "Server and drives dark, 20,480 acked writes in cache, pack "
                        "only: destination?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It uses the pack to keep the drives running just long enough "
                            "to finish writing them there"
                        ),
                        standard=(
                            "Onto the drives: the pack powers the drives long enough to "
                            "finish the flush"
                        ),
                        expert=(
                            "Drives; pack powers the flush"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It leaves them in the fast memory and uses the pack to keep "
                            "that memory switched on until power comes back"
                        ),
                        standard=(
                            "They stay in cache: the pack keeps the cache memory alive "
                            "until power returns"
                        ),
                        expert=(
                            "Cache, held up by the pack"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It copies them into flash, a memory inside the controller that "
                            "keeps its contents with no power at all"
                        ),
                        standard=(
                            "Into the controller's own flash: the chip copies the cache "
                            "there on the pack alone"
                        ),
                        expert=(
                            "Controller flash, on pack power"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Running only on its stored energy, with the server and the "
                        "drives dark, the controller's chip copies its fast memory into "
                        "flash. Dell's guide calls this cache preservation. The copy is "
                        "a short hop that never leaves the controller, so it does not "
                        "need the drives at all. Afterwards the sum is: 34,816 writes "
                        "promised = 14,336 on the drives + 20,480 in flash, with "
                        "nothing lost. The copy used 307 J of the pack's 800 J; those "
                        "sizes are illustrative."
                    ),
                    standard=(
                        "On stored energy alone, with the host and the drives dark, the "
                        "RAID-on-chip copies the cache to flash; Dell's guide calls "
                        "this cache preservation. The save path is the short hop from "
                        "cache to flash and never leaves the controller. The ledger: "
                        "34,816 acknowledged = 14,336 on drives + 20,480 in flash, "
                        "nothing lost, for 307 J of the pack's 800 J (illustrative)."
                    ),
                    expert=(
                        "Cache preservation: RoC copies cache to flash on the pack, "
                        "entirely inside the controller. 34,816 acknowledged = 14,336 "
                        "on drives + 20,480 in flash; 307 J of 800 J (illustrative)."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            photo_id="perc-4e-dc-bbu",
            title="Acknowledged means kept",
            script=L(
                novice=(
                    "This is the moment the tour is about. With the server "
                    "dark, the controller's processor has copied the whole "
                    "cache into the flash chip beside it, a kind of "
                    "memory that keeps its contents with no power. The "
                    "copy took about twenty seconds and travelled almost "
                    "no distance: from one block inside the controller to "
                    "its neighbour. No drive was involved. Now count. The "
                    "computer was told 34,816 pieces were saved. 14,336 "
                    "are on the drives and 20,480 are in flash, which "
                    "makes 34,816. Not one is missing. The rescue used "
                    "307 of the pack's 800 joules, so there was energy to "
                    "spare, and there would have been with an older, "
                    "weaker pack too. Those figures are illustrative, "
                    "because Dell does not publish them. The principle is "
                    "the controller's: it said 'done' early because it "
                    "had already put aside what it needed to make that "
                    "true."
                ),
                standard=(
                    "The twin's one idea. On stored energy alone, with "
                    "the host and the drives dark, the RAID-on-chip has "
                    "copied the cache to flash; Dell's guide calls this "
                    "cache preservation. The save path is the short hop "
                    "from cache to flash and never leaves the controller. "
                    "The ledger: 34,816 acknowledged = 14,336 on drives + "
                    "20,480 in flash, nothing lost. The save cost 307 J "
                    "of the pack's 800 J, and an aged pack at 70% would "
                    "still hold 1.8 times the need. Sizes and joules are "
                    "illustrative, since Dell publishes neither the cache "
                    "size nor the pack's capacity. The inequality is what "
                    "matters, and the engine checked it before it allowed "
                    "the acknowledgement."
                ),
                expert=(
                    "Offload complete on pack power: 34,816 = 14,336 "
                    "drives + 20,480 flash. 307 J of 800. Lost 0."
                ),
            ),
            camera=frame(*_CONTROLLER),
            region_ids=list(_CONTROLLER),
            layer_reveal=_KEEPERS,
            trace_cursor=9,
            duration_ms=34_000,
        ),
        TourStep(
            id="three-days-of-nothing",
            title="Three days of nothing",
            script=L(
                novice=(
                    "The power stays off for three days. Nothing in the "
                    "controller is running. The energy pack slowly leaks "
                    "away to empty, and it does not matter, because the "
                    "pack's job ended when the copy finished. The flash "
                    "chip, picked out here, needs no power to remember. "
                    "Dell says data in it stays indefinitely. Older "
                    "controllers used a battery to keep the memory itself "
                    "alive, so the data lasted only as long as the "
                    "battery, a day or three. Here the outage could run "
                    "for a week or a month and the counters would read "
                    "the same."
                ),
                standard=(
                    "Seventy-two hours unpowered. The controller is off "
                    "and the supercapacitor has drained to zero, which "
                    "Dell's guide treats as normal and harmless: its "
                    "purpose is only to transfer the cache to flash, and "
                    "data in flash remains stored indefinitely. The "
                    "ledger is unchanged, 14,336 on drives and 20,480 in "
                    "flash. Retention costs no energy, so the length of "
                    "the outage is not a variable, unlike a "
                    "battery-backed cache."
                ),
                expert=(
                    "72 h dark, pack 0 J, NAND holds 20,480. Outage "
                    "length is not a variable."
                ),
            ),
            camera=frame(*_CONTROLLER),
            region_ids=["flash"],
            layer_reveal=_KEEPERS,
            trace_cursor=10,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-interrupted-job-is-finished",
            title="The interrupted job is finished",
            script=L(
                novice=(
                    "The power is back. The controller woke before the "
                    "rest of the server, found the data waiting in its "
                    "flash chip, and has now written all of it to the "
                    "drives on the right, including any piece that was "
                    "only half written when the lights went out. Every "
                    "piece of data the computer was told was saved is on "
                    "the drives: all 34,816. The copy in flash is thrown "
                    "away only now. Notice that the energy pack is still "
                    "refilling, so for new data the controller is back in "
                    "its slow, careful way until the pack is ready. The "
                    "exact order of these steps is this twin's "
                    "understanding. Dell's guide gives only the outline."
                ),
                standard=(
                    "Power has returned. The controller found the "
                    "preserved image in flash, read it back, and replayed "
                    "it: parity recomputed, every preserved stripe "
                    "written in full, torn stripes repaired. The ledger "
                    "is one term long, 34,816 acknowledged and 34,816 on "
                    "the drives, and only now is the flash image "
                    "discarded. The pack is at 365 J (illustrative) and "
                    "still charging, so the policy is write-through for "
                    "the moment. The "
                    "order shown is the twin's reading; Dell's guide says "
                    "only that the data remains in flash until power is "
                    "restored and the system is started."
                ),
                expert=(
                    "Replay: 34,816 on drives, flash cleared. Pack "
                    "charging, write-through."
                ),
            ),
            camera=frame("flash", "roc", "backplane", *_DRIVES),
            region_ids=["flash", "roc", "backplane", *_DRIVES],
            layer_reveal=_KEEPERS,
            trace_cursor=12,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-ledger-never-leaked",
            title="The ledger never leaked",
            script=L(
                novice=(
                    "Step back and look at the whole map again. The "
                    "server is running, the pack is full, and the "
                    "controller is back in its fast way of working. The "
                    "computer was told 34,816 pieces of data were saved, "
                    "and 34,816 are on the drives. The counter of "
                    "acknowledged writes lost read zero at every step, "
                    "and it was worked out each time from where the data "
                    "really was. The table beside the map runs the same "
                    "power cut two other ways. With no energy pack and "
                    "the slow, careful way, nothing is lost and every "
                    "save takes eight times as long. With no energy pack "
                    "and the fast way forced on, which Dell allows with a "
                    "warning, 20,480 pieces vanish. The energy pack is "
                    "what lets the controller be fast and honest at once."
                ),
                standard=(
                    "The whole map. Service has resumed, the pack is back "
                    "at 800 J and write-back has returned on its own. "
                    "Final ledger: 34,816 acknowledged, 34,816 on the "
                    "drives, lost zero on every step. The contrast table "
                    "runs the same cut through the same engine. "
                    "Write-through with no pack loses nothing and takes "
                    "240 microseconds a write against 30. Forced "
                    "write-back with no stored energy, which Dell's guide "
                    "offers with a caution, loses 20,480 acknowledged "
                    "writes. Counts, joules and latencies are "
                    "illustrative; the policy rule is Dell's."
                ),
                expert=(
                    "34,816 acked = 34,816 on drives. Forced write-back "
                    "at 0 J would lose 20,480."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=13,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="perc-h975i-tour",
        title="One burst of writes, one power cut",
        intro=L(
            novice=(
                "A guided walk through what a RAID controller does with "
                "data it has promised to keep when the power fails, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one burst of writes and one power "
                "cut. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated write-back trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ControllerAnatomy) -> TourResponse:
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
