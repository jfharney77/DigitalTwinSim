"""Use-case build sheets for the Data Lakehouse twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Deployments are illustrative, not named customers;
node counts are examples, since Dell publishes no sizing rule."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="join-without-moving",
        title="Joining the lake to a live database without an ETL project",
        summary=(
            "An analytics team needs order history from the lake beside "
            "customer records from an operational database, this week, "
            "not after a pipeline is built."
        ),
        narrative=[
            (
                "The order history is already an Iceberg table on Dell "
                "object storage. The customer records are in PostgreSQL "
                "behind the CRM application, owned by another team. The "
                "traditional route is an ETL (extract, transform, load) "
                "job that copies the customer table into the lake every "
                "night, which needs a pipeline, a schedule, an owner, and "
                "an answer to the question of what happens when it fails."
            ),
            (
                "With a PostgreSQL catalog configured, the join is one SQL "
                "statement. The region filter is pushed down to the "
                "database, which returns only matching customers; the date "
                "range prunes the Iceberg table to a few partitions. This "
                "is the trace's first two scans. The data is current to "
                "the moment of the query, because there is no copy to go "
                "stale."
            ),
            (
                "The costs are the ones the trace shows. Each query is "
                "load on the CRM database, so the catalog points at a read "
                "replica. And the join runs in worker memory, so the "
                "cluster is sized for the join, not for the data at rest."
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
            "A federated dashboard is slow. The ledger shows one small "
            "source is most of the bytes moved; converting that one table "
            "fixes it."
        ),
        narrative=[
            (
                "A weekly returns dashboard joins three sources and takes "
                "over a minute. The first instinct is to give up on "
                "federation and load everything into a warehouse. The "
                "query plan says something narrower: two of the three "
                "sources filter for themselves and return little, and the "
                "third, a directory of CSV exports, is read in full on "
                "every run. In this twin's trace that source is 1.8% of "
                "the data at rest and 65% of the bytes moved."
            ),
            (
                "The fix is aimed at that table alone. One CREATE TABLE AS "
                "statement rewrites the CSV files as an Iceberg table "
                "partitioned by the column the dashboard filters on. After "
                "that the predicate prunes most partitions from metadata, "
                "the scan reads only the columns it needs, and the source "
                "behaves like the orders table in the trace. The other "
                "two sources are left alone."
            ),
            (
                "This is a copy, and it is fair to say so: the returns now "
                "exist twice until the export is retired. The difference "
                "from a warehouse load is scope. One table was converted "
                "because the ledger showed it was the cost, instead of "
                "every table being copied because some table might be."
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
            "An enterprise wants agents to answer questions from live "
            "business data without giving each agent credentials to every "
            "database."
        ),
        narrative=[
            (
                "Agents that answer business questions need current data "
                "from several systems. Wiring each agent to each database "
                "multiplies credentials and leaves no single place to see "
                "who asked what. Copying everything into a store for the "
                "agents creates a second estate that drifts from the "
                "first."
            ),
            (
                "A federated engine gives one endpoint. The agent, through "
                "the MCP server Dell announced in October 2025, sends SQL "
                "to the coordinator like any other client; the same "
                "role-based rules apply to it as to a human analyst; and "
                "the query goes to the data as in the trace. Dell "
                "positions this inside the Dell AI Data Platform, beside "
                "the search and orchestration engines that handle "
                "unstructured data."
            ),
            (
                "Two cautions belong here. An agent can write a query "
                "that scans a no-pushdown source in full as easily as a "
                "person can, so limits on query cost matter more, not "
                "less. And which agentic features have shipped in which "
                "release is not in Dell's public notes; this build sheet "
                "describes the announced design."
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
