"""Query-path map data: the Dell Data Lakehouse, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: four workers stand for however many a cluster has, and three
sources stand for the fifty-odd kinds the engine has connectors for (project
scope guardrail: a correct mental model over real counts).

Left to right, the map reads as the direction the question travels:

* the **client** that asks;
* the **coordinator**, with the **catalog** under it. It parses, plans and
  schedules, and it sits to the left of the workers, off the line between
  the workers and the data;
* four identical **workers**, the engine's hands;
* a narrow **network** strip, the one boundary in the picture. Everything to
  its right is data where it already lives; everything to its left is the
  engine, which stores none;
* the three **sources**: an Iceberg table with Dell **object storage**
  directly beneath it, a PostgreSQL database, and a set of CSV files.

Under the engine, on its side of the strip, is the **warehouse copy** an
extract-and-load design would fill before the first question. It is drawn
dashed and no step of the trace ever lights it.

The geometry lessons, all pinned by tests: every source is strictly right of
the network strip and every engine part strictly left; the coordinator is
left of the workers, never between them and the data; the workers are
identical; the object store lies directly under the lake table and spans
it; and the ghost warehouse sits on the engine's side of the boundary.
"""

from __future__ import annotations

from .leveling import L
from .models import LakehouseAnatomy, LakehouseRegion, Photo, SourceLink, Stat

PATH_ILLO = Photo(
    url="/lakehouse-query-path.svg",
    caption=(
        "The query travels to the data, schematically: on the left, three "
        "sources copied whole into a warehouse before any question; on the "
        "right, one query sent to the three sources and only matching rows "
        "coming back."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_WORKER_DESC = (
    "One worker node of the Dell Data Analytics Engine, standing for as many "
    "as the cluster has. Workers do the reading and the computing: each "
    "takes splits (sections of a table to scan) from the coordinator, "
    "fetches the data from the source, and runs filters, joins and "
    "aggregates in memory, passing rows to other workers between stages. "
    "Dell's compute node for this role is the DDAE660, built on the 1U "
    "PowerEdge R660. A worker keeps no table data between queries, apart "
    "from the optional Warp Speed index and cache on its local SSDs."
)


def _worker(i: int) -> LakehouseRegion:
    return LakehouseRegion(
        id=f"worker-w{i}", kind="worker", label=f"Worker {i}",
        x=38, y=6 + 11 * (i - 1), w=14, h=9, description=_WORKER_DESC,
    )


ANATOMY = LakehouseAnatomy(
    id="data-lakehouse",
    name="Dell Data Lakehouse · federated query path",
    vendor="Dell Technologies (engine powered by Starburst, built on Trino)",
    form_factor=(
        "Turnkey cluster: PowerEdge R660-based compute nodes plus Dell "
        "S3-compatible object storage"
    ),
    generation=(
        "Launched March 2024; since 2025 part of the Dell AI Data Platform"
    ),
    year=2024,
    width=100,
    height=64,
    overview=L(
        novice=(
            "A company's data usually lives in several places: a database "
            "behind the sales system, a pile of files exported from an old "
            "application, and a very large store of history. The traditional "
            "way to ask one question across all of them is to copy "
            "everything into a single large database first, called a data "
            "warehouse, and keep that copy up to date for ever after. The "
            "Dell Data Lakehouse works the other way round. Its engine holds "
            "no data. It takes a question written in SQL, the standard "
            "database language, works out which system holds each piece, "
            "and sends each system the part of the question it can answer. "
            "Only the rows that match come back, and the engine combines "
            "them. The map shows that journey from left to right: the "
            "person asking, a coordinator that plans, four workers that "
            "fetch and combine, a thin strip marking the network, and three "
            "places data lives. The dashed box under the engine is the "
            "warehouse copy that is never made. Dell sells this as a "
            "ready-built system of servers, software and storage; the "
            "engine is made by a company called Starburst from open-source "
            "software named Trino."
        ),
        plain=(
            "The Dell Data Lakehouse is a turnkey system for running SQL "
            "over data wherever it sits. Its query engine, the Dell Data "
            "Analytics Engine, is powered by Starburst, a commercial "
            "distribution of open-source Trino. It runs as one coordinator "
            "and a set of workers on PowerEdge servers, with Dell object "
            "storage (ECS or ObjectScale) holding lakehouse tables in open "
            "formats such as Apache Iceberg. The engine stores nothing "
            "itself. A query is planned by the coordinator, pushed down to "
            "each source as far as that source allows, scanned in parallel "
            "by the workers, and joined at the engine. The map draws that "
            "path left to right, with the network as the one boundary, and "
            "the warehouse copy this design avoids drawn dashed. Dell "
            "launched it in March 2024 and now positions it inside the Dell "
            "AI Data Platform."
        ),
        standard=(
            "The Dell Data Lakehouse pairs a query engine with storage and "
            "sells them as one system. The engine is the Dell Data Analytics "
            "Engine, powered by Starburst, which is a commercial "
            "distribution of Trino, the open-source distributed SQL engine: "
            "one coordinator that parses, plans and schedules, and workers "
            "that scan and compute, on PowerEdge R660-based nodes. The "
            "storage is Dell S3-compatible object storage (ECS, ObjectScale "
            "or PowerScale) holding tables in open formats: Iceberg, Delta "
            "Lake, Hudi. The engine also reaches outside the lake through "
            "connectors, more than 50 by Dell's count, so one SQL statement "
            "can join a lakehouse table to an operational database without "
            "first copying either. That is federation, and the map draws "
            "its path: client, coordinator and catalog, workers, the "
            "network boundary, then the sources, with the warehouse copy an "
            "extract-and-load design would need drawn dashed and never "
            "built. Dell launched the product in March 2024; its current spec "
            "sheet (April 2026) is titled Dell AI Data Platform, where this "
            "engine sits beside Spark-based processing, search and "
            "orchestration engines."
        ),
        technical=(
            "Dell Data Lakehouse, now under the Dell AI Data Platform: Dell "
            "Data Analytics Engine (Starburst Enterprise, tracking releases "
            "429-e to 480-e; Trino MPP SQL) on DDAE660 nodes (PowerEdge "
            "R660), three control-plane nodes per cluster plus coordinator "
            "and N workers, Kubernetes-based system software; S3 storage on "
            "ECS EX500/EXF900, ObjectScale XF960 or PowerScale. Iceberg, "
            "Delta Lake, Hudi and Hive tables; internal Hive metastore; 50+ "
            "connectors (Dell). Federation by connector pushdown: predicate, "
            "projection, aggregate, join (same catalog only), limit, top-N, "
            "per connector. Asserted in this twin: copiedToWarehouseGb = 0 "
            "on every step; scope = left at source + moved; a source "
            "without pushdown leaves 0 rows behind; the join lights no "
            "source. Geometry pinned: sources right of the network strip, "
            "engine left, coordinator off the worker-to-source line."
        ),
        expert=(
            "Starburst/Trino MPP on R660 nodes over ECS/ObjectScale S3; "
            "Iceberg, Delta, Hudi; 50+ connectors. Federation by per-"
            "connector pushdown; engine stateless. March 2024; now in Dell "
            "AI Data Platform."
        ),
    ),
    regions=[
        LakehouseRegion(
            id="client", kind="client", label="SQL client",
            x=2, y=20, w=11, h=14,
            description=(
                "Whatever asks the question: a business-intelligence tool, a "
                "notebook, an application, or a person at a SQL prompt, "
                "connected over JDBC, ODBC or the engine's client protocol. "
                "The client sees one SQL endpoint with many catalogs in it "
                "and does not need to know that each catalog is a different "
                "system. In October 2025 Dell announced an MCP (Model Context "
                "Protocol) server for the engine, with a first release "
                "slated for February 2026, so that an AI agent can be the "
                "client."
            ),
        ),
        LakehouseRegion(
            id="coordinator", kind="coordinator", label="Coordinator",
            x=17, y=10, w=15, h=16,
            description=(
                "The engine's single entry point. In Trino's own words the "
                "coordinator is responsible for parsing statements, planning "
                "queries and managing workers. It turns SQL into a "
                "distributed plan, asks each connector what it can push "
                "down, cuts the scans into splits and hands them to "
                "workers. It reads metadata, not table data: during a scan "
                "the bytes go from source to worker without passing through "
                "it, which is why it is drawn to the left of the workers and "
                "not between them and the sources. It does carry the final "
                "result back to the client. Dell's spec sheet says that if "
                "the coordinator fails, its service moves temporarily to a "
                "worker node."
            ),
        ),
        LakehouseRegion(
            id="catalog", kind="catalog", label="Catalog + metastore",
            x=17, y=30, w=15, h=10,
            description=(
                "Where the engine learns what tables exist and where they "
                "are. Each catalog is a configured connection to one source "
                "through one connector. For lake tables the engine also "
                "needs a metastore, the service that maps a table name to "
                "its files; Dell's system includes an internal Hive "
                "metastore, and its spec sheet also names AWS Glue and "
                "PostgreSQL as metadata stores. Access control lives here "
                "too: built-in role-based access control, with Apache "
                "Ranger integration listed by Dell."
            ),
        ),
        *[_worker(i) for i in range(1, 5)],
        LakehouseRegion(
            id="warehouse-copy", kind="ghost",
            label="Warehouse copy: never loaded",
            x=17, y=52, w=35, h=9,
            description=(
                "The copy that is not made. An extract-and-load design "
                "would pull every table out of every source, all 4,910 GB "
                "in this twin's example, and load it into one warehouse on "
                "this side of the network before the first question could "
                "be asked, then run pipelines to keep it current. A "
                "federated engine skips that step and pays at query time "
                "instead. The box is drawn dashed and no step of the trace "
                "lights it; the counter for it reads 0 throughout. It is "
                "not a claim that warehouses are wrong: a question asked "
                "a thousand times a day against slow sources is exactly "
                "what one is for."
            ),
        ),
        LakehouseRegion(
            id="network", kind="network", label="Network: what crosses",
            x=56, y=4, w=4, h=57,
            description=(
                "The one boundary in the picture. To the right, data where "
                "it already lives; to the left, an engine that stores none. "
                "Every row the engine works on has to cross here, so the "
                "twin's ledger is kept at this line: rows left at the "
                "source on one side, rows moved to the engine on the other. "
                "In Dell's reference design the cluster network is "
                "PowerSwitch S5248F-ON leaves under Z9432F-ON spines."
            ),
        ),
        LakehouseRegion(
            id="src-lake", kind="lake", label="Iceberg table · orders",
            x=64, y=4, w=32, h=14,
            description=(
                "A lakehouse table in Apache Iceberg, an open table format. "
                "The data is ordinary Parquet files, stored column by "
                "column; Iceberg adds metadata files that list every data "
                "file with its partition and the lowest and highest value "
                "of each column inside it. That list is what makes pruning "
                "possible: the engine reads the metadata, sees which files "
                "cannot contain matching rows, and never requests them. "
                "The Dell engine also reads and writes Delta Lake and Hudi "
                "tables. In the trace this is the orders table: 24 billion "
                "rows, 36 monthly partitions (illustrative)."
            ),
        ),
        LakehouseRegion(
            id="object-store", kind="objectstore",
            label="Dell object storage · ECS / ObjectScale (S3)",
            x=64, y=19, w=32, h=9,
            description=(
                "The storage under the lakehouse tables: Dell ECS (EX500, "
                "EXF900) or ObjectScale (XF960), reached over the S3 "
                "protocol; Dell's spec sheet lists PowerScale as well. It "
                "holds the Parquet and metadata files and serves the byte "
                "ranges workers ask for. It runs no part of the query. "
                "Compute and storage are separate purchases that scale "
                "separately, which is the lakehouse's other argument "
                "beside open formats."
            ),
        ),
        LakehouseRegion(
            id="src-db", kind="database", label="PostgreSQL · customers",
            x=64, y=32, w=32, h=12,
            description=(
                "An operational database outside the lake, reached through "
                "a connector over JDBC. A database can run a filter itself, "
                "so the connector rewrites the pushed-down part of the "
                "query into SQL the database executes with its own indexes. "
                "What can be pushed is specific to each connector. For "
                "PostgreSQL, Trino documents that equality and IN "
                "predicates on text columns are pushed down while range "
                "predicates on them are not, and that a join is pushed only "
                "when both tables are in the same catalog. Dell names "
                "MySQL, PostgreSQL, Oracle, SQL Server, MongoDB and "
                "Cassandra among the sources. In the trace: 40 million "
                "customers (illustrative)."
            ),
        ),
        LakehouseRegion(
            id="src-files", kind="files", label="CSV files · returns",
            x=64, y=48, w=32, h=13,
            description=(
                "Raw text files in a data lake, exposed as a table through "
                "the Hive connector. This is the source with nothing to "
                "push a predicate to. CSV carries no statistics and no "
                "columnar layout, and this table is not partitioned by the "
                "column the query filters on, so the only way to find "
                "matching rows is to read every row. The engine still "
                "queries it in place, with no copy made first, and pays for "
                "that by moving all of it. In the trace: 600 million "
                "returns, 90 GB (illustrative)."
            ),
        ),
    ],
    stats=[
        Stat(label="Query engine", value="Dell Data Analytics Engine, powered by Starburst (Trino)"),
        Stat(label="Compute nodes", value="DDAE660, built on PowerEdge R660 (1U); 3 control-plane nodes per cluster, plus coordinator and N workers"),
        Stat(label="Storage", value="Dell ECS (EX500, EXF900), ObjectScale (XF960) or PowerScale, S3-compatible"),
        Stat(label="Table formats", value="Apache Iceberg, Delta Lake, Hudi; Hive connector"),
        Stat(label="Connectors", value="50+ (Dell's count; the list includes utility connectors)"),
        Stat(label="Vendor claims", value="Up to 90% faster time to insight, 53% lower TCO (Starburst launch post; no published basis)"),
        Stat(label="Worker count limits", value="Not published in Dell's spec sheet"),
        Stat(label="Status", value="Launched March 2024; spec sheet now titled Dell AI Data Platform (April 2026)"),
        Stat(label="This twin's example", value="4,910 GB at rest, 138.32 GB moved, 0 GB copied (illustrative)"),
    ],
    photo=PATH_ILLO,
    sources=[
        SourceLink(
            label="Dell AI Data Platform specification sheet (April 2026) — DDAE660 nodes, storage, table formats, connectors, access control",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/dell-data-lakehouse-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell Data Lakehouse documentation index (versions 1.0 to 1.9)",
            url="https://www.dell.com/support/kbdoc/en-us/000223035/dell-data-lakehouse-documentation-index",
        ),
        SourceLink(
            label="Dell Data Analytics Engine documentation, powered by Starburst — connectors",
            url="https://dell.starburst.io/latest/connector.html",
        ),
        SourceLink(
            label="Starburst — Dell Data Lakehouse launch post, March 2024 (90% / 53% claims)",
            url="https://starburst.io/blog/dell-data-lakehouse-ai",
        ),
        SourceLink(
            label="Dell blog — Dell Data Lakehouse going Warp Speed (index and cache layer; 3x to 5x claim and its test basis)",
            url="https://www.dell.com/en-uk/blog/dell-data-lakehouse-going-warp-speed/",
        ),
        SourceLink(
            label="Dell blog, July 2026 — Two years in: how Dell and Starburst are removing the data bottleneck for enterprise AI",
            url="https://www.dell.com/en-us/blog/two-years-in-how-dell-and-starburst-are-removing-the-data-bottleneck-for-enterprise-ai/",
        ),
        SourceLink(
            label="Blocks & Files, Oct 2025 — Dell adds search and analytics engines to AI Data Platform (Agentic Layer, MCP server)",
            url="https://blocksandfiles.com/2025/10/22/dell-adds-search-and-analytics-engines-to-ai-data-platform/",
        ),
        SourceLink(
            label="TechTarget — Dell Data Orchestration Engine joins AI data pipeline fray (GTC 2026)",
            url="https://www.techtarget.com/searchstorage/news/366640330/Dell-Data-Orchestration-Engine-joins-AI-data-pipeline-fray",
        ),
        SourceLink(
            label="Trino documentation — concepts (coordinator, workers, connectors, splits)",
            url="https://trino.io/docs/current/overview/concepts.html",
        ),
        SourceLink(
            label="Trino documentation — pushdown (predicate, projection, aggregation, join, limit, top-N)",
            url="https://trino.io/docs/current/optimizer/pushdown.html",
        ),
        SourceLink(
            label="Trino documentation — PostgreSQL connector (which predicates are pushed down)",
            url="https://trino.io/docs/current/connector/postgresql.html",
        ),
        SourceLink(
            label="Trino documentation — Iceberg connector (file statistics, table maintenance)",
            url="https://trino.io/docs/current/connector/iceberg.html",
        ),
        SourceLink(
            label="Trino documentation — dynamic filtering",
            url="https://trino.io/docs/current/admin/dynamic-filtering.html",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
QUERY_INTRO_TITLE = L(
    novice="How one question gets answered from three places without copying them",
    plain="How a federated query reaches data where it lives",
    standard="The query travels to the data",
    technical="Federated SQL: pushdown, parallel scan, engine-side join",
    expert="Pushdown ledger for one federated query",
)

QUERY_INTRO = L(
    novice=(
        "Watch one question travel. An analyst asks about damaged returns "
        "from one region last quarter, and the answer needs three sets of "
        "data kept in three different systems. Instead of copying all of it "
        "into one place first, the engine sends each system the part of the "
        "question it can handle and brings back only what matches. The "
        "counters on the right keep score: how many rows stayed where they "
        "were, how many had to travel, and how much was copied into a "
        "warehouse beforehand, which is zero from start to finish. Watch "
        "for the third source. It cannot filter anything, so all of it has "
        "to be shipped, and the playback stays on that step the longest."
    ),
    plain=(
        "The trace follows one SQL query across three sources: an Iceberg "
        "table on Dell object storage, a PostgreSQL database and a set of "
        "CSV files. The coordinator plans it and pushes the WHERE clause "
        "down to each source; four workers scan in parallel; the join runs "
        "at the engine. The counters keep a ledger of rows left at the "
        "source against rows moved, and of data copied to a warehouse "
        "first, which stays at 0. Two sources filter for themselves. The "
        "third cannot, ships everything, and is the longest stage."
    ),
    standard=(
        "One federated query, from submission to answer. The coordinator "
        "parses and plans it, offers each source the predicates it can "
        "apply, and schedules four workers to scan. The Iceberg table "
        "prunes 33 of 36 partitions from its own metadata; PostgreSQL "
        "filters with its own index; the CSV files can do neither and ship "
        "every row. The join then runs at the engine, because no single "
        "source holds all three tables. Every step carries the ledger: "
        "rows in scope, rows left at the source, rows moved, and the "
        "amount copied into a warehouse beforehand, which exists to be 0. "
        "Table sizes, selectivities and timings are illustrative; the "
        "mechanisms are Trino's documented ones."
    ),
    technical=(
        "Steps 0-3: parse, plan (2,158 splits), connector pushdown "
        "negotiation (2 of 3 sources). Steps 4-6: scans drawn serially "
        "(Iceberg 2,000 M of 24,000 M rows; PostgreSQL 8 M of 40 M; CSV "
        "600 M of 600 M, max dwell). Step 7: engine-side filter and hash "
        "joins. Steps 8-9: 65-row result, ledger closed at 138.32 GB "
        "moved of 4,910 GB at rest, 0 copied."
    ),
    expert=(
        "Plan, pushdown (2 of 3), scan, engine join. 2.8% of bytes move; "
        "0 copied."
    ),
)
