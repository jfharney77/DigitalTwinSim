"""The narrated tour of the H710 and A310 twin. Pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera across the three node pools, peel the map from the pools down
to their processors, drives and read ceilings, pin the file trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The storyboard follows the twin's one idea, that a tier is the computer in
front of the disks: one namespace over three pools, the two hard-disk pools'
identical sixty drives, the file landing on flash, the policy moving it with
its path unchanged, the three ceilings, and then the signature beat,
``same-disks-half-the-processor``, pinned to the trace step where the file
reaches the A310 pool and the binding ceiling flips from disk to processor.
The beat before it asks the reader to predict that. Every number a script
quotes is read from the engine's pools, and every claim is one the engine,
the anatomy or ``tests/test_engine.py`` already makes.

Layers (region id -> layer) ride with the tour, not on the anatomy model:

    0  what an administrator names: the namespace, the pools, the policy
    1  inside a pool: its processors, drives and cache SSDs
    2  what the model derives and what moves the file: ceilings, back end

No photographs: none are licensed for these products.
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

from .engine import FILE_PATH, pools
from .leveling import L
from .models import ClusterAnatomy
from .vibration import vibration

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "same-disks-half-the-processor"

_FACE = 0
_INSIDE = 1
_DERIVED = 2

#: Trace indices the beats pin (checked by phase in tests/test_tour.py).
_AT_INGEST, _AT_POLICY_H, _AT_POLICY_A, _AT_RECALL, _AT_STEADY = 0, 2, 4, 5, 6

#: No photographs are shown, so there is nothing for a step to illustrate.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def layer_map(anatomy: ClusterAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    by_kind = {
        "namespace": _FACE,
        "pool": _FACE,
        "policy": _FACE,
        "cpu": _INSIDE,
        "media": _INSIDE,
        "cache": _INSIDE,
        "metrics": _DERIVED,
        "interconnect": _DERIVED,
    }
    return {r.id: by_kind.get(r.kind, _INSIDE) for r in anatomy.regions}


def _photos() -> list[TourPhoto]:
    return []


def _n(v: float) -> str:
    return f"{v:,.0f}"


def _share(drive: str, forcing: float) -> str:
    """Writes at the worst fan speed, as a share of the bench rate."""
    share = vibration(drive, forcing).worst.write_fraction * 100
    return f"{share:.0f}%" if share >= 10 else f"{share:.1f}%"


#: The fan-tone beat's three figures, from ``vibration.py`` (DCI-323).
_FAN = {
    "fitted": _share("exos-x18", 3.0),
    "doubled": _share("exos-x18", 6.0),
    "bare": _share("no-feed-forward", 3.0),
}


def build_tour(anatomy: ClusterAnatomy) -> Tour:
    """The tour, framed against ``anatomy``."""
    p = {pool.id: pool for pool in pools()}
    f, h, a = p["flash"], p["h710"], p["a310"]

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="cluster-exterior",
            title="One cluster, three pools, one namespace",
            script=L(
                novice=(
                    "This is one storage cluster: a group of storage computers, "
                    "called nodes, that run Dell's OneFS software and behave as "
                    "one system. The nodes are sorted into three groups by the "
                    "hardware they are built from. Each group is called a node "
                    "pool. On the left is a pool of fast flash nodes. In the "
                    "middle is a pool of PowerScale H710 nodes, and on the right "
                    "a pool of PowerScale A310 nodes. Both of those store data "
                    "on spinning hard disks. Across the top runs one band, the "
                    "namespace: the single tree of folders that everyone sees. "
                    "It covers all three pools. We are going to follow one file "
                    "as it moves from pool to pool, and watch two things: its "
                    "address and its reading speed."
                ),
                standard=(
                    "One OneFS cluster, drawn as three node pools: a flash pool, "
                    "a pool of PowerScale H710 hybrid nodes and a pool of "
                    "PowerScale A310 archive nodes. A node pool is a group of "
                    "nodes of one hardware class. Across the top is the "
                    "namespace, one file system rooted at /ifs, and it is the "
                    "only shape that spans all three pools. The tour follows one "
                    "file from pool to pool and watches two things: its path and "
                    "its read rate."
                ),
                expert=(
                    "One OneFS cluster, three node pools (flash, H710, A310), one "
                    "namespace over all of them. One file is followed across the "
                    "pools: watch path and read rate."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["namespace", "pool-flash", "pool-h710", "pool-a310"],
            layer_reveal=_FACE,
            trace_cursor=_AT_INGEST,
            duration_ms=30_000,
        ),
        TourStep(
            id="same-sixty-disks",
            title="The same sixty disks, twice",
            script=L(
                novice=(
                    "Look inside the two hard-disk pools. Each is one chassis, a "
                    "box about seven inches tall that holds four nodes. Dell's "
                    f"product pages say each chassis holds {h.drives} hard disks, "
                    f"{h.drives_per_node} for each node, and they say it for the "
                    "H710 and for the A310 in the same words. The sizes on offer "
                    "are the same too, from 2 to 24 terabytes a disk, so either "
                    "chassis holds from 120 terabytes to 1.4 petabytes. In this "
                    f"cluster both use {h.drive_tb:g} terabyte disks. Count the "
                    "marks in each box: the two pools hold exactly the same "
                    "storage. If you are choosing between these two products, "
                    "you are not choosing how much they hold."
                ),
                standard=(
                    "Inside the two hard-disk pools. Dell's pages give the H710 "
                    f"and the A310 the same chassis: four nodes, {h.drives} "
                    f"3.5-inch drives, {h.drives_per_node} per node, in the same "
                    "seven sizes from 2 to 24 TB, so 120 TB to 1.4 PB raw either "
                    f"way. Here both pools use {h.drive_tb:g} TB drives: "
                    f"{_n(h.raw_tb)} TB raw each. The capacity rows are "
                    "identical. Whatever separates the two products, it is not "
                    "terabytes."
                ),
                expert=(
                    f"Both chassis: 4 nodes, {h.drives} HDDs, same size ladder, "
                    f"120 TB to 1.4 PB. Here {_n(h.raw_tb)} TB raw each. "
                    "Capacity does not distinguish them."
                ),
            ),
            camera=frame("media-h710", "media-a310", "pool-h710", "pool-a310"),
            region_ids=["media-h710", "media-a310"],
            layer_reveal=_INSIDE,
            trace_cursor=_AT_INGEST,
            duration_ms=30_000,
        ),
        TourStep(
            id="file-lands-on-flash",
            title="A file lands on flash",
            script=L(
                novice=(
                    "Now the file. An instrument writes two terabytes of data to "
                    f"the address {FILE_PATH}. An address like this is called a "
                    "path. The cluster's rules say new files go to the flash "
                    f"pool: {f.nodes} nodes with {f.drives_per_node} fast "
                    "solid-state drives each. While the file is new, people read "
                    "it hundreds of times a day, and the flash pool can serve it "
                    f"at about {_n(f.read_mbps)} megabytes a second. That speed "
                    "is an illustrative figure from this twin's model, not a "
                    "Dell number. Remember the path. It is the thing that will "
                    "not change."
                ),
                standard=(
                    f"The file: 2 TB written to {FILE_PATH}. The file pool "
                    "policy's first rule keeps files under thirty days old on "
                    f"the flash pool, {f.nodes} F910 nodes of "
                    f"{f.drives_per_node} NVMe drives. Its read ceiling here is "
                    f"{_n(f.read_mbps)} MB/s in the twin's model (illustrative). "
                    "Note the path; it is the constant of this story."
                ),
                expert=(
                    f"2 TB at {FILE_PATH}, placed on flash by the age rule. "
                    f"Ceiling {_n(f.read_mbps)} MB/s (illustrative)."
                ),
            ),
            camera=frame("namespace", "pool-flash", "cpu-flash", "media-flash", "ceil-flash"),
            region_ids=["namespace", "pool-flash", "cpu-flash", "media-flash"],
            layer_reveal=_INSIDE,
            trace_cursor=_AT_INGEST,
            duration_ms=26_000,
        ),
        TourStep(
            id="policy-moves-it",
            title="The policy moves it, and the path stays",
            script=L(
                novice=(
                    "A month later the file is no longer new. Every night a "
                    "housekeeping job called the SmartPools job checks files "
                    "against the rules, and tonight it moves this file to the "
                    "H710 pool. The file's pieces travel across the private "
                    "network at the bottom of the map and settle on the hard "
                    "disks. People can keep using the file while this happens. "
                    f"Its path is still {FILE_PATH}. That is because a path says "
                    "where a file sits in the tree of folders, and the tree "
                    "belongs to the whole cluster, not to a pool. No pointer is "
                    "left behind on flash. The file has simply changed which "
                    "disks hold it."
                ),
                standard=(
                    "Day 31: the SmartPools job runs, the thirty-day rule no "
                    "longer matches, and the file is restriped onto the H710 "
                    "pool across the back-end network, online. The path is "
                    f"still {FILE_PATH}. A path names a place in the one "
                    "namespace, and a node pool is a set of nodes, not a "
                    "directory. Dell's SmartPools paper says file pool tiering "
                    "involves no file stubbing: nothing is left behind on flash."
                ),
                expert=(
                    "Day 31: job restripes the file to the H710 pool over the "
                    "back end, online, no stub. Path unchanged: pools are node "
                    "sets, not directories."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["namespace", "policy", "interconnect", "pool-flash", "pool-h710"],
            layer_reveal=_INSIDE,
            trace_cursor=_AT_POLICY_H,
            duration_ms=30_000,
        ),
        TourStep(
            id="fans-and-the-disks",
            title="A disk's speed is not only the disk's",
            script=L(
                novice=(
                    "That move was a write onto sixty hard disks, and they "
                    "share their box with its fans. A fan hums at a pitch set "
                    "by its speed, and the hum shakes the trays the disks sit "
                    "in. A disk that is nudged off its track while writing "
                    "stops, waits one full turn and tries again. Reading can "
                    "stand about twice the error, so reads carry on. How much "
                    "this costs depends on numbers Dell does not publish, so "
                    "the twin estimates them. With a disk matched to one "
                    "maker's published tolerance, writes keep "
                    f"{_FAN['fitted']} of their quiet speed at the worst fan "
                    f"speed. Shake the box twice as hard and they keep "
                    f"{_FAN['doubled']}. A disk with no vibration sensing would "
                    f"keep {_FAN['bare']}. The page called The sixty disks "
                    "shows the model."
                ),
                standard=(
                    "That move was a write onto sixty drives sharing a chassis "
                    "with its fans. A fan's blade-pass tone turns the drive "
                    "carriers; a drive pushed off track mid-write waits a "
                    "revolution and retries, and reads tolerate about twice "
                    "the error. On this twin's estimates, a drive fitted to "
                    "one maker's published vibration tolerance keeps "
                    f"{_FAN['fitted']} of the bench write rate at the worst fan "
                    f"speed, {_FAN['doubled']} if the chassis shakes twice as "
                    f"hard, and {_FAN['bare']} with no vibration feed-forward. "
                    "Dell publishes none of the inputs. The sixty disks page "
                    "has the model."
                ),
                expert=(
                    "The move wrote to sixty drives beside the fans. Blade-pass "
                    "tone, carrier mode, servo residual, write-inhibit: "
                    f"{_FAN['fitted']} of bench writes at the worst speed on a "
                    f"drive fitted to a published tolerance, {_FAN['doubled']} "
                    f"at twice the forcing, {_FAN['bare']} without "
                    "feed-forward. Estimates; reads spared."
                ),
            ),
            camera=frame("pool-h710", "cpu-h710", "media-h710", "cache-h710", "ceil-h710"),
            region_ids=["pool-h710", "media-h710"],
            layer_reveal=_INSIDE,
            trace_cursor=_AT_POLICY_H,
            duration_ms=26_000,
        ),
        TourStep(
            id="three-ceilings",
            title="Three ceilings, and the lowest one wins",
            script=L(
                novice=(
                    "The file reads more slowly on the H710 pool. Here is why. "
                    "Three things limit how fast a file can be read from start "
                    "to finish. The disks can deliver only so much. The "
                    "processors, which check each piece and send it out, can "
                    "handle only so much. The network ports can carry only so "
                    "much. The file moves at the speed of the lowest limit. On "
                    f"this pool the disks can deliver {_n(h.disk_ceiling_mbps)} "
                    "megabytes a second, the processors could handle "
                    f"{_n(h.cpu_ceiling_mbps)}, and the network far more. So "
                    "the disks are the limit, and their bar is the lit one. An "
                    "H710 node has sixteen processor cores, more than its "
                    "fifteen disks can keep busy. All of these figures are "
                    "illustrative."
                ),
                standard=(
                    "On the H710 pool the read ceiling is "
                    f"{_n(h.read_mbps)} MB/s. The model takes the least of three "
                    f"ceilings across the pool: disk {_n(h.disk_ceiling_mbps)}, "
                    f"processor {_n(h.cpu_ceiling_mbps)}, network "
                    f"{_n(h.network_ceiling_mbps)} MB/s. Disk binds. Sixteen "
                    "cores a node carry more than fifteen hard drives deliver, "
                    "so this pool gets everything its disks have. The rates are "
                    "illustrative constants; Dell publishes no throughput."
                ),
                expert=(
                    f"H710 pool: disk {_n(h.disk_ceiling_mbps)}, cpu "
                    f"{_n(h.cpu_ceiling_mbps)}, network "
                    f"{_n(h.network_ceiling_mbps)} MB/s. Disk-bound at "
                    f"{_n(h.read_mbps)}. Illustrative."
                ),
            ),
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Months from now the file will move again, to the A310 "
                        "pool. That pool has the same sixty hard disks, but each "
                        "of its nodes has half the processor: eight cores, not "
                        "sixteen. What do you think happens to the file's "
                        "reading speed?"
                    ),
                    standard=(
                        "The file's next move is to the A310 pool: the same "
                        "sixty drives, eight cores a node where the H710 has "
                        "sixteen. What happens to its read ceiling?"
                    ),
                    expert="Next: A310 pool, same 60 drives, half the cores. Read ceiling?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Nothing changes. The disks are the same, and the "
                            "disks were the limit, so the speed stays the same"
                        ),
                        standard="Unchanged: same disks, and disk was the binding ceiling",
                        expert="Unchanged; still disk-bound",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It gets slower, and the limit is now the processor: "
                            "eight cores cannot keep up with sixty disks"
                        ),
                        standard="It falls, and the binding ceiling moves from disk to processor",
                        expert="Falls; binding flips disk to processor",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It gets slower, because disks sold for archive use "
                            "are slower disks than the ones in the H710"
                        ),
                        standard="It falls, because archive nodes ship slower drives",
                        expert="Falls; slower archive drives",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It gets slower, because the network ports on an "
                            "archive node are smaller and cannot carry as much"
                        ),
                        standard="It falls, because the A310 has smaller front-end ports",
                        expert="Falls; smaller A310 ports",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The disks and the network ports are the same on both "
                        "products, by Dell's own pages. Only the processor is "
                        "different. With eight cores a node, the processors' "
                        "limit drops below what the disks can deliver, so the "
                        "limit moves from disk to processor and the file "
                        "slows down."
                    ),
                    standard=(
                        "Dell lists the same drives and the same ports for both. "
                        "Only the node differs. Halving the cores halves the "
                        "processor ceiling, which drops below the unchanged disk "
                        "ceiling: the binding ceiling moves from disk to "
                        "processor."
                    ),
                    expert=(
                        "Drives and ports are identical; halving cores drops the "
                        "cpu ceiling below disk. The binding ceiling moves from "
                        "disk to processor."
                    ),
                ),
            ),
            camera=frame("pool-h710", "cpu-h710", "media-h710", "cache-h710", "ceil-h710"),
            region_ids=["cpu-h710", "media-h710", "ceil-h710"],
            layer_reveal=_DERIVED,
            trace_cursor=_AT_POLICY_H,
            duration_ms=32_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The same disks, half the processor",
            script=L(
                novice=(
                    "Six months pass and nobody opens the file, so the nightly "
                    "job moves it to the A310 pool. Compare the two columns row "
                    "by row. The pools are the same size. The disks are the "
                    "same: sixty in each. The one row that differs is the "
                    "processor: sixteen cores in each H710 node, eight in each "
                    f"A310 node. The file's path is still {FILE_PATH}. Its "
                    f"reading speed has dropped from {_n(h.read_mbps)} to "
                    f"{_n(a.read_mbps)} megabytes a second. The disks did not "
                    f"get slower. They could still deliver "
                    f"{_n(a.disk_ceiling_mbps)}. The lit bar has moved from the "
                    "disks to the processors, because eight cores cannot keep "
                    "up with sixty disks. So when Dell calls one product hybrid "
                    "and the other archive, the difference is the computer in "
                    "front of the disks, not the disks. The speeds are "
                    "illustrative."
                ),
                standard=(
                    "Day 215: 180 days without an access, and the job moves the "
                    "file to the A310 pool. Same chassis, same sixty drives, "
                    "same ports. Half the cores and half the memory per node. "
                    f"The path is still {FILE_PATH}. The read ceiling falls "
                    f"from {_n(h.read_mbps)} to {_n(a.read_mbps)} MB/s on "
                    "identical disks, and the binding ceiling moves from disk "
                    f"to processor: the disks could still deliver "
                    f"{_n(a.disk_ceiling_mbps)} MB/s. A tier is the computer in "
                    "front of the disks, not the disks. Rates illustrative."
                ),
                expert=(
                    "Day 215: file restriped to the A310 pool. Identical "
                    "drives, half the cores. Path unchanged. Ceiling "
                    f"{_n(h.read_mbps)} to {_n(a.read_mbps)} MB/s; binding "
                    "ceiling flips disk to cpu. The tier is the node, not the "
                    "media."
                ),
            ),
            camera=frame(
                "namespace", "cpu-h710", "cpu-a310", "media-h710", "media-a310",
                "ceil-h710", "ceil-a310",
            ),
            region_ids=[
                "namespace", "cpu-h710", "cpu-a310", "media-h710", "media-a310",
                "ceil-a310",
            ],
            layer_reveal=_DERIVED,
            trace_cursor=_AT_POLICY_A,
            duration_ms=40_000,
        ),
        TourStep(
            id="read-where-it-lies",
            title="Read where it lies",
            script=L(
                novice=(
                    "More than a year after it was written, a new study needs "
                    "the file, and people open it sixty times in one day. They "
                    "use the same path they always used. On many archive "
                    "systems this is the slow, awkward step: the old address "
                    "holds only a pointer, and the real file has to be fetched "
                    "back before anyone can read it. Here there is nothing to "
                    "fetch. The file is in the same file system it has always "
                    "been in, and the A310 pool serves it directly at "
                    f"{_n(a.read_mbps)} megabytes a second. Being archived cost "
                    "the file some speed. It did not cost it its address."
                ),
                standard=(
                    "Day 400: sixty reads through the unchanged path, served in "
                    "place from the A310 pool. There is no stub to resolve and "
                    "no recall step. The price of having been archived is the "
                    f"ceiling, {_n(a.read_mbps)} MB/s and processor-bound, and "
                    "nothing else."
                ),
                expert=(
                    "Day 400: read burst served in place from A310 at "
                    f"{_n(a.read_mbps)} MB/s, cpu-bound. No stub, no recall."
                ),
            ),
            camera=frame("namespace", "pool-a310", "cpu-a310", "media-a310", "cache-a310", "ceil-a310"),
            region_ids=["namespace", "pool-a310", "cpu-a310", "ceil-a310"],
            layer_reveal=_DERIVED,
            trace_cursor=_AT_RECALL,
            duration_ms=28_000,
        ),
        TourStep(
            id="same-path-throughout",
            title="Three moves, one path",
            script=L(
                novice=(
                    "That night the job sees the file was read today, so by "
                    "this cluster's rules it goes back to the H710 pool, and "
                    "its speed returns to what the disks can deliver. Count up "
                    "the file's life. It has changed hardware three times: "
                    "flash to H710, H710 to A310, and back to H710. Its path "
                    "has changed zero times. If each pool had been a separate "
                    "storage system, that would have been three new addresses. "
                    "And the two hard-disk pools turned out to be the same "
                    "disks behind two sizes of computer. Whether a real cluster "
                    "moves a file back like this depends on the rules its "
                    "administrator writes."
                ),
                standard=(
                    "Day 401: the file was accessed yesterday, so the job "
                    "returns it to the H710 pool and the disk-bound ceiling. "
                    "Three moves, zero path changes; three separate systems "
                    "would have meant three new paths. And the two hard-disk "
                    "tiers were the same sixty drives behind sixteen cores or "
                    "eight. Moving a file back on access is this twin's stated "
                    "policy, not a OneFS default."
                ),
                expert=(
                    "Day 401: promoted back to H710 by the access-time rule. "
                    "Three moves, zero path changes. Two tiers, one drive "
                    "chassis, two node sizes. Promotion is this twin's policy."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["namespace", "pool-flash", "pool-h710", "pool-a310", "policy"],
            layer_reveal=_FACE,
            trace_cursor=_AT_STEADY,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="powerscale-h710-a310-tour",
        title="One file across the H710 and the A310",
        intro=L(
            novice=(
                "A guided walk that follows one file through three groups of "
                "storage nodes, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits for "
                "you."
            ),
            standard=(
                "A narrated walk following one file across three node pools. "
                "Watch it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="One file across three node pools, narrated. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ClusterAnatomy) -> TourResponse:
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
