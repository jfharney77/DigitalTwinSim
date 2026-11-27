"""Use-case build sheets for the MetadataIQ twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Deployments are illustrative, not named customers;
cluster counts and sizes are examples, since Dell publishes no sizing rule."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="cold-data-across-sites",
        title="Finding cold data on three sites before buying more capacity",
        summary=(
            "A media company is about to order nodes for a cluster that is "
            "nearly full, and wants to know first how much of what is on "
            "its three clusters nobody has touched in years."
        ),
        narrative=[
            (
                "The question is simple to state: which large files have "
                "not been modified in three years, on which cluster, in "
                "which project tree. Answering it by walking the file "
                "systems means three walks, on three sites, over the same "
                "links the editors use, and a spreadsheet to combine the "
                "results. Nobody volunteers to run that on the production "
                "cluster in the middle of a delivery."
            ),
            (
                "With MetadataIQ each cluster exports its metadata to one "
                "index, and the question becomes a filter on size and "
                "modification time grouped by cluster. This is the trace's "
                "query step. Because a directory's document carries the "
                "total size of everything beneath it, the follow-up "
                "question (which top-level project folders hold the most "
                "cold data) is another index query, not another walk."
            ),
            (
                "The costs are the ones the trace shows. The first build "
                "takes hours per cluster and should be started well before "
                "the answer is wanted. The index then trails each cluster "
                "by up to a schedule interval, which does not matter for a "
                "question about three-year-old files. The archive cluster "
                "can run a two-hour schedule and nobody will notice."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="release", option_id="onefs-910", qty=3,
                rationale="All three clusters need OneFS 9.10 or later for the feature to exist.",
            ),
            UseCaseItem(
                category_id="path", option_id="single-path", qty=3,
                rationale="One path per cluster: the project root on the two production clusters, /ifs on the archive.",
            ),
            UseCaseItem(
                category_id="snapshots", option_id="cycle-snapshots", qty=3,
                rationale="SnapshotIQ must be licensed on each cluster; MetadataIQ takes one snapshot per cycle.",
            ),
            UseCaseItem(
                category_id="schedule", option_id="every-30-minutes", qty=2,
                rationale="The two busy clusters, so that recent project folders show up the same afternoon.",
            ),
            UseCaseItem(
                category_id="schedule", option_id="every-2-hours", qty=1,
                rationale="The archive changes little; fewer cycles means less background work.",
            ),
            UseCaseItem(
                category_id="index", option_id="multi-cluster", qty=1,
                rationale="One index for all three, so the question is asked once and grouped by cluster name.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="kibana-discover", qty=1,
                rationale="A size-by-age chart per cluster is the artefact the capacity meeting needs.",
            ),
        ],
        outcomes=[
            Stat(label="Directories walked per question", value="0"),
            Stat(label="Clusters covered by one query", value="3"),
            Stat(label="First build, largest cluster", value="about 5 hours (illustrative)"),
            Stat(label="Index age on a 30-minute schedule", value="4 to 34 minutes (illustrative)"),
        ],
    ),
    UseCase(
        id="who-owns-what",
        title="A monthly usage report by owner and group, without a walk",
        summary=(
            "A research institute bills its departments for storage and "
            "needs, every month, the space each group uses on each "
            "cluster."
        ),
        narrative=[
            (
                "The institute's two clusters hold data for forty research "
                "groups. The monthly report has been a script that walks "
                "both file systems over a weekend, adding up sizes by "
                "group ID. It takes most of the weekend, and it has twice "
                "been killed on Monday morning because it was still "
                "running when the instruments started writing."
            ),
            (
                "With the metadata in an index, the report is an "
                "aggregation: sum of physical size grouped by cluster and "
                "gid. It runs in seconds, any day of the month, and puts "
                "no load on either cluster. Physical size is a separate "
                "field from logical size, so the report can bill for the "
                "space the data occupies after protection overhead, "
                "which is what the institute pays for."
            ),
            (
                "Two caveats shape the build. The index holds numeric uid "
                "and gid values, not names, so the report joins the "
                "results against the institute's directory service to "
                "print group names. And the figures are as of each "
                "cluster's last cycle; the report prints that time on "
                "its first line so that nobody disputes an invoice over "
                "data deleted that morning."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="release", option_id="onefs-915", qty=2,
                rationale="Groups rename their directories often; 9.15 carries a rename through without a full resync.",
            ),
            UseCaseItem(
                category_id="path", option_id="metadata-fields", qty=1,
                rationale="The report uses physical size, gid and cluster name, all in the schema; names are joined afterwards.",
            ),
            UseCaseItem(
                category_id="changelist", option_id="changelist-create", qty=2,
                rationale="One changelist job per cycle per cluster does the work the weekend walk used to do.",
            ),
            UseCaseItem(
                category_id="services", option_id="excluded-nodes", qty=1,
                rationale="The transfer is kept off the nodes the instruments write to.",
            ),
            UseCaseItem(
                category_id="schedule", option_id="every-2-hours", qty=2,
                rationale="A monthly report does not need a fresher index than this.",
            ),
            UseCaseItem(
                category_id="index", option_id="elasticsearch", qty=1,
                rationale="One Linux host, owned and backed up by the storage team.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="api-consumers", qty=1,
                rationale="The report is a script against the Elasticsearch API, not a person in a browser.",
            ),
        ],
        outcomes=[
            Stat(label="Report run time", value="seconds, from the index"),
            Stat(label="Load on the clusters from the report", value="none"),
            Stat(label="Owner fields", value="numeric uid and gid; names joined from the directory service"),
            Stat(label="Figures correct as of", value="each cluster's last cycle"),
        ],
    ),
    UseCase(
        id="choose-before-you-move",
        title="Choosing what to move before a migration or an AI project",
        summary=(
            "A team planning to extend a file estate into the cloud, and "
            "to feed part of it to an AI pipeline, needs an inventory "
            "before it moves or reads a single file."
        ),
        narrative=[
            (
                "Two projects want the same thing from the storage team. "
                "One plans to stand up OneFS in a public cloud and "
                "replicate some trees there. The other wants to index "
                "documents by meaning for a retrieval system. Both are "
                "expensive per file: one pays for transfer and cloud "
                "capacity, the other for reading and embedding content. "
                "Both start with the question of which files are worth "
                "it."
            ),
            (
                "The metadata index answers that question cheaply. File "
                "type, size, age and location are enough to rule out most "
                "of an estate: scratch output, duplicate renders, trees "
                "untouched for a decade. The team builds its candidate "
                "lists as index queries, at no cost to the clusters, and "
                "hands those lists to the tools that do the moving or the "
                "reading."
            ),
            (
                "The limit is stated plainly in the catalog: this index "
                "knows what a file is called and how big it is, not what "
                "it says. Choosing by content is the next system's job. "
                "And because a list is as old as the last cycle, the "
                "migration tool checks each file on the cluster before "
                "acting on it. The DellPowerScaleAzure twin covers OneFS "
                "running on Azure virtual machines; whether MetadataIQ "
                "itself runs there is something this twin found no Dell "
                "statement on either way."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="release", option_id="onefs-915", qty=1,
                rationale="One on-premises cluster, on the current release.",
            ),
            UseCaseItem(
                category_id="path", option_id="single-path", qty=1,
                rationale="/ifs, because the candidate trees share no parent below it.",
            ),
            UseCaseItem(
                category_id="changelist", option_id="first-cycle", qty=1,
                rationale="Indexing all of /ifs makes the first build the longest it can be; it is started a week ahead.",
            ),
            UseCaseItem(
                category_id="link", option_id="https-api-key", qty=1,
                rationale="Path names are sensitive here, so the index host sits on the storage management network.",
            ),
            UseCaseItem(
                category_id="schedule", option_id="resync", qty=1,
                rationale="Planned once, after the pre-migration tidy-up renames whole trees.",
            ),
            UseCaseItem(
                category_id="discovery", option_id="api-consumers", qty=2,
                rationale="Two consumers: the migration planner and the AI pipeline's file selector.",
            ),
            UseCaseItem(
                category_id="alternatives", option_id="not-content-search", qty=1,
                rationale="Recorded in the design so that nobody expects the index to find files by what they say.",
            ),
        ],
        outcomes=[
            Stat(label="Files read to build the candidate lists", value="0"),
            Stat(label="What the lists select on", value="type, size, age, path, owner ID"),
            Stat(label="What they cannot select on", value="file content"),
            Stat(label="MetadataIQ on cloud-deployed OneFS", value="not confirmed by the twin's sources"),
        ],
    ),
]
