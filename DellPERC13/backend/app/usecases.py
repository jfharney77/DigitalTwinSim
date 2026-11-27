"""Use-case build sheets for the PERC H975i twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Counts, joules and latencies in the outcomes are the
twin's illustrative arithmetic unless they are labelled as Dell's figure or
StorageReview's. The three deployments are representative, not reported
customers."""

from __future__ import annotations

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
            (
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
            (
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
            (
                "What to watch in production is the first few minutes "
                "after a cold start, and any alert that the write policy "
                "has changed to write-through. Nothing is at risk in "
                "that state. Commit latency is simply higher until the "
                "supercapacitor is back above its threshold, which Dell "
                "puts at minutes."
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
            (
                "The controller measures its own energy pack after every "
                "cold boot and every 24 hours. One night the measurement "
                "comes back poor and the pack is declared failed. Dell's "
                "guide says what happens next: all virtual disks in "
                "write-back mode transition to write-through, and they "
                "transition back after the pack is replaced. iDRAC "
                "raises the alerts."
            ),
            (
                "This is the system working as designed, and it is the "
                "honest cost of the idea. The controller will no longer "
                "say 'done' before the drives have the data, because it "
                "could no longer make that true through a power cut. "
                "The twin's contrast table has this row: the same "
                "writes, the same cut, no pack, nothing lost, and every "
                "acknowledgement eight times slower by the twin's "
                "illustrative figures."
            ),
            (
                "The temptation is the third row. Force write-back is "
                "one setting away and restores the performance at once. "
                "Dell's guide permits it and cautions that a power "
                "backup system is recommended. In the twin, that row "
                "loses 20,480 acknowledged writes in the same cut. The "
                "better answer is the part."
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
            (
                "A storm takes out the feed to a small site. The "
                "uninterruptible supply carries the server for some "
                "minutes and then gives out mid-workload. The crew "
                "cannot reach the site for a week."
            ),
            (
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
            (
                "When power returns the server boots, the preserved "
                "writes are flushed, and for a few minutes the "
                "controller runs in write-through while the "
                "supercapacitor recharges. Then it is as it was."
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
