"""Use-case build sheets for the ObjectScale twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). All three deployments are representative, not named
customers; sizes are examples, and each summary says so."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem
from .rebalance import plan as _rebalance_plan
from .reclaim import FORMER_THRESHOLD as _FORMER, reclaim as _reclaim

# The rebalance step's duration and orders (DCI-124), computed, so the last
# card cannot drift from the engine.
_JOB = _rebalance_plan()
_BY = {o.id: o for o in _JOB.orders}

# A quarter of the lake deleted (TI-130), computed for the same reason.
_RAND = _reclaim(0.25, "random")
_RAND_OLD = _reclaim(0.25, "random", _FORMER)
_HALF = _reclaim(0.5, "random")
_AGED = _reclaim(0.25, "oldest-first")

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
            L(
                standard=(
                    "The corpus is hundreds of millions of small objects that "
                    "are written once and read many times. Nobody renames a "
                    "frame and nobody edits one. That is the access pattern a "
                    "flat namespace is built for: each object is addressed by "
                    "a key the labelling pipeline already knows, and a write "
                    "costs the same at a billion objects as at one. This is "
                    "the trace's grow step."
                ),
                novice=(
                    "The team's collection is hundreds of millions of small "
                    "pictures. Each one is saved once and then read many times. "
                    "Nobody renames a picture and nobody changes one. That is "
                    "exactly the kind of use storage without folders is built "
                    "for. Each picture has a name that the labelling software "
                    "already knows, and saving a new one takes the same effort "
                    "whether the bucket holds one picture or a billion. In the "
                    "trace this is the grow step."
                ),
                expert=(
                    "Hundreds of millions of small write-once, read-many objects, "
                    "never renamed or edited: the access pattern a flat namespace "
                    "is built for. Keys are known to the labelling pipeline and "
                    "write cost is flat with scale. The trace's grow step."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "What the team cannot do is look through the collection the "
                    "way you look through folders. A training run might need "
                    "every picture taken in the rain with a person walking in it, "
                    "and nothing in a picture's name says that. So when the "
                    "bucket is created, the team decides which labels to keep a "
                    "searchable index of. The search step in the trace is how a "
                    "training run then builds its list of pictures. The listing "
                    "step shows what happens when someone asks a question nobody "
                    "planned for. Tidy tables of labels are kept in the same "
                    "store, in the Iceberg format, and are questioned with SQL."
                ),
                expert=(
                    "Browsing is not available, and the properties a run filters "
                    "on are not in the keys. Labels to index are chosen at bucket "
                    "creation; the search step assembles a run's file list and "
                    "the listing step is the unplanned question. Curated label "
                    "tables sit in the same store as Iceberg tables."
                ),
            ),
            L(
                standard=(
                    "The GPU servers read over S3 on RDMA, so the storage "
                    "nodes' and the servers' processors are not spent copying "
                    "bytes. The same hardware in an Exascale rack could run "
                    "the parallel file system for checkpoints; object storage "
                    "holds the corpus because the corpus is too large and "
                    "too flat for anything else to hold cheaply."
                ),
                novice=(
                    "The servers that do the training read the pictures over the "
                    "faster network path, S3 over RDMA. With it, neither the "
                    "storage servers' processors nor the training servers' "
                    "processors spend their time copying data. The same hardware "
                    "in an Exascale rack could instead run the parallel file "
                    "system, which suits the large snapshots a training run saves "
                    "of its own progress. The pictures themselves stay in object "
                    "storage, because the collection is too large and too flat "
                    "for anything else to hold it cheaply."
                ),
                expert=(
                    "GPU servers read over S3 on RDMA, sparing processors on both "
                    "ends the copies. The same Exascale hardware could run the "
                    "parallel file system for checkpoints; the corpus stays in "
                    "object storage on cost and shape."
                ),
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
            L(
                standard=(
                    "Records arrive as whole documents and are never edited, "
                    "which matches what S3 offers: an object is written "
                    "once, whole. Object Lock in compliance mode then makes "
                    "each one impossible to delete or overwrite until its "
                    "retention date, for every user including "
                    "administrators. There is no rename to audit, because "
                    "there is no rename."
                ),
                novice=(
                    "Each record arrives as a complete document and is never "
                    "changed afterwards. That is all S3 offers anyway: an object "
                    "is written once, all at once. Object Lock in its strict "
                    "form, compliance mode, then makes each record impossible to "
                    "delete or replace until its keep-until date. That holds for "
                    "every user, including the people who run the system. Nobody "
                    "has to check whether a record was quietly renamed, because "
                    "renaming does not exist here."
                ),
                expert=(
                    "Whole-document, never-edited records match S3's whole-object "
                    "writes. Compliance-mode Object Lock blocks delete and "
                    "overwrite until the retention date for every user, "
                    "administrators included. No rename exists to audit."
                ),
            ),
            L(
                standard=(
                    "The archive is large and cold, so it goes on dense disk "
                    "nodes with a wide erasure coding scheme, and a second "
                    "site holds a replica. Replication is asynchronous: the "
                    "firm has to decide how it accounts for the last few "
                    "moments of writes if a site is lost."
                ),
                novice=(
                    "The archive is very large and seldom read, so it is kept on "
                    "servers packed with hard disks, the cheapest way to hold a "
                    "lot of data. It is protected with one of the schemes that "
                    "cuts data into many pieces and adds only a few extra, which "
                    "wastes little space. A second site holds a copy of "
                    "everything. That copy is made a little after each write and "
                    "not at the same instant. If a site is lost, the last few "
                    "moments of writes may be missing from the other one, and the "
                    "firm has to decide in advance how it will account for that."
                ),
                expert=(
                    "Large and cold: dense disk nodes, a wide erasure coding "
                    "scheme, and a replica at a second site. Replication is "
                    "asynchronous, so the firm must decide how it accounts for "
                    "the last writes on site loss."
                ),
            ),
            L(
                standard=(
                    "Retrieval is by key when an auditor asks for a specific "
                    "record and by indexed metadata, such as account and "
                    "trade date, when a regulator asks for a set. The "
                    "fields were fixed at bucket creation. A request "
                    "phrased around a field nobody indexed is a listing of "
                    "the whole archive, and the firm should know that "
                    "before the regulator asks."
                ),
                novice=(
                    "When an auditor wants one particular record, the firm "
                    "fetches it by name. When a regulator wants a whole set, such "
                    "as every trade for one account on one date, the firm "
                    "searches the index of facts kept about each record. Which "
                    "facts are indexed was settled when the bucket was created. "
                    "If a request is worded around a fact nobody indexed, the "
                    "only way to answer it is to read through the names of "
                    "everything in the archive. The firm should find that out "
                    "before a regulator asks."
                ),
                expert=(
                    "By key for a specific record; by indexed metadata such as "
                    "account and trade date for a set. Fields were fixed at "
                    "bucket creation, and a request on an unindexed field is a "
                    "full listing of the archive."
                ),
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
            L(
                standard=(
                    "The estate has the problem a flat namespace solves: "
                    "directories with tens of millions of entries, backups "
                    "that cannot finish a tree walk in a night, and a "
                    "namespace split across servers by hand. Moved to a "
                    "bucket, each file becomes an object whose key is its "
                    "old path, and the write and read paths stop caring how "
                    "many there are."
                ),
                novice=(
                    "The institute has the very problem this kind of storage was "
                    "made to solve. Some of its folders hold tens of millions of "
                    "files. Its nightly backups cannot get through every folder "
                    "before morning. Its files are split across several servers "
                    "by hand. Once moved to a bucket, each file becomes an object "
                    "whose name is the file's old path. From then on, saving and "
                    "reading take the same effort no matter how many objects "
                    "there are."
                ),
                expert=(
                    "Directories of tens of millions of entries, tree walks that "
                    "outlast the backup window, a namespace split across servers "
                    "by hand. In a bucket each file is an object keyed by its old "
                    "path, and read and write cost no longer depend on count."
                ),
            ),
            L(
                standard=(
                    "The hard part is the applications. The instruments' "
                    "software writes a temporary file and renames it into "
                    "place when complete, and the analysis scripts find "
                    "work by listing a directory. Neither habit survives. "
                    "Rename becomes copy and delete, which is not atomic and "
                    "doubles the writes; scanning becomes a paged listing or "
                    "has to be replaced by a metadata query. The migration "
                    "plan is mostly a list of programs to change."
                ),
                novice=(
                    "The hard part is the programs. The software on the "
                    "laboratory instruments saves each result under a temporary "
                    "name and renames it once it is complete. The analysis "
                    "scripts find their work by listing what is in a folder. "
                    "Neither habit works any more. A rename becomes a copy "
                    "followed by a delete, which writes everything twice and can "
                    "be caught half done. Looking through a folder becomes a "
                    "listing fetched a page at a time, or has to be replaced by a "
                    "search of the index. Most of the migration plan turns out to "
                    "be a list of programs that need changing."
                ),
                expert=(
                    "Instrument software renames a temporary file into place; "
                    "analysis scripts find work by listing a directory. Rename "
                    "becomes a non-atomic copy and delete with double the writes; "
                    "scanning becomes a paged listing or a metadata query. The "
                    "plan is mostly a list of programs to change."
                ),
            ),
            L(
                standard=(
                    "Data that genuinely needs rename, locking and a shared "
                    "directory tree stays on file storage. The DellPowerScale "
                    "twin is that other answer: one file namespace that "
                    "grows without volumes. The two are complements, and "
                    "the institute ends up with both."
                ),
                novice=(
                    "Some data really does need folders that several people "
                    "share, files that can be renamed, and a way to stop two "
                    "programs changing the same file at once. That data stays on "
                    "file storage. The DellPowerScale twin shows that other "
                    "answer: one set of folders that keeps growing without being "
                    "split into volumes. The two kinds of storage do different "
                    "jobs, and the institute ends up running both."
                ),
                expert=(
                    "Data needing rename, locking and a shared tree stays on file "
                    "storage: DellPowerScale's single namespace without volumes. "
                    "The institute runs both."
                ),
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
    UseCase(
        id="growing-a-training-lake",
        title="Growing a 480 TB training lake",
        summary=(
            "A perception team's bucket has filled eight nodes and eight "
            "more are added while training runs keep reading. The sizes "
            "are the trace's own and the copy rate is illustrative. "
            "Representative, not a named customer."
        ),
        narrative=[
            L(
                standard=(
                    "The lake holds 480 TB of frames in 640 TB of raw space "
                    "on eight nodes, two fragments of every chunk on each. "
                    "Doubling the cluster moves half of each chunk's "
                    f"fragments: {_JOB.moved_tb} TB in all, "
                    f"{_JOB.per_node_tb} TB out of each old node and "
                    f"{_JOB.per_node_tb} TB into each new one. No key "
                    "changes, which is the trace's rebalance step. What the "
                    "step does not show is that the copy takes time. At an "
                    f"illustrative {_JOB.mb_s_per_node} MB/s into each new "
                    f"node it takes {_JOB.hours:.1f} hours. Dell publishes "
                    "no Smart Rebalance rate, and a real rebalance shares "
                    "the network with the training reads."
                ),
                novice=(
                    "The team's storage holds 480 terabytes of pictures on "
                    "eight servers, and it is nearly full. Eight more "
                    "servers are added. To use them, half of the stored "
                    f"pieces have to be copied across: {_JOB.moved_tb} "
                    f"terabytes, {_JOB.per_node_tb} from each old server "
                    "to each new one. No picture's name changes, and the "
                    "training programs keep reading the whole time. What "
                    "takes planning is the time. If each new server takes "
                    f"in {_JOB.mb_s_per_node} megabytes a second, the copy "
                    f"runs for about {_JOB.hours:.1f} hours. That speed is "
                    "an example. Dell does not publish one, and the copy "
                    "has to share the network with the training programs."
                ),
                expert=(
                    f"480 TB in 640 TB raw on 8 nodes. Doubling moves "
                    f"{_JOB.moved_tb} TB, {_JOB.per_node_tb} TB per node, "
                    f"0 keys. {_JOB.hours:.1f} h at an illustrative "
                    f"{_JOB.mb_s_per_node} MB/s per new node; Dell publishes "
                    "no rate, and foreground reads compete."
                ),
            ),
            L(
                standard=(
                    "During those hours the old protection holds. A chunk "
                    f"survives {_JOB.tolerance_after} node losses only when "
                    "all eight of its moved fragments have landed, and "
                    f"{_JOB.tolerance_during} until then. The order of the "
                    "moves decides how long a chunk waits. Fragment by "
                    "fragment across all chunks, no chunk is finished "
                    "before seven eighths of the job is done, and the mean "
                    f"wait is {_BY['index'].exposure_hours:.1f} hours. "
                    "Independent workers picking moves at random do little "
                    f"better, {_BY['random'].exposure_hours:.1f} hours. "
                    "Moving eight chunks at a time, all their fragments "
                    "together, finishes chunks from the first hour and the "
                    f"mean wait is {_BY['chunk'].exposure_hours:.1f} hours, "
                    "half the job. Eight consecutive chunks take the same "
                    "from every old node and give the same to every new "
                    "one, so the batch keeps all sixteen nodes equally "
                    "busy."
                ),
                novice=(
                    "While the copy runs, a block of data is exactly as "
                    f"safe as it was before: it can lose "
                    f"{_JOB.tolerance_during} servers. It becomes safer, "
                    f"able to lose {_JOB.tolerance_after}, only when all "
                    "eight of its moving pieces have arrived. So the order "
                    "of the copying decides how long each block waits. "
                    "Copy one piece of every block, then a second piece of "
                    "every block, and nothing is finished until the job is "
                    "nearly over: the average wait is "
                    f"{_BY['index'].exposure_hours:.1f} hours. Copy pieces "
                    "in no particular order and it is "
                    f"{_BY['random'].exposure_hours:.1f} hours. Copy all "
                    "the pieces of eight blocks, then the next eight, and "
                    "blocks are finished steadily from the first hour: "
                    f"{_BY['chunk'].exposure_hours:.1f} hours on average, "
                    "half the job."
                ),
                expert=(
                    f"Tolerance stays {_JOB.tolerance_during} until a "
                    "chunk's eighth fragment lands. Mean wait: index order "
                    f"{_BY['index'].exposure_hours:.1f} h (15/16), random "
                    f"{_BY['random'].exposure_hours:.1f} h (8/9), eight "
                    f"chunks at a time {_BY['chunk'].exposure_hours:.1f} h "
                    "(1/2). A batch of eight loads all sixteen nodes "
                    "alike."
                ),
            ),
            L(
                standard=(
                    "Read the result for what it is. The three orders are "
                    "this twin's model on its own round-robin placement; "
                    "Dell does not publish ObjectScale's placement rule or "
                    "how Smart Rebalance schedules its moves, so this is "
                    "not a description of the product. The ratio between "
                    "the orders does not depend on the rate. And hours at "
                    "the lower tolerance are not a chance of losing data: "
                    "that needs a node failure rate and a repair model, "
                    "which this twin does not have."
                ),
                novice=(
                    "Be careful what this shows. The three orders are ones "
                    "this twin made up, on its own simple way of spreading "
                    "pieces over servers. Dell does not say how its "
                    "product spreads pieces or what order it copies them "
                    "in, so this is not a claim about the product. The "
                    "comparison between the orders holds at any copying "
                    "speed. And the hours are not a chance of losing "
                    "data. Working that out needs to know how often "
                    "servers fail and how fast they are repaired, and this "
                    "twin does not model either."
                ),
                expert=(
                    "The orders are the twin's model on round-robin "
                    "placement, not Smart Rebalance's scheduler. The ratio "
                    "is rate-free. Hours at lower tolerance are not a loss "
                    "probability; no failure or repair model here."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="scale", option_id="add-nodes-rebalance", qty=8,
                rationale="Eight nodes join; the chunk table is rewritten and no key changes.",
            ),
            UseCaseItem(
                category_id="scale", option_id="rebalance-order", qty=1,
                rationale="Chunks are moved eight at a time, so each one waits half the job on average.",
            ),
            UseCaseItem(
                category_id="protection", option_id="ec-12-4", qty=1,
                rationale="Sixteen fragments on sixteen nodes is one per node once the move is done.",
            ),
            UseCaseItem(
                category_id="namespace", option_id="flat-keys", qty=1,
                rationale="Training runs keep reading by the same keys throughout.",
            ),
        ],
        outcomes=[
            Stat(label="Data moved", value=f"{_JOB.moved_tb} TB, {_JOB.per_node_tb} TB per node"),
            Stat(
                label="Time to move it",
                value=f"{_JOB.hours:.1f} hours at {_JOB.mb_s_per_node} MB/s per new node (illustrative rate)",
            ),
            Stat(
                label="Mean wait for the wider protection",
                value=(
                    f"{_BY['chunk'].exposure_hours:.1f} hours by chunk, "
                    f"{_BY['random'].exposure_hours:.1f} at random, "
                    f"{_BY['index'].exposure_hours:.1f} by fragment index"
                ),
            ),
            Stat(label="Keys changed", value="0"),
        ],
    ),
    UseCase(
        id="deleting-a-quarter",
        title="Deleting a quarter of the lake",
        summary=(
            "A perception team deletes a quarter of its frames to make room. "
            "How much room comes back depends on which quarter. The bucket is "
            "the trace's own. Representative, not a named customer."
        ),
        narrative=[
            L(
                standard=(
                    "A chunk is 128 MB and holds 32 of these 4 MB frames. A "
                    "delete removes the frame's key at once, but its bytes "
                    "stay until the chunk is reclaimed: either every frame in "
                    "it is dead, or enough of it is dead that the survivors "
                    "are copied into a new chunk. Dell gives that threshold "
                    "as 50 % from ObjectScale 4.0 and two thirds before."
                ),
                novice=(
                    "The storage does not keep each picture on its own. It "
                    "packs them into boxes of 32, called chunks. Deleting a "
                    "picture forgets its name straight away, but the box "
                    "still takes up the same room. The room comes back only "
                    "when the whole box is rubbish, or when so much of it is "
                    "rubbish that the pictures still wanted are moved to a "
                    "new box. Dell says the usual line for that is half the "
                    "box, in current releases."
                ),
                expert=(
                    "32 frames per 128 MB chunk. Space returns on a wholly "
                    "dead chunk, or by partial GC merge at the threshold: "
                    "50 % from 4.0, 66.6 % before."
                ),
            ),
            L(
                standard=(
                    "Delete a quarter at random and each chunk loses about "
                    "eight of its 32 frames. No chunk dies whole. At the 50 % "
                    f"threshold {_RAND.merged_chunks:,} chunks qualify for a "
                    f"merge and {_RAND.raw_freed_tb} TB of the "
                    f"{_RAND.deleted_raw_tb:.0f} TB deleted comes back. At "
                    f"two thirds only {_RAND_OLD.merged_chunks:,} chunk does, "
                    "which is next to nothing. "
                    "Delete the oldest quarter instead and whole chunks die: "
                    f"all {_AGED.raw_freed_tb:.0f} TB returns and nothing is "
                    "copied, because frames written together were deleted "
                    "together."
                ),
                novice=(
                    "Delete a quarter of the pictures picked at random and "
                    "almost every box loses about 8 of its 32 pictures. Not "
                    "one box becomes completely empty. Only the unlucky few "
                    "that lose half or more are tidied up, so about "
                    f"{_RAND.raw_freed_tb} terabytes come back out of "
                    f"{_RAND.deleted_raw_tb:.0f}. Delete the oldest quarter "
                    "instead and whole boxes empty out, because pictures "
                    "saved together are in the same boxes. Then all "
                    f"{_AGED.raw_freed_tb:.0f} terabytes come back with "
                    "nothing to move."
                ),
                expert=(
                    f"25 % random: Bin(32, 0.25), 0 empty chunks, "
                    f"{_RAND.raw_freed_tb} TB freed at 50 %, "
                    f"{_RAND_OLD.raw_freed_tb:.0f} TB at 66.6 %. 25 % "
                    f"oldest-first: {_AGED.raw_freed_tb:.0f} TB, 0 copied."
                ),
            ),
            L(
                standard=(
                    "Delete half at random and most chunks cross the line. "
                    f"{_HALF.raw_freed_tb:.0f} TB of "
                    f"{_HALF.deleted_raw_tb:.0f} TB comes back, after "
                    f"{_HALF.copied_tb:.0f} TB of survivors are copied: "
                    f"about {_HALF.copy_hours:.0f} hours at an illustrative "
                    "rate. Real deletions fall between random and oldest "
                    "first, and lifecycle rules that delete by age sit at "
                    "the good end. Versioning and Object Lock keep deleted "
                    "objects alive, and neither is assumed here."
                ),
                novice=(
                    "Delete half at random and most boxes are now at least "
                    "half rubbish, so the storage starts moving the pictures "
                    f"you kept: {_HALF.copied_tb:.0f} terabytes of copying, "
                    f"about {_HALF.copy_hours:.0f} hours at an example speed, "
                    f"to get back {_HALF.raw_freed_tb:.0f} of "
                    f"{_HALF.deleted_raw_tb:.0f} terabytes. In real life "
                    "deleting is somewhere between random and oldest first. "
                    "This also assumes the storage is not set to keep old "
                    "copies or to lock files, which would stop them going."
                ),
                expert=(
                    f"50 % random: {_HALF.raw_freed_tb:.0f} of "
                    f"{_HALF.deleted_raw_tb:.0f} TB, {_HALF.copied_tb:.0f} "
                    f"TB copied, {_HALF.copy_hours:.0f} h (rate "
                    "illustrative). No versioning, no Object Lock."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="namespace", option_id="flat-keys", qty=1,
                rationale="A delete removes one index entry at once, long before any space returns.",
            ),
            UseCaseItem(
                category_id="protection", option_id="mirror-then-ec", qty=1,
                rationale="Frames share sealed chunks, so one frame's space cannot be taken back alone.",
            ),
            UseCaseItem(
                category_id="protection", option_id="ec-12-4", qty=1,
                rationale="Each logical terabyte reclaimed returns four thirds of a terabyte of raw space.",
            ),
        ],
        outcomes=[
            Stat(label="Quarter deleted at random", value=f"{_RAND.raw_freed_tb} TB of {_RAND.deleted_raw_tb:.0f} TB raw returns"),
            Stat(label="Oldest quarter deleted", value=f"{_AGED.raw_freed_tb:.0f} TB of {_AGED.deleted_raw_tb:.0f} TB raw returns"),
            Stat(label="Copied for the oldest quarter", value=f"{_AGED.copied_tb:.0f} TB"),
        ],
    ),
]
