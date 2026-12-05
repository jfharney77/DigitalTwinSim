"""Use-case build sheets for the MetadataIQ twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Deployments are illustrative, not named customers;
cluster counts and sizes are examples, since Dell publishes no sizing rule."""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
                    "The question is simple to state: which large files have "
                    "not been modified in three years, on which cluster, in "
                    "which project tree. Answering it by walking the file "
                    "systems means three walks, on three sites, over the same "
                    "links the editors use, and a spreadsheet to combine the "
                    "results. Nobody volunteers to run that on the production "
                    "cluster in the middle of a delivery."
                ),
                novice=(
                    "The question is easy to put into words. Which large files "
                    "have not been modified in three years, on which cluster, and "
                    "in which project folder? The old way to answer it is to walk "
                    "each file system, opening every directory in turn. That means "
                    "three walks on three sites, running over the same network "
                    "links the editors are working on, and then a spreadsheet to "
                    "put the three sets of results together. Nobody wants to start "
                    "that on the production cluster in the middle of a delivery."
                ),
                expert=(
                    "Which large files are unmodified for three years, per cluster "
                    "and project tree? By walking: three walks on three sites over "
                    "the editors' links, merged by hand. Not something to run on "
                    "production mid-delivery."
                ),
            ),
            L(
                standard=(
                    "With MetadataIQ each cluster exports its metadata to one "
                    "index, and the question becomes a filter on size and "
                    "modification time grouped by cluster. This is the trace's "
                    "query step. Because a directory's document carries the "
                    "total size of everything beneath it, the follow-up "
                    "question (which top-level project folders hold the most "
                    "cold data) is another index query, not another walk."
                ),
                novice=(
                    "With MetadataIQ each cluster sends its metadata, the facts "
                    "about its files, to one shared index. The question turns into "
                    "a search of that index: filter on size and on the date of "
                    "last modification, and group the results by cluster. This is "
                    "the query step of the trace. There is a bonus. The index "
                    "entry for a directory carries the total size of everything "
                    "beneath it. So the natural next question, which top-level "
                    "project folders hold the most untouched data, is one more "
                    "search of the index. It is not another walk."
                ),
                expert=(
                    "Each cluster exports to one index, so the question is a "
                    "filter on size and mtime grouped by cluster: the trace's "
                    "query step. Directory documents carry subtree totals, so "
                    "ranking top-level project folders by cold data is another "
                    "index query, not a walk."
                ),
            ),
            L(
                standard=(
                    "The costs are the ones the trace shows. The first build "
                    "takes hours per cluster and should be started well before "
                    "the answer is wanted. The index then trails each cluster "
                    "by up to a schedule interval, which does not matter for a "
                    "question about three-year-old files. The archive cluster "
                    "can run a two-hour schedule and nobody will notice."
                ),
                novice=(
                    "The costs are the ones the trace shows. Building the index "
                    "for the first time takes hours for each cluster, so it should "
                    "be started well before the answer is wanted. After that, the "
                    "index lags behind each cluster by up to one schedule "
                    "interval, the gap between cycles. For a question about files "
                    "nobody has touched in three years, that lag does not matter. "
                    "The archive cluster can run on a two-hour schedule and nobody "
                    "will notice."
                ),
                expert=(
                    "Costs as traced: the first build takes hours per cluster, so "
                    "start early. Thereafter the index trails by up to a schedule "
                    "interval, irrelevant for three-year-old files. The archive "
                    "cluster can run a two-hour schedule."
                ),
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
            L(
                standard=(
                    "The institute's two clusters hold data for forty research "
                    "groups. The monthly report has been a script that walks "
                    "both file systems over a weekend, adding up sizes by "
                    "group ID. It takes most of the weekend, and it has twice "
                    "been killed on Monday morning because it was still "
                    "running when the instruments started writing."
                ),
                novice=(
                    "The institute's two clusters hold data for forty research "
                    "groups. Until now the monthly report has come from a script "
                    "that walks both file systems over a weekend, opening every "
                    "directory and adding up file sizes for each group ID. It "
                    "takes most of the weekend. Twice it has had to be killed on "
                    "Monday morning, because it was still running when the lab "
                    "instruments started writing their data."
                ),
                expert=(
                    "Two clusters, forty groups. The monthly report is a "
                    "weekend-long walk summing sizes by gid, twice killed on "
                    "Monday morning when it collided with instrument writes."
                ),
            ),
            L(
                standard=(
                    "With the metadata in an index, the report is an "
                    "aggregation: sum of physical size grouped by cluster and "
                    "gid. It runs in seconds, any day of the month, and puts "
                    "no load on either cluster. Physical size is a separate "
                    "field from logical size, so the report can bill for the "
                    "space the data occupies after protection overhead, "
                    "which is what the institute pays for."
                ),
                novice=(
                    "Once the metadata is in an index, the report is a single "
                    "request to add things up: the sum of physical size, grouped "
                    "by cluster and by gid, the number that identifies a group. It "
                    "runs in seconds on any day of the month, and it puts no load "
                    "on either cluster. The index keeps two sizes for every file. "
                    "Logical size is the size of the data itself. Physical size is "
                    "the space it occupies after protection overhead, the extra "
                    "data the cluster stores to guard against failures. The "
                    "institute pays for physical space, so that is the field the "
                    "report bills on."
                ),
                expert=(
                    "The report becomes an aggregation, sum of physical size by "
                    "cluster and gid: seconds, any day, no cluster load. Physical "
                    "size is separate from logical, so billing reflects space "
                    "after protection overhead, which is what the institute pays "
                    "for."
                ),
            ),
            L(
                standard=(
                    "Two caveats shape the build. The index holds numeric uid "
                    "and gid values, not names, so the report joins the "
                    "results against the institute's directory service to "
                    "print group names. And the figures are as of each "
                    "cluster's last cycle; the report prints that time on "
                    "its first line so that nobody disputes an invoice over "
                    "data deleted that morning."
                ),
                novice=(
                    "Two limits shape how the report is built. First, the index "
                    "holds owners as numbers, uid for a user and gid for a group, "
                    "and not as names. To print group names, the report looks the "
                    "numbers up in the institute's directory service. Second, the "
                    "figures are only as current as each cluster's last cycle. The "
                    "report prints that time on its first line, so that nobody "
                    "disputes an invoice over data they deleted that morning."
                ),
                expert=(
                    "Two caveats: uid and gid are numeric, so names come from a "
                    "join against the directory service; and figures are as of "
                    "each cluster's last cycle, a time the report prints on its "
                    "first line to head off invoice disputes."
                ),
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
            L(
                standard=(
                    "Two projects want the same thing from the storage team. "
                    "One plans to stand up OneFS in a public cloud and "
                    "replicate some trees there. The other wants to index "
                    "documents by meaning for a retrieval system. Both are "
                    "expensive per file: one pays for transfer and cloud "
                    "capacity, the other for reading and embedding content. "
                    "Both start with the question of which files are worth "
                    "it."
                ),
                novice=(
                    "Two projects are asking the storage team for the same thing. "
                    "One plans to set up OneFS in a public cloud and copy some "
                    "folders there. The other wants to index documents by their "
                    "meaning, for a system that retrieves them in answer to "
                    "questions. Both are expensive for every file they handle. The "
                    "first pays for the transfer and for cloud capacity. The "
                    "second pays for reading each file's content and embedding it, "
                    "turning it into a form a model can search. So both begin with "
                    "the same question: which files are worth it?"
                ),
                expert=(
                    "Two projects, one need: a OneFS-in-cloud replication and a "
                    "retrieval-by-meaning index. Both are expensive per file "
                    "(transfer and cloud capacity; reading and embedding), so both "
                    "start by asking which files are worth it."
                ),
            ),
            L(
                standard=(
                    "The metadata index answers that question cheaply. File "
                    "type, size, age and location are enough to rule out most "
                    "of an estate: scratch output, duplicate renders, trees "
                    "untouched for a decade. The team builds its candidate "
                    "lists as index queries, at no cost to the clusters, and "
                    "hands those lists to the tools that do the moving or the "
                    "reading."
                ),
                novice=(
                    "The metadata index answers that question cheaply. Knowing a "
                    "file's type, size, age and location is enough to rule out "
                    "most of what an organization stores: scratch output, "
                    "duplicate renders, folders nobody has touched for a decade. "
                    "The team builds its lists of candidate files as searches of "
                    "the index, which cost the clusters nothing. It then hands "
                    "those lists to the tools that do the moving or the reading."
                ),
                expert=(
                    "Type, size, age and location rule out most of an estate "
                    "(scratch output, duplicate renders, decade-old trees). "
                    "Candidate lists are index queries at no cluster cost, handed "
                    "to the moving or reading tools."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The catalog states the limit plainly. This index knows what a "
                    "file is called and how big it is. It does not know what the "
                    "file says. Choosing files by their content is a job for the "
                    "next system. Also, any list from the index is as old as the "
                    "last cycle, so the migration tool checks each file on the "
                    "cluster before acting on it. The DellPowerScaleAzure twin "
                    "covers OneFS running on Azure virtual machines. Whether "
                    "MetadataIQ itself runs there, this twin found no statement "
                    "from Dell either way."
                ),
                expert=(
                    "The index knows names and sizes, not contents; choosing by "
                    "content is the next system's job. Lists are as old as the "
                    "last cycle, so the migration tool verifies each file on the "
                    "cluster. The DellPowerScaleAzure twin covers OneFS on Azure "
                    "VMs; no Dell statement was found on whether MetadataIQ runs "
                    "there."
                ),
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
