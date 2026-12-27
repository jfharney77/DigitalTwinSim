"""The narrated tour of Dell ObjectScale — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats that
follow one object from an empty bucket to a GET three years later. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``gave-up-the-tree``: the whole key is hashed once,
the request handler and the flat namespace light, and the directory tree
drawn beside them stays dark. Every claim the scripts make is one the
engine, the anatomy or ``tests/test_engine.py`` already makes; the trace
index named in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ObjectAnatomy`` is unchanged:

    0  what is seen from outside: the client, the S3 endpoint, management
    1  where a request is resolved: request handling, the namespace, search
    2  where the bytes are: the chunk layer and the nodes; and the
       directory tree that is not there, so the peel never fades it
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ObjectAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "gave-up-the-tree"

_OUTSIDE = 0
_RESOLVE = 1
_BYTES = 2

_OUTSIDE_KINDS = {"client", "api", "management"}
_RESOLVE_KINDS = {"router", "namespace", "search"}


def layer_map(anatomy: ObjectAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""

    def layer(kind: str) -> int:
        if kind in _OUTSIDE_KINDS:
            return _OUTSIDE
        if kind in _RESOLVE_KINDS:
            return _RESOLVE
        return _BYTES

    return {r.id: layer(r.kind) for r in anatomy.regions}


def build_tour(anatomy: ObjectAnatomy) -> Tour:
    """The ObjectScale tour, framed against ``anatomy``."""

    def of(kind: str) -> list[str]:
        return [r.id for r in anatomy.regions if r.kind == kind]

    nodes = of("datanode")
    first_three, first_eight = nodes[:3], nodes[:8]

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-bucket-of-keys",
            title="A bucket, and no folders",
            script=L(
                novice=(
                    "This map shows a storage system built from ordinary "
                    "computers, called nodes, drawn as columns along the "
                    "bottom. It stores things called objects, and every "
                    "object has one name, called a key. The wide band "
                    "across the middle is the list of all the keys. Notice "
                    "its shape: wide and flat, with nothing inside it. "
                    "There are no folders in there. The dashed column on "
                    "the right is what folders would look like, a tree "
                    "with levels. This system gave that up on purpose. "
                    "Watch the dashed column during the tour. It never "
                    "lights."
                ),
                standard=(
                    "Dell ObjectScale, drawn as the path a request takes. "
                    "Across the top: an S3 client, the endpoint, the "
                    "request handling that hashes a key, the metadata "
                    "search index. Below, the namespace as one flat band, "
                    "then the chunk layer, then sixteen identical nodes, "
                    "eight of them in the cluster so far. The dashed "
                    "column on the right is the directory tree a file "
                    "system would keep where the band is. Namespace depth "
                    "is 1, directories 0, and no step lights the tree."
                ),
                expert=(
                    "S3 path top to bottom: endpoint, key hash, flat "
                    "object table, chunks, nodes. Dashed: the tree that "
                    "is not there."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="bytes-into-a-chunk",
            title="The bytes go into a chunk",
            script=L(
                novice=(
                    "An application sends one picture, 4 megabytes from a "
                    "camera, and a name to store it under. Any node can "
                    "take the request. The first thing the system does is "
                    "about the picture's contents, not its name. It adds "
                    "the picture to the end of a large container called a "
                    "chunk, which many objects share, and it writes that "
                    "chunk on three different nodes at once. If two of "
                    "the three failed this second, the picture would "
                    "still be safe. Nobody has looked at the name yet."
                ),
                standard=(
                    "A client PUTs a 4 MB object. Every node serves S3, "
                    "so any of them takes it. Data first: the bytes are "
                    "appended to an open 128 MB chunk shared with other "
                    "objects of the bucket, and because the object is "
                    "under 128 MB that chunk is triple mirrored, three "
                    "copies on three nodes. Two can be lost. The key has "
                    "played no part in where the bytes went."
                ),
                expert=(
                    "PUT 4 MB: append to an open 128 MB chunk, triple "
                    "mirrored. Key not yet touched."
                ),
            ),
            camera=frame("client", "api", "router", "chunks", *first_three, pad=1.5),
            region_ids=["client", "api", "router", "chunks", *first_three],
            layer_reveal=_RESOLVE,
            trace_cursor=1,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The object's name looks like a folder path, with slashes "
                        "splitting it into five parts. The store now has to find "
                        "where the entry for that name belongs. How many look-ups "
                        "do you think that takes?"
                    ),
                    standard=(
                        "The key looks like a path with five components. How many "
                        "lookups does the handling node need to find where its "
                        "entry belongs?"
                    ),
                    expert=(
                        "Five-component key. Lookups to place its entry?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Five, one for each part of the name, the way folders "
                            "inside folders are opened in turn"
                        ),
                        standard=(
                            "Five, one per component, as a directory tree would "
                            "take"
                        ),
                        expert=(
                            "Five, one per component"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It depends on how full the bucket is, so more look-ups "
                            "as more objects are stored"
                        ),
                        standard=(
                            "It depends on how many objects the bucket already "
                            "holds"
                        ),
                        expert=(
                            "Grows with object count"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "One. The whole name is treated as a single piece of "
                            "text and hashed once, slashes and all"
                        ),
                        standard=(
                            "One: the whole key is hashed once, slashes included"
                        ),
                        expert=(
                            "One; whole key hashed once"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The name looks like a path and is not one. The server that "
                        "takes the request treats the whole name as one piece of "
                        "text. It is hashed once, and the result picks the part of "
                        "the list of names that the entry belongs in. That is one "
                        "look-up. A tree of folders would need five for the same "
                        "name, one for each part. The slashes group nothing: the "
                        "very next name lands in a different part of the list."
                    ),
                    standard=(
                        "The key is not a path. The whole string is hashed once and "
                        "the hash names a partition of the object table: one "
                        "lookup, where a directory tree would take five for the "
                        "same name. The neighbouring frame lands in a different "
                        "partition, so the slashes group nothing."
                    ),
                    expert=(
                        "Whole string hashed once to a partition: one lookup "
                        "against a tree's five. Slashes group nothing."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="It gave up the tree",
            script=L(
                novice=(
                    "Now the name: corpus, slash, 2026-11, slash, cam-07, "
                    "slash, clip-0412, slash, frame-000123.jpg. It looks "
                    "like a path through five folders, and a file system "
                    "would open them one after another to get there. "
                    "This system does not. It takes the whole name as one "
                    "string of characters, slashes and all, and turns it "
                    "into a number with a calculation called a hash. The "
                    "number picks one of 128 sections of the flat list: "
                    "section 76. That is the only step. Look at the "
                    "dashed column on the right. It is dark, because "
                    "there were no folders to open. This is the whole "
                    "idea. With nothing nested, there is no tree for all "
                    "the nodes to keep in agreement, so the list can be "
                    "split across as many nodes as you like. It can grow "
                    "because it gave the tree up."
                ),
                standard=(
                    "The key looks like a path and is not one. The "
                    "handling node hashes the whole string and the hash "
                    "names a partition of the object table, 76 of 128 "
                    "here: one lookup, where a directory tree would take "
                    "five for the same name and lock a parent to add the "
                    "entry. The frame beside it, frame-000124, lands in "
                    "partition 53, so the slashes group nothing. The "
                    "namespace band lights and the tree drawn beside it "
                    "does not. With nothing nested there is no hierarchy "
                    "to keep globally consistent, so the table partitions "
                    "across any number of nodes. Hashing the key to pick "
                    "a partition, and the count of 128, are this twin's "
                    "reading of Dell's description."
                ),
                expert=(
                    "hash(whole key) mod 128 = 76. One lookup against "
                    "five for a tree; no parent read or locked. Depth 1."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["router", "namespace"],
            layer_reveal=_RESOLVE,
            trace_cursor=2,
            duration_ms=36_000,
        ),
        TourStep(
            id="one-entry-then-the-ack",
            title="One entry, then the acknowledgement",
            script=L(
                novice=(
                    "The node in charge of section 76 writes one line in "
                    "its logbook: this name is in that chunk. The line is "
                    "copied to three nodes, and only then is the "
                    "application told its picture is stored. At the same "
                    "moment two notes that came with the picture, which "
                    "camera took it and what it shows, are written into "
                    "the search index at the top right. That is a little "
                    "extra work on every picture stored. Keep it in mind. "
                    "It pays off later."
                ),
                standard=(
                    "The partition's owner logs the key and chunk id to "
                    "the object table's journal, three nodes hold the "
                    "entry, and the client is acknowledged; the memory "
                    "table and on-disk B+ tree catch up in the "
                    "background. The object's indexed metadata fields, "
                    "camera and label, go into the search index on the "
                    "same write. A PUT is one chunk append, one hash and "
                    "one journal entry, with no parent to read or "
                    "update."
                ),
                expert=(
                    "Journal entry key to chunk, three replicas, ack. "
                    "Search index written on the same PUT."
                ),
            ),
            camera=frame("client", "api", "router", "search", "namespace"),
            region_ids=["client", "api", "router", "namespace", "search"],
            layer_reveal=_RESOLVE,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="copies-become-fragments",
            title="Three copies become sixteen fragments",
            script=L(
                novice=(
                    "Down to where the data lives. After 32 pictures the "
                    "chunk is full. Keeping three whole copies for ever "
                    "would triple the cost, so the system changes the "
                    "protection. It cuts the chunk into 12 pieces and "
                    "works out 4 extra pieces from them, in such a way "
                    "that any 12 of the 16 can rebuild everything. The 16 "
                    "pieces are spread over the eight nodes and the "
                    "three copies are deleted. The chunk can now lose any "
                    "four pieces, or two whole nodes, and it takes a "
                    "third more disk than the pictures themselves where "
                    "it used to take three times as much. The name "
                    "written a moment ago did not change."
                ),
                standard=(
                    "At 128 MB the chunk is sealed and erasure coded in "
                    "place: 12 data fragments, 4 coding fragments, any 12 "
                    "of 16 sufficient, and the mirror copies dropped. On "
                    "eight nodes that is two fragments each in this "
                    "drawing, so two nodes can fail. Raw space per chunk "
                    "falls from 3 times the data to 16/12. It happens in "
                    "the background after the acknowledgement, and the "
                    "key is untouched because it names a chunk id, not a "
                    "place."
                ),
                expert=(
                    "Sealed at 128 MB, EC 12+4 in place, mirrors "
                    "dropped. 3.0x to 1.33x raw. Keys untouched."
                ),
            ),
            camera=frame("chunks", *first_eight, pad=3.0),
            region_ids=["chunks", *first_eight],
            layer_reveal=_BYTES,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="longer-not-deeper",
            title="A hundred and twenty million keys: longer, not deeper",
            script=L(
                novice=(
                    "Six months later the bucket holds 120 million "
                    "pictures, and one more arrives. Compare what lights "
                    "up now with what lit up for the very first picture. "
                    "It is the same: into an open chunk on three nodes, "
                    "one hash of the name, one line in the logbook. The "
                    "lookup count is 1, exactly as it was when the bucket "
                    "was empty. A folder holding 120 million things would "
                    "be slow to add to. This is not, because adding a "
                    "name has nothing to do with the other names. And the "
                    "depth counter still reads 1. The list got longer. It "
                    "has no way to get deeper."
                ),
                standard=(
                    "The bucket holds 120 million objects: 3,750,000 "
                    "sealed chunks, 480 TB in 640 TB raw. Object "
                    "120,000,001 is then written, and the twin compares "
                    "its path with the first object's: the same kinds of "
                    "region, one hash, one lookup, one journal entry. "
                    "Write cost depends on the key being written, not on "
                    "how many exist. Namespace depth is still 1 and "
                    "directories still 0; each partition simply holds "
                    "more entries."
                ),
                expert=(
                    "120 M objects; PUT #120,000,001 takes the same path "
                    "as #1. Depth 1, 0 directories."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["client", "api", "router", "namespace", "search", "chunks", *first_three],
            layer_reveal=_BYTES,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="listing-is-the-price",
            title="Listing is the price",
            script=L(
                novice=(
                    "Here is what giving up folders costs, and the tour "
                    "stays on it. Someone asks which pictures from camera "
                    "07 show a pedestrian. There is no camera 07 folder "
                    "to open. The only way to browse is to ask for the "
                    "list of names, and it comes a thousand names at a "
                    "time, each answer carrying a bookmark for the next. "
                    "For 120 million names that is 120,001 requests in a "
                    "row, about 80 minutes in this example. And the names "
                    "do not say what is in the pictures, so even then the "
                    "question is only half answered. There is also no "
                    "rename: to change a name the application must copy "
                    "the object and delete the old one."
                ),
                standard=(
                    "The honest cost. A flat namespace can be navigated "
                    "one way, by enumeration: 1,000 keys per request, "
                    "each page carrying the token for the next, so "
                    "120,000,001 keys are 120,001 sequential requests, "
                    "about 80 minutes at this twin's illustrative page "
                    "time. A prefix helps only when the question matches "
                    "how the keys were composed, left to right, and here "
                    "it does not. This is the longest stage of the "
                    "trace. The same missing tree is why S3 has no rename "
                    "or move, only copy and delete. Dell claims listing "
                    "three times faster in 4.4 than 4.3; it is still "
                    "enumeration."
                ),
                expert=(
                    "LIST: 120,001 sequential pages, ~80 min. No rename "
                    "either. The price of a flat key space."
                ),
            ),
            camera=frame("client", "api", "router", "namespace"),
            region_ids=["client", "api", "router", "namespace"],
            layer_reveal=_BYTES,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="search-follows-the-answer",
            title="Search is sized by the answer",
            script=L(
                novice=(
                    "Now the same question, asked differently. Remember "
                    "the two notes written into the search index with "
                    "every picture. The question goes to that index "
                    "instead, and the index already knows which pictures "
                    "are marked camera 07 and pedestrian: 42,000 of them. "
                    "It returns their names in 42 requests, under two "
                    "seconds. Look at the wide band. It is dark. The list "
                    "of 120 million names was not read. If the bucket "
                    "were ten times bigger and the same pictures "
                    "matched, it would still be 42 requests. Having given "
                    "up browsing, you ask for what you want. It only "
                    "works for notes someone chose to index when the "
                    "bucket was made."
                ),
                standard=(
                    "The same question as a metadata search on two "
                    "indexed fields. The search hop on the map reaches "
                    "the index and never the object table, so the keys "
                    "read are the 42,000 matches: 42 requests against "
                    "120,001, and the same 42 at any bucket size. "
                    "Navigation was given up and query replaces it. The "
                    "limits are real: up to 30 indexed fields per bucket, "
                    "chosen at bucket creation. Dell's AI-Optimized "
                    "Search extends this with S3 Tables, generally "
                    "available in ObjectScale 4.4, and S3 Vector, which "
                    "no source found here confirms has shipped."
                ),
                expert=(
                    "Indexed metadata query: 42 pages for 42,000 hits. "
                    "Cost follows matches, not objects."
                ),
            ),
            camera=frame("client", "api", "router", "search", "namespace"),
            region_ids=["client", "api", "router", "search"],
            layer_reveal=_BYTES,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="data-moves-keys-do-not",
            title="The data moves and the keys do not",
            script=L(
                novice=(
                    "A year in, eight more nodes are added, and all "
                    "sixteen columns light. The system moves half of all "
                    "the pieces, 30 million of them, onto the new nodes, "
                    "so each chunk ends with one piece on every node. "
                    "That is a great deal of data moving. The counter for "
                    "keys changed reads 0. A name does not say where its "
                    "data is. It points to a chunk number, and a second "
                    "list says where each chunk's pieces are. Only the "
                    "second list was rewritten. Every application that "
                    "knew a name before the move can use the same name "
                    "after it."
                ),
                standard=(
                    "The cluster doubles to 16 nodes and rebalances: 8 of "
                    "each chunk's 16 fragments move, 30 million in all, "
                    "and tolerance rises from two node failures to four. "
                    "Every chunk-table entry is rewritten and no "
                    "object-table entry is, because a key maps to a chunk "
                    "id and only the chunk id maps to places. Keys "
                    "changed: 0. Nothing is migrated from a client's "
                    "point of view. The placement rule is illustrative; "
                    "Smart Rebalance is Dell's, from ObjectScale 4.0."
                ),
                expert=(
                    "8 to 16 nodes: 30 M of 60 M fragments move; chunk "
                    "table rewritten; 0 keys change."
                ),
            ),
            camera=frame("mgmt", "chunks", *nodes, pad=1.0),
            region_ids=["mgmt", "chunks", *nodes],
            layer_reveal=_BYTES,
            trace_cursor=9,
            duration_ms=26_000,
        ),
        TourStep(
            id="same-key-years-later",
            title="The same key, three years later",
            script=L(
                novice=(
                    "Step back to the whole map. Three years after it was "
                    "stored, the first picture is asked for again, by "
                    "exactly the name it was given. Its three copies "
                    "became sixteen pieces, the pieces moved, and the "
                    "bucket is 120 million objects bigger. Finding it "
                    "works as it did on the first day: hash the name, "
                    "section 76, one lookup, read the one piece it sits in, done. The "
                    "depth is still 1, and the dashed tree never lit. "
                    "What you pay for that is a slow list and no rename. "
                    "The sizes, counts and times in this tour are made-up "
                    "round numbers chosen to be easy to follow. The way "
                    "it works is the way Dell documents it."
                ),
                standard=(
                    "GET by the original key, three years on: hash, "
                    "partition 76, one lookup to a chunk id, the chunk "
                    "table for where its fragments are now, the one data "
                    "fragment holding the frame read. The bytes were mirrored, coded and "
                    "moved, and the name never changed. Depth 1 and 0 "
                    "directories on every step; the cost was the listing "
                    "and the missing rename. Object size and count, node "
                    "counts, the partition count and all timings are "
                    "illustrative. The mechanism is Dell's documented "
                    "one."
                ),
                expert=(
                    "GET, same key: one lookup, one fragment. Depth 1 "
                    "throughout. Figures illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["client", "api", "router", "namespace", "chunks", nodes[0]],
            layer_reveal=_BYTES,
            trace_cursor=10,
            duration_ms=26_000,
        ),
        TourStep(
            id="slowest-fragment-sets-the-read",
            title="The slowest fragment sets the read",
            script=L(
                novice=(
                    "Now a big read, a 128 MB training file spread over "
                    "12 nodes. It is done only when the last piece "
                    "arrives, so one slow node, here node 7, makes the "
                    "whole read slow. Because any 12 of the 16 pieces "
                    "can rebuild the file, the system could ask for a "
                    "few spare pieces and keep the first 12 that come "
                    "back. That cuts the slow reads by about ten times, "
                    "and it costs every node extra work. For the small "
                    "picture it would mean reading 13 pieces to get one, "
                    "so it is not worth it. Dell does not say ObjectScale "
                    "does this; the times are made-up round numbers."
                ),
                standard=(
                    "A 128 MB shard touches all 12 data fragments, so the "
                    "read waits for the slowest node, and one slow node "
                    "sets it. Any 12 of the 16 fragments rebuild the "
                    "chunk, so issuing parity reads too and finishing on "
                    "the twelfth reply cuts the tail by about ten times, "
                    "at the price of load on every node. A 4 MB frame "
                    "touches one fragment, and hedging it would read 13, "
                    "so it is read plainly. Hedging is a design option "
                    "the code allows, not documented ObjectScale "
                    "behaviour; times and loads are illustrative."
                ),
                expert=(
                    "Wide read = max of 12; any 12 of 16 lets parity "
                    "hedge the slow node. Not documented behaviour; "
                    "figures illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["chunks", *nodes],
            layer_reveal=_OUTSIDE,
            trace_cursor=11,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="objectscale-tour",
        title="It scales because it gave up the tree",
        intro=L(
            novice=(
                "A guided walk through how storage with no folders keeps "
                "track of 120 million things, what that costs and what "
                "makes up for it, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one object's life in a flat "
                "namespace: the write, the hash, the erasure coding, the "
                "bucket at scale, a listing against a search, a "
                "rebalance, and the read. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated PUT to GET in a flat key space. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ObjectAnatomy) -> TourResponse:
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
