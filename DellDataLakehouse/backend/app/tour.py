"""The narrated tour of the Dell Data Lakehouse — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats that
follow one federated query from the client, through the coordinator's plan,
out to three sources and back. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``query-travels-to-data``: the ledger closed, with
4,910 GB at rest, 138 GB moved and nothing copied into a warehouse first.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat is
the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``LakehouseAnatomy`` is unchanged:

    0  the asking side: client, coordinator, catalog
    1  the engine's hands and the boundary: workers, network
    2  the data where it lives: the three sources, the object store, and the
       warehouse copy that is never made
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import LakehouseAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "query-travels-to-data"

_ASKING = 0
_ENGINE = 1
_DATA = 2

_ASKING_KINDS = {"client", "coordinator", "catalog"}
_ENGINE_KINDS = {"worker", "network"}
_WORKERS = [f"worker-w{i}" for i in range(1, 5)]
_SOURCES = ["src-lake", "object-store", "src-db", "src-files"]


def layer_map(anatomy: LakehouseAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""

    def layer(kind: str) -> int:
        if kind in _ASKING_KINDS:
            return _ASKING
        if kind in _ENGINE_KINDS:
            return _ENGINE
        return _DATA

    return {r.id: layer(r.kind) for r in anatomy.regions}


def build_tour(anatomy: LakehouseAnatomy) -> Tour:
    """The Data Lakehouse tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="three-places-one-question",
            title="Three places, one question",
            script=L(
                novice=(
                    "This map shows a question on its way to an answer. On "
                    "the far left is the person asking. On the right are "
                    "three places a company keeps data: a huge table of "
                    "orders on Dell object storage, a customer database, and "
                    "a pile of plain text files about returns. In between is "
                    "the Dell Data Lakehouse engine, which will fetch and "
                    "combine. Notice the dashed box at the bottom. That is "
                    "the usual approach: copy everything into one big "
                    "database before asking anything. Watch that box during "
                    "the tour. It never fills."
                ),
                standard=(
                    "One map, read left to right. A SQL client; the engine's "
                    "coordinator and catalog; four workers; a strip marking "
                    "the network; then three sources where the data already "
                    "lives: an Iceberg table on Dell object storage, a "
                    "PostgreSQL database, and CSV files. The dashed box "
                    "under the engine is the warehouse copy an "
                    "extract-and-load design would fill first. Nothing has "
                    "been copied, and nothing will be."
                ),
                expert=(
                    "Client, coordinator, workers, network, three sources. "
                    "Dashed: the warehouse copy, never loaded."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_ASKING,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="coordinator-plans",
            title="The coordinator plans; it does not fetch",
            script=L(
                novice=(
                    "The question arrives at one server called the "
                    "coordinator. Think of it as a foreman. It reads the "
                    "question, looks up in its catalog which system holds "
                    "each table, and writes a plan. It finds that the three "
                    "tables hold 24.64 billion rows between them, and it "
                    "cuts the reading into 2,158 small jobs that workers "
                    "can do side by side. The foreman does not carry any "
                    "of the data itself. So far it has only read "
                    "descriptions of the tables."
                ),
                standard=(
                    "The client sends one SQL statement to the coordinator. "
                    "It parses it, resolves three table names to three "
                    "connectors through the catalog, and builds a "
                    "distributed plan: 24,640 million rows in scope, 2,158 "
                    "splits of scan work. The coordinator reads metadata "
                    "and statistics only. It will schedule the workers and "
                    "return the answer, but table data will not pass "
                    "through it."
                ),
                expert=(
                    "Parse, resolve, plan: 24,640 M rows in scope, 2,158 "
                    "splits. Metadata I/O only."
                ),
            ),
            camera=frame("client", "coordinator", "catalog", "worker-w1", "worker-w4"),
            region_ids=["client", "coordinator", "catalog"],
            layer_reveal=_ASKING,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="predicates-go-out",
            title="The conditions go out to the data",
            script=L(
                novice=(
                    "The question has conditions: only last quarter, only "
                    "one region, only damaged goods. Here is the idea the "
                    "product is built on. The coordinator does not fetch "
                    "everything and sort it out later. It hands each "
                    "condition to the system holding that data and asks it "
                    "to do the sorting on the spot. Two of the three can. "
                    "The orders table keeps a list of which files hold "
                    "which month. The customer database knows how to "
                    "filter. The text files cannot help at all; nothing "
                    "about them says which lines matter."
                ),
                standard=(
                    "Predicate pushdown. The coordinator offers each "
                    "connector the part of the WHERE clause on its table. "
                    "Iceberg applies the date range to its own metadata and "
                    "keeps 3 of 36 monthly partitions. PostgreSQL will "
                    "receive region = 'EMEA' in the SQL sent to it. The CSV "
                    "table can accept nothing: no statistics, no partition "
                    "on reason. Two of three sources accept, and the third "
                    "is where the cost will be."
                ),
                expert=(
                    "Pushdown negotiated per connector: Iceberg 3/36 "
                    "partitions, PostgreSQL remote WHERE, CSV none."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["coordinator", "catalog", "src-lake", "src-db", "src-files"],
            layer_reveal=_ENGINE,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="metadata-prunes",
            title="22 billion rows that are never read",
            script=L(
                novice=(
                    "Now the four workers start reading, all together. "
                    "First the orders, which sit as files on Dell object "
                    "storage, drawn just below the table. Because the table "
                    "keeps a list of what is in each file, the workers open "
                    "only the files for the three months that matter, and "
                    "take only the three columns the question uses. "
                    "Twenty-two billion rows stay where they are, never "
                    "touched. What crosses the network strip is 48 "
                    "gigabytes out of 4,800, one percent of the table."
                ),
                standard=(
                    "All four workers scan the Iceberg table in parallel, "
                    "reading Parquet files straight from Dell object "
                    "storage. Thirty-three partitions are never opened: "
                    "22,000 million rows left at the source. The other "
                    "2,000 million are read, 3 columns of 25, so 48 GB "
                    "crosses the network from a 4,800 GB table. The object "
                    "store computes nothing; the saving comes from "
                    "metadata saying what not to ask for."
                ),
                expert=(
                    "Iceberg scan, 4 workers: 22,000 M rows pruned, 2,000 M "
                    "read, 48 GB of 4,800 GB."
                ),
            ),
            camera=frame(*_WORKERS, "network", "src-lake", "object-store", "src-db"),
            region_ids=[*_WORKERS, "network", "src-lake", "object-store"],
            layer_reveal=_DATA,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="source-filters-itself",
            title="Only matching rows cross",
            script=L(
                novice=(
                    "Next, the customer database. This time the database "
                    "does the filtering itself. The engine sends it a short "
                    "request: the customers in this one region, please. The "
                    "database searches its own 40 million customers using "
                    "its own index and sends back the 8 million that match. "
                    "The other 32 million never leave. That is a third of a "
                    "gigabyte crossing, from a 20 gigabyte table. The "
                    "question went to the data, and only the useful part "
                    "came back."
                ),
                standard=(
                    "The PostgreSQL connector sends the database a query "
                    "carrying the pushed-down predicate, and the database "
                    "filters with its own index. Of 40 million customers, 8 "
                    "million cross the network, 0.32 GB from 20 GB; 32 "
                    "million are filtered at the source. The work has not "
                    "vanished: the operational database just ran it, which "
                    "is why this is usually aimed at a read replica."
                ),
                expert=(
                    "PostgreSQL remote WHERE: 8 M of 40 M rows cross, "
                    "0.32 GB. Load lands on the source."
                ),
            ),
            camera=frame(*_WORKERS, "network", "src-lake", "src-db", "src-files"),
            region_ids=[*_WORKERS, "network", "src-db"],
            layer_reveal=_DATA,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-source-ships-everything",
            title="The honest cost: one source ships everything",
            script=L(
                novice=(
                    "Now the source that could not help. The returns are "
                    "plain text, one line each, with nothing to say which "
                    "lines are about damaged goods. The only way to find "
                    "them is to read every line. So all 600 million rows, "
                    "all 90 gigabytes, come across. This is the slowest "
                    "part of the whole query. Look at how lopsided it is: "
                    "this source is under two percent of the data involved, "
                    "and about two thirds of everything that had to move. "
                    "Sending the question to the data only helps when the "
                    "data's home can do some of the work."
                ),
                standard=(
                    "The CSV table has nothing to push a predicate to, so "
                    "the workers read all of it: 600 million rows, whole "
                    "rows, 90 GB, with 0 left at the source. It is the "
                    "longest stage in the trace. This one table is 1.8% of "
                    "the bytes at rest and 65% of the bytes moved. "
                    "Federation is as cheap as each source's ability to "
                    "filter for itself. The usual fix is to rewrite this "
                    "one table as partitioned Iceberg, not to copy "
                    "everything."
                ),
                expert=(
                    "CSV, no pushdown: 600 M rows, 90 GB, all moved. Max "
                    "dwell. 65% of bytes moved."
                ),
            ),
            camera=frame(*_WORKERS, "network", "src-db", "src-files"),
            region_ids=[*_WORKERS, "network", "src-files"],
            layer_reveal=_DATA,
            trace_cursor=6,
            duration_ms=30_000,
        ),
        TourStep(
            id="fix-the-source-once",
            title="Fix the source once",
            script=L(
                novice=(
                    "There is a repair for this, and it is not copying "
                    "everything into a warehouse. It is tidying this one "
                    "pile of text into an organised table, once, sorted by "
                    "the reason for the return. After that the same "
                    "question takes about half a gigabyte from the returns "
                    "where it took 90, and the whole query drops from about "
                    "70 seconds to about 28. The tidying costs a little "
                    "more than one query saves, so it has paid for itself "
                    "by the second time the question is asked. These are "
                    "estimates, and the query page has a switch that shows "
                    "them."
                ),
                standard=(
                    "The fix is at the source, once. Rewritten as an "
                    "Iceberg table partitioned by reason, the returns send "
                    "about 0.48 GB where the CSV files sent 90 GB, the "
                    "query moves 48.8 GB where it moved 138.32 GB, and it "
                    "ends at about 27.6 s where it ended at 70.5 s. The "
                    "rewrite reads the 90 GB once and writes about 18 GB "
                    "into the lake, about 52 s, so it is paid back during "
                    "the second run. It is a copy of one table inside the "
                    "lake, not a warehouse load. These are estimates; the "
                    "switch on the query page plays that trace."
                ),
                expert=(
                    "Rewrite returns as Iceberg by reason: 0.48 GB moved, "
                    "48.8 GB total, 27.6 s; 52 s once, payback 1.21 "
                    "queries (estimates)."
                ),
            ),
            camera=frame(*_WORKERS, "network", "src-db", "src-files"),
            region_ids=["src-files", "object-store"],
            layer_reveal=_DATA,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="join-at-the-engine",
            title="The join happens somewhere, and it is here",
            script=L(
                novice=(
                    "The sources have gone quiet. What is left is done by "
                    "the workers, in their own memory. First they throw "
                    "away the 540 million returns that were not about "
                    "damaged goods, rows that were shipped for nothing. "
                    "Then they match up what remains: each return with its "
                    "order, each order with its customer. No single source "
                    "could do this matching, because no single source has "
                    "all three tables. One million matched rows come out, "
                    "and they add up to 65 lines of totals."
                ),
                standard=(
                    "No source is lit. The workers apply the filter the CSV "
                    "source could not, discarding 540 million of its 600 "
                    "million rows, then join 2,000 million orders, 8 "
                    "million customers and 60 million returns, exchanging "
                    "rows among themselves by key. One million rows "
                    "survive and aggregate to 65. A join across systems "
                    "cannot be pushed to either system, so the engine "
                    "needs the memory for it. That is why it is a cluster."
                ),
                expert=(
                    "Engine-side filter drops 540 M; hash joins across 4 "
                    "workers; 1 M rows, 65 after aggregation."
                ),
            ),
            camera=frame("coordinator", "catalog", *_WORKERS, "network"),
            region_ids=[*_WORKERS],
            layer_reveal=_DATA,
            trace_cursor=7,
            question=TourQuestion(
                prompt=L(
                    novice="All three places have now been read, and the workers are combining what came back. Think about everything stored in those three places put together. How much of it do you think had to travel across the network to the engine to answer this one question?",
                    standard="Three scans have run: one pruned by metadata, one filtered by its database, one shipped whole. Of all the bytes at rest in the three sources, what share crossed the network to the engine?",
                    expert="Three scans done. Share of bytes at rest that crossed to the engine?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice="Only a sliver, about 3 parts in every 100: roughly 138 GB out of nearly 5,000 GB stored",
                        standard="About 3%: roughly 138 GB of the 4,910 GB at rest",
                        expert="About 3% (138 GB of 4,910 GB)",
                    )),
                    TourChoice(text=L(
                        novice="About two thirds of it, because the CSV files could not filter anything and had to be sent whole",
                        standard="About 65%, because the CSV source shipped everything",
                        expert="About 65%, per the CSV scan",
                    )),
                    TourChoice(text=L(
                        novice="All of it. To combine tables from three places, the engine first needs its own complete copy of each one",
                        standard="All of it: a join across systems needs every table copied to the engine first",
                        expert="100%: cross-system joins need full copies",
                    )),
                ],
                explanation=L(
                    novice="The count closes at 138 GB moved out of 4,910 GB stored, which is 2.8%. The figure of 65% is easy to mix up with this. It is the CSV files' share of the bytes that moved, not of everything stored. Nothing was copied into a warehouse beforehand, on any step, so each source is still the only copy of its data.",
                    standard="The ledger closes at 138 GB crossed out of 4,910 GB at rest, 2.8%. The 65% is the CSV source's share of the bytes moved, not of the bytes at rest. Copied into a warehouse first is 0 on every step, so each source is still the single copy of its data.",
                    expert="Ledger: 138 GB of 4,910 GB, 2.8%. The 65% is CSV's share of bytes moved, not of bytes at rest. Copied to a warehouse: 0 on every step.",
                ),
            ),
            duration_ms=26_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The query travelled to the data",
            script=L(
                novice=(
                    "Here is the whole idea in one picture. The answer is "
                    "back with the person who asked, and the three sources "
                    "are exactly as they were. Of 24.64 billion rows the "
                    "question covered, 22 billion never left home. In "
                    "bytes, 138 gigabytes travelled out of 4,910, under "
                    "three percent. And the dashed box, the copy of "
                    "everything that the usual approach makes first, is "
                    "still empty: zero, at every step. The question went "
                    "to the data. The data did not come to the question."
                ),
                standard=(
                    "The ledger closes. Rows: 24,640 million in scope "
                    "equals 22,032 million left at the sources plus 2,608 "
                    "million moved. Bytes: 138 GB crossed the network out "
                    "of 4,910 GB at rest, 2.8%. Copied into a warehouse "
                    "first: 0, on every step. Each source is still the "
                    "only copy of its data, so there is no load job to run "
                    "and nothing to drift. The query travelled to the "
                    "data."
                ),
                expert=(
                    "22,032 M left + 2,608 M moved = 24,640 M. 138 GB of "
                    "4,910 GB. Copied: 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["client", *_SOURCES],
            layer_reveal=_DATA,
            trace_cursor=9,
            duration_ms=36_000,
        ),
        TourStep(
            id="what-it-costs",
            title="What it costs, and what Dell sells",
            script=L(
                novice=(
                    "Two honest costs before you go. A source that cannot "
                    "filter has to be shipped whole, and the matching-up "
                    "needs servers with plenty of memory. Ask the same "
                    "question again tomorrow and the same data moves "
                    "again. What Dell sells is this engine, made by "
                    "Starburst from open-source software called Trino, "
                    "together with PowerEdge servers and Dell object "
                    "storage, as one supported system. It launched in "
                    "March 2024 and is now part of what Dell calls the Dell "
                    "AI Data Platform. The sizes and timings in this tour "
                    "are made-up examples; the way it works is not."
                ),
                standard=(
                    "The costs, stated plainly: a source without pushdown "
                    "ships everything, the join takes cluster memory, and "
                    "the engine keeps nothing, so a repeated query pays "
                    "again unless a cache or materialized view sits in "
                    "front. The product is the Dell Data Analytics Engine, "
                    "powered by Starburst and built on Trino, on PowerEdge "
                    "R660-based nodes over Dell object storage. Dell "
                    "launched it in March 2024 and now positions it inside "
                    "the Dell AI Data Platform. Sizes and timings here are "
                    "illustrative."
                ),
                expert=(
                    "Costs: no-pushdown scans, join memory, no state "
                    "between queries. Starburst/Trino on R660 over "
                    "ECS/ObjectScale; March 2024; now in Dell AI Data "
                    "Platform."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["coordinator", *_WORKERS, "object-store"],
            layer_reveal=_ASKING,
            trace_cursor=9,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="data-lakehouse-tour",
        title="The query travels to the data",
        intro=L(
            novice=(
                "A guided walk through one question being answered from "
                "three different places, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one federated query, from the "
                "coordinator's plan to the closed ledger. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated federated-query walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LakehouseAnatomy) -> TourResponse:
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
