"""Use-case build sheets for the ObjectScale twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three deployments are representative, not named
customers; sizes are examples, and each summary says so."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="training-data-lake",
        title="A training-data lake feeding an AI factory",
        summary=(
            "A perception team keeps every camera frame it has ever "
            "collected in one bucket and needs GPU servers to find and "
            "read the right subset for each training run. Representative, "
            "not a named customer."
        ),
        narrative=[
            (
                "The corpus is hundreds of millions of small objects that "
                "are written once and read many times. Nobody renames a "
                "frame and nobody edits one. That is the access pattern a "
                "flat namespace is built for: each object is addressed by "
                "a key the labelling pipeline already knows, and a write "
                "costs the same at a billion objects as at one. This is "
                "the trace's grow step."
            ),
            (
                "What the team cannot do is browse. A training run wants "
                "every frame from wet-weather drives with a pedestrian in "
                "it, and those properties are not in the keys. The team "
                "decides, when the bucket is created, which labels to "
                "index as metadata; the trace's search step is then the "
                "way a run assembles its file list, and the listing step "
                "is what happens to a question nobody planned for. "
                "Curated tables of labels live in the same store as "
                "Iceberg tables and are queried with SQL."
            ),
            (
                "The GPU servers read over S3 on RDMA, so the storage "
                "nodes' and the servers' processors are not spent copying "
                "bytes. The same hardware in an Exascale rack could run "
                "the parallel file system for checkpoints; object storage "
                "holds the corpus because the corpus is too large and "
                "too flat for anything else to hold cheaply."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment", option_id="exascale-personality", qty=1,
                rationale="One Exascale deployment with nodes licensed as ObjectScale beside the parallel file tier.",
            ),
            UseCaseItem(
                category_id="s3-api", option_id="s3-rdma", qty=1,
                rationale="GPU servers read training shards without the processor copying every byte.",
            ),
            UseCaseItem(
                category_id="namespace", option_id="flat-keys", qty=1,
                rationale="One bucket for the corpus; keys are produced by the ingest pipeline and never change.",
            ),
            UseCaseItem(
                category_id="protection", option_id="ec-12-4", qty=1,
                rationale="Small frames are mirrored on arrival and settle at 1.33 times their size.",
            ),
            UseCaseItem(
                category_id="search", option_id="metadata-search", qty=1,
                rationale="Labels a run filters on are indexed fields, chosen when the bucket is made.",
            ),
            UseCaseItem(
                category_id="search", option_id="s3-tables", qty=1,
                rationale="Label and provenance tables are kept as Iceberg tables in the same store.",
            ),
            UseCaseItem(
                category_id="ai-platform", option_id="ai-data-platform", qty=1,
                rationale="The data engines that build and query the indexes sit above the store.",
            ),
        ],
        outcomes=[
            Stat(label="Write cost as the corpus grows", value="Unchanged: one hash, one lookup per object"),
            Stat(label="Finding a training subset", value="A metadata query sized by the matches, if the fields were indexed"),
            Stat(label="An unplanned question", value="A full listing, a thousand keys per request"),
        ],
    ),
    UseCase(
        id="regulated-retention",
        title="Seven-year retention with immutability",
        summary=(
            "A financial firm must keep trade records unaltered for seven "
            "years and prove nobody could have changed them. "
            "Representative, not a named customer."
        ),
        narrative=[
            (
                "Records arrive as whole documents and are never edited, "
                "which matches what S3 offers: an object is written "
                "once, whole. Object Lock in compliance mode then makes "
                "each one impossible to delete or overwrite until its "
                "retention date, for every user including "
                "administrators. There is no rename to audit, because "
                "there is no rename."
            ),
            (
                "The archive is large and cold, so it goes on dense disk "
                "nodes with a wide erasure coding scheme, and a second "
                "site holds a replica. Replication is asynchronous: the "
                "firm has to decide how it accounts for the last few "
                "moments of writes if a site is lost."
            ),
            (
                "Retrieval is by key when an auditor asks for a specific "
                "record and by indexed metadata, such as account and "
                "trade date, when a regulator asks for a set. The "
                "fields were fixed at bucket creation. A request "
                "phrased around a field nobody indexed is a listing of "
                "the whole archive, and the firm should know that "
                "before the regulator asks."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment", option_id="appliance-x7700", qty=2,
                rationale="Dense disk clusters at two sites for a cold archive.",
            ),
            UseCaseItem(
                category_id="immutability", option_id="object-lock-compliance", qty=1,
                rationale="Seven-year locks that nobody can shorten.",
            ),
            UseCaseItem(
                category_id="immutability", option_id="object-lock-governance", qty=1,
                rationale="Legal holds for records under dispute, kept past their retention date.",
            ),
            UseCaseItem(
                category_id="protection", option_id="ec-10-2", qty=1,
                rationale="Lower overhead for cold data on many nodes.",
            ),
            UseCaseItem(
                category_id="replication", option_id="global-group", qty=1,
                rationale="A second site, replicated asynchronously.",
            ),
            UseCaseItem(
                category_id="search", option_id="metadata-search", qty=1,
                rationale="Account and trade date indexed so a regulator's request is a query.",
            ),
            UseCaseItem(
                category_id="management", option_id="bucket-settings", qty=1,
                rationale="Lock, replication group and indexed fields are all set when the bucket is created.",
            ),
        ],
        outcomes=[
            Stat(label="Alteration of a record", value="Not possible: whole-object writes, compliance-mode lock"),
            Stat(label="Raw space", value="1.2 times the data per site at 10+2"),
            Stat(label="Site loss", value="Survived, less whatever had not yet replicated"),
        ],
    ),
    UseCase(
        id="file-estate-migration",
        title="Replacing a file-server estate that outgrew its tree",
        summary=(
            "A research institute's file servers hold a few billion small "
            "files in directories too large to list, and it wants to move "
            "the data to object storage. Representative, not a named "
            "customer."
        ),
        narrative=[
            (
                "The estate has the problem a flat namespace solves: "
                "directories with tens of millions of entries, backups "
                "that cannot finish a tree walk in a night, and a "
                "namespace split across servers by hand. Moved to a "
                "bucket, each file becomes an object whose key is its "
                "old path, and the write and read paths stop caring how "
                "many there are."
            ),
            (
                "The hard part is the applications. The instruments' "
                "software writes a temporary file and renames it into "
                "place when complete, and the analysis scripts find "
                "work by listing a directory. Neither habit survives. "
                "Rename becomes copy and delete, which is not atomic and "
                "doubles the writes; scanning becomes a paged listing or "
                "has to be replaced by a metadata query. The migration "
                "plan is mostly a list of programs to change."
            ),
            (
                "Data that genuinely needs rename, locking and a shared "
                "directory tree stays on file storage. The DellPowerScale "
                "twin is that other answer: one file namespace that "
                "grows without volumes. The two are complements, and "
                "the institute ends up with both."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="deployment", option_id="software-defined", qty=1,
                rationale="ObjectScale on servers the institute already buys.",
            ),
            UseCaseItem(
                category_id="s3-api", option_id="no-rename", qty=1,
                rationale="Every program that renames or edits in place has to be found and changed.",
            ),
            UseCaseItem(
                category_id="namespace", option_id="prefix-convention", qty=1,
                rationale="Old paths become keys, so prefix listings mimic the directories people remember.",
            ),
            UseCaseItem(
                category_id="listing", option_id="list-pages", qty=1,
                rationale="Scripts that scanned a directory now page through a prefix.",
            ),
            UseCaseItem(
                category_id="search", option_id="metadata-search", qty=1,
                rationale="Instrument and run number indexed, so finding work is a query and not a scan.",
            ),
            UseCaseItem(
                category_id="scale", option_id="add-nodes-rebalance", qty=1,
                rationale="Capacity added by node, with no namespace to re-split.",
            ),
        ],
        outcomes=[
            Stat(label="Largest directory", value="None: the namespace has no directories"),
            Stat(label="Rename", value="Copy and delete, per object, not atomic"),
            Stat(label="What stays on file storage", value="Workloads that need rename, locks or a shared tree"),
        ],
    ),
]
