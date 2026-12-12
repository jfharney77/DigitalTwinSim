"""Component catalog for the ObjectScale twin — backend data, not frontend
code, exactly like the other twins. Categories map onto the object-path
map's regions via ``region_ids`` so the UI can light up where an option
lives. Copy is written for a technically skilled reader new to object
storage: bucket, key, chunk, erasure coding, partition and Object Lock are
spelled out on first use. Facts come from Dell's Info Hub papers and blogs
listed in ``anatomy.py``; what Dell has not published, or what this build
could not confirm, is said to be so, and the twin's own readings are
labelled as such."""

from __future__ import annotations

from twinkit.glossary import term

from .anatomy import NODE_IDS
from .leveling import L
from .models import CatalogCategory, CatalogOption
from .rebalance import plan as _rebalance_plan

# The rebalance step's duration and orders (DCI-124), computed, so the copy
# below cannot drift from the engine.
_JOB = _rebalance_plan()
_BY = {o.id: o for o in _JOB.orders}

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="deployment",
        name="Deployment form",
        blurb=(
            "ObjectScale is software. The same object store is sold as an "
            "appliance with Dell hardware under it, as software for "
            "servers you already run, and as one personality of the "
            "Exascale rack."
        ),
        limits="ECS and ObjectScale became one product at release 4.0 (April 2025); the current release is 4.4 (August 2026)",
        region_ids=[*NODE_IDS],
        options=[
            CatalogOption(
                id="appliance-xf960",
                name="ObjectScale XF960: all-flash appliance",
                summary=(
                    "The all-flash node, introduced with ObjectScale 4.1 "
                    "in August 2025 and aimed at AI and analytics data."
                ),
                details=(
                    "An appliance is a node Dell ships with the software "
                    "installed and supports as one thing. The XF960 holds "
                    "NVMe flash drives; Dell's release contents page "
                    "records 122 TB drives and scaling to seven racks "
                    "from release 4.3. On all-flash systems the on-disk "
                    "index chunks are triple mirrored where disk systems "
                    "erasure code them. It replaces the earlier EXF900, "
                    "and 4.3 added a node refresh path from one to the "
                    "other. The node columns on this twin's map are not "
                    "any particular model."
                ),
            ),
            CatalogOption(
                id="appliance-x7700",
                name="ObjectScale X7700: dense disk appliance",
                summary=(
                    "The hard-disk capacity tier, launched with release "
                    "4.4 in August 2026."
                ),
                details=(
                    "Dell describes the X7700 as a 1U compute and 4U "
                    "storage design in which compute and capacity scale "
                    "separately, and as the dense disk tier of the Dell "
                    "AI Data Platform. Dell claims 45% more capacity in "
                    "the same footprint than the previous ECS EX5000; "
                    "the footnote compares a planned X7700 configuration. "
                    "The release contents page names the model X7700S "
                    "and allows it to be mixed with EX5000 nodes. The "
                    "smaller X560 arrived with release 4.0. Dell "
                    "publishes no per-node capacity in the pages opened "
                    "for this twin."
                ),
            ),
            CatalogOption(
                id="software-defined",
                name="ObjectScale Software-Defined",
                summary=(
                    "The same object store installed on qualified "
                    "PowerEdge servers, generally available from release "
                    "4.3 (April 2026)."
                ),
                details=L(
                    standard=(
                        "Software-defined means the storage is a program, not "
                        "a box: you bring servers and Dell supplies and "
                        "supports the software. It was a technology preview "
                        "in 4.2 and reached general availability in 4.3. It "
                        "is one of the three platforms on which S3 over RDMA "
                        "is supported. The DellPowerFlex twin is the block "
                        "storage version of the same decision: ordinary "
                        "servers, no controller, every node taking part."
                    ),
                    novice=(
                        "Storage is often bought as a sealed machine. "
                        "Software-defined storage is sold the other way: you "
                        "supply ordinary servers, and Dell supplies the program "
                        "that turns them into a storage system and supports it. "
                        "For ObjectScale this was offered as an early trial in "
                        "release 4.2 and as a finished product in 4.3. It is one "
                        "of three platforms on which the faster network path, S3 "
                        "over RDMA, is supported. The DellPowerFlex twin shows "
                        "the same choice made for block storage: ordinary "
                        "servers, no special controller, and every server doing a "
                        "share of the work."
                    ),
                    expert=(
                        "Customer servers, Dell software and support. Technology "
                        "preview in 4.2, GA in 4.3. One of the three platforms "
                        "supporting S3 over RDMA. DellPowerFlex is the block "
                        "counterpart."
                    ),
                ),
            ),
            CatalogOption(
                id="exascale-personality",
                name="Object personality of Dell Exascale",
                summary=(
                    "ObjectScale as one of the storage engines that can "
                    "run on an Exascale node, the PowerEdge R7725xd."
                ),
                details=(
                    "Dell Exascale is a storage hardware base on which a "
                    "node runs PowerScale (file), ObjectScale (object) or "
                    "the Lightning parallel file system; block storage "
                    "with PowerFlex is targeted for the first half of "
                    "2027. Dell's Exascale paper says the platform was "
                    "released in August 2026, that some or all nodes can "
                    "be re-licensed from one engine to another without a "
                    "hardware change, and that deployments start at 10 "
                    "PB. It also says ObjectScale on these nodes supports "
                    "S3 over RDMA. The DellExascale twin covers the "
                    "parallel file path on the same hardware; this twin "
                    "is the object path, a different answer for a "
                    "different access pattern."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="s3-api",
        name="The S3 interface",
        blurb=(
            "Applications reach ObjectScale through S3, the HTTP interface "
            "that Amazon's Simple Storage Service made the common language "
            "of object storage. What that interface leaves out matters as "
            "much as what it has."
        ),
        limits="Whole-object operations only: PUT, GET, DELETE, copy and list; no rename, no move, no update in place",
        region_ids=["client", "api"],
        options=[
            CatalogOption(
                id="s3-https",
                name="S3 over HTTPS",
                summary=(
                    "The ordinary path: requests over TCP to any node, "
                    "spread by a load balancer."
                ),
                details=L(
                    standard=(
                        "Every node serves the S3 endpoint, so a client can "
                        "be sent to any of them. ObjectScale 4.2 previewed an "
                        "integrated load balancer and 4.3 made it a "
                        "production feature; 4.4 added request throttling so "
                        "one tenant cannot starve another. Dell states "
                        "99.999% availability for ObjectScale, based on "
                        "request error rate estimates."
                    ),
                    novice=(
                        "A node is one of the servers that make up the store. "
                        "Every node can take a request, so it does not matter "
                        "which one a program is sent to. A load balancer, a piece "
                        "of software that shares incoming requests out between "
                        "the nodes, does the sending. ObjectScale 4.2 offered a "
                        "built-in one as a trial and 4.3 made it ready for real "
                        "use. Release 4.4 added a limit on how fast any one "
                        "customer of the store can send requests, so that one "
                        "cannot crowd out another. Dell states 99.999% "
                        "availability for ObjectScale, a figure it bases on "
                        "estimates of how often a request fails."
                    ),
                    expert=(
                        "Any node serves S3. Integrated load balancer previewed "
                        "in 4.2, production in 4.3; per-tenant request throttling "
                        "in 4.4. Dell states 99.999% availability from request "
                        "error rate estimates."
                    ),
                ),
            ),
            CatalogOption(
                id="s3-rdma",
                name="S3 over RDMA",
                summary=(
                    "S3 requests carried by remote direct memory access, "
                    "generally available from release 4.4."
                ),
                details=L(
                    standard=(
                        "RDMA lets a network card place data directly in an "
                        "application's memory, so the processor spends far "
                        "less time copying bytes. It was a technology preview "
                        "in 4.2 and 4.3 and, per Dell's release contents "
                        "page, generally available in 4.4 on the "
                        "software-defined product, the XF960 and the EXF900. "
                        "Dell claims up to 99% lower processor use than "
                        "ordinary S3. It is meant for GPU servers reading "
                        "training data and checkpoints. It changes how bytes "
                        "travel and nothing about how a key is resolved."
                    ),
                    novice=(
                        "Normally, when data arrives over a network, the "
                        "computer's processor has to copy it from place to place "
                        "before the program that asked for it can use it. RDMA, "
                        "remote direct memory access, lets the network card put "
                        "the data straight into the program's memory, so the "
                        "processor does far less copying. ObjectScale offered "
                        "this as a trial in releases 4.2 and 4.3. Dell's release "
                        "contents page says it is a finished feature in 4.4 on "
                        "the software-defined product and on the XF960 and EXF900 "
                        "appliances. Dell claims the processor does up to 99% "
                        "less work than with ordinary S3. It is meant for servers "
                        "full of GPUs that read huge amounts of training data. It "
                        "changes how the bytes are carried. It changes nothing "
                        "about how an object is found."
                    ),
                    expert=(
                        "NIC places data directly in application memory. Preview "
                        "in 4.2 and 4.3; GA in 4.4 on software-defined, XF960 and "
                        "EXF900 per the release contents page. Dell claims up to "
                        "99% lower processor use than ordinary S3. For GPU "
                        "servers reading training data and checkpoints. Transport "
                        "only; key resolution is unchanged."
                    ),
                ),
            ),
            CatalogOption(
                id="no-rename",
                name="What is missing: rename, move, partial update",
                summary=(
                    "S3 has no request that renames an object, because "
                    "there is no directory entry to change."
                ),
                details=L(
                    standard=(
                        "In a file system a rename edits one directory entry "
                        "and everything beneath it follows. In a flat "
                        "namespace a key is the object's whole identity, so "
                        "changing it means copying the object to a new key "
                        "and deleting the old one. Renaming what looks like a "
                        "folder of ten million objects is ten million copies "
                        "and ten million deletes. An object also cannot be "
                        "edited in place; it is replaced whole. Applications "
                        "written for files often rely on rename to publish a "
                        "finished file atomically, and that habit is the "
                        "hardest part of moving them to object storage. "
                        "ObjectScale 4.1 added S3FS, a way to mount a bucket "
                        "as a file system; it presents files and does not put "
                        "a tree back in the namespace."
                    ),
                    novice=(
                        "On an ordinary computer, renaming a folder is quick. The "
                        "folder is one entry in a list, and everything inside it "
                        "follows along. An object store has no folders. An "
                        "object's key, its full name, is the only thing that "
                        "identifies it. To change a key you have to copy the "
                        "whole object under the new name and then delete the old "
                        "one. If ten million objects share the beginning of their "
                        "names and you want to change that beginning, that is ten "
                        "million copies and ten million deletes. You also cannot "
                        "change part of an object. You replace all of it. Many "
                        "programs written for files save their work under a "
                        "temporary name and rename it when it is complete, so "
                        "that nobody ever sees a half-written file. Programs with "
                        "that habit are the hardest ones to move to object "
                        "storage. ObjectScale 4.1 added S3FS, which lets a bucket "
                        "be opened as if it were a file system. It shows the "
                        "objects as files. It does not put real folders back."
                    ),
                    expert=(
                        "A tree rename edits one directory entry; in a flat "
                        "namespace the key is the identity, so rename is copy "
                        "plus delete per object. Ten million objects under a "
                        "'folder' is ten million of each. No in-place edit "
                        "either. Rename-to-publish is the hard habit to migrate. "
                        "S3FS (4.1) mounts a bucket as a file system without "
                        "restoring a tree."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="namespace",
        name="The flat namespace",
        blurb=(
            "A bucket is one table of keys. This is the decision "
            "everything else follows from: nothing is nested, so nothing "
            "has to be walked or kept consistent as a hierarchy."
        ),
        limits="No limit on objects per bucket, per Dell's FAQ; the partition count and rule are not in the Dell papers opened for this twin",
        region_ids=["router", "namespace"],
        options=[
            CatalogOption(
                id="flat-keys",
                name="Keys, not paths",
                summary=(
                    "A key is one string; slashes in it are characters, "
                    "not directory separators."
                ),
                details=L(
                    standard=(
                        "The object table maps each whole key to the chunk "
                        "that holds its bytes. Resolving a key is one lookup, "
                        "whatever the key looks like and however many "
                        "objects the bucket holds. This twin builds that "
                        "table from sample keys and measures it: depth 1, no "
                        "directories. The DellPowerScale twin is the sibling "
                        "argument. OneFS kept the directory tree and removed "
                        "the volume, so file storage grows without "
                        "migration; ObjectScale removed the tree, so the "
                        "namespace itself can be split across nodes. "
                        "PhysicsStorage carries ObjectScale as one of its "
                        "product personalities if you want the capacity "
                        "arithmetic as a simulator."
                    ),
                    novice=(
                        "A bucket keeps one long list, the object table. Each "
                        "line pairs an object's full name, its key, with the "
                        "place its contents are kept. Finding an object means "
                        "looking up one line. That is true however long the name "
                        "is, however many slashes it has, and however many "
                        "objects the bucket holds. This twin builds such a table "
                        "from sample names and measures it: it is one level deep "
                        "and has no folders. The DellPowerScale twin shows the "
                        "opposite choice. Its file system kept the folders and "
                        "got rid of separate volumes, so file storage can grow "
                        "without moving data. ObjectScale got rid of the folders, "
                        "so the list itself can be divided between many servers. "
                        "PhysicsStorage includes ObjectScale as one of its "
                        "products if you want to work through the capacity sums "
                        "in a simulator."
                    ),
                    expert=(
                        "The object table maps whole key to chunk: one lookup at "
                        "any key shape and any bucket size. Measured here at "
                        "depth 1 with no directories. DellPowerScale is the "
                        "sibling argument (OneFS kept the tree and removed the "
                        "volume); PhysicsStorage carries ObjectScale as a "
                        "personality."
                    ),
                ),
            ),
            CatalogOption(
                id="partitioned-table",
                name="A table partitioned across the nodes",
                summary=(
                    "The object table is divided into partitions, each "
                    "owned by a node."
                ),
                details=L(
                    standard=(
                        "Dell's high-availability paper describes key-value "
                        "tables found through a hash function, each divided "
                        "into partitions distributed across the nodes of a "
                        "site, with a service called vnest keeping the map "
                        "of partition owners. A write is logged to the "
                        "owning partition's journal, replicated to three "
                        "nodes, and acknowledged; a memory table and an "
                        "on-disk B+ tree, a sorted index structure, follow "
                        "in the background. Hashing the key to choose among "
                        "128 partitions is this twin's illustration. A B+ "
                        "tree inside one partition is an index on one node; "
                        "it is not a hierarchy clients can see."
                    ),
                    novice=(
                        "The list of names is too big for one server, so it is "
                        "cut into parts called partitions, and the partitions are "
                        "shared out between the servers at a site. A hash "
                        "function, a calculation that turns any name into a "
                        "number, decides which partition a name belongs to. A "
                        "service called vnest keeps track of which server holds "
                        "each partition. All of that comes from Dell's paper on "
                        "high availability. When an object is written, a note of "
                        "it is added to that partition's journal, a running log, "
                        "and copied to three servers. Only then is the program "
                        "told the write succeeded. Tidier, sorted records are "
                        "brought up to date afterwards: one held in memory, and "
                        "one on disk called a B+ tree. The figure of 128 "
                        "partitions is this twin's own example. The B+ tree is a "
                        "filing method inside one server. It is not a set of "
                        "folders anyone outside can see."
                    ),
                    expert=(
                        "Per Dell's HA paper: hash-addressed key-value tables, "
                        "partitioned across a site's nodes, ownership mapped by "
                        "vnest. A write is journaled, replicated to three nodes "
                        "and acknowledged; memtable and on-disk B+ tree follow. "
                        "128 partitions is this twin's illustration. The B+ tree "
                        "is a per-node index, not a client-visible hierarchy."
                    ),
                ),
            ),
            CatalogOption(
                id="prefix-convention",
                name="Prefixes: a naming convention",
                summary=(
                    "A listing can be limited to keys that start with a "
                    "given string, which is the nearest thing to a "
                    "folder."
                ),
                details=L(
                    standard=(
                        "Because keys are kept sorted, a listing can ask for "
                        "only those beginning with a prefix, and with a "
                        "delimiter it can summarise what would be "
                        "subfolders. This is why browsing tools can show "
                        "folders in a bucket. It is a convention on names. "
                        "It helps only when the question matches the order "
                        "the key was composed in: keys that start with the "
                        "month can be listed by month and not by camera. "
                        "Deciding the key layout is therefore a design "
                        "decision made once, and hard to change, since "
                        "changing it means renaming."
                    ),
                    novice=(
                        "Names in a bucket are kept in alphabetical order. That "
                        "makes it cheap to ask for every name that starts with "
                        "the same letters, called a prefix. With one more option, "
                        "the answer can group names at the next slash, which "
                        "looks just like a list of subfolders. This is how tools "
                        "manage to show folders inside a bucket. They are only a "
                        "habit in how things are named. The trick works when your "
                        "question follows the order the names were built in. If "
                        "every name starts with the month, you can list one month "
                        "easily, but you cannot list one camera. So the pattern "
                        "for names has to be decided once, at the start, and it "
                        "is hard to change later, because changing a name means "
                        "copying the object."
                    ),
                    expert=(
                        "Sorted keys allow prefix-limited listings, and a "
                        "delimiter summarises pseudo-subfolders. A naming "
                        "convention only: it helps when the query matches key "
                        "composition order. Key layout is a one-time decision, "
                        "since changing it means renaming."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protection",
        name="Chunks and erasure coding",
        blurb=(
            "Bytes are packed into 128 MB chunks. A chunk is protected by "
            "three copies while it fills and by erasure coding once it is "
            "sealed."
        ),
        limits="Dell quotes eleven nines of durability; schemes are 12+4, 10+2, and from release 4.3, 24+4 and 24+2",
        region_ids=["chunks", *NODE_IDS],
        options=[
            CatalogOption(
                id="mirror-then-ec",
                name="Triple mirror, then erasure code in place",
                summary=(
                    "Objects under 128 MB are written as three copies and "
                    "converted when their chunk is sealed."
                ),
                details=L(
                    standard=(
                        "Erasure coding cuts data into fragments and "
                        "computes extra coding fragments so that the "
                        "original can be rebuilt from a subset. Dell's FAQ "
                        "says a chunk holding objects smaller than 128 MB is "
                        "triple mirrored and then erasure coded in place, "
                        "and that objects of 128 MB or more are erasure "
                        "coded inline as they arrive. The conversion happens "
                        "after the client has been acknowledged. Until it "
                        "does, the data takes three times its size."
                    ),
                    novice=(
                        "There are two ways to make sure data survives a broken "
                        "drive or server. The simple way is to keep three full "
                        "copies. The thrifty way is erasure coding: the data is "
                        "cut into pieces, and a few extra pieces are worked out "
                        "from them, so that the original can be rebuilt even if "
                        "some pieces are lost. ObjectScale uses both, one after "
                        "the other. Dell's FAQ says that objects smaller than 128 "
                        "MB are first kept as three copies and are later erasure "
                        "coded where they sit, and that objects of 128 MB or more "
                        "are erasure coded as they arrive. The change happens "
                        "after the program has already been told its write is "
                        "safe. Until it happens, the data takes up three times "
                        "its own size."
                    ),
                    expert=(
                        "Per Dell's FAQ: chunks of sub-128 MB objects are triple "
                        "mirrored, then erasure coded in place; objects of 128 MB "
                        "or more are coded inline. Conversion follows the "
                        "acknowledgement; until then the data occupies 3x."
                    ),
                ),
            ),
            CatalogOption(
                id="ec-12-4",
                name="12+4, the default",
                summary=(
                    "Twelve data fragments and four coding fragments; "
                    "any twelve rebuild the chunk."
                ),
                details=L(
                    standard=(
                        "Raw space is 16/12 of the data, about 1.33 times. "
                        "Four fragments can be lost. How many nodes can be "
                        "lost depends on how many nodes there are to spread "
                        "sixteen fragments over: Dell's papers give the "
                        "minimum as four or five nodes, depending on the "
                        "document, with one node failure tolerated at that "
                        "size. This twin deals two fragments to each of "
                        "eight nodes and one to each of sixteen, which is an "
                        "illustration of the principle and not Dell's "
                        "placement algorithm."
                    ),
                    novice=(
                        "Here each block of data is cut into twelve pieces and "
                        "four extra pieces are worked out from them, making "
                        "sixteen. Any twelve of the sixteen are enough to rebuild "
                        "the data, so four can be lost. Storing sixteen pieces "
                        "where twelve would hold the data means using about 1.33 "
                        "times the space. How many whole servers can fail is a "
                        "separate question. It depends on how many servers there "
                        "are to spread the sixteen pieces over. Dell's papers "
                        "give the smallest allowed cluster as four or five "
                        "servers, depending on which document you read, and at "
                        "that size one server can fail safely. In this twin each "
                        "of eight servers gets two pieces, and later each of "
                        "sixteen gets one. That shows the principle. It is not "
                        "the method Dell's software actually uses to place "
                        "pieces."
                    ),
                    expert=(
                        "Overhead 16/12, about 1.33x; four fragment losses "
                        "tolerated. Node tolerance depends on spread: Dell's "
                        "minimum is four or five nodes depending on the document, "
                        "tolerating one node failure. Two fragments per node on "
                        "eight nodes and one on sixteen is this twin's "
                        "illustration, not Dell's placement algorithm."
                    ),
                ),
            ),
            CatalogOption(
                id="ec-10-2",
                name="10+2, for larger sites",
                summary=(
                    "Ten data and two coding fragments: less overhead, "
                    "two losses tolerated."
                ),
                details=(
                    "Raw space is 1.2 times the data. Dell's "
                    "high-availability paper gives a minimum of six "
                    "nodes and its FAQ gives seven. It suits cold data "
                    "on many nodes, where the chance of three "
                    "simultaneous failures in one chunk is small and "
                    "the saved capacity is large."
                ),
            ),
            CatalogOption(
                id="ec-24",
                name="24+4 and 24+2",
                summary=(
                    "Wider schemes added in ObjectScale 4.3 for large "
                    "clusters."
                ),
                details=(
                    "With 24 data fragments the overhead falls to 28/24 "
                    "or 26/24 of the data. Dell's tables start 24+4 at "
                    "eight nodes and 24+2 at fourteen. 24+4 was a "
                    "technology preview in 4.2. Wider schemes cost more "
                    "work to rebuild a lost fragment, since more "
                    "fragments must be read."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="listing",
        name="Listing",
        blurb=(
            "The cost of having no tree. The only way to navigate a flat "
            "namespace is to enumerate it, a page of keys at a time."
        ),
        limits="1,000 keys per request in the S3 listing interface, pages fetched in sequence; assumed here for ObjectScale as an S3-compatible store",
        region_ids=["router", "namespace"],
        options=[
            CatalogOption(
                id="list-pages",
                name="Paged listing",
                summary=(
                    "A listing returns keys in sorted order, a page at a "
                    "time, each page carrying a token for the next."
                ),
                details=L(
                    standard=(
                        "Because each response carries the continuation "
                        "token for the next request, pages cannot be fetched "
                        "in parallel without knowing the key layout in "
                        "advance. Listing a bucket of 120 million keys is "
                        "120,000 requests. This is the longest stage in the "
                        "twin's trace, on purpose. Workloads that list "
                        "constantly, such as tools that treat a bucket as a "
                        "directory to scan, are the ones a flat namespace "
                        "serves worst."
                    ),
                    novice=(
                        "To see what is in a bucket you ask for a list of names, "
                        "and the answer comes a page at a time. Each page ends "
                        "with a marker that says where the next page starts. You "
                        "cannot ask for page two until page one has arrived, so "
                        "the pages cannot be fetched side by side to save time, "
                        "unless you already know how the names are laid out. A "
                        "bucket of 120 million names, at a thousand names a page, "
                        "takes 120,000 requests one after another. This is the "
                        "longest step in the twin's trace, and it was made so on "
                        "purpose. Programs that list constantly, such as tools "
                        "that treat a bucket like a folder to look through, are "
                        "the ones this kind of storage serves worst."
                    ),
                    expert=(
                        "Each page carries the token for the next, so pages "
                        "cannot be fetched in parallel without prior knowledge of "
                        "the key layout. 120 million keys is 120,000 requests: "
                        "the trace's longest stage by design. List-heavy "
                        "workloads are the worst case for a flat namespace."
                    ),
                ),
            ),
            CatalogOption(
                id="listing-speedups",
                name="Dell's listing improvements",
                summary=(
                    "Releases 4.1 and 4.4 both made listing faster; "
                    "neither makes it something other than enumeration."
                ),
                details=(
                    "Dell's release contents page credits 4.1 with up to "
                    "three times faster object listing in multi-site "
                    "environments and 4.4 with listing prefetch. Dell's "
                    "August 2026 blog claims listing up to three times "
                    "faster in 4.4 than in 4.3, from internal testing in "
                    "July 2026. Those are Dell's figures. This twin's 40 "
                    "ms per page is illustrative and is not derived from "
                    "them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="search",
        name="Search in place of navigation",
        blurb=(
            "Having given up browsing, object storage has to be asked "
            "for things by what they are. This is where Dell's recent "
            "work on ObjectScale has gone."
        ),
        limits="Metadata search: up to 30 indexed fields per bucket, chosen at bucket creation; S3 Vector not confirmed as shipped",
        region_ids=["search"],
        options=[
            CatalogOption(
                id="metadata-search",
                name="Metadata search",
                summary=(
                    "An index over chosen system and user metadata "
                    "fields, queried through an S3 extension."
                ),
                details=L(
                    standard=(
                        "Metadata is the set of facts stored with an object: "
                        "its size and dates, and any name-value pairs the "
                        "application attaches. Dell's best-practices guide "
                        "says a bucket can index up to 30 system and user "
                        "fields and that they are configured when the bucket "
                        "is created. A query then returns matching keys "
                        "without listing the bucket, which is the search "
                        "step of this twin's trace. The index is updated on "
                        "every write, and a field nobody chose cannot be "
                        "searched. The DellPowerScaleMetadataIQ twin shows "
                        "the file-system counterpart, where the index is "
                        "built off the cluster on a schedule and so trails "
                        "the files by minutes."
                    ),
                    novice=(
                        "Every object carries a few facts about itself, called "
                        "metadata: its size, when it was made, and any labels the "
                        "program chose to attach, such as which camera took a "
                        "picture. A bucket can keep an index of some of those "
                        "facts, in the way a book's index lists where each "
                        "subject appears. Dell's best-practices guide says up to "
                        "30 facts can be indexed and that they are chosen when "
                        "the bucket is created. After that, a question such as "
                        "which objects carry a certain label is answered from the "
                        "index, with no need to read through every name in the "
                        "bucket. That is the search step in this twin's trace. "
                        "There are two costs. The index has to be updated every "
                        "time an object is written, and a fact nobody chose to "
                        "index cannot be searched. The DellPowerScaleMetadataIQ "
                        "twin shows the same idea for a file system, where the "
                        "index is built on a schedule outside the storage and so "
                        "runs a few minutes behind."
                    ),
                    expert=(
                        "Up to 30 system and user metadata fields indexed per "
                        "bucket, fixed at bucket creation (Dell's best-practices "
                        "guide). A query returns matching keys without a listing: "
                        "the trace's search step. Index maintained on every "
                        "write; unindexed fields are unsearchable. "
                        "DellPowerScaleMetadataIQ is the off-cluster, scheduled "
                        "file counterpart."
                    ),
                ),
            ),
            CatalogOption(
                id="s3-tables",
                name="S3 Tables",
                summary=(
                    "Apache Iceberg tables stored and managed in the "
                    "object store, generally available in release 4.4."
                ),
                details=L(
                    standard=(
                        "Iceberg is an open format that describes a set of "
                        "data files as one table that SQL engines such as "
                        "Spark and Trino can query. S3 Tables puts that in "
                        "ObjectScale itself: it was a technology preview in "
                        "4.3 and production-ready in 4.4. Dell claims up to "
                        "4.5 times faster queries from internal testing in "
                        "September 2025. It is one half of what Dell calls "
                        "AI-Optimized Search. The DellDataLakehouse twin is "
                        "the query engine's side of this: there the query "
                        "travels to the data, and object storage holding "
                        "table files is what it most often travels to."
                    ),
                    novice=(
                        "Much business data lives in tables, rows and columns "
                        "that are queried with a language called SQL. Apache "
                        "Iceberg is a free, open way of describing a large "
                        "collection of data files as a single table, so that "
                        "query programs such as Spark and Trino can treat it as "
                        "one. S3 Tables builds that into ObjectScale itself. It "
                        "was offered as a trial in release 4.3 and declared ready "
                        "for real use in 4.4. Dell claims queries run up to 4.5 "
                        "times faster, based on its own tests in September 2025. "
                        "It is one of the two parts of what Dell calls "
                        "AI-Optimized Search. The DellDataLakehouse twin shows "
                        "the other side of this arrangement, the program that "
                        "runs the queries. There the query is sent to wherever "
                        "the data is kept, and an object store holding table "
                        "files is the most common place for it to go."
                    ),
                    expert=(
                        "S3 Tables manages Apache Iceberg tables in the object "
                        "store for engines such as Spark and Trino: preview in "
                        "4.3, production in 4.4. Dell claims up to 4.5x faster "
                        "queries (internal testing, September 2025). One half of "
                        "AI-Optimized Search; DellDataLakehouse is the "
                        "query-engine side."
                    ),
                ),
            ),
            CatalogOption(
                id="s3-vector",
                name="S3 Vector",
                summary=(
                    "Similarity search over vector indexes kept beside "
                    "the objects; announced, and not confirmed as "
                    "shipped."
                ),
                details=(
                    "A vector is a list of numbers a model produces to "
                    "represent what a document or image means, so that "
                    "similar things have nearby vectors. Dell announced "
                    "S3 Vector in October 2025 for the second half of "
                    "2026, with a preliminary internal result of "
                    "sub-second queries over billions of vectors. "
                    "Dell's release contents page, updated November "
                    "2026, does not list it in any release through 4.4, "
                    "and no source found for this twin says it is "
                    "generally available. The unbuilt DellAIDataPlatform "
                    "spec in this repo is about the search and embedding "
                    "path that would sit on top of it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="immutability",
        name="Object Lock and retention",
        blurb=(
            "An object can be made impossible to delete or overwrite "
            "until a date passes. Whole-object writes make this simpler "
            "than it is for files."
        ),
        limits="S3 Object Lock in governance and compliance modes, plus legal hold; details here are from Dell's best-practices guide, read as a search excerpt",
        region_ids=["namespace"],
        options=[
            CatalogOption(
                id="object-lock-compliance",
                name="Compliance mode",
                summary=(
                    "A retention period nobody can shorten or remove, "
                    "administrators included."
                ),
                details=L(
                    standard=(
                        "Object Lock is "
                        + term(
                            "Object Lock",
                            "the S3 feature for write once, read many storage"
                        )
                        + ". In compliance mode a lock cannot be removed, shortened "
                        "or downgraded until it expires. Dell's ECS documentation, "
                        "which ObjectScale inherits, says locked objects are also "
                        "protected from lifecycle deletion. Dell's guide suggests "
                        "trying retention settings in governance mode before "
                        "committing to compliance mode. The DellPowerProtect twin "
                        "models the same retention idea for backup copies in a "
                        "vault."
                    ),
                    novice=(
                        "Some records must be kept exactly as they were written, "
                        "for a set number of years. Object Lock is the feature "
                        "that does this: it stops an object from being deleted or "
                        "replaced until a chosen date. In its strict form, "
                        "compliance mode, nobody can remove the lock, shorten it "
                        "or weaken it before it runs out, and that includes the "
                        "people who run the system. Dell's documentation for ECS, "
                        "the product ObjectScale grew out of, says locked objects "
                        "are also safe from the automatic clean-up rules that "
                        "delete old data. Because a compliance lock cannot be "
                        "undone, Dell's guide suggests trying your settings in "
                        "the gentler governance mode first. The DellPowerProtect "
                        "twin uses the same idea to protect backup copies in a "
                        "vault."
                    ),
                    expert=(
                        "S3 WORM. In compliance mode a lock cannot be removed, "
                        "shortened or downgraded before expiry, by anyone. Per "
                        "Dell's ECS documentation, locked objects are also exempt "
                        "from lifecycle deletion. Dell's guide advises trialling "
                        "retention in governance mode first. DellPowerProtect "
                        "models the same retention for vault copies."
                    ),
                ),
            ),
            CatalogOption(
                id="object-lock-governance",
                name="Governance mode and legal hold",
                summary=(
                    "A lock that a specially permitted user can lift, "
                    "and a hold with no end date."
                ),
                details=L(
                    standard=(
                        "In governance mode a user holding a specific permission "
                        "can remove or bypass the lock, which protects against "
                        "accidents more than against insiders. A legal hold "
                        + term(
                            "legal hold",
                            "gives the same protection as a retention period with "
                            "no expiry and stays until someone removes it"
                        )
                        + ". Dell's FAQ notes that its older Advanced Retention "
                        "Management features apply only to the CAS interface, not "
                        "to S3."
                    ),
                    novice=(
                        "Governance mode is the gentler kind of lock. A person "
                        "who has been given one particular permission can lift "
                        "the lock or work around it. It therefore guards well "
                        "against mistakes, and less well against someone inside "
                        "the organisation who means harm. A legal hold is a "
                        "separate switch. It protects an object in the same way "
                        "but has no end date, and it stays until somebody removes "
                        "it. Dell's FAQ adds that its older set of retention "
                        "features works only through a different interface called "
                        "CAS, and not through S3."
                    ),
                    expert=(
                        "Governance mode: a user with a specific permission can "
                        "remove or bypass the lock, so it guards against accident "
                        "more than insiders. Legal hold: the same protection with "
                        "no expiry, until removed. Advanced Retention Management "
                        "applies to CAS only, per Dell's FAQ."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="replication",
        name="Replication across sites",
        blurb=(
            "Protection inside one site is erasure coding. Protection "
            "against losing a site is replication, set per bucket."
        ),
        limits="Replication is asynchronous, per Dell's FAQ; replication groups are assigned at the bucket level",
        region_ids=["chunks"],
        options=[
            CatalogOption(
                id="local-group",
                name="Local replication group",
                summary=(
                    "Data protected within one site against disk and "
                    "node failures."
                ),
                details=(
                    "A replication group defines where a bucket's data "
                    "is protected. A local group keeps it in one site, "
                    "which Dell's documents call a virtual data center, "
                    "relying on mirroring and erasure coding as the "
                    "trace shows."
                ),
            ),
            CatalogOption(
                id="global-group",
                name="Global replication group",
                summary=(
                    "Data protected across two or more sites, so a whole "
                    "site can be lost."
                ),
                details=L(
                    standard=(
                        "A global group spans sites. Chunks are replicated "
                        "asynchronously, so the most recent writes may not "
                        "have reached the other site when one fails. With "
                        "three or more sites the system can combine chunks "
                        "from different sites with XOR to cut the space the "
                        "extra copies take. The namespace stays one bucket "
                        "addressed by the same keys from any site."
                    ),
                    novice=(
                        "To survive the loss of a whole building, a bucket's data "
                        "can be copied to other sites. A global group is the "
                        "setting that says which sites. The copying is "
                        "asynchronous, which means it happens a little after the "
                        "original write. If a site fails, the newest writes may "
                        "not yet have reached the others. With three or more "
                        "sites, the system can save space by combining blocks "
                        "from different sites using a piece of arithmetic called "
                        "XOR, so the extra copies take up less room. To the "
                        "programs using it, there is still one bucket, and the "
                        "same names work from any site."
                    ),
                    expert=(
                        "Spans sites with asynchronous chunk replication, so the "
                        "latest writes may be missing on failover. With three or "
                        "more sites, chunks from different sites are XORed to cut "
                        "replica overhead. One bucket, same keys, from any site."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale",
        name="Growing the cluster",
        blurb=(
            "Capacity is added a node at a time. The data spreads onto "
            "new nodes and the keys do not notice."
        ),
        limits="XF960 clusters scale to seven racks from release 4.3; Exascale deployments start at 10 PB (both Dell's statements)",
        region_ids=["mgmt", *NODE_IDS],
        options=[
            CatalogOption(
                id="add-nodes-rebalance",
                name="Add nodes and rebalance",
                summary=(
                    "New nodes join and existing chunk fragments are "
                    "redistributed onto them."
                ),
                details=L(
                    standard=(
                        "Dell introduced Smart Rebalance in ObjectScale 4.0. "
                        "A key maps to a chunk id and the chunk table maps "
                        "that id to places, so moving fragments rewrites "
                        "chunk-table entries and leaves every key alone. "
                        "The twin's rebalance step doubles the cluster, "
                        "moves half the fragments and counts zero keys "
                        "changed. DellPowerScale makes the same promise for "
                        "files: growing is adding a node, never a migration."
                    ),
                    novice=(
                        "When new servers are added, the stored pieces of data "
                        "are spread out again so the new servers carry their "
                        "share. Dell introduced this in ObjectScale 4.0 and calls "
                        "it Smart Rebalance. It works without disturbing anyone "
                        "because of two separate lists. One list pairs each "
                        "object's name with the number of a block of data. The "
                        "other pairs each block number with the places its pieces "
                        "are kept. Moving pieces changes only the second list, so "
                        "no object's name or entry changes. In this twin's trace "
                        "the cluster doubles in size, half the pieces move, and "
                        "the count of names changed is zero. DellPowerScale makes "
                        "the same promise for files: to grow, you add a server, "
                        "and nothing has to be moved by hand."
                    ),
                    expert=(
                        "Smart Rebalance, from 4.0. Key maps to chunk id and the "
                        "chunk table maps id to locations, so moving fragments "
                        "rewrites chunk-table entries only. The twin doubles the "
                        "cluster, moves half the fragments and counts zero keys "
                        "changed. DellPowerScale promises the same for files."
                    ),
                ),
            ),
            CatalogOption(
                id="rebalance-order",
                name="Rebalance order (illustrative)",
                summary=(
                    "Moving all of one chunk's fragments together halves "
                    "the time each chunk waits for the wider protection."
                ),
                details=L(
                    standard=(
                        "A rebalance is a copy job, and it takes as long as "
                        "the copy takes. In the twin's trace the moved "
                        f"fragments hold {_JOB.moved_tb} TB, {_JOB.per_node_tb} TB out "
                        "of each old node and the same into each new one. "
                        f"At an illustrative {_JOB.mb_s_per_node} MB/s into each "
                        f"new node that is {_JOB.hours:.1f} hours; Dell "
                        "publishes no Smart Rebalance rate. A chunk survives "
                        f"{_JOB.tolerance_after} node losses only when all eight "
                        "of its moved fragments have landed, and "
                        f"{_JOB.tolerance_during} until then. So the order "
                        "matters. Moving every chunk's ninth fragment, then "
                        "every tenth, finishes no chunk until seven eighths "
                        "of the job is done, and a chunk waits "
                        f"{_BY['index'].exposure_hours:.1f} hours on average. "
                        f"A random order gives {_BY['random'].exposure_hours:.1f}. "
                        "Finishing eight chunks at a time gives "
                        f"{_BY['chunk'].exposure_hours:.1f}, half the job. "
                        "These orders are the twin's model on its own "
                        "placement, not a description of how Dell's "
                        "scheduler works, and hours at the lower tolerance "
                        "are not a chance of losing data."
                    ),
                    novice=(
                        "Spreading data onto new servers means copying it, "
                        "and copying takes time. In this twin's example the "
                        f"pieces that move hold {_JOB.moved_tb} terabytes. If "
                        f"each new server takes in {_JOB.mb_s_per_node} "
                        "megabytes a second, a made-up but reasonable speed, "
                        f"the job takes about {_JOB.hours:.1f} hours. Dell "
                        "does not publish a speed. While the job runs, a "
                        "block of data is only as safe as before, able to "
                        f"lose {_JOB.tolerance_during} servers, until all "
                        "eight of its moving pieces have arrived. Then it "
                        f"can lose {_JOB.tolerance_after}. So it matters what "
                        "gets copied first. If the system copies one piece "
                        "of every block, then a second piece of every block, "
                        "and so on, no block is finished until the job is "
                        "nearly over, and a block waits "
                        f"{_BY['index'].exposure_hours:.1f} hours on average. "
                        "Copying in no particular order is hardly better: "
                        f"{_BY['random'].exposure_hours:.1f} hours. Copying "
                        "all eight pieces of a few blocks, then the next "
                        "few, finishes blocks steadily from the first hour, "
                        "and the average wait is "
                        f"{_BY['chunk'].exposure_hours:.1f} hours, half the "
                        "job. This compares three orders the twin made up. "
                        "It does not say which one Dell's product uses, and "
                        "the hours are not a chance of losing data."
                    ),
                    expert=(
                        f"{_JOB.moved_tb} TB moves, {_JOB.per_node_tb} TB per "
                        f"node; {_JOB.hours:.1f} h at an illustrative "
                        f"{_JOB.mb_s_per_node} MB/s per new node (no Dell "
                        "figure). A chunk reaches tolerance "
                        f"{_JOB.tolerance_after} when its eighth fragment "
                        "lands. Mean time at tolerance "
                        f"{_JOB.tolerance_during}: index order 15/16 of the "
                        f"job ({_BY['index'].exposure_hours:.1f} h), random "
                        f"8/9 ({_BY['random'].exposure_hours:.1f} h), "
                        "chunk-major 1/2 "
                        f"({_BY['chunk'].exposure_hours:.1f} h). The twin's "
                        "model, not Smart Rebalance's scheduler; not a loss "
                        "probability."
                    ),
                ),
            ),
            CatalogOption(
                id="no-object-limit",
                name="No per-bucket object limit",
                summary=(
                    "Dell's FAQ says there is no limit on the number of "
                    "objects in a bucket."
                ),
                details=L(
                    standard=(
                        "This is the claim the flat namespace exists to "
                        "support. A bucket does not get slower to write to "
                        "as it fills, because adding a key touches one "
                        "partition and no parent. What does grow with the "
                        "bucket is the time to list it, and the size of the "
                        "indexes each partition's node keeps."
                    ),
                    novice=(
                        "Dell says a bucket can hold any number of objects. The "
                        "design with no folders exists to make that true. Adding "
                        "a name means adding one line to one part of the list. No "
                        "folder above it has to be updated, so writing to a very "
                        "full bucket is no slower than writing to an empty one. "
                        "Two things do grow as the bucket grows. Listing "
                        "everything in it takes longer, and the records each "
                        "server keeps for its part of the list get bigger."
                    ),
                    expert=(
                        "Adding a key touches one partition and no parent, so "
                        "write cost does not rise with bucket size. What grows is "
                        "listing time and each partition's index."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ai-platform",
        name="AI data platform and GPU access",
        blurb=(
            "Dell positions ObjectScale as the object storage engine of "
            "the Dell AI Data Platform, feeding GPU servers."
        ),
        limits="No source found for this twin describes an NVIDIA-Certified Storage listing for ObjectScale",
        region_ids=["api", "search"],
        options=[
            CatalogOption(
                id="ai-data-platform",
                name="Storage engine of the Dell AI Data Platform",
                summary=(
                    "ObjectScale holds the corpus; data engines above it "
                    "index, search and query it."
                ),
                details=(
                    "Dell's AI Data Platform pairs storage engines, "
                    "PowerScale and ObjectScale, with data engines for "
                    "search, analytics and orchestration. Dell's August "
                    "2026 blog calls the X7700 the dense object storage "
                    "engine of that platform. Further platform updates "
                    "were announced in November 2026 for availability "
                    "from December 2026. The DellDataLakehouse twin in "
                    "this repo covers the federated query engine, and "
                    "the DellAIDataPlatform spec the pipeline as a "
                    "whole."
                ),
            ),
            CatalogOption(
                id="nvidia-validation",
                name="NVIDIA validation: not confirmed",
                summary=(
                    "This twin's original spec expected NVIDIA-Certified "
                    "Storage validation in the second quarter of 2026; "
                    "no source found says it happened."
                ),
                details=(
                    "The NVIDIA storage certifications found while "
                    "building this twin were for PowerScale. What is "
                    "documented for ObjectScale is integration: S3 over "
                    "RDMA works with NVIDIA's libraries for moving data "
                    "straight to GPU memory, and Dell describes using it "
                    "to offload a language model's key-value cache to "
                    "object storage. Treat any certification claim as "
                    "something to check with Dell."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=(
            "The management plane creates buckets, sets protection and "
            "adds nodes. No object request passes through it."
        ),
        limits="Per-bucket settings such as indexed fields and Object Lock are fixed or hard to change after creation",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="bucket-settings",
                name="Bucket settings chosen up front",
                summary=(
                    "Indexed metadata fields, the replication group and "
                    "Object Lock are decided when a bucket is created."
                ),
                details=L(
                    standard=(
                        "A flat namespace moves design effort to the start. "
                        "The key layout, the fields to index and the "
                        "protection group are all cheap to choose at "
                        "creation and expensive to change with 120 million "
                        "objects in place. Release 4.2 added compression "
                        "settings per bucket, and 4.4 added request "
                        "throttling and Kafka as a destination for event "
                        "notifications."
                    ),
                    novice=(
                        "With this kind of storage, the important choices come at "
                        "the beginning. How objects are named, which facts about "
                        "them are indexed for searching, and where copies are "
                        "kept are all easy to choose when a bucket is created. "
                        "They are costly to change once 120 million objects are "
                        "in it. Later releases added a few more settings for each "
                        "bucket: compression in 4.2, and in 4.4 a limit on "
                        "request rates and the option to send notices of events "
                        "to Kafka, a widely used system for passing messages "
                        "between programs."
                    ),
                    expert=(
                        "Key layout, indexed fields and protection group are "
                        "cheap at creation and expensive at 120 million objects. "
                        "Per-bucket compression in 4.2; request throttling and "
                        "Kafka event notification in 4.4."
                    ),
                ),
            ),
            CatalogOption(
                id="aiops",
                name="Dell AIOps",
                summary=(
                    "Health, capacity and performance monitoring from "
                    "Dell's cloud service."
                ),
                details=(
                    "Dell's AIOps service, formerly CloudIQ, collects "
                    "telemetry from storage systems and reports health "
                    "scores and capacity forecasts. The DellCloudIQ "
                    "twin follows a batch of that telemetry from "
                    "collection to an insight."
                ),
            ),
        ],
    ),
]
