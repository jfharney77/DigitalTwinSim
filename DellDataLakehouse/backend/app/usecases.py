"""Use-case build sheets for the Data Lakehouse twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Deployments are illustrative, not named customers;
node counts are examples, since Dell publishes no sizing rule."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="join-without-moving",
        title="Joining the lake to a live database without an ETL project",
        summary=(
            L(
                standard=(
                    "An analytics team needs order history from the lake beside "
                    "customer records from an operational database, this week, "
                    "not after a pipeline is built."
                ),
                novice=(
                    "A team of analysts needs two things side by side: years of "
                    "order history kept in the lake, and customer records kept in a "
                    "live database that runs the business. They need it this week, "
                    "and not after someone has built a nightly copying job."
                ),
                expert=(
                    "Lake order history joined to a live operational customer table "
                    "this week, with no pipeline built first."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "The order history is already an Iceberg table on Dell "
                        "object storage. The customer records are in PostgreSQL "
                        "behind the CRM application, owned by another team. The "
                        "traditional route is an ETL (extract, transform, load) "
                        "job that copies the customer table into the lake every "
                        "night, which needs a pipeline, a schedule, an owner, and "
                        "an answer to the question of what happens when it fails."
                    ),
                    novice=(
                        "The order history is already in the lake, as an Iceberg table "
                        "(files plus an index of what is in them) on Dell object "
                        "storage. The customer records are somewhere else: in a "
                        "PostgreSQL database behind the customer relationship (CRM) "
                        "application, and another team owns that. The usual way to "
                        "bring the two together is an ETL job. ETL stands for extract, "
                        "transform, load, and it means copying the customer table into "
                        "the lake every night. That needs a pipeline to do the copying, "
                        "a schedule, someone responsible for it, and a plan for the "
                        "night it fails."
                    ),
                    expert=(
                        "Orders are an Iceberg table on Dell object storage; customers "
                        "are in another team's PostgreSQL behind the CRM. The "
                        "conventional route is a nightly ETL copy, with its pipeline, "
                        "schedule, owner and failure handling."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "With a PostgreSQL catalog configured, the join is one SQL "
                        "statement. The region filter is pushed down to the "
                        "database, which returns only matching customers; the date "
                        "range prunes the Iceberg table to a few partitions. This "
                        "is the trace's first two scans. The data is current to "
                        "the moment of the query, because there is no copy to go "
                        "stale."
                    ),
                    novice=(
                        "Once the engine has been given a connection to the PostgreSQL "
                        "database, called a catalog, combining the two tables takes a "
                        "single SQL statement. The filter on region is handed to the "
                        "database itself, which sends back only the customers that "
                        "match. Handing a filter to the source like this is called "
                        "pushdown. The date range lets the engine skip all but a few "
                        "monthly slices, called partitions, of the Iceberg table. These "
                        "are the first two scans in the playback. The answer is as "
                        "fresh as the moment the question was asked, because there is "
                        "no copy that could have gone out of date."
                    ),
                    expert=(
                        "With a PostgreSQL catalog the join is one statement: the "
                        "region predicate is pushed down to the database, the date "
                        "range prunes the Iceberg table to a few partitions (the "
                        "trace's first two scans). Results are current as of query "
                        "time; no copy exists to go stale."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The costs are the ones the trace shows. Each query is "
                        "load on the CRM database, so the catalog points at a read "
                        "replica. And the join runs in worker memory, so the "
                        "cluster is sized for the join, not for the data at rest."
                    ),
                    novice=(
                        "This is not free, and the costs are the ones the playback "
                        "shows. Every question puts real work on the CRM database, so "
                        "the connection is pointed at a read replica, a second copy of "
                        "that database kept for reading, where analysts cannot slow the "
                        "application down. And the combining of the two tables happens "
                        "in the workers' memory. So the cluster has to be sized for how "
                        "big that join is, not for how much data is sitting in storage."
                    ),
                    expert=(
                        "Costs as in the trace: each query is source load, so the "
                        "catalog targets a read replica; the join is in worker memory, "
                        "so size for the join, not for data at rest."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="data-lakehouse", qty=1,
                rationale="One turnkey cluster: engine, system software and storage under one support contract.",
            ),
            UseCaseItem(
                category_id="compute", option_id="ddae660", qty=7,
                rationale="Illustrative: one coordinator and six workers. Dell publishes no sizing rule; six matches the smaller cluster in its Warp Speed tests.",
            ),
            UseCaseItem(
                category_id="compute", option_id="control-plane", qty=3,
                rationale="Three control-plane nodes are in every cluster.",
            ),
            UseCaseItem(
                category_id="table-formats", option_id="iceberg", qty=1,
                rationale="The order history, partitioned by month so date ranges prune.",
            ),
            UseCaseItem(
                category_id="federation", option_id="jdbc-sources", qty=1,
                rationale="One PostgreSQL catalog, pointed at a read replica of the CRM database.",
            ),
            UseCaseItem(
                category_id="pushdown", option_id="predicate-pushdown", qty=1,
                rationale="The region filter runs in PostgreSQL; only matching rows cross.",
            ),
            UseCaseItem(
                category_id="governance", option_id="access-control", qty=1,
                rationale="Analysts get column-level rules at the engine instead of accounts on the CRM database.",
            ),
        ],
        outcomes=[
            Stat(label="Data copied in advance", value="0"),
            Stat(label="Freshness", value="As of query time"),
            Stat(label="New load on the source", value="One filtered scan per query, on a replica"),
        ],
    ),
    UseCase(
        id="fix-the-slow-source",
        title="Finding the source that ships everything, and fixing only that",
        summary=(
            L(
                standard=(
                    "A federated dashboard is slow. The ledger shows one small "
                    "source is most of the bytes moved; converting that one table "
                    "fixes it."
                ),
                novice=(
                    "A dashboard that draws on three separate systems is slow. The "
                    "twin's running count of what moved shows that one small source "
                    "accounts for most of the bytes that travel. Converting that "
                    "one table to a better format fixes the problem."
                ),
                expert=(
                    "Slow federated dashboard; the ledger attributes most bytes "
                    "moved to one small source. Convert that table only."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A weekly returns dashboard joins three sources and takes "
                        "over a minute. The first instinct is to give up on "
                        "federation and load everything into a warehouse. The "
                        "query plan says something narrower: two of the three "
                        "sources filter for themselves and return little, and the "
                        "third, a directory of CSV exports, is read in full on "
                        "every run. In this twin's trace that source is 1.8% of "
                        "the data at rest and 65% of the bytes moved."
                    ),
                    novice=(
                        "A weekly dashboard about returned goods combines three sources "
                        "and takes more than a minute to load. The first reaction is to "
                        "give up on asking each system directly and copy everything "
                        "into one warehouse database. But the query plan, the engine's "
                        "own account of how it ran the question, points at something "
                        "much narrower. Two of the three sources do their own filtering "
                        "and send back little. The third is a folder of CSV exports, "
                        "plain text files, and it is read from start to finish every "
                        "single time. In this twin's playback that source is only 1.8% "
                        "of the stored data and yet 65% of the bytes that travel."
                    ),
                    expert=(
                        "A weekly returns dashboard over three sources takes over a "
                        "minute. The plan shows two sources pushing down and returning "
                        "little, and a CSV directory scanned in full on every run: 1.8% "
                        "of data at rest, 65% of bytes moved in this twin's trace. No "
                        "case for abandoning federation."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The fix is aimed at that table alone. One CREATE TABLE AS "
                        "statement rewrites the CSV files as an Iceberg table "
                        "partitioned by the column the dashboard filters on. After "
                        "that the predicate prunes most partitions from metadata, "
                        "the scan reads only the columns it needs, and the source "
                        "behaves like the orders table in the trace. The other "
                        "two sources are left alone."
                    ),
                    novice=(
                        "The fix touches that one table and nothing else. A single SQL "
                        "statement, CREATE TABLE AS, rewrites the CSV files as an "
                        "Iceberg table, divided into slices (partitions) by the same "
                        "column the dashboard filters on. From then on the engine can "
                        "read the table's index, rule out most slices without opening "
                        "them, and fetch only the columns the dashboard needs. The "
                        "source now behaves like the orders table in the playback. The "
                        "other two sources are left exactly as they were."
                    ),
                    expert=(
                        "One CREATE TABLE AS rewrites the CSV as an Iceberg table "
                        "partitioned on the dashboard's filter column; the predicate "
                        "then prunes from metadata and the scan is columnar, as with "
                        "orders in the trace. The other two sources are untouched."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "This is a copy, and it is fair to say so: the returns now "
                        "exist twice until the export is retired. The difference "
                        "from a warehouse load is scope. One table was converted "
                        "because the ledger showed it was the cost, instead of "
                        "every table being copied because some table might be."
                    ),
                    novice=(
                        "It is fair to admit that this is a copy. Until the old export "
                        "is switched off, the returns data exists in two places. What "
                        "makes it different from loading a warehouse is how little was "
                        "copied. One table was converted, because the running count "
                        "showed that this table was where the cost was. In a warehouse "
                        "load every table gets copied, on the grounds that any one of "
                        "them might turn out to matter."
                    ),
                    expert=(
                        "It is a copy: returns exist twice until the export is retired. "
                        "The difference from a warehouse load is scope, one table "
                        "converted on the ledger's evidence."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="pushdown", option_id="no-pushdown", qty=1,
                rationale="The diagnosis: one source with nothing to push a predicate to.",
            ),
            UseCaseItem(
                category_id="table-formats", option_id="hive-files", qty=1,
                rationale="The CSV exports as they are today, readable in place but only in full.",
            ),
            UseCaseItem(
                category_id="table-formats", option_id="iceberg", qty=1,
                rationale="The same rows rewritten once, partitioned on the filtered column.",
            ),
            UseCaseItem(
                category_id="pushdown", option_id="projection-pruning", qty=1,
                rationale="What the converted table gains: partitions and columns that are never read.",
            ),
            UseCaseItem(
                category_id="storage", option_id="objectscale", qty=1,
                rationale="The converted table lands on the lakehouse's own object storage.",
            ),
            UseCaseItem(
                category_id="acceleration", option_id="materialized-views", qty=1,
                rationale="If the dashboard is still asked every few minutes, materialize its result and refresh on a schedule.",
            ),
        ],
        outcomes=[
            Stat(label="Tables converted", value="1 of 3"),
            Stat(label="Bytes moved by the returns scan", value="From all of it to the matching partitions"),
            Stat(label="Sources left untouched", value="2"),
        ],
    ),
    UseCase(
        id="governed-data-for-agents",
        title="One governed SQL endpoint for analysts and AI agents",
        summary=(
            L(
                standard=(
                    "An enterprise wants agents to answer questions from live "
                    "business data without giving each agent credentials to every "
                    "database."
                ),
                novice=(
                    "A large company wants AI agents, programs that use a language "
                    "model to carry out tasks, to answer questions from its current "
                    "business data. It does not want to hand every agent a username "
                    "and password for every database."
                ),
                expert=(
                    "Agents on live business data through one governed endpoint, "
                    "without per-database credentials per agent."
                ),
            )
        ),
        narrative=[
            (
                L(
                    standard=(
                        "Agents that answer business questions need current data "
                        "from several systems. Wiring each agent to each database "
                        "multiplies credentials and leaves no single place to see "
                        "who asked what. Copying everything into a store for the "
                        "agents creates a second estate that drifts from the "
                        "first."
                    ),
                    novice=(
                        "An AI agent that answers business questions needs up-to-date "
                        "data from several systems. One approach is to connect each "
                        "agent to each database directly. That multiplies the number of "
                        "logins to look after, and leaves no single place to see who "
                        "asked for what. Another approach is to copy everything into a "
                        "separate store just for the agents. That creates a second set "
                        "of data that slowly stops matching the first."
                    ),
                    expert=(
                        "Agents need current data from several systems. Per-agent, "
                        "per-database wiring multiplies credentials and has no single "
                        "audit point; a dedicated copy for agents is a second estate "
                        "that drifts."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "A federated engine gives one endpoint. The agent, through "
                        "the MCP server Dell announced in October 2025, sends SQL "
                        "to the coordinator like any other client; the same "
                        "role-based rules apply to it as to a human analyst; and "
                        "the query goes to the data as in the trace. Dell "
                        "positions this inside the Dell AI Data Platform, beside "
                        "the search and orchestration engines that handle "
                        "unstructured data."
                    ),
                    novice=(
                        "An engine that reaches every system from one place gives the "
                        "agents a single door to knock on. The agent connects through "
                        "the MCP server that Dell announced in October 2025, and sends "
                        "SQL to the coordinator just as any other client would. The "
                        "same rules about who may see what, set by job role, apply to "
                        "the agent as to a human analyst. The question then travels to "
                        "the data, as the playback shows. Dell places all this inside "
                        "its Dell AI Data Platform, next to separate search and "
                        "orchestration engines that deal with unstructured data such as "
                        "documents."
                    ),
                    expert=(
                        "One endpoint: the agent, via the MCP server Dell announced in "
                        "October 2025, submits SQL to the coordinator under the same "
                        "RBAC as an analyst, and the query federates as in the trace. "
                        "Positioned within the Dell AI Data Platform beside the search "
                        "and orchestration engines."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "Two cautions belong here. An agent can write a query "
                        "that scans a no-pushdown source in full as easily as a "
                        "person can, so limits on query cost matter more, not "
                        "less. And which agentic features have shipped in which "
                        "release is not in Dell's public notes; this build sheet "
                        "describes the announced design."
                    ),
                    novice=(
                        "Two warnings belong here. First, an agent can write a question "
                        "that forces the engine to read an entire unfilterable source, "
                        "such as the CSV files, just as easily as a person can. So "
                        "limits on how expensive a query may be matter more with "
                        "agents, not less. Second, Dell's public notes do not say which "
                        "of these agent features have actually shipped in which "
                        "release. This build sheet describes the design as Dell "
                        "announced it."
                    ),
                    expert=(
                        "Cautions: an agent can issue a full scan of a no-pushdown "
                        "source as readily as a person, so query-cost limits matter "
                        "more; and shipped status per release is not in Dell's public "
                        "notes, so this sheet reflects the announced design."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="ai-data-platform", qty=1,
                rationale="The analytics engine as one part of the wider platform.",
            ),
            UseCaseItem(
                category_id="clients", option_id="agentic-mcp", qty=1,
                rationale="The agent-facing entry point, as announced by Dell.",
            ),
            UseCaseItem(
                category_id="clients", option_id="sql-clients", qty=1,
                rationale="Analysts and dashboards use the same endpoint and the same rules.",
            ),
            UseCaseItem(
                category_id="governance", option_id="access-control", qty=1,
                rationale="One set of role-based rules in front of every source.",
            ),
            UseCaseItem(
                category_id="federation", option_id="jdbc-sources", qty=3,
                rationale="Illustrative: three operational databases exposed as catalogs.",
            ),
            UseCaseItem(
                category_id="acceleration", option_id="warp-speed", qty=1,
                rationale="Index and cache for the lake tables agents hit repeatedly.",
            ),
        ],
        outcomes=[
            Stat(label="Endpoints an agent needs", value="1"),
            Stat(label="Places access rules live", value="1, at the engine (sources keep their own)"),
            Stat(label="Shipped status of agent features", value="Not in public release notes"),
        ],
    ),
]
