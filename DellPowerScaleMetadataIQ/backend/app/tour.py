"""The narrated tour of Dell PowerScale MetadataIQ — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
follow an index from nothing, through the first full build and a normal
cycle, to one question asked of it. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``question-never-walks``: the question reaches Kibana
and the index, every cluster stays dark, and the directories walked count is
0. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat is
the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``IndexAnatomy`` is unchanged:

    0  the asking side: the client and Kibana
    1  the index
    2  the clusters (path, snapshots, changelist, transfer), the boundary
       they sit behind, and the tree walk that is never made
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
from .models import IndexAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "question-never-walks"

_ASKING = 0
_INDEX = 1
_CLUSTERS = 2

_ASKING_KINDS = {"client", "dashboard"}
_INDEX_KINDS = {"index"}


def layer_map(anatomy: IndexAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""

    def layer(kind: str) -> int:
        if kind in _ASKING_KINDS:
            return _ASKING
        if kind in _INDEX_KINDS:
            return _INDEX
        return _CLUSTERS

    return {r.id: layer(r.kind) for r in anatomy.regions}


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "powerscale-f600-nodes": ("fs-c1", "fs-c2", "fs-c3"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="powerscale-f600-nodes",
            url="/photos/powerscale-f600-nodes-1600.webp",
            caption="Three Dell PowerScale F600 nodes racked as one small cluster. MetadataIQ is software; this is the kind of cluster it exports changes from, one of three in the twin.",
            credit="Btrs · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: IndexAnatomy) -> Tour:
    """The MetadataIQ tour, framed against ``anatomy``."""

    def of(kind: str) -> list[str]:
        return [r.id for r in anatomy.regions if r.kind == kind]

    fs, snaps = of("namespace"), of("snapshot")
    changelists, transfers = of("changelist"), of("transfer")

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="three-clusters-no-index",
            title="Three clusters and a question",
            script=L(
                novice=(
                    "This map shows three large file storage systems, "
                    "called clusters, stacked on the left. They are in "
                    "Amsterdam, Austin and Singapore, and between them "
                    "they hold about one and a half billion files in 60 "
                    "million folders. Someone wants to know which big "
                    "files have not been touched in years. The usual way "
                    "to find out is to open every folder on every cluster "
                    "and look. That is the dashed bar along the bottom, "
                    "running from the person asking all the way into the "
                    "clusters. Watch it during the tour. It never lights."
                ),
                standard=(
                    "Three PowerScale clusters on the left, each drawn as "
                    "its MetadataIQ pipeline: the path, a snapshot pair, "
                    "the changelist job, the transfer services. A strip "
                    "for the network. On the right, an Elasticsearch "
                    "index, Kibana and a client. The dashed bar along the "
                    "bottom is the tree walk a question about files would "
                    "otherwise need: 60 million directories opened across "
                    "three sites. No step lights it."
                ),
                expert=(
                    "Three clusters, a boundary, an off-cluster index, a "
                    "client. Dashed: the tree walk, never made."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_ASKING,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="index-lives-off-the-cluster",
            title="The index lives off the cluster",
            script=L(
                novice=(
                    "Start on the right, because that is where the answers "
                    "will live. An ordinary Linux computer, separate from "
                    "every cluster, runs a search database called "
                    "Elasticsearch and a web page for searching it called "
                    "Kibana. Each cluster is given the address of that "
                    "computer, a secret key that lets it write there, one "
                    "part of its file system to describe, and a timetable. "
                    "Here the timetable is every 30 minutes. Notice which "
                    "side of the thin strip everything is on. The clusters "
                    "are on the left. The database is on the right. It is "
                    "not part of any cluster, and it starts out empty."
                ),
                standard=(
                    "The index is stood up first, on a separate Linux host: "
                    "Elasticsearch and Kibana in containers. Each cluster "
                    "gets the host's name and port, an API key, a CA "
                    "certificate, one path under /ifs and a schedule, here "
                    "every 30 minutes. A schedule is mandatory. All three "
                    "clusters point at the same index, which is what lets "
                    "one question cover all of them later. It holds no "
                    "documents yet."
                ),
                expert=(
                    "ELK on a separate host. Per cluster: host, API key, "
                    "CA, one path, 30-minute schedule. Index empty."
                ),
            ),
            camera=frame("wan", "index", "kibana", "client", *transfers),
            region_ids=["index", "kibana", "wan", *transfers],
            layer_reveal=_INDEX,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="snapshot-fixes-the-moment",
            photo_id="powerscale-f600-nodes",
            title="A snapshot fixes the moment",
            script=L(
                novice=(
                    "Now the left side. Each cluster begins by taking a "
                    "snapshot, which is like a photograph of its whole "
                    "folder tree at one instant. People keep working and "
                    "files keep changing, but the photograph does not. The "
                    "cluster will describe the photograph, not the moving "
                    "original, so the description hangs together even if "
                    "it takes hours to send. Hold on to one consequence. "
                    "Whatever the index says later will be true as of this "
                    "photograph. It will not know about anything that "
                    "happened afterwards until the next one is taken."
                ),
                standard=(
                    "Each cycle starts with a SnapshotIQ snapshot of the "
                    "configured path, named MetadataIQ_ and a timestamp. "
                    "Everything exported describes that frozen view, which "
                    "keeps the result consistent however long the transfer "
                    "runs. It also sets the index's as-of time: the index "
                    "will be true as of this snapshot and silent about "
                    "anything later."
                ),
                expert=(
                    "Cycle start: MetadataIQ_<timestamp> snapshot per "
                    "cluster. That is the index's as-of time."
                ),
            ),
            camera=frame(*fs, *snaps, *changelists),
            region_ids=[*fs, *snaps],
            layer_reveal=_CLUSTERS,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="first-build-ships-everything",
            title="The first build ships everything",
            script=L(
                novice=(
                    "Here is the expensive part, and the tour stays on it. "
                    "A cluster normally compares its new snapshot with the "
                    "last one and lists only what changed. The first time, "
                    "there is no last one, so the list is everything: a "
                    "line for each of 1,610 million files and folders. "
                    "That list is sent across the network a couple of "
                    "thousand lines at a time, 786,135 batches in all. In "
                    "this example the largest cluster needs a little over "
                    "five hours. Until it is done, the index cannot answer "
                    "anything. And when it is done, it is already five "
                    "hours behind. This is paid once per cluster. It is "
                    "the cluster's own background work, and nobody's "
                    "question is waiting on it."
                ),
                standard=(
                    "The first cycle has no earlier snapshot, so "
                    "ChangelistCreate lists every entry: 1,610 million "
                    "across the three clusters. The transfer agents drain "
                    "that in batches of up to 2,048, 786,135 batches in "
                    "all, and the largest cluster takes 310 minutes at "
                    "this twin's illustrative rate. This is the longest "
                    "stage and the design's up-front cost: one full pass "
                    "per cluster, run by the Job Engine against a "
                    "snapshot. The index arrives 310 minutes old."
                ),
                expert=(
                    "Baseline: changelist vs HEAD, 1,610 M entries, "
                    "786,135 batches, 310 min. One full pass per cluster."
                ),
            ),
            camera=frame(*changelists, *transfers, "wan", "index"),
            region_ids=[*changelists, *transfers, "wan", "index"],
            layer_reveal=_CLUSTERS,
            trace_cursor=4,
            duration_ms=32_000,
        ),
        TourStep(
            id="only-the-difference-crosses",
            title="After that, only the difference crosses",
            script=L(
                novice=(
                    "From now on it is cheap. At the next half-hour mark "
                    "each cluster takes a new snapshot and compares it "
                    "with the previous one. The list this time holds only "
                    "what actually changed, about 4.95 million lines "
                    "instead of 1,610 million. It crosses in 2,419 batches "
                    "and the whole cycle is over in about four minutes. "
                    "The database adds, updates and removes records to "
                    "match. Look at the index age afterwards: four "
                    "minutes. It is not zero, and it never will be, "
                    "because the snapshot is already four minutes old by "
                    "the time its changes have arrived."
                ),
                standard=(
                    "On the next tick each cluster snapshots again and "
                    "ChangelistCreate compares the two snapshots. The "
                    "delta is 4,950 thousand entries, 0.3% of the first "
                    "changelist, and it crosses in 2,419 batches. The "
                    "cycle takes 4 minutes here, and that is the floor on "
                    "the index's age: it reflects a snapshot, so it can "
                    "be minutes behind but never level. No full pass was "
                    "needed."
                ),
                expert=(
                    "Cycle 2: 4,950 K changes, 2,419 batches, 4 min. Age "
                    "floor = cycle time."
                ),
            ),
            camera=frame(*changelists, *transfers, "wan", "index"),
            region_ids=[*changelists, *transfers, "wan", "index"],
            layer_reveal=_CLUSTERS,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="index-ages-between-cycles",
            title="Between cycles, the index ages",
            script=L(
                novice=(
                    "Now nothing is being sent, and the map shows it: only "
                    "the file systems on the far left are lit. People are "
                    "working. About 15 thousand files or folders change "
                    "every minute across the three clusters, and the index "
                    "hears about none of it until the next half-hour mark. "
                    "At this point it is 26 minutes old and 390 thousand "
                    "changes behind. A file created a minute ago is not in "
                    "it. A file deleted a minute ago still is. This is the "
                    "second cost of the design. The first build is paid "
                    "once. This one is permanent. The timer cannot simply "
                    "be set very short, either. Each round costs about "
                    "three minutes of preparation whatever has changed, so "
                    "a cluster allowed to spend a tenth of its time on this "
                    "can start a round about every half hour."
                ),
                standard=(
                    "Between ticks the pipeline is idle and the file "
                    "systems are not. The index is 26 minutes old here, "
                    "with 390 thousand changes unseen: new files missing, "
                    "deleted files still listed. With a 30-minute schedule "
                    "and a 4-minute cycle its age runs between 4 and 34 "
                    "minutes. A shorter schedule narrows that range; "
                    "nothing makes it 0. Dell publishes no freshness "
                    "figure. In this twin the 3 fixed minutes of a cycle, "
                    "not the amount that changed, set how short the "
                    "schedule can go: a tenth of the cluster's time buys "
                    "about 30 minutes."
                ),
                expert=(
                    "Drift: age 26 min, 390 K unseen changes. Range 4 to "
                    "34 min on this schedule. Period floor is about c0 "
                    "over the job budget."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*fs],
            layer_reveal=_CLUSTERS,
            trace_cursor=7,
            duration_ms=32_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Someone is about to ask a question that covers all three "
                        "clusters: which files of a certain type and size have not "
                        "been changed since a certain date, sorted by cluster and "
                        "by owner. How many directories on the clusters do you "
                        "think will be opened to answer it?"
                    ),
                    standard=(
                        "A question covering all three clusters is about to be "
                        "asked: file type, size and modification time, grouped by "
                        "cluster and owner ID. How many directories on the "
                        "clusters are opened to answer it?"
                    ),
                    expert=(
                        "Attribute query across three clusters: directories walked "
                        "on-cluster?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "All 60 million. The index says where to look, and then "
                            "each cluster is checked to confirm what it found"
                        ),
                        standard=(
                            "All 60 million: the index says where to look, and the "
                            "clusters confirm each match"
                        ),
                        expert=(
                            "60 M: index, then verify on-cluster"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None. The question goes to Kibana and the index, and "
                            "nothing on the cluster side of the boundary takes part"
                        ),
                        standard=(
                            "None: the question reaches Kibana and the index and "
                            "nothing on the cluster side"
                        ),
                        expert=(
                            "0: reach is Kibana and index only"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Only the ones that changed after the last cycle. The "
                            "index answers the rest, and the clusters fill in what it "
                            "has not seen yet"
                        ),
                        standard=(
                            "Only those changed since the last cycle: the clusters "
                            "fill in what the index has not seen"
                        ),
                        expert=(
                            "Delta only: clusters fill the gap"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The twin follows the path the question takes on the map, "
                        "starting from the person asking. It reaches Kibana and "
                        "the index, and nothing on the cluster side of the "
                        "boundary. So the question opens no directories at all, "
                        "where walking the file systems would open 60 million. The "
                        "facts about the files travelled to the index earlier, on "
                        "the clusters' own schedule. That is why the question "
                        "itself does not have to travel."
                    ),
                    standard=(
                        "No directory is opened. "
                        "Following the map's ask path from the client reaches "
                        "Kibana and the index and nothing on the cluster side of "
                        "the boundary. So the directories walked by the query "
                        "number 0, against 60 million for a tree walk. The "
                        "metadata travelled first, on the clusters' schedule, so "
                        "the question does not travel at all."
                    ),
                    expert=(
                        "Query reach = {Kibana, index}: 0 of 60 M directories "
                        "walked. Metadata moved first, on schedule."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The question never walks the file system",
            script=L(
                novice=(
                    "Now the question from the start: which files over a "
                    "gigabyte has nobody modified in three years, and "
                    "whose are they? The person types it into Kibana on "
                    "the right. Kibana hands it to the search database. "
                    "And that is where it stops. Look at the left side of "
                    "the map. All three clusters are dark. The network "
                    "strip is dark. The dashed bar at the bottom is dark. "
                    "The question did not go to Amsterdam, Austin or "
                    "Singapore, and not one of their 60 million folders "
                    "was opened to answer it. The clusters did their part "
                    "earlier, on their own timetable. This is the whole "
                    "idea: the description of the files travelled first, "
                    "so the question does not have to."
                ),
                standard=(
                    "The question is put to the index: a filter on file "
                    "type, size and modification time, grouped by cluster "
                    "and owner ID. Following the map's ask path from the "
                    "client reaches Kibana and the index and nothing on "
                    "the cluster side of the boundary. So the directories "
                    "walked by the query number 0, against 60 million for "
                    "a tree walk. No cluster region is lit, and neither "
                    "is the boundary. The metadata travelled first, on "
                    "the clusters' schedule, so the question does not "
                    "travel at all."
                ),
                expert=(
                    "Query reach = {kibana, index}. 0 of 60 M directories "
                    "walked; clusters and boundary dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["client", "kibana", "index"],
            layer_reveal=_CLUSTERS,
            trace_cursor=8,
            duration_ms=34_000,
        ),
        TourStep(
            id="answer-as-of-a-snapshot",
            title="An answer as of a snapshot",
            script=L(
                novice=(
                    "The answer is back in under a second: about 2.3 "
                    "million files, sorted by cluster and by owner. It "
                    "covers all three cities at once, because every record "
                    "says which cluster it came from. Read it with two "
                    "cautions. The owners are numbers, since the index "
                    "keeps each file's numeric user ID and not a name. And "
                    "the answer is 28 minutes old, because that is when "
                    "the last snapshot was taken. For files nobody has "
                    "touched in three years, half an hour makes no "
                    "difference. For a question about this morning's "
                    "work, check the file system itself."
                ),
                standard=(
                    "About 2.3 million matching files come back in under a "
                    "second, bucketed by cluster_name and uid. One query "
                    "spans three sites because cluster identity is a field "
                    "on every document. Owners are numeric IDs; names are "
                    "not in the schema. The answer is as of a snapshot 28 "
                    "minutes old, with 420 thousand later changes unseen. "
                    "For cold-data questions that is immaterial; for the "
                    "last half hour, the file system is the authority."
                ),
                expert=(
                    "2,300 K hits, sub-second, three clusters, numeric "
                    "uid. As of 28 min ago."
                ),
            ),
            camera=frame("index", "kibana", "client", "wan"),
            region_ids=["client", "kibana", "index"],
            layer_reveal=_CLUSTERS,
            trace_cursor=9,
            duration_ms=26_000,
        ),
        TourStep(
            id="steady-state",
            title="The trade, in steady state",
            script=L(
                novice=(
                    "Step back to the whole map. The half-hour mark comes "
                    "round again, a short list crosses, and the index is "
                    "four minutes old once more. It goes on like this. "
                    "Each cluster went through its whole file system once, "
                    "at the start. Every question since has cost the "
                    "clusters nothing, and the dashed bar never lit. What "
                    "you pay is a long first build, a small amount of "
                    "regular work on each cluster, and an index that is "
                    "always a little behind. The sizes, speeds and times "
                    "in this tour are made-up round numbers chosen to be "
                    "easy to follow. The way it works is the way Dell "
                    "documents it."
                ),
                standard=(
                    "The steady state: every 30 minutes a delta crosses "
                    "and the index's age drops back to 4 minutes. One "
                    "full pass per cluster at baseline and none since; no "
                    "directory walked by any query; an age that is "
                    "bounded and never 0. Cluster sizes, change rates, the "
                    "export rate and all timings are illustrative, since "
                    "Dell publishes no throughput for MetadataIQ. The "
                    "mechanism is Dell's documented one."
                ),
                expert=(
                    "Steady state: delta every 30 min, age 4 to 34 min, 0 "
                    "walks. Figures illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*snaps, *changelists, *transfers, "wan", "index"],
            layer_reveal=_ASKING,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="metadataiq-tour",
        title="The question never walks the file system",
        intro=L(
            novice=(
                "A guided walk through how a description of a billion files "
                "ends up in a search database, and what a question costs "
                "after that, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one metadata index: the first "
                "full build, a normal cycle, the drift between cycles, and "
                "one question. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated index build, cycle and query. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: IndexAnatomy) -> TourResponse:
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
