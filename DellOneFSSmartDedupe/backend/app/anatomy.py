"""The cluster's shelves in the middle, people on the left, the job below and the two full copies on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("people", "persons", "People at work", (2, 2, 16, 18), dict(
        novice="A thousand people who save files and don't know what the others have saved. They go on working while the job runs.",
        standard="Everybody who writes to the cluster. Their writing isn't checked for doubles here.",
        expert="Clients writing over NFS and SMB.")),
    _r("trial", "nightwork", "The trial run", (2, 24, 16, 12), dict(
        novice="A job that only estimates. It goes through the files, changes nothing and says how much could be gained. It costs nothing.",
        standard="The assessment job. It estimates the gain, changes nothing and needs no license.",
        expert="DedupeAssessment: read-only, unlicensed.")),
    _r("small-files", "limit", "Files under 32 KB", (2, 41, 16, 11), dict(
        novice="Very small files. Even where two are alike, the job leaves them, because the slip and the search would cost more than they bring. In this example 5 terabytes of doubles stay for that reason.",
        standard="The job skips files under 32 KB. In this example they hold 5 TB of doubles that stay.",
        expert="Below the 32 KB minimum: not deduplicated.")),
    _r("shelves", "shelf", "100 TB on the cluster's disks", (24, 2, 44, 34), dict(
        novice="The storage system, one square for each terabyte that people have written. Yellow is there once. Orange is a second copy of something. Green has been given back and can be used again. The squares are sorted here. In "
               "reality the doubles lie all over the place.",
        standard="One square for each terabyte that people have written. Yellow is kept once, orange lies there a second time, green has been given back. They are sorted here, and scattered in reality.",
        expert="Physical state of 100 TB logical: unique, redundant, reclaimed."), grid=[20, 5]),
    _r("job", "nightwork", "The night job", (24, 41, 20, 11), dict(
        novice="The program that goes round. It picks pieces, compares them and replaces one of two by a slip. Each machine in the cluster manages about 1 terabyte a day. Only one such job can run at a time.",
        standard="SmartDedupe's job. It reads the chosen folders, about 1 TB a day for each node, and shares what is alike.",
        expert="Dedupe job, about 1 TB per node-day, low priority.")),
    _r("store", "shelf", "The single copies", (48, 41, 20, 11), dict(
        novice="A hidden store for the one copy of each piece that stays. The files that had it now only point here. One piece can serve up to 32,000 files.",
        standard="The shadow stores, hidden containers of about 2 GB. One block here can serve up to 32,000 files.",
        expert="Shadow stores, about 2 GB, 32,000 references per block.")),
    _r("snapshot", "copies", "Snapshot from day 0", (74, 2, 24, 15), dict(
        novice="A picture of all files as they were on day 0. To be able to bring them back, it keeps every old piece, doubles too. The job may not take anything from it.",
        standard="A snapshot from before the first round. It owns the old blocks, and the job doesn't touch data in a snapshot. Until it is deleted, no space comes back.",
        expert="Pre-dedupe snapshot, holding the original blocks.")),
    _r("other-site", "copies", "Copy at the other site", (74, 21, 24, 15), dict(
        novice="A second storage system in another place that gets a copy of everything. The slips don't travel. Each file arrives there whole, so this site needs the full 100 terabytes, unless the job is run there as well.",
        standard="The target of a copy to another cluster. Files arrive in full size, and the job can be run there separately.",
        expert="SyncIQ target: data is rehydrated, shadow stores aren't sent.")),
    _r("calendar", "counter", "Days gone by", (74, 41, 24, 11), dict(
        novice="A calendar, drawn here and not a part. It is full at day 40, when this story ends.",
        standard="Drawn here, not a part: the days since everything was written, up to day 40.",
        expert="Elapsed days, 40 full scale."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="smartdedupe", name="OneFS SmartDedupe", tagline="A night job that finds the same data twice, long after it was written",
    height=54, left_caption="People and their files", right_caption="Full copies elsewhere",
    kind_labels={"persons": "people", "nightwork": "nightwork", "limit": "what is left alone", "shelf": "stored data", "copies": "full copies", "counter": "a calendar, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A large storage system for files often holds the same thing many times. SmartDedupe is a job that goes through it afterwards, keeps one of each piece and puts a slip where the others were. Nobody has to wait while saving. In "
               "return the space comes back late: with four machines and 100 terabytes the first round takes 25 days. It doesn't come back at all while an old snapshot holds on to the pieces, and it shrinks again as people go on "
               "working. Newer systems can also check at the door, as the data comes in.",
        plain="A job that looks for doubles in stored files and keeps only one of each. It takes weeks for the first round, frees nothing while an old snapshot exists, and has to be repeated because people go on working.",
        standard="SmartDedupe finds equal blocks on a PowerScale cluster after they have been written. Writing isn't slowed, and the first round takes about a day for each terabyte and node. Blocks in older snapshots aren't freed, files under "
                 "32 KB are skipped, and edited files come apart again, so the job runs every two weeks. Many nodes can also find doubles as data comes in.",
        technical="Post-process, 8 KB blocks, SHA-1 on 1 of 16, byte comparison, shadow stores of 2 GB with 32,000 references. About 1 TB a day for each node. Older snapshots pin blocks. Inline dedupe is separate, on by default on new "
                  "clusters from OneFS 9.4.",
        expert="Post-process dedupe, about 1 TB per node-day. Run before snapshots, repeat fortnightly. Inline is the alternative on current nodes."),
    stats=[Stat(label="Compares", value="blocks of 8 KB"), Stat(label="Looks first at", value="1 block in 16"), Stat(label="Skips", value="files under 32 KB"), Stat(label="Speed", value="about 1 TB a day for each node"),
           Stat(label="Again", value="every two weeks"), Stat(label="License", value="needed, except for the trial run"), Stat(label="At the door", value="inline dedupe, default on new clusters from 9.4")],
)
