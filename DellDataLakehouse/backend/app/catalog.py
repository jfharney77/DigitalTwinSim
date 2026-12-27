"""Component catalog for the Dell Data Lakehouse twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the
query-path map's regions via ``region_ids`` so the UI can light up where an
option lives. Copy is written for a technically skilled reader new to
lakehouses: federation, pushdown, connector, split, Iceberg and metastore
are spelled out on first use. Figures come from Dell's spec sheet and blogs,
Starburst's launch post, or Trino's documentation; vendor claims are labeled
as whose they are, and what Dell has not published is said to be
unpublished."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_WORKERS = [f"worker-w{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb=(
            L(
                standard=(
                    "A query engine, servers and object storage sold as one system. "
                    "It began as the Dell Data Lakehouse and is now the analytics "
                    "part of the Dell AI Data Platform."
                ),
                novice=(
                    "Three things sold together as one product: the software that "
                    "answers questions (a query engine), the servers it runs on, "
                    "and the storage that holds the data files. It started out with "
                    "the name Dell Data Lakehouse. Today it is the analytics part "
                    "of a larger offering called the Dell AI Data Platform."
                ),
                expert=(
                    "Engine, compute and object storage as one system; formerly "
                    "Dell Data Lakehouse, now the analytics part of the Dell AI "
                    "Data Platform."
                ),
            )
        ),
        limits="Launched March 2024; software versions 1.0 to 1.9 so far; minimum and maximum cluster sizes are not published in the spec sheet",
        region_ids=["coordinator", *_WORKERS, "object-store"],
        options=[
            CatalogOption(
                id="data-lakehouse",
                name="Dell Data Lakehouse (turnkey)",
                summary=(
                    "The Dell Data Analytics Engine on PowerEdge compute "
                    "nodes, Kubernetes-based system software and Dell "
                    "object storage, delivered and supported as one product."
                ),
                details=(
                    L(
                        standard=(
                            (
                                term("lakehouse", "A lakehouse keeps data as open-format files on cheap object storage, as a data lake does, and adds the table behavior of a warehouse on top: schemas, transactions, SQL.")
                                + " Dell and Starburst announced the collaboration in September "
                                "2023 and Dell launched the product in March 2024. Every "
                                "cluster has three control-plane nodes for the system software, "
                                "plus a coordinator and workers for the engine. Dell handles "
                                "lifecycle and support for the whole stack, which is the "
                                "argument for buying it assembled instead of running Trino "
                                "yourself."
                            )
                        ),
                        novice=(
                            "The word lakehouse joins two older ideas. A data lake keeps "
                            "data as plain files, in formats any tool can read, on "
                            "inexpensive object storage. A data warehouse is a database "
                            "with firm rules: named columns (a schema), changes that either "
                            "fully happen or do not happen at all (transactions), and "
                            "questions asked in SQL. A lakehouse keeps the cheap open files "
                            "and adds the warehouse's table behaviour on top. Dell and "
                            "Starburst announced they were working together in September "
                            "2023, and Dell launched the product in March 2024. Every "
                            "cluster has three control-plane nodes that run the system "
                            "software, plus a coordinator and a set of workers that make up "
                            "the engine. Dell looks after updates and support for the whole "
                            "stack. That is the argument for buying it ready-assembled and "
                            "not running the open-source Trino engine yourself."
                        ),
                        expert=(
                            "Open-format files on object storage with warehouse semantics "
                            "(schemas, transactions, SQL). Collaboration announced "
                            "September 2023, launched March 2024. Three control-plane nodes "
                            "per cluster plus coordinator and workers; Dell owns lifecycle "
                            "and support for the stack."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ai-data-platform",
                name="Dell AI Data Platform (the current umbrella)",
                summary=(
                    "The name on Dell's current spec sheet: the same "
                    "analytics engine beside processing, search and "
                    "orchestration engines."
                ),
                details=(
                    "Dell's April 2026 specification sheet is titled Dell AI "
                    "Data Platform and calls the system software by that "
                    "name; the support documentation index still says Dell "
                    "Data Lakehouse. Under the umbrella sit the Data "
                    "Analytics Engine (this twin), a Data Processing Engine "
                    "on Apache Spark, a Data Search Engine on Elasticsearch, "
                    "and a Data Orchestration Engine that came from Dell's "
                    "December 2025 Dataloop acquisition and was announced "
                    "at GTC 2026. Whether the search engine has shipped "
                    "could not be confirmed from public pages. The repo's "
                    "DellAIDataPlatform spec covers the retrieval side of "
                    "that platform; this twin covers the SQL side."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="engine",
        name="Query engine",
        blurb=(
            L(
                standard=(
                    "The part that answers SQL: a coordinator and workers that "
                    "store no data and reach every source through a connector."
                ),
                novice=(
                    "This is the part that actually answers questions written in "
                    "SQL. It is one planning computer, called the coordinator, and "
                    "a group of working computers, called workers. None of them "
                    "stores any data. They reach each outside system through a "
                    "connector, a piece of software that knows how to talk to that "
                    "kind of system."
                ),
                expert=(
                    "Coordinator plus workers; stateless; every source reached "
                    "through a connector."
                ),
            )
        ),
        limits="Tracks Starburst Enterprise releases (429-e to 480-e); one coordinator per cluster",
        region_ids=["coordinator", *_WORKERS],
        options=[
            CatalogOption(
                id="analytics-engine",
                name="Dell Data Analytics Engine, powered by Starburst",
                summary=(
                    "Starburst Enterprise, a commercial distribution of the "
                    "open-source Trino engine, packaged and supported by "
                    "Dell."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "Trino is "
                                + term("Trino", "a massively parallel SQL engine that began at Facebook as Presto")
                                + ". It separates compute from storage completely: the engine is "
                                "a cluster of stateless processes, and every table lives "
                                "somewhere else. Starburst adds connectors, security and "
                                "performance features on top; Dell ships it under its own name "
                                "and hosts the documentation at dell.starburst.io."
                            )
                        ),
                        novice=(
                            "Trino is open-source software that answers SQL questions by "
                            "spreading the work across many computers at once. It began at "
                            "Facebook, where it was called Presto. Its central idea is to "
                            "keep the computing completely apart from the storing. The "
                            "engine is a cluster of programs that remember nothing between "
                            "questions, and every table lives somewhere else. A company "
                            "called Starburst takes Trino and adds more connectors, "
                            "security and speed features. Dell ships Starburst's version "
                            "under its own name, the Dell Data Analytics Engine, and hosts "
                            "the documentation at dell.starburst.io."
                        ),
                        expert=(
                            "Trino (ex-Presto, Facebook): MPP SQL with compute fully "
                            "separated from storage, stateless processes. Starburst adds "
                            "connectors, security and performance features; Dell rebrands "
                            "it, docs at dell.starburst.io."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="coordinator",
                name="Coordinator",
                summary=(
                    "Parses, plans and schedules every query, and returns "
                    "the result; it does not scan."
                ),
                details=(
                    L(
                        standard=(
                            "One coordinator per cluster accepts statements from "
                            "clients, builds the distributed plan, assigns splits "
                            "(sections of a table to read) to workers and tracks "
                            "their progress. It reads table metadata and statistics "
                            "but no table data, so its load grows with the number "
                            "and complexity of queries, not with data volume. "
                            "Dell's spec sheet says the coordinator service moves "
                            "temporarily to a worker node if the coordinator fails."
                        ),
                        novice=(
                            "Each cluster has one coordinator. It receives the questions "
                            "that clients send, works out a plan that spreads the work "
                            "across the workers, and hands each worker its sections of a "
                            "table to read. Those sections are called splits. It then keeps "
                            "track of how each worker is getting on. The coordinator reads "
                            "information about the tables, such as how big they are, but "
                            "never the data inside them. So it gets busier when there are "
                            "more questions or harder ones, and not when there is more "
                            "data. Dell's spec sheet says that if the coordinator fails, "
                            "its job moves to a worker node for a while."
                        ),
                        expert=(
                            "One per cluster: accepts statements, builds the distributed "
                            "plan, assigns splits, tracks progress. Reads metadata and "
                            "statistics only, so load follows query count and complexity, "
                            "not data volume. Fails over temporarily to a worker node (Dell "
                            "spec sheet)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="workers",
                name="Workers",
                summary=(
                    "The nodes that read from sources and run filters, "
                    "joins and aggregates in memory."
                ),
                details=(
                    L(
                        standard=(
                            "Workers are added to make queries faster or to run "
                            "more of them at once; they hold no data, so adding or "
                            "removing one moves nothing. Scans are limited by the "
                            "network and the source; joins and aggregates are "
                            "limited by worker memory. Dell's spec sheet lists "
                            "worker and coordinator nodes as N per cluster and "
                            "publishes no minimum or maximum."
                        ),
                        novice=(
                            "A company adds workers for one of two reasons: to make each "
                            "question finish sooner, or to let more questions run at the "
                            "same time. Workers hold no data. So adding one or taking one "
                            "away does not mean moving any data around. Two different "
                            "things limit a worker. When it is reading, the limit is how "
                            "fast the network and the source system can deliver. When it is "
                            "combining tables or adding up totals, the limit is how much "
                            "memory it has. Dell's spec sheet gives the number of workers "
                            "and coordinators as N per cluster, and does not publish a "
                            "smallest or largest size."
                        ),
                        expert=(
                            "Scale workers for latency or concurrency; stateless, so "
                            "resizing moves nothing. Scans are bound by network and source, "
                            "joins and aggregates by memory. Dell lists N per cluster, no "
                            "published minimum or maximum."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute",
        name="Compute nodes",
        blurb=(
            L(
                standard=(
                    "The PowerEdge servers the engine and the system software run "
                    "on."
                ),
                novice=(
                    "The physical computers. These are Dell PowerEdge servers, and "
                    "both the query engine and the system software that manages the "
                    "cluster run on them."
                ),
                expert=(
                    "PowerEdge nodes for the engine and system software."
                ),
            )
        ),
        limits="One node model in the spec sheet; three control-plane nodes in every cluster",
        region_ids=["coordinator", *_WORKERS],
        options=[
            CatalogOption(
                id="ddae660",
                name="DDAE660 compute node (PowerEdge R660)",
                summary=(
                    "A 1U two-socket server, the node type Dell lists for "
                    "coordinator and workers."
                ),
                details=(
                    L(
                        standard=(
                            "The DDAE660 is Dell's lakehouse-specific build of the "
                            "PowerEdge R660. Because the engine works in memory and "
                            "reads over the network, what matters in a worker is "
                            "cores, RAM and network speed; local SSDs matter only "
                            "for the optional Warp Speed index and cache. Dell's "
                            "Warp Speed tests used workers of 64 virtual CPUs and "
                            "256 GB each."
                        ),
                        novice=(
                            "The DDAE660 is a PowerEdge R660 server that Dell configures "
                            "specifically for this product. The engine does its work in "
                            "memory and reads its data over the network. So the things that "
                            "matter in a worker are the number of processor cores, the "
                            "amount of memory (RAM), and the speed of the network "
                            "connection. The server's own solid-state drives matter only if "
                            "the optional Warp Speed feature is used, because that keeps an "
                            "index and a cache on them. When Dell tested Warp Speed, each "
                            "worker had 64 virtual CPUs and 256 GB of memory."
                        ),
                        expert=(
                            "Lakehouse build of the PowerEdge R660. Workers are sized on "
                            "cores, RAM and network; local SSD only matters for Warp Speed. "
                            "Dell's Warp Speed tests: 64 vCPU, 256 GB per worker."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="control-plane",
                name="Control-plane nodes",
                summary=(
                    "Three nodes per cluster that run the Kubernetes-based "
                    "system software."
                ),
                details=(
                    "The system software handles deployment, upgrades, "
                    "monitoring and identity (it includes Keycloak) for the "
                    "cluster. It is separate from the query engine's own "
                    "coordinator: these three nodes keep the platform "
                    "running, and no query passes through them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Lakehouse storage",
        blurb=(
            L(
                standard=(
                    "Dell S3-compatible storage under the lakehouse tables. It "
                    "holds the files and runs none of the query."
                ),
                novice=(
                    "The storage that sits underneath the lake's tables. It is made "
                    "by Dell and speaks S3, a widely adopted protocol for fetching "
                    "stored files by name. It keeps the files safe and hands them "
                    "over when asked. It does none of the work of answering a "
                    "question."
                ),
                expert=(
                    "Dell S3 storage under the tables; holds files, executes "
                    "nothing."
                ),
            )
        ),
        limits="S3 protocol; compute and storage scale separately",
        region_ids=["object-store"],
        options=[
            CatalogOption(
                id="ecs",
                name="Dell ECS (EX500, EXF900)",
                summary=(
                    "Dell's established object storage appliance, the "
                    "storage the product launched on."
                ),
                details=(
                    L(
                        standard=(
                            "Object storage keeps data as whole objects addressed "
                            "by key over HTTP, which suits the large immutable "
                            "files a lakehouse writes. The EXF900 is the all-flash "
                            "model. Dell's Warp Speed benchmark ran against ECS."
                        ),
                        novice=(
                            "Object storage keeps each piece of data as one whole object. A "
                            "program fetches it by asking for its name, called a key, over "
                            "HTTP, the same protocol web pages use. That suits a lakehouse "
                            "well, because a lakehouse writes large files and then never "
                            "changes them. The EXF900 is the model built entirely on flash "
                            "storage. When Dell measured its Warp Speed feature, the test "
                            "ran against ECS."
                        ),
                        expert=(
                            "Whole objects by key over HTTP, a fit for large immutable "
                            "lakehouse files. EXF900 is all-flash. Dell's Warp Speed "
                            "benchmark ran on ECS."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="objectscale",
                name="Dell ObjectScale (XF960)",
                summary=(
                    "Dell's software-defined, all-flash object platform, "
                    "the successor line to ECS."
                ),
                details=(
                    "The ObjectScale XF960 is listed in the spec sheet "
                    "beside ECS. ObjectScale is also the object personality "
                    "of the Exascale rack; see the DellObjectScale spec in "
                    "this repo for why giving up the directory tree is what "
                    "lets object storage scale."
                ),
            ),
            CatalogOption(
                id="powerscale",
                name="Dell PowerScale",
                summary=(
                    "Scale-out NAS that also speaks S3, for sites whose "
                    "files already live in OneFS."
                ),
                details=(
                    "PowerScale presents one namespace over NFS, SMB, S3 "
                    "and HDFS, so data already on a PowerScale cluster can "
                    "be queried in place through its S3 or HDFS access "
                    "without moving it to an object store first. The "
                    "DellPowerScale twin covers the cluster itself."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="table-formats",
        name="Table formats",
        blurb=(
            L(
                standard=(
                    "The metadata that turns a folder of files into a table, and "
                    "the reason a lake table can skip most of itself."
                ),
                novice=(
                    "A folder full of data files is not yet a table. A table format "
                    "is the extra bookkeeping, called metadata, that says which "
                    "files belong to the table and what each one contains. That "
                    "same bookkeeping is the reason a query against a lake table "
                    "can skip most of the table without reading it."
                ),
                expert=(
                    "Table metadata over files, and the basis for pruning."
                ),
            )
        ),
        limits="Open formats: the files stay readable by other engines",
        region_ids=["src-lake"],
        options=[
            CatalogOption(
                id="iceberg",
                name="Apache Iceberg",
                summary=(
                    "An open table format whose metadata lists every data "
                    "file with its partition and per-column value bounds."
                ),
                details=(
                    L(
                        standard=(
                            "Iceberg keeps a tree of metadata files beside the "
                            "Parquet data. A query reads the metadata first and "
                            "skips any file whose partition or value range cannot "
                            "match, which is the pruning step in this twin's trace. "
                            "Tables need upkeep: Trino documents optimize (compact "
                            "small files), expire_snapshots and remove_orphan_files "
                            "procedures. Dell's marketing describes automated "
                            "Iceberg table management in the AI Data Platform; the "
                            "release notes that would say what is automated are "
                            "behind a sign-in and could not be checked."
                        ),
                        novice=(
                            "Iceberg keeps a set of index files, arranged like a tree, next "
                            "to the Parquet files that hold the actual data. A query reads "
                            "the index first. Any file whose slice of the table or whose "
                            "range of values could not match the question is skipped "
                            "without being opened. That skipping is the pruning step in "
                            "this twin's playback. These tables need housekeeping. The "
                            "Trino documentation describes procedures to merge many small "
                            "files into fewer large ones (optimize), to discard old "
                            "versions of the table (expire_snapshots), and to delete files "
                            "nothing refers to any more (remove_orphan_files). Dell's "
                            "marketing says the AI Data Platform manages Iceberg tables "
                            "automatically. The release notes that would say exactly what "
                            "is automated sit behind a sign-in and could not be checked."
                        ),
                        expert=(
                            "Metadata tree beside Parquet; planning reads it and skips "
                            "files by partition and value bounds (the trace's pruning "
                            "step). Maintenance per Trino: optimize, expire_snapshots, "
                            "remove_orphan_files. Dell markets automated Iceberg "
                            "management; the release notes are gated and unverified."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="delta-hudi",
                name="Delta Lake and Apache Hudi",
                summary=(
                    "The other two open table formats the spec sheet lists."
                ),
                details=(
                    "Delta Lake came from Databricks and Hudi from Uber. "
                    "All three formats solve the same problem, transactions "
                    "and schema over files in object storage, with "
                    "different metadata layouts. Supporting all of them "
                    "means tables written by other tools can be queried "
                    "without conversion."
                ),
            ),
            CatalogOption(
                id="hive-files",
                name="Hive-style tables over raw files",
                summary=(
                    "Plain directories of CSV, JSON, ORC or Parquet files "
                    "exposed as tables through the Hive connector."
                ),
                details=(
                    L(
                        standard=(
                            "The oldest way to query a data lake: a metastore entry "
                            "points a table name at a directory. Columnar files "
                            "(ORC, Parquet) still carry statistics a reader can use "
                            "to skip data. Text formats such as CSV carry none, "
                            "which makes them the no-pushdown source in this twin's "
                            "trace. Converting such a table to Iceberg is one SQL "
                            "statement and usually the right fix."
                        ),
                        novice=(
                            "This is the oldest way to ask questions of a data lake. An "
                            "entry in the metastore, the lake's table of contents, simply "
                            "says that a table name means everything in a certain folder. "
                            "Some file formats, ORC and Parquet, store data column by "
                            "column and carry a short summary of what is inside. A reader "
                            "can use that summary to skip data. Plain text formats such as "
                            "CSV carry no summary at all. That is why the CSV files are the "
                            "source that cannot filter anything in this twin's playback. "
                            "Turning such a table into an Iceberg table takes one SQL "
                            "statement, and that is usually the right fix."
                        ),
                        expert=(
                            "A metastore entry maps a table name to a directory. ORC and "
                            "Parquet carry statistics a reader can skip on; CSV carries "
                            "none, hence the no-pushdown source in the trace. Converting to "
                            "Iceberg is one statement and usually the fix."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="federation",
        name="Connectors and federation",
        blurb=(
            L(
                standard=(
                    "How one SQL statement reaches systems outside the lake: a "
                    "connector per kind of source, each with its own limits on "
                    "what it can push down."
                ),
                novice=(
                    "This is how a single question can reach systems that are not "
                    "part of the lake at all. Each kind of outside system has its "
                    "own connector, a piece of software that speaks that system's "
                    "language. Each connector has its own limits on how much of the "
                    "filtering it can hand over to the system. Handing work over "
                    "like this is called pushdown."
                ),
                expert=(
                    "One connector per source type; pushdown capability varies by "
                    "connector."
                ),
            )
        ),
        limits="50+ connectors by Dell's count; pushdown support is specific to each connector",
        region_ids=["src-db", "src-files", "network"],
        options=[
            CatalogOption(
                id="jdbc-sources",
                name="Relational databases",
                summary=(
                    "PostgreSQL, MySQL, Oracle, SQL Server and others, "
                    "queried in place over JDBC."
                ),
                details=(
                    L(
                        standard=(
                            "A relational source can run filters, and sometimes "
                            "aggregates and joins, itself, so these connectors gain "
                            "the most from pushdown. The limits are documented per "
                            "connector. Trino's PostgreSQL connector pushes "
                            "equality and IN predicates on text columns but not "
                            "range predicates on them, and pushes a join only when "
                            "both tables are in the same catalog. Every pushed "
                            "query is real load on the source database, so "
                            "analytics against a busy system is usually aimed at a "
                            "replica. Dell's connector page also lists Snowflake, "
                            "Teradata, Redshift, BigQuery, Db2 and SAP HANA."
                        ),
                        novice=(
                            "A relational database can filter its own rows, and sometimes "
                            "it can also add up totals or combine tables by itself. So "
                            "connectors to these databases benefit most from handing work "
                            "over, which is called pushdown. What can be handed over is "
                            "written down for each connector. For PostgreSQL, the Trino "
                            "documentation says that tests for an exact text value or for "
                            "membership of a list (IN) are handed over, but tests for a "
                            "range of text values are not. A join is handed over only when "
                            "both tables are in the same catalog. Every piece of work "
                            "handed over is real work for the source database. So when the "
                            "database is a busy one, analysts are usually pointed at a "
                            "replica, a second copy kept for reading. Dell's connector page "
                            "also lists Snowflake, Teradata, Redshift, BigQuery, Db2 and "
                            "SAP HANA."
                        ),
                        expert=(
                            "Relational sources execute filters and sometimes aggregates "
                            "and joins, so they gain most from pushdown; limits are per "
                            "connector. PostgreSQL: equality and IN on text columns pushed, "
                            "ranges not; join pushdown within one catalog only. Pushed "
                            "queries are source load, so target a replica. Also listed: "
                            "Snowflake, Teradata, Redshift, BigQuery, Db2, SAP HANA."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nosql-streams",
                name="NoSQL stores and streams",
                summary=(
                    "MongoDB, Cassandra, Elasticsearch, HBase, Kafka and "
                    "Kinesis, exposed as tables."
                ),
                details=(
                    L(
                        standard=(
                            "These sources were not built to answer SQL, so their "
                            "connectors can push down little. For Kafka, the only "
                            "pushdown Trino documents is an upper bound on the "
                            "message timestamp; any other filter means reading the "
                            "topic and filtering at the engine. They can be joined "
                            "to anything else, at the price the CSV source pays in "
                            "this twin's trace."
                        ),
                        novice=(
                            "These systems were built for other jobs, such as storing "
                            "documents or carrying streams of messages, and not for "
                            "answering SQL. So their connectors can hand over very little "
                            "of the filtering. Take Kafka, a system that carries streams of "
                            "messages. The only filter the Trino documentation says can be "
                            "handed to it is an upper limit on a message's timestamp. Any "
                            "other filter means reading the whole stream, called a topic, "
                            "and filtering afterwards at the engine. These sources can "
                            "still be combined with anything else. The price is the one the "
                            "CSV files pay in this twin's playback: everything has to "
                            "travel."
                        ),
                        expert=(
                            "Not SQL systems, so little pushes down. Kafka: only an upper "
                            "bound on message timestamp, per Trino; anything else is a full "
                            "topic read filtered at the engine. Joinable to anything, at "
                            "the CSV source's cost in the trace."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="connector-count",
                name="The 50+ connector count",
                summary=(
                    "Dell's spec sheet says 50+ connectors; the "
                    "documentation page lists about that many names."
                ),
                details=(
                    "The list on Dell's connector page includes utility "
                    "connectors (a TPC-H data generator, an in-memory "
                    "store, a black hole for testing) along with real "
                    "sources, and Stargate, which connects one cluster to "
                    "another. The count is Dell's and is a fair one; the "
                    "number of connectors matters less than what each can "
                    "push down."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pushdown",
        name="Pushdown and pruning",
        blurb=(
            L(
                standard=(
                    "The mechanisms that decide how much data stays where it is. "
                    "This is where the twin's ledger is won or lost."
                ),
                novice=(
                    "These are the techniques that decide how much data gets to "
                    "stay where it is and how much has to travel to the engine. The "
                    "twin keeps a running count of both, and this is where that "
                    "count turns out well or badly."
                ),
                expert=(
                    "What sets rows left at source against rows moved; the ledger "
                    "is decided here."
                ),
            )
        ),
        limits="Applied per source, per query; anything not pushed runs at the engine",
        region_ids=["src-lake", "src-db", "src-files", "network"],
        options=[
            CatalogOption(
                id="predicate-pushdown",
                name="Predicate pushdown",
                summary=(
                    (
                        term("predicate pushdown", "Sending the WHERE clause to the source so it returns only matching rows.")
                    )
                ),
                details=(
                    L(
                        standard=(
                            "During planning the engine offers each connector the "
                            "predicates on its table, and the connector answers "
                            "with what it can enforce. For a database that becomes "
                            "SQL run remotely; for a lake table it becomes "
                            "partition and file pruning from metadata. Whatever is "
                            "declined stays in the plan as a filter on the workers."
                        ),
                        novice=(
                            "A predicate is the condition in a question, the part after the "
                            "word WHERE, such as a region or a date range. While it plans, "
                            "the engine shows each connector the conditions that apply to "
                            "its table. The connector replies with the ones it can enforce "
                            "at the source. For a database, those conditions become SQL "
                            "that the database runs itself. For a lake table, they become a "
                            "way to skip whole slices and files using the table's index. "
                            "Any condition the connector turns down stays in the plan, and "
                            "the workers apply it after the rows have arrived."
                        ),
                        expert=(
                            "At planning the engine offers each connector its table's "
                            "predicates; the connector returns what it can enforce. "
                            "Databases get remote SQL, lake tables get partition and file "
                            "pruning from metadata. Declined predicates remain as "
                            "worker-side filters."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="projection-pruning",
                name="Projection pushdown and partition pruning",
                summary=(
                    "Reading only the columns the query names, from only "
                    "the partitions that can match."
                ),
                details=(
                    L(
                        standard=(
                            "Parquet stores each column separately, so a query "
                            "that names 3 of 25 columns fetches about that share of "
                            "the bytes. Partitioning stores rows in separate "
                            "directories by a column such as month, so a date range "
                            "rules out whole partitions before any file is opened. "
                            "Together they are why the Iceberg scan in the trace "
                            "moves 1% of the table."
                        ),
                        novice=(
                            "Two savings work together here. The first is about columns. "
                            "Parquet files store each column separately, so a question that "
                            "mentions 3 of a table's 25 columns fetches roughly that share "
                            "of the bytes and leaves the rest. The second is about rows. "
                            "Partitioning means storing rows in separate folders according "
                            "to one column, such as the month. A question about a date "
                            "range can then rule out whole folders before opening a single "
                            "file. Together these are why the scan of the Iceberg table in "
                            "the playback moves only 1% of the table."
                        ),
                        expert=(
                            "Columnar Parquet: 3 of 25 columns is about that share of "
                            "bytes. Partitioning by a column such as month lets a date "
                            "range eliminate partitions before any file is opened. "
                            "Together: the trace's Iceberg scan moves 1% of the table."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dynamic-filtering",
                name="Dynamic filtering",
                summary=(
                    (
                        term("dynamic filtering", "Using the small side of a join, at run time, to shrink the scan of the large side.")
                    )
                ),
                details=(
                    L(
                        standard=(
                            "Trino collects the join-key values from the smaller "
                            "table once it has been read and applies them as an "
                            "extra filter on the larger table's scan, pruning "
                            "splits, partitions and Parquet row groups. In this "
                            "twin's query it would let the customer and return keys "
                            "cut the orders scan further. The trace leaves it out "
                            "to keep the arithmetic readable, and says so."
                        ),
                        novice=(
                            "When two tables are combined, the engine matches rows using a "
                            "shared column, called the join key. Trino reads the smaller "
                            "table first and collects the key values it actually found. It "
                            "then uses those values as an extra filter while it reads the "
                            "larger table, so it can skip sections, slices and blocks of "
                            "files that hold none of them. In this twin's question, that "
                            "would let the customer and return keys shrink the read of the "
                            "orders table even further. The playback leaves this out so "
                            "that the arithmetic stays easy to follow, and it says so."
                        ),
                        expert=(
                            "Join-key values from the build side are applied at run time as "
                            "a filter on the probe-side scan, pruning splits, partitions "
                            "and Parquet row groups. Would further cut the orders scan "
                            "here; omitted from the trace for readable arithmetic, and "
                            "stated."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="no-pushdown",
                name="A source with no pushdown",
                summary=(
                    "When the source cannot filter, every row crosses the "
                    "network and the engine filters afterwards."
                ),
                details=(
                    L(
                        standard=(
                            "The honest cost of federation. The query still runs "
                            "and nothing is copied in advance, but the scan is as "
                            "large as the table. In the trace the CSV source is "
                            "1.8% of the bytes at rest and 65% of the bytes moved "
                            "(illustrative figures, computed from the twin's "
                            "example tables)."
                        ),
                        novice=(
                            "This is the honest price of asking each system directly. When "
                            "a source cannot filter, the question still gets answered and "
                            "nothing is copied beforehand. But the engine has to read the "
                            "whole table, however little of it matches. In the playback the "
                            "CSV source holds only 1.8% of the stored bytes and yet makes "
                            "up 65% of the bytes that travel. Those figures are "
                            "illustrative, worked out from the twin's example tables."
                        ),
                        expert=(
                            "Federation's real cost: no advance copy, but a scan the size "
                            "of the table. Trace: CSV is 1.8% of bytes at rest, 65% of "
                            "bytes moved (illustrative, from the example tables)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="acceleration",
        name="Acceleration",
        blurb=(
            L(
                standard=(
                    "What to do about a federated query that is asked often: "
                    "index it, cache it, precompute it, or give it GPUs."
                ),
                novice=(
                    "Some questions get asked again and again, and doing all the "
                    "work from scratch each time is wasteful. These are the ways to "
                    "speed such a question up: build an index for it, keep recently "
                    "used data close by in a cache, work the answer out ahead of "
                    "time, or use graphics processors (GPUs)."
                ),
                expert=(
                    "Options for hot federated queries: index, cache, materialize, "
                    "GPU."
                ),
            )
        ),
        limits="Performance figures in this category are vendor claims",
        region_ids=[*_WORKERS],
        options=[
            CatalogOption(
                id="warp-speed",
                name="Warp Speed",
                summary=(
                    "Starburst's index and cache layer on the workers' "
                    "local SSDs, for lake tables on object storage."
                ),
                details=(
                    L(
                        standard=(
                            "Warp Speed builds indexes and a columnar cache on "
                            "worker SSDs for Hive, Iceberg and Delta tables, "
                            "choosing what to index from the queries it sees. Dell "
                            "claims 3x to 5x faster for the top 20% of queries, "
                            "and cluster sizes reduced by up to 40%, from its July "
                            "2024 tests: TPC-DS at 1 TB and 10 TB on ECS, comparing "
                            "6 workers with Warp Speed to 11 without. It is the one "
                            "place a worker keeps table data, and it is a cache, "
                            "not a copy of record."
                        ),
                        novice=(
                            "Warp Speed is a Starburst feature that uses the solid-state "
                            "drives inside each worker. It builds indexes, which help find "
                            "rows quickly, and a cache, which keeps recently read columns "
                            "close at hand. It works for lake tables in the Hive, Iceberg "
                            "and Delta formats, and it decides what to index by watching "
                            "the questions that come in. Dell claims the top 20% of queries "
                            "run 3 to 5 times faster, and that clusters can be up to 40% "
                            "smaller. Those claims come from Dell's own tests in July 2024, "
                            "which ran a standard benchmark called TPC-DS at 1 TB and 10 TB "
                            "on ECS storage and compared 6 workers with Warp Speed against "
                            "11 without. This is the one place where a worker keeps table "
                            "data. It is a cache that can be rebuilt, not the official copy "
                            "of anything."
                        ),
                        expert=(
                            "Index and columnar cache on worker SSD for Hive, Iceberg and "
                            "Delta tables, workload-driven. Dell claims 3x to 5x on the top "
                            "20% of queries and up to 40% smaller clusters (July 2024: "
                            "TPC-DS 1 TB and 10 TB on ECS, 6 workers with versus 11 "
                            "without). The only table data a worker holds; a cache, not a "
                            "copy of record."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="materialized-views",
                name="Materialized views",
                summary=(
                    "A stored, refreshable result of a query, kept as a "
                    "lake table."
                ),
                details=(
                    L(
                        standard=(
                            "When the same federated join is asked repeatedly, its "
                            "result can be materialized into an Iceberg table and "
                            "refreshed on a schedule. This is a deliberate, small, "
                            "named copy of an answer, as opposed to a wholesale "
                            "copy of every source made in advance."
                        ),
                        novice=(
                            "When the same question, combining the same sources, is asked "
                            "over and over, the engine can save its answer. The saved "
                            "answer is kept as an Iceberg table in the lake and worked out "
                            "again on a schedule. This is called a materialized view. It is "
                            "a copy, but a small and deliberate one with a name: the answer "
                            "to one question. That is very different from copying every "
                            "source in full before anyone has asked anything."
                        ),
                        expert=(
                            "A repeated federated join materialized as an Iceberg table and "
                            "refreshed on a schedule: a small, named copy of a result, not "
                            "a wholesale advance copy of the sources."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gpu-acceleration",
                name="GPU acceleration",
                summary=(
                    "Dell's July 2026 claim of up to 6x faster on NVIDIA "
                    "Blackwell GPUs."
                ),
                details=(
                    "Dell's blog marking two years of the partnership "
                    "claims up to 6x faster on NVIDIA Blackwell GPUs and up "
                    "to 12x faster vector indexing, on the basis of Dell "
                    "internal testing and/or partner-published benchmarks; "
                    "it names NVIDIA RAPIDS. The Spark-based Data "
                    "Processing Engine ships with the Spark RAPIDS plug-in. "
                    "The workloads and baselines behind the 6x figure are "
                    "not published."
                ),
            ),
            CatalogOption(
                id="fault-tolerant-execution",
                name="Fault-tolerant execution",
                summary=(
                    "An optional mode that retries failed parts of a long "
                    "query instead of the whole query."
                ),
                details=(
                    "By default a Trino query fails if a worker dies "
                    "mid-flight. Fault-tolerant execution writes the data "
                    "passed between stages to an object store such as ECS, "
                    "so a failed task can be rerun. It trades some speed "
                    "for the ability to run long batch-style queries on "
                    "the same engine."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="governance",
        name="Catalog, metadata and access control",
        blurb=(
            L(
                standard=(
                    "The directory of what exists and the rules for who may "
                    "query it."
                ),
                novice=(
                    "Two things live here: the list of which tables exist and where "
                    "to find them, and the rules about which people are allowed to "
                    "ask questions of which data."
                ),
                expert=(
                    "Metadata and authorization."
                ),
            )
        ),
        limits="Unity Catalog support in Dell's build could not be confirmed from public pages",
        region_ids=["catalog"],
        options=[
            CatalogOption(
                id="metastore",
                name="Internal Hive metastore",
                summary=(
                    "The built-in service that maps lake table names to "
                    "their files."
                ),
                details=(
                    L(
                        standard=(
                            "A metastore is the lake's table of contents. Dell's "
                            "system includes one, and external Spark or Flink jobs "
                            "can use it too, so tables written by other engines "
                            "are visible to this one. The spec sheet also names "
                            "AWS Glue and PostgreSQL as metadata stores, and "
                            "Kerberos access to an external Hive metastore arrived "
                            "in the July 2024 release."
                        ),
                        novice=(
                            "A metastore is the table of contents for the lake: it records "
                            "which files make up which table. Dell's system comes with one "
                            "built in. Other data tools that a company runs separately, "
                            "such as Spark or Flink jobs, can use the same metastore. That "
                            "way a table written by one of those tools shows up in this "
                            "engine too. The spec sheet also names AWS Glue and PostgreSQL "
                            "as places this information can be kept. The ability to reach "
                            "an outside Hive metastore protected by Kerberos, a login "
                            "system, arrived in the July 2024 release."
                        ),
                        expert=(
                            "Built-in Hive metastore, shareable with external Spark or "
                            "Flink jobs. AWS Glue and PostgreSQL also named as metadata "
                            "stores; Kerberos access to an external Hive metastore since "
                            "the July 2024 release."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="access-control",
                name="Access control",
                summary=(
                    "Built-in role-based access control, with Apache "
                    "Ranger integration."
                ),
                details=(
                    L(
                        standard=(
                            "Because every query enters through the coordinator, "
                            "one set of rules can cover every source behind it. "
                            "Dell lists built-in role-based access control, Apache "
                            "Ranger integration, and authentication by password "
                            "file, LDAP or OAuth2. Federation changes a governance "
                            "question: the engine's service account can read "
                            "sources, so the rules at the engine have to be at "
                            "least as strict as the ones at each source."
                        ),
                        novice=(
                            "Every question comes in through the coordinator. So one set of "
                            "rules, kept there, can cover every system behind it. Dell "
                            "lists built-in role-based access control, which grants "
                            "permissions according to a person's job role, and integration "
                            "with Apache Ranger, a separate tool for managing such rules. "
                            "People can prove who they are with a password file, a company "
                            "directory (LDAP) or a sign-in service (OAuth2). Reaching many "
                            "systems from one place raises a new question about safety. The "
                            "engine has its own account on each source, and that account "
                            "can read the data there. So the rules at the engine must be at "
                            "least as strict as the rules at each source."
                        ),
                        expert=(
                            "Single entry point, so one rule set covers every source. "
                            "Built-in RBAC, Apache Ranger integration; password file, LDAP "
                            "or OAuth2 authentication. The engine's service account can "
                            "read the sources, so engine-side rules must be at least as "
                            "strict as each source's."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="clients",
        name="Clients and AI access",
        blurb=(
            L(
                standard=(
                    "What sits on the asking end: SQL tools, applications and, by "
                    "Dell's October 2025 announcement, AI agents."
                ),
                novice=(
                    "Everything that sits on the asking end of the system: tools "
                    "for writing SQL, business applications and, since an "
                    "announcement Dell made in October 2025, AI agents as well."
                ),
                expert=(
                    "SQL tools, applications and, per Dell's October 2025 "
                    "announcement, agents."
                ),
            )
        ),
        limits="Per-version feature lists are not public",
        region_ids=["client"],
        options=[
            CatalogOption(
                id="sql-clients",
                name="SQL and BI clients",
                summary=(
                    "Anything that speaks JDBC, ODBC or the Trino client "
                    "protocol."
                ),
                details=(
                    L(
                        standard=(
                            "Dashboards, notebooks and applications connect to one "
                            "endpoint and see every source as a catalog in the same "
                            "database. That single endpoint is the practical point "
                            "of federation for the people asking: they do not need "
                            "an account on, or knowledge of, each source."
                        ),
                        novice=(
                            "Dashboards, notebooks and applications all connect to one "
                            "address. From there every outside system appears as a section, "
                            "called a catalog, of what looks like a single database. For "
                            "the people asking questions, that one address is the practical "
                            "benefit of the whole design. They do not need a login for each "
                            "source system, and they do not need to know how any of them "
                            "works."
                        ),
                        expert=(
                            "One endpoint; each source appears as a catalog. Users need "
                            "neither accounts on nor knowledge of the individual sources."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="agentic-mcp",
                name="Agentic Layer and MCP server",
                summary=(
                    "Dell's October 2025 announcement: language models "
                    "inside SQL workflows, and an MCP server so agents can "
                    "query."
                ),
                details=(
                    "Dell announced an Agentic Layer that uses language "
                    "models to document data and embed AI in SQL "
                    "workflows, and an MCP (Model Context Protocol) server "
                    "through which an AI agent can run queries, with a "
                    "first release slated for February 2026. Dell also "
                    "describes the engine unifying access to vector stores "
                    "across Iceberg, the Data Search Engine and PostgreSQL "
                    "with pgvector. Which of these have shipped in which "
                    "version is not in public release notes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="claims",
        name="Vendor claims, with their basis",
        blurb=(
            L(
                standard=(
                    "The headline numbers attached to this product, whose they "
                    "are, and what is known about how they were measured."
                ),
                novice=(
                    "The big numbers that appear in the advertising for this "
                    "product. For each one, this section says which company made "
                    "the claim and what is known about how it was measured."
                ),
                expert=(
                    "Headline figures, their owners and their stated basis."
                ),
            )
        ),
        limits="None of these is reproduced by this twin; its own numbers are illustrative",
        region_ids=[],
        options=[
            CatalogOption(
                id="claim-90-53",
                name="90% faster time to insight, 53% lower TCO",
                summary=(
                    "Starburst's launch-post figures, repeated by Dell as "
                    "up to 90% faster."
                ),
                details=(
                    L(
                        standard=(
                            "Starburst's March 2024 launch post states 90% faster "
                            "time to information insight and 53% lower total cost "
                            "of ownership, with no footnote or method. Dell's July "
                            "2026 blog repeats up to 90% faster for federated "
                            "querying on the basis of Dell internal testing and/or "
                            "partner-published benchmarks. The comparison baseline "
                            "is not published, so read both as vendor-reported."
                        ),
                        novice=(
                            "When the product launched in March 2024, Starburst's "
                            "announcement said it gives 90% faster time to information "
                            "insight and 53% lower total cost of ownership, meaning the "
                            "full cost of buying and running it. The post gave no footnote "
                            "and no description of how either number was measured. Dell's "
                            "blog of July 2026 repeats the claim as up to 90% faster for "
                            "federated querying, and gives as its basis Dell internal "
                            "testing and/or partner-published benchmarks. Nobody has "
                            "published what the product was being compared against. So both "
                            "numbers should be read as what the vendors report, not as "
                            "independent measurements."
                        ),
                        expert=(
                            "Starburst, March 2024: 90% faster time to insight, 53% lower "
                            "TCO, no method given. Dell, July 2026: up to 90% faster "
                            "federated querying, on internal testing and/or partner "
                            "benchmarks. Baseline unpublished; vendor-reported."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="claim-third-party",
                name="Analyst and benchmark figures",
                summary=(
                    "3x faster at about half the cost (GigaOm); 45% lower "
                    "three-year TCO and 414% ROI (Enterprise Strategy "
                    "Group)."
                ),
                details=(
                    "Dell's 2026 blog cites a GigaOm benchmark for 3x "
                    "faster at roughly half the cost, and an Enterprise "
                    "Strategy Group study of Starburst for 45% lower "
                    "three-year total cost of ownership and 414% return on "
                    "investment. Both studies are of Starburst rather than "
                    "of Dell's packaged system, and figures of this kind "
                    "should be read with their assumptions."
                ),
            ),
        ],
    ),
]
