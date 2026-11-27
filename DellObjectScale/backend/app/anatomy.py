"""Object-path map data: Dell ObjectScale, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: sixteen node columns stand for a cluster of any size, and the
blocks are roles the software plays, not boxes in a rack (project scope
guardrail: a correct mental model over real counts).

Top to bottom, the map reads as the way a request is served:

* across the top, the **client**, the **S3 endpoint**, the **request
  handling** that hashes a key, the **metadata search index**, and
  **management** off to the side;
* below them, the **namespace**: the object table, drawn as one wide flat
  band with nothing inside it. It is the only place a key is resolved;
* below that, the **chunk layer**: 128 MB chunks, mirrored while they fill
  and erasure coded when sealed;
* along the bottom, sixteen identical **storage nodes**. Eight are in the
  cluster from the start; eight are added during the trace.

Down the right edge, tall and narrow, is the **directory tree** a file
system would keep in the namespace's place. It is drawn dashed, it is on no
path, and no step of the trace ever lights it.

``LINKS`` is the path as a directed graph. The engine follows the ``list``
and ``search`` hops to decide how many keys a question has to read, and the
tests pin that a search never reaches the object table.
"""

from __future__ import annotations

from .leveling import L
from .models import ObjectAnatomy, ObjectRegion, PathLink, Photo, SourceLink, Stat

#: Node columns drawn, and how many are in the cluster before the rebalance.
NODE_COUNT = 16
INITIAL_NODES = 8

NODE_IDS = [f"dn-{i}" for i in range(1, NODE_COUNT + 1)]

PATH_ILLO = Photo(
    url="/objectscale-flat-namespace.svg",
    caption=(
        "Two ways to hold the same five names, schematically: on the left, "
        "a directory tree, where reaching a file means opening each "
        "directory on its path; on the right, a flat table of keys, where "
        "the whole key is hashed once and the slashes mean nothing."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_NODE_DESC = (
    "One storage node: a server with its own drives, running the same "
    "ObjectScale services as every other node. There is no head node and no "
    "controller in front of the others; any node can take an S3 request, "
    "and every node holds some partitions of the tables and some pieces of "
    "the chunks. While a chunk is filling, three nodes each hold a full "
    "copy of it. Once it is sealed and erasure coded, its sixteen fragments "
    "are spread across the nodes, so in this drawing each of the first "
    "eight nodes holds two. Nodes 9 to 16 are drawn from the start and join "
    "the cluster in the rebalance step, after which every node holds one "
    "fragment of each chunk. In Dell's product a node is an XF960 "
    "(all-flash), an X7700 or X560 (disk), a PowerEdge server running "
    "ObjectScale Software-Defined, or an R7725xd in an Exascale rack. The "
    "node count and the even spread are this twin's illustration. The "
    "DellPowerFlex twin makes the same move for block storage: delete the "
    "controller and let every node take part."
)


def _nodes() -> list[ObjectRegion]:
    return [
        ObjectRegion(
            id=f"dn-{i}", kind="datanode", label=f"n{i}",
            x=3 + 5 * (i - 1), y=38, w=4.2, h=15, description=_NODE_DESC,
        )
        for i in range(1, NODE_COUNT + 1)
    ]


LINKS: list[PathLink] = [
    PathLink(a="client", b="api", kind="request"),
    PathLink(a="api", b="router", kind="request"),
    PathLink(a="router", b="namespace", kind="name"),
    PathLink(a="namespace", b="chunks", kind="name"),
    PathLink(a="router", b="chunks", kind="data"),
    *[PathLink(a="chunks", b=node, kind="data") for node in NODE_IDS],
    PathLink(a="router", b="namespace", kind="list"),
    PathLink(a="router", b="search", kind="search"),
]


ANATOMY = ObjectAnatomy(
    id="objectscale",
    name="Dell ObjectScale · object path",
    vendor="Dell Technologies",
    form_factor=(
        "Software-defined object storage, sold as appliances (XF960 "
        "all-flash, X7700 and X560 disk), as software on PowerEdge "
        "servers, and as the object personality of Dell Exascale"
    ),
    generation="ObjectScale 4.4 (August 2026); the 4.x line began in April 2025, when ECS and ObjectScale became one product",
    year=2026,
    width=100,
    height=57,
    overview=L(
        novice=(
            "A file system keeps files in folders inside folders. To open "
            "a file it looks in the top folder, then the next, then the "
            "next, and the whole arrangement has to be kept consistent "
            "every time something is renamed or moved. That bookkeeping is "
            "what gets hard when there are billions of files. Object "
            "storage gives the folders up. Dell ObjectScale stores each "
            "thing, called an object, under a single name called a key, "
            "inside a container called a bucket. A key can look like a "
            "path, with slashes in it, but the slashes mean nothing to the "
            "system: it is one string, looked up once in one big flat "
            "list. On the map that list is the wide band labelled "
            "namespace. Below it are the pieces that hold the data and the "
            "sixteen storage computers they sit on. The dashed column on "
            "the right is the folder tree a file system would have there. "
            "It is not part of ObjectScale and it never lights. Giving up "
            "folders has a price: there is no rename, and finding things "
            "by going through the list is slow when the list is long. A "
            "separate search index, top right, is the answer to that."
        ),
        plain=(
            "ObjectScale is Dell's object storage: applications store and "
            "fetch objects by key over the S3 protocol, the interface "
            "Amazon's storage service made standard. A bucket is one flat "
            "namespace. A key such as corpus/2026-11/cam-07/frame.jpg is a "
            "single string, not a path through directories; the system "
            "hashes it once to find the part of the object table that "
            "holds it. Because nothing is nested, the table can be split "
            "across any number of nodes. The map shows a request coming in "
            "at the top, the flat namespace as one wide band, the chunk "
            "layer that protects the data, and sixteen identical nodes. "
            "The dashed column is the directory tree that is not there. "
            "The cost of having no tree is at the API: no rename, and a "
            "listing that reads every key. A metadata search index, kept "
            "beside the table, answers questions without listing."
        ),
        standard=(
            "ObjectScale is Dell's software-defined object store, the "
            "successor to ECS since release 4.0 in April 2025. Clients "
            "speak S3. A bucket is a flat namespace of keys, and a key "
            "that looks like a path is a string with slashes in it: the "
            "handling node hashes the whole key once to find the partition "
            "of the object table that owns it, and no directory is "
            "consulted because none exists. With nothing nested there is "
            "no tree to keep globally consistent, so the table is "
            "partitioned across the nodes and grows by adding them. Data "
            "is packed into 128 MB chunks, triple mirrored while a chunk "
            "fills and erasure coded (12 data and 4 coding fragments by "
            "default) once it is sealed. The map draws that path top to "
            "bottom, with the namespace as the one flat band every key "
            "passes through and the directory tree it replaced drawn "
            "dashed and never used. The price is paid at the API: no "
            "rename, no partial update, and a listing that enumerates "
            "keys a thousand at a time. The metadata search index is the "
            "other half of the trade: having given up navigation, you ask "
            "for what you want by its attributes."
        ),
        technical=(
            "ObjectScale 4.x (ECS lineage). S3 front end on every node. "
            "Metadata lives in key-value tables partitioned across the "
            "nodes of a site; a service Dell calls vnest maps partitions "
            "to owners. Object table: key to chunk id, offset, length. "
            "Chunk table: chunk id to fragment locations. A write appends "
            "to an open 128 MB chunk (three copies for objects under 128 "
            "MB, inline erasure coding at or above), then the partition "
            "owner journals the key, the journal entry is replicated to "
            "three nodes, and the client is acknowledged; memory table "
            "and on-disk B+ tree follow in the background. Sealed chunks "
            "are erasure coded 12+4 (10+2, 24+4 and 24+2 also offered). "
            "Asserted in this twin: namespaceDepth = 1 and directories = "
            "0, computed from the key table; one lookup per key at 1 "
            "object and at 120 million; listRequests = ceil(objects / "
            "1,000); search cost follows matches, not objects; a rebalance "
            "changes chunk-table entries and no object-table entry. "
            "Geometry pinned: the namespace is one band at least ten times "
            "wider than tall, spanning every node, with no region inside "
            "another."
        ),
        expert=(
            "S3 object store, ECS lineage. Flat key space, hashed to "
            "partitioned object table; 128 MB chunks, mirror then 12+4. "
            "No rename; LIST is O(keys). Metadata search and S3 Tables "
            "replace navigation."
        ),
    ),
    regions=[
        ObjectRegion(
            id="client", kind="client", label="S3 client",
            x=3, y=3, w=14, h=9,
            description=(
                "An application that stores and fetches objects over S3, "
                "the HTTP interface Amazon's Simple Storage Service made "
                "the common language of object storage. It knows four "
                "things about an object: the endpoint to talk to, the "
                "bucket, the key, and its credentials. It does not mount "
                "anything and it never sees a directory. Everything it can "
                "do is a whole-object request: PUT writes an object, GET "
                "reads one, DELETE removes one, and a listing returns keys "
                "in pages. There is no request for rename or move. To "
                "change a key the client copies the object to the new key "
                "and deletes the old one, and to change the first part of "
                "ten million keys it does that ten million times. That is "
                "S3's interface, and it follows directly from the "
                "namespace having no directories to rename."
            ),
        ),
        ObjectRegion(
            id="api", kind="api", label="S3 endpoint",
            x=21, y=3, w=16, h=9,
            description=(
                "The S3-compatible front end. Every node runs it, and a "
                "load balancer spreads clients across them; ObjectScale "
                "4.3 made Dell's integrated load balancer a production "
                "feature. Requests arrive over HTTPS as TCP traffic. From "
                "release 4.4 Dell also offers S3 over RDMA as a generally "
                "available feature on the software-defined product, the "
                "XF960 and the EXF900: remote direct memory access, where "
                "the network card places data straight into the "
                "application's memory and the host processor does far less "
                "copying. Dell claims up to 99% lower processor use against "
                "ordinary S3 for that path; it changes how the bytes "
                "travel, not how a key is resolved."
            ),
        ),
        ObjectRegion(
            id="router", kind="router", label="Hash the whole key",
            x=41, y=3, w=18, h=9,
            description=(
                "What the node that received the request does with the "
                "key. It does not parse it. It takes the bucket and the "
                "whole key as one string, hashes it, and the hash names "
                "the partition of the object table that owns that key and "
                "so the node to ask. One step, whatever the key looks "
                "like and however many objects the bucket holds. Dell's "
                "high-availability paper says the tables are key-value "
                "pairs looked up through a hash function, that each table "
                "is divided into partitions spread across the nodes, and "
                "that a service called vnest keeps the map of which node "
                "owns which partition. The papers opened for this twin do "
                "not publish the rule that picks a partition or how many "
                "there are; hashing the key into 128 partitions is this "
                "twin's illustration of that mechanism. The same handler "
                "sends a search to the search index and a listing to the "
                "object table."
            ),
        ),
        ObjectRegion(
            id="search", kind="search", label="Metadata search index",
            x=63, y=3, w=20, h=9,
            description=(
                "The answer to having no tree to browse. When a bucket is "
                "created, up to 30 metadata fields can be named for "
                "indexing: system fields such as size and creation time, "
                "and user fields the application attaches to each object, "
                "such as a camera number or a label. Each write then adds "
                "an entry to the index, and a query returns the keys whose "
                "fields match without reading the rest of the bucket. Two "
                "limits are worth knowing. The fields are chosen when the "
                "bucket is created, so a question about a field nobody "
                "indexed still means a listing. And the index is kept on "
                "every write, which is work the write path pays. Dell's "
                "newer AI-Optimized Search goes further in two parts: S3 "
                "Tables, which stores Apache Iceberg tables in the object "
                "store for SQL engines and became generally available in "
                "ObjectScale 4.4, and S3 Vector, similarity search over "
                "vector indexes kept beside the objects, announced in "
                "October 2025 for the second half of 2026. No Dell source "
                "found for this twin confirms S3 Vector has shipped. The "
                "DellPowerScaleMetadataIQ twin solves the same problem "
                "for a file system, with an index kept off the cluster."
            ),
        ),
        ObjectRegion(
            id="mgmt", kind="management", label="Management",
            x=87, y=3, w=10, h=9,
            description=(
                "The management plane: the web interface and API an "
                "administrator uses to create buckets, add nodes, set "
                "protection schemes and quotas, and watch capacity. It is "
                "drawn off to the side because no request for an object "
                "passes through it. In the trace it lights once, when "
                "eight nodes are added and the cluster redistributes "
                "fragments onto them; Dell introduced Smart Rebalance for "
                "that in ObjectScale 4.0. Dell's AIOps service, the "
                "subject of the DellCloudIQ twin, watches ObjectScale "
                "systems alongside the rest of an estate."
            ),
        ),
        ObjectRegion(
            id="namespace", kind="namespace",
            label="Flat namespace · object table: key → chunk",
            x=3, y=17, w=80, h=5,
            description=(
                "The namespace: one table that maps each key to the chunk "
                "that holds its bytes, with an offset and a length. It is "
                "drawn as a single flat band with nothing inside it "
                "because that is what it is. There are no directories, so "
                "a key such as corpus/2026-11/cam-07/clip-0412/"
                "frame-000123.jpg is not five nested things; it is one "
                "entry. Nothing has to be walked to find it and no parent "
                "has to be locked to add a sibling, which is what lets the "
                "table be cut into partitions and spread across every "
                "node. The band spans all sixteen node columns for that "
                "reason. Growing the bucket makes the band's table longer "
                "and never deeper. Dell's FAQ states there is no limit on "
                "the number of objects in a bucket. A write is durable "
                "once the owning node has logged the key and chunk id to "
                "the table's journal and three nodes hold that entry; the "
                "sorted on-disk form, a B+ tree, is updated afterwards. "
                "The DellPowerScale twin is the sibling argument: OneFS "
                "kept the directory tree and removed the volume, where "
                "this removes the tree."
            ),
        ),
        ObjectRegion(
            id="chunks", kind="erasure",
            label="Chunk table · 128 MB chunks, mirrored then 12+4 erasure coded",
            x=3, y=27, w=80, h=6,
            description=(
                "Where the bytes go. ObjectScale does not store an object "
                "as a file; it appends it to a chunk, a 128 MB container "
                "that holds data from many objects of one bucket. A "
                "second table, the chunk table, records where each chunk "
                "physically is. While a chunk is filling, objects smaller "
                "than 128 MB are written as three full copies on three "
                "nodes. When the chunk is full it is sealed and erasure "
                "coded in place: cut into 12 data fragments, with 4 coding "
                "fragments computed from them, and the chunk can be "
                "rebuilt from any 12 of the 16. The three copies are then "
                "dropped. Objects of 128 MB or more skip the copies and "
                "are erasure coded as they arrive. Dell also offers 10+2, "
                "and from ObjectScale 4.3, 24+4 and 24+2. Dell quotes "
                "eleven nines of durability for ObjectScale; that is "
                "Dell's figure, and this twin counts only how many "
                "fragments and nodes can be lost. Because a key points at "
                "a chunk id and not at a place, fragments can move between "
                "nodes without any key changing."
            ),
        ),
        *_nodes(),
        ObjectRegion(
            id="tree", kind="ghost", label="Directory tree: not here",
            x=87, y=17, w=10, h=36,
            description=(
                "What a file system keeps where the flat band is: "
                "directories inside directories, each one a list that "
                "must be opened to find the next. It is drawn tall and "
                "narrow because a tree has depth, and dashed because "
                "ObjectScale does not have one. Resolving the trace's key "
                "through a tree would take five lookups, one per "
                "component, where the flat table takes one. The larger "
                "cost is consistency: a rename or a move in a tree is a "
                "change to a structure every client shares, and keeping "
                "that structure correct across many servers is what limits "
                "how far a single file namespace can be spread. No step of "
                "the trace lights this block. It is not a claim that "
                "trees are bad. A tree gives rename, move and browsing "
                "for almost nothing, and applications that depend on those "
                "are the hard part of moving to object storage."
            ),
        ),
    ],
    links=LINKS,
    stats=[
        Stat(label="Current release", value="ObjectScale 4.4, August 2026 (Dell's release contents page)"),
        Stat(label="Lineage", value="ECS and ObjectScale converged as ObjectScale 4.0 in April 2025"),
        Stat(label="Interface", value="S3 over HTTPS; S3 over RDMA generally available from 4.4 on software-defined, XF960 and EXF900"),
        Stat(label="Chunk size", value="128 MB"),
        Stat(label="Protection", value="Triple mirror while a chunk fills (objects under 128 MB), then 12+4; 10+2, 24+4 and 24+2 also offered"),
        Stat(label="Durability", value="99.999999999%, eleven nines (Dell's figure)"),
        Stat(label="Objects per bucket", value="No limit, per Dell's FAQ"),
        Stat(label="Metadata search", value="Up to 30 indexed fields per bucket, chosen when the bucket is created"),
        Stat(label="Partition rule and count", value="Not published in the Dell papers opened; 128 here is illustrative"),
        Stat(label="This twin's example", value="120 million objects of 4 MB, 8 nodes growing to 16, depth 1 throughout (illustrative)"),
    ],
    photo=PATH_ILLO,
    sources=[
        SourceLink(
            label="Dell Info Hub — Dell ObjectScale Release Contents (updated November 2026): releases 4.0 to 4.4, platforms, S3 Tables and S3 over RDMA status",
            url="https://www.dell.com/en-us/infohub/articles/dell-objectscale-release-contents",
        ),
        SourceLink(
            label="Dell Info Hub — Dell ObjectScale Technical FAQ (October 2026): durability, chunk size, erasure coding schemes, no object limit per bucket (first 100,000 characters read)",
            url="https://www.dell.com/en-us/infohub/articles/dell-objectscale-technical-faq",
        ),
        SourceLink(
            label="Dell Info Hub — Dell ObjectScale High Availability Design (H16344.14, May 2026): tables, partitions, vnest, journal, write acknowledgement (first half read)",
            url="https://www.dell.com/en-us/infohub/articles/dell-objectscale-high-availability-design-1",
        ),
        SourceLink(
            label="Dell Info Hub — Dell Exascale Storage Platform (H04744.2, November 2026): ObjectScale as a personality on the PowerEdge R7725xd",
            url="https://www.dell.com/en-us/infohub/articles/dell-exascale-storage-platform",
        ),
        SourceLink(
            label="Dell blog — Activate More Data, Spend Less (26 August 2026): ObjectScale X7700 and the 4.4 features, with Dell's listing-speed footnote",
            url="https://www.dell.com/en-us/blog/activate-more-data-spend-less/",
        ),
        SourceLink(
            label="Dell blog — Dell AI Data Platform Innovations Announced at SuperComputing 2025: S3 Tables and S3 Vector described",
            url="https://www.dell.com/en-us/blog/dell-ai-data-platform-innovations-announced-at-supercomputing-2025/",
        ),
        SourceLink(
            label="Dell Info Hub — ObjectScale General Best Practices: metadata search limits and Object Lock (read as a search excerpt)",
            url="https://infohub.delltechnologies.com/en-us/l/dell-objectscale-general-best-practices-1/objectscale-extensions-1/",
        ),
        SourceLink(
            label="Dell blog — Power AI Innovation: All-Flash ObjectScale XF960 with 4.1 (read as a search excerpt)",
            url="https://www.dell.com/en-us/blog/power-ai-innovation-all-flash-objectscale-xf960-with-4-1/",
        ),
        SourceLink(
            label="Blocks & Files (16 November 2026): Exascale as a hardware base for ObjectScale, PowerScale and Lightning personalities",
            url="https://www.blocksandfiles.com/flash/2026/11/16/dell-ai-factory-news-blast-headlined-by-liquid-cooled-storage/5310114",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
OBJECT_INTRO_TITLE = L(
    novice="How storage with no folders finds one thing among 120 million",
    plain="What a flat namespace costs and what it buys, followed through one object",
    standard="It scales because it gave up the tree",
    technical="Hash, journal, chunk, 12+4; LIST against indexed search",
    expert="Flat key space: PUT to GET at 120 M objects",
)

OBJECT_INTRO = L(
    novice=(
        "Follow one object, a single camera frame, from the moment it is "
        "stored to the moment it is fetched three years later. Its name "
        "looks like a path with folders in it, but there are no folders: "
        "the counter for namespace depth on the right reads 1 the whole "
        "way through, and the counter for directories reads 0. The bucket "
        "grows from one object to 120 million and storing the next one "
        "works exactly as the first did. Then someone asks a question "
        "about what is in the bucket. Going through the list of names "
        "takes 120,001 requests and the playback stays on that step the "
        "longest, because it is the real price of having no folders. The "
        "same question put to the search index takes 42."
    ),
    plain=(
        "The trace writes one object to an ObjectScale bucket, grows the "
        "bucket to 120 million objects, asks one question of it two ways, "
        "doubles the cluster, and reads the object back. The key is "
        "hashed once and resolved in one lookup at every size; the "
        "namespace depth stays 1 and the directory count stays 0. Listing "
        "the bucket reads every key, a thousand per request, and is the "
        "longest stage. The metadata search index answers the same "
        "question by reading only the matches."
    ),
    standard=(
        "The life of one object. A PUT lands its bytes in an open chunk as "
        "three copies, the whole key is hashed once to a partition of the "
        "object table, one journal entry is written and the client is "
        "acknowledged; later the chunk is sealed and erasure coded 12+4. "
        "The bucket then grows to 120 million objects and the next PUT is "
        "unchanged. Every step carries the ledger: namespace depth, which "
        "exists to be 1; directories, which exists to be 0; lookups per "
        "key against what a tree would need; and, once the question is "
        "asked, the requests a listing takes against the requests a "
        "search takes. Object sizes, node counts, the partition count "
        "and all timings are illustrative; the mechanism is the one "
        "Dell documents."
    ),
    technical=(
        "Step 0: empty bucket. Steps 1-3: PUT, three copies of an open "
        "chunk, key hashed to partition 76 of 128, journal entry, "
        "acknowledgement. Step 4: chunk sealed, 12+4. Steps 5-6: 120 M "
        "objects, 3,750,000 chunks, 480 TB logical in 640 TB raw; the "
        "next PUT is one lookup. Step 7: LIST, 120,001 requests (max "
        "dwell). Step 8: metadata search, 42 requests. Step 9: 8 to 16 "
        "nodes, half the fragments move, 0 keys change. Step 10: GET by "
        "the same key."
    ),
    expert=(
        "PUT, hash, journal, 12+4, grow to 120 M, LIST vs search, "
        "rebalance, GET. Depth 1 throughout."
    ),
)
