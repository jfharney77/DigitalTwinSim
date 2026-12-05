"""Use-case build sheets for the PERC H975i twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Counts, joules and latencies in the outcomes are the
twin's illustrative arithmetic unless they are labelled as Dell's figure or
StorageReview's. The three deployments are representative, not reported
customers."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="database-commit",
        title="A database whose commits must mean something",
        summary=(
            "A transactional database on a RAID 5 group of NVMe drives. "
            "Every commit waits for one small write to be acknowledged, "
            "and the business treats that acknowledgement as final."
        ),
        narrative=[
            L(
                standard=(
                    "A database makes a transaction durable by writing a log "
                    "record and waiting for the storage to say the write is "
                    "complete. Only then does it tell the client the "
                    "transaction committed. Those log writes are small and "
                    "there are a great many of them, so the time each one "
                    "takes sets the commit rate. On a parity RAID level, "
                    "write-through puts two reads and two writes on the "
                    "drives in front of every commit. Write-back puts one "
                    "copy into the controller's cache there instead."
                ),
                novice=(
                    "A database is a program that keeps records, such as orders or "
                    "payments. When it finishes a transaction it writes a short note "
                    "to its log and waits for the storage to say the note is saved. "
                    "Only then does it tell the customer the transaction went "
                    "through. Those notes are small and there are a huge number of "
                    "them, so the time each one takes decides how many transactions "
                    "the database can finish in a second. RAID 5 guards against a "
                    "failed drive by keeping extra check data called parity. In the "
                    "slow, safe mode (write-through) that puts two reads and two "
                    "writes on the drives in front of every transaction. In the fast "
                    "mode (write-back) the wait is one copy into the controller's "
                    "memory."
                ),
                expert=(
                    "Durability is a log write plus the storage's acknowledgement, so "
                    "small-write latency sets the commit rate. On parity RAID, "
                    "write-through puts two reads and two writes ahead of every "
                    "commit; write-back puts one cache copy there."
                ),
            ),
            L(
                standard=(
                    "The database has no way to check what 'complete' meant. "
                    "It trusts the acknowledgement, and so does everyone "
                    "downstream of it. That is the case the energy pack "
                    "exists for, and it is the trace this twin plays: 20,480 "
                    "acknowledged writes are in cache when the power fails, "
                    "and all of them are on the drives after the restart. "
                    "The 384 writes that were in flight are gone, and the "
                    "database handles those the way it handles any failed "
                    "write: the transactions were never reported as "
                    "committed."
                ),
                novice=(
                    "The database cannot check what 'saved' really meant. It takes "
                    "the controller's word for it, and so does everyone who relies on "
                    "the database. The energy pack exists for exactly this case, and "
                    "it is the story this twin plays. When the power fails, 20,480 "
                    "writes that the controller had already called saved are still "
                    "only in its memory. After the restart, every one of them is on "
                    "the drives. Another 384 writes were still on their way and had "
                    "not been called saved. Those are gone, and the database treats "
                    "them like any write that failed: it never told anyone those "
                    "transactions had gone through."
                ),
                expert=(
                    "The database trusts the acknowledgement blindly. The trace: "
                    "20,480 acknowledged writes in cache at the cut, all on the "
                    "drives after restart. The 384 in flight are lost and handled as "
                    "failed writes, never reported committed."
                ),
            ),
            L(
                standard=(
                    "What to watch in production is the first few minutes "
                    "after a cold start, and any alert that the write policy "
                    "has changed to write-through. Nothing is at risk in "
                    "that state. Commit latency is simply higher until the "
                    "supercapacitor is back above its threshold, which Dell "
                    "puts at minutes."
                ),
                novice=(
                    "In day-to-day running there are two things to watch. One is the "
                    "first few minutes after the server starts from cold. The other "
                    "is any warning that the write policy has changed to "
                    "write-through, the slow and safe mode. No data is in danger in "
                    "that state. Each transaction just takes longer until the "
                    "supercapacitor, the controller's energy store, is charged past "
                    "its required level again. Dell says that takes minutes."
                ),
                expert=(
                    "Watch the minutes after a cold start and any write-through "
                    "policy alert. Nothing is at risk; commit latency is higher until "
                    "the supercapacitor is above threshold, minutes per Dell."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="cache-policy", option_id="write-back", qty=1,
                        rationale="Commit latency is one copy into cache, and the acknowledgement is backed by the pack."),
            UseCaseItem(category_id="energy-pack", option_id="supercapacitor", qty=1,
                        rationale="Pays for the save; recharges within minutes after an outage (Dell)."),
            UseCaseItem(category_id="flash-backup", option_id="nand-offload", qty=1,
                        rationale="Where acknowledged log writes go if the power fails before the drives have them."),
            UseCaseItem(category_id="raid-levels", option_id="raid5", qty=1,
                        rationale="Capacity-efficient; the cache hides the four-operation small write and closes the write hole."),
            UseCaseItem(category_id="drives", option_id="nvme", qty=4,
                        rationale="The RAID 5 group in the trace."),
            UseCaseItem(category_id="monitoring", option_id="policy-change-alert", qty=1,
                        rationale="A drop to write-through is a latency change the application team should hear about."),
        ],
        outcomes=[
            Stat(label="Acknowledged writes lost in the trace's power cut", value="0 of 34,816"),
            Stat(label="Unacknowledged writes dropped", value="384, never reported as complete"),
            Stat(label="Time to acknowledge, write-back vs write-through", value="30 vs 240 microseconds (illustrative)"),
            Stat(label="Time in write-through after a cold start", value="Minutes, while the supercapacitor charges (Dell)"),
        ],
    ),
    UseCase(
        id="pack-failed",
        title="The night the energy pack is declared failed",
        summary=(
            "A learn cycle finds the pack's health is not good. Nothing "
            "is lost and nothing is at risk; the server gets slower "
            "until someone replaces a part."
        ),
        narrative=[
            L(
                standard=(
                    "The controller measures its own energy pack after every "
                    "cold boot and every 24 hours. One night the measurement "
                    "comes back poor and the pack is declared failed. Dell's "
                    "guide says what happens next: all virtual disks in "
                    "write-back mode transition to write-through, and they "
                    "transition back after the pack is replaced. iDRAC "
                    "raises the alerts."
                ),
                novice=(
                    "The controller tests its own energy pack after every start from "
                    "cold and every 24 hours. One night the test comes back poor, and "
                    "the pack is declared failed. Dell's guide says what happens "
                    "next. Every group of drives that was in the fast mode, "
                    "write-back, moves to the slow and safe mode, write-through. They "
                    "move back once the pack is replaced. iDRAC, the server's "
                    "built-in management computer, raises the warnings."
                ),
                expert=(
                    "The learn cycle (every cold boot, every 24 hours) returns poor "
                    "health and the pack is declared failed. Per Dell, write-back "
                    "virtual disks go to write-through and revert on replacement. "
                    "iDRAC alerts."
                ),
            ),
            L(
                standard=(
                    "This is the system working as designed, and it is the "
                    "honest cost of the idea. The controller will no longer "
                    "say 'done' before the drives have the data, because it "
                    "could no longer make that true through a power cut. "
                    "The twin's contrast table has this row: the same "
                    "writes, the same cut, no pack, nothing lost, and every "
                    "acknowledgement eight times slower by the twin's "
                    "illustrative figures."
                ),
                novice=(
                    "Nothing has gone wrong here. The system is doing what it was "
                    "built to do, and this is the fair price of the whole idea. The "
                    "controller will no longer say 'saved' before the drives have the "
                    "data, because without a working pack it could not keep that "
                    "promise through a power cut. The twin's comparison table has a "
                    "row for this: the same writes, the same power cut, no pack, "
                    "nothing lost. Every 'saved' answer is eight times slower by the "
                    "twin's illustrative figures."
                ),
                expert=(
                    "Working as designed: no early ack without the means to honour it "
                    "through a cut. Contrast table row: same writes, same cut, no "
                    "pack, nothing lost, each ack eight times slower (illustrative)."
                ),
            ),
            L(
                standard=(
                    "The temptation is the third row. Force write-back is "
                    "one setting away and restores the performance at once. "
                    "Dell's guide permits it and cautions that a power "
                    "backup system is recommended. In the twin, that row "
                    "loses 20,480 acknowledged writes in the same cut. The "
                    "better answer is the part."
                ),
                novice=(
                    "The temptation is the third row of that table. A setting called "
                    "force write-back is one click away and brings the speed back at "
                    "once. It tells the controller to give the early 'saved' answer "
                    "with no working pack behind it. Dell's guide allows it and warns "
                    "that a backup power system is recommended. In the twin, that row "
                    "loses 20,480 writes the server had been told were safe, in the "
                    "same power cut. The better answer is to replace the part."
                ),
                expert=(
                    "Force write-back restores performance in one setting; Dell "
                    "permits it and recommends a power backup system. In the twin "
                    "that row loses 20,480 acknowledged writes in the same cut. "
                    "Replace the pack."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="cache-policy", option_id="write-through", qty=1,
                        rationale="What the controller chooses for itself once the pack cannot back a save."),
            UseCaseItem(category_id="energy-pack", option_id="learn-cycle", qty=1,
                        rationale="How the failure was found before a power cut found it."),
            UseCaseItem(category_id="monitoring", option_id="idrac-pack-status", qty=1,
                        rationale="The alert that turns a silent slowdown into a ticket."),
            UseCaseItem(category_id="cache-policy", option_id="force-write-back", qty=1,
                        rationale="Listed because it will be suggested. It trades the promise for the speed."),
            UseCaseItem(category_id="server-power", option_id="redundant-psu", qty=1,
                        rationale="Makes a cut unlikely while the part is on order; does not make force write-back safe."),
        ],
        outcomes=[
            Stat(label="Acknowledged writes lost, write-through, same cut", value="0"),
            Stat(label="Acknowledged writes lost, forced write-back with no stored energy, same cut", value="20,480 (the twin's contrast run)"),
            Stat(label="Time to acknowledge while in write-through", value="240 microseconds against 30 (illustrative)"),
            Stat(label="Return to write-back", value="Automatic after the pack is replaced (Dell)"),
        ],
    ),
    UseCase(
        id="long-outage",
        title="A site that loses power for a week",
        summary=(
            "A branch server room with no generator. The outage outlasts "
            "every battery in the building, and the writes are still "
            "there."
        ),
        narrative=[
            L(
                standard=(
                    "A storm takes out the feed to a small site. The "
                    "uninterruptible supply carries the server for some "
                    "minutes and then gives out mid-workload. The crew "
                    "cannot reach the site for a week."
                ),
                novice=(
                    "A storm cuts the electricity to a small site. The UPS, a battery "
                    "unit that keeps equipment running when the mains fails, carries "
                    "the server for some minutes and then runs out while the server "
                    "is still busy. The repair crew cannot get to the site for a "
                    "week."
                ),
                expert=(
                    "A storm drops the feed; the UPS lasts minutes and gives out "
                    "mid-workload. No site access for a week."
                ),
            ),
            L(
                standard=(
                    "With the older battery-backed cache, the length of the "
                    "outage was the question: the battery kept the cache "
                    "memory alive, and when the battery ran down the data "
                    "went with it. With a flash-backed cache the question "
                    "does not arise. The supercapacitor's work was over "
                    "within seconds of the cut, and Dell's guide says the "
                    "data in flash remains stored indefinitely. The trace "
                    "uses three days in the dark; nothing in the engine "
                    "depends on that number, and a test pins that the pack "
                    "is at zero while the flash still holds every write."
                ),
                novice=(
                    "The older design used a battery to keep the controller's memory "
                    "switched on. With that design, the length of the power cut was "
                    "the whole question: when the battery ran down, the data went "
                    "with it. With flash, a memory that keeps its contents with no "
                    "power, the question never comes up. The supercapacitor finished "
                    "its work within seconds of the cut, and Dell's guide says data "
                    "in flash stays stored indefinitely. The twin's story uses three "
                    "days without power. Nothing in the engine depends on that "
                    "number, and a test checks that the pack is at zero while the "
                    "flash still holds every write."
                ),
                expert=(
                    "A battery-backed cache held data only as long as the battery. "
                    "With flash backing the outage length is irrelevant: the "
                    "supercapacitor is done in seconds and Dell says flash retains "
                    "indefinitely. The trace uses three days; a test pins pack at "
                    "zero with every write still in flash."
                ),
            ),
            L(
                standard=(
                    "When power returns the server boots, the preserved "
                    "writes are flushed, and for a few minutes the "
                    "controller runs in write-through while the "
                    "supercapacitor recharges. Then it is as it was."
                ),
                novice=(
                    "When the electricity comes back, the server starts up and the "
                    "rescued writes are sent on to the drives. For a few minutes the "
                    "controller runs in the slow, safe mode, write-through, while the "
                    "supercapacitor charges up again. After that everything is as it "
                    "was before the storm."
                ),
                expert=(
                    "On restore the server boots, preserved cache is flushed, and the "
                    "controller runs write-through for the minutes the supercapacitor "
                    "takes to recharge."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="flash-backup", option_id="indefinite-retention", qty=1,
                        rationale="The outage length stops being a variable."),
            UseCaseItem(category_id="flash-backup", option_id="nand-offload", qty=1,
                        rationale="The save completes in seconds, long before anything else at the site matters."),
            UseCaseItem(category_id="energy-pack", option_id="supercapacitor", qty=1,
                        rationale="Needed for seconds; its discharge over the following days is harmless (Dell)."),
            UseCaseItem(category_id="cache-policy", option_id="write-back", qty=1,
                        rationale="Safe to run at a site with poor power, because the protection does not depend on the outage being short."),
            UseCaseItem(category_id="host-interface", option_id="supported-servers", qty=1,
                        rationale="A single 17th-generation PowerEdge with a front controller."),
        ],
        outcomes=[
            Stat(label="Energy the save uses", value="307 J of 800 J (illustrative)"),
            Stat(label="Energy needed to hold the data afterwards", value="None"),
            Stat(label="Retention in flash (Dell)", value="Indefinite"),
            Stat(label="After power returns", value="Preserved writes flushed; write-through for minutes while the pack recharges"),
        ],
    ),
]
