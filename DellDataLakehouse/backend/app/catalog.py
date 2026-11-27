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

from .models import CatalogCategory, CatalogOption

_WORKERS = [f"worker-w{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb=(
            "A query engine, servers and object storage sold as one system. "
            "It began as the Dell Data Lakehouse and is now the analytics "
            "part of the Dell AI Data Platform."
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
                    "A lakehouse keeps data as open-format files on cheap "
                    "object storage, as a data lake does, and adds the table "
                    "behavior of a warehouse on top: schemas, transactions, "
                    "SQL. Dell and Starburst announced the collaboration in "
                    "September 2023 and Dell launched the product in March "
                    "2024. Every cluster has three control-plane nodes for "
                    "the system software, plus a coordinator and workers "
                    "for the engine. Dell handles lifecycle and support for "
                    "the whole stack, which is the argument for buying it "
                    "assembled instead of running Trino yourself."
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
            "The part that answers SQL: a coordinator and workers that "
            "store no data and reach every source through a connector."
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
                    "Trino is a massively parallel SQL engine that began at "
                    "Facebook as Presto. It separates compute from storage "
                    "completely: the engine is a cluster of stateless "
                    "processes, and every table lives somewhere else. "
                    "Starburst adds connectors, security and performance "
                    "features on top; Dell ships it under its own name and "
                    "hosts the documentation at dell.starburst.io."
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
                    "One coordinator per cluster accepts statements from "
                    "clients, builds the distributed plan, assigns splits "
                    "(sections of a table to read) to workers and tracks "
                    "their progress. It reads table metadata and statistics "
                    "but no table data, so its load grows with the number "
                    "and complexity of queries, not with data volume. "
                    "Dell's spec sheet says the coordinator service moves "
                    "temporarily to a worker node if the coordinator fails."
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
                    "Workers are added to make queries faster or to run "
                    "more of them at once; they hold no data, so adding or "
                    "removing one moves nothing. Scans are limited by the "
                    "network and the source; joins and aggregates are "
                    "limited by worker memory. Dell's spec sheet lists "
                    "worker and coordinator nodes as N per cluster and "
                    "publishes no minimum or maximum."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute",
        name="Compute nodes",
        blurb=(
            "The PowerEdge servers the engine and the system software run "
            "on."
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
                    "The DDAE660 is Dell's lakehouse-specific build of the "
                    "PowerEdge R660. Because the engine works in memory and "
                    "reads over the network, what matters in a worker is "
                    "cores, RAM and network speed; local SSDs matter only "
                    "for the optional Warp Speed index and cache. Dell's "
                    "Warp Speed tests used workers of 64 virtual CPUs and "
                    "256 GB each."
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
            "Dell S3-compatible storage under the lakehouse tables. It "
            "holds the files and runs none of the query."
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
                    "Object storage keeps data as whole objects addressed "
                    "by key over HTTP, which suits the large immutable "
                    "files a lakehouse writes. The EXF900 is the all-flash "
                    "model. Dell's Warp Speed benchmark ran against ECS."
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
            "The metadata that turns a folder of files into a table, and "
            "the reason a lake table can skip most of itself."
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
                    "The oldest way to query a data lake: a metastore entry "
                    "points a table name at a directory. Columnar files "
                    "(ORC, Parquet) still carry statistics a reader can use "
                    "to skip data. Text formats such as CSV carry none, "
                    "which makes them the no-pushdown source in this twin's "
                    "trace. Converting such a table to Iceberg is one SQL "
                    "statement and usually the right fix."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="federation",
        name="Connectors and federation",
        blurb=(
            "How one SQL statement reaches systems outside the lake: a "
            "connector per kind of source, each with its own limits on "
            "what it can push down."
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
            ),
            CatalogOption(
                id="nosql-streams",
                name="NoSQL stores and streams",
                summary=(
                    "MongoDB, Cassandra, Elasticsearch, HBase, Kafka and "
                    "Kinesis, exposed as tables."
                ),
                details=(
                    "These sources were not built to answer SQL, so their "
                    "connectors can push down little. For Kafka, the only "
                    "pushdown Trino documents is an upper bound on the "
                    "message timestamp; any other filter means reading the "
                    "topic and filtering at the engine. They can be joined "
                    "to anything else, at the price the CSV source pays in "
                    "this twin's trace."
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
            "The mechanisms that decide how much data stays where it is. "
            "This is where the twin's ledger is won or lost."
        ),
        limits="Applied per source, per query; anything not pushed runs at the engine",
        region_ids=["src-lake", "src-db", "src-files", "network"],
        options=[
            CatalogOption(
                id="predicate-pushdown",
                name="Predicate pushdown",
                summary=(
                    "Sending the WHERE clause to the source so it returns "
                    "only matching rows."
                ),
                details=(
                    "During planning the engine offers each connector the "
                    "predicates on its table, and the connector answers "
                    "with what it can enforce. For a database that becomes "
                    "SQL run remotely; for a lake table it becomes "
                    "partition and file pruning from metadata. Whatever is "
                    "declined stays in the plan as a filter on the workers."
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
                    "Parquet stores each column separately, so a query "
                    "that names 3 of 25 columns fetches about that share of "
                    "the bytes. Partitioning stores rows in separate "
                    "directories by a column such as month, so a date range "
                    "rules out whole partitions before any file is opened. "
                    "Together they are why the Iceberg scan in the trace "
                    "moves 1% of the table."
                ),
            ),
            CatalogOption(
                id="dynamic-filtering",
                name="Dynamic filtering",
                summary=(
                    "Using the small side of a join, at run time, to shrink "
                    "the scan of the large side."
                ),
                details=(
                    "Trino collects the join-key values from the smaller "
                    "table once it has been read and applies them as an "
                    "extra filter on the larger table's scan, pruning "
                    "splits, partitions and Parquet row groups. In this "
                    "twin's query it would let the customer and return keys "
                    "cut the orders scan further. The trace leaves it out "
                    "to keep the arithmetic readable, and says so."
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
                    "The honest cost of federation. The query still runs "
                    "and nothing is copied in advance, but the scan is as "
                    "large as the table. In the trace the CSV source is "
                    "1.8% of the bytes at rest and 65% of the bytes moved "
                    "(illustrative figures, computed from the twin's "
                    "example tables)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="acceleration",
        name="Acceleration",
        blurb=(
            "What to do about a federated query that is asked often: "
            "index it, cache it, precompute it, or give it GPUs."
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
            ),
            CatalogOption(
                id="materialized-views",
                name="Materialized views",
                summary=(
                    "A stored, refreshable result of a query, kept as a "
                    "lake table."
                ),
                details=(
                    "When the same federated join is asked repeatedly, its "
                    "result can be materialized into an Iceberg table and "
                    "refreshed on a schedule. This is a deliberate, small, "
                    "named copy of an answer, as opposed to a wholesale "
                    "copy of every source made in advance."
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
            "The directory of what exists and the rules for who may "
            "query it."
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
                    "A metastore is the lake's table of contents. Dell's "
                    "system includes one, and external Spark or Flink jobs "
                    "can use it too, so tables written by other engines "
                    "are visible to this one. The spec sheet also names "
                    "AWS Glue and PostgreSQL as metadata stores, and "
                    "Kerberos access to an external Hive metastore arrived "
                    "in the July 2024 release."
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
                    "Because every query enters through the coordinator, "
                    "one set of rules can cover every source behind it. "
                    "Dell lists built-in role-based access control, Apache "
                    "Ranger integration, and authentication by password "
                    "file, LDAP or OAuth2. Federation changes a governance "
                    "question: the engine's service account can read "
                    "sources, so the rules at the engine have to be at "
                    "least as strict as the ones at each source."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="clients",
        name="Clients and AI access",
        blurb=(
            "What sits on the asking end: SQL tools, applications and, by "
            "Dell's October 2025 announcement, AI agents."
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
                    "Dashboards, notebooks and applications connect to one "
                    "endpoint and see every source as a catalog in the same "
                    "database. That single endpoint is the practical point "
                    "of federation for the people asking: they do not need "
                    "an account on, or knowledge of, each source."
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
            "The headline numbers attached to this product, whose they "
            "are, and what is known about how they were measured."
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
                    "Starburst's March 2024 launch post states 90% faster "
                    "time to information insight and 53% lower total cost "
                    "of ownership, with no footnote or method. Dell's July "
                    "2026 blog repeats up to 90% faster for federated "
                    "querying on the basis of Dell internal testing and/or "
                    "partner-published benchmarks. The comparison baseline "
                    "is not published, so read both as vendor-reported."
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
