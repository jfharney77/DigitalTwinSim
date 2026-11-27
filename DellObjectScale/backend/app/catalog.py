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

from .anatomy import NODE_IDS
from .models import CatalogCategory, CatalogOption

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
                details=(
                    "Software-defined means the storage is a program, not "
                    "a box: you bring servers and Dell supplies and "
                    "supports the software. It was a technology preview "
                    "in 4.2 and reached general availability in 4.3. It "
                    "is one of the three platforms on which S3 over RDMA "
                    "is supported. The DellPowerFlex twin is the block "
                    "storage version of the same decision: ordinary "
                    "servers, no controller, every node taking part."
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
                details=(
                    "Every node serves the S3 endpoint, so a client can "
                    "be sent to any of them. ObjectScale 4.2 previewed an "
                    "integrated load balancer and 4.3 made it a "
                    "production feature; 4.4 added request throttling so "
                    "one tenant cannot starve another. Dell states "
                    "99.999% availability for ObjectScale, based on "
                    "request error rate estimates."
                ),
            ),
            CatalogOption(
                id="s3-rdma",
                name="S3 over RDMA",
                summary=(
                    "S3 requests carried by remote direct memory access, "
                    "generally available from release 4.4."
                ),
                details=(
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
            ),
            CatalogOption(
                id="no-rename",
                name="What is missing: rename, move, partial update",
                summary=(
                    "S3 has no request that renames an object, because "
                    "there is no directory entry to change."
                ),
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="partitioned-table",
                name="A table partitioned across the nodes",
                summary=(
                    "The object table is divided into partitions, each "
                    "owned by a node."
                ),
                details=(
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
            ),
            CatalogOption(
                id="prefix-convention",
                name="Prefixes: a naming convention",
                summary=(
                    "A listing can be limited to keys that start with a "
                    "given string, which is the nearest thing to a "
                    "folder."
                ),
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="ec-12-4",
                name="12+4, the default",
                summary=(
                    "Twelve data fragments and four coding fragments; "
                    "any twelve rebuild the chunk."
                ),
                details=(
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
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="s3-tables",
                name="S3 Tables",
                summary=(
                    "Apache Iceberg tables stored and managed in the "
                    "object store, generally available in release 4.4."
                ),
                details=(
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
                details=(
                    "Object Lock is the S3 feature for write once, read "
                    "many storage. In compliance mode a lock cannot be "
                    "removed, shortened or downgraded until it expires. "
                    "Dell's ECS documentation, which ObjectScale "
                    "inherits, says locked objects are also protected "
                    "from lifecycle deletion. Dell's guide suggests "
                    "trying retention settings in governance mode before "
                    "committing to compliance mode. The DellPowerProtect "
                    "twin models the same retention idea for backup "
                    "copies in a vault."
                ),
            ),
            CatalogOption(
                id="object-lock-governance",
                name="Governance mode and legal hold",
                summary=(
                    "A lock that a specially permitted user can lift, "
                    "and a hold with no end date."
                ),
                details=(
                    "In governance mode a user holding a specific "
                    "permission can remove or bypass the lock, which "
                    "protects against accidents more than against "
                    "insiders. A legal hold gives the same protection as "
                    "a retention period with no expiry and stays until "
                    "someone removes it. Dell's FAQ notes that its "
                    "older Advanced Retention Management features apply "
                    "only to the CAS interface, not to S3."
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
                details=(
                    "A global group spans sites. Chunks are replicated "
                    "asynchronously, so the most recent writes may not "
                    "have reached the other site when one fails. With "
                    "three or more sites the system can combine chunks "
                    "from different sites with XOR to cut the space the "
                    "extra copies take. The namespace stays one bucket "
                    "addressed by the same keys from any site."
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
                details=(
                    "Dell introduced Smart Rebalance in ObjectScale 4.0. "
                    "A key maps to a chunk id and the chunk table maps "
                    "that id to places, so moving fragments rewrites "
                    "chunk-table entries and leaves every key alone. "
                    "The twin's rebalance step doubles the cluster, "
                    "moves half the fragments and counts zero keys "
                    "changed. DellPowerScale makes the same promise for "
                    "files: growing is adding a node, never a migration."
                ),
            ),
            CatalogOption(
                id="no-object-limit",
                name="No per-bucket object limit",
                summary=(
                    "Dell's FAQ says there is no limit on the number of "
                    "objects in a bucket."
                ),
                details=(
                    "This is the claim the flat namespace exists to "
                    "support. A bucket does not get slower to write to "
                    "as it fills, because adding a key touches one "
                    "partition and no parent. What does grow with the "
                    "bucket is the time to list it, and the size of the "
                    "indexes each partition's node keeps."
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
                details=(
                    "A flat namespace moves design effort to the start. "
                    "The key layout, the fields to index and the "
                    "protection group are all cheap to choose at "
                    "creation and expensive to change with 120 million "
                    "objects in place. Release 4.2 added compression "
                    "settings per bucket, and 4.4 added request "
                    "throttling and Kafka as a destination for event "
                    "notifications."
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
