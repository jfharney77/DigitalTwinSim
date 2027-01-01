"""Two shelves of disks with a job between them and a mark on the second. A square is 10 TB."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("rule", "setting", "Rule for files untouched for 90 days", (2, 2, 28, 9), dict(
        novice="A sentence that an administrator writes once. It says which files belong where. The job reads it every night.",
        standard="A file pool policy. It picks files by age, size, name or place and names the group of disks they belong in.",
        expert="File pool policy: match on access time, target the archive tier.")),
    _r("fast", "shelf", "Fast disks, 10 TB a square", (2, 15, 28, 25), dict(
        novice="The dear disks, where everybody works. Blue squares hold files that are in use. Yellow squares hold old files that should go. Dark squares have been cleared.",
        standard="The fast group of 200 TB. Blue is in use, yellow is old by the rule, dark has been freed by the job.",
        expert="Performance tier, 200 TB. Yellow is policy-eligible data."), grid=[4, 5]),
    _r("left", "count", "Old files still on the fast disks", (2, 44, 28, 10), dict(
        novice="A count drawn here. It is the number that tells whether the clearing up has worked. The job doesn't hang it on the wall for you.",
        standard="Not a part: what the rule wants gone and the job has not moved. Dell's article shows no report of it.",
        expert="Backlog left in place. Not surfaced in the article."), gauge="right"),
    _r("mark", "setting", "The mark on the archive", (37, 2, 20, 9), dict(
        novice="A share of the archive, in percent. If the archive is fuller than that, the job carries nothing more into it. It can be moved or turned off.",
        standard="The transfer limit: 90% by default, for each group of disks, and it can be turned off. The job compares it with how full the archive is.",
        expert="Transfer limit per tier or node pool; default 90%, or disabled.")),
    _r("job", "tool", "The job that carries files", (37, 17, 20, 21), dict(
        novice="A program that runs once a night. It takes files that the rule names from the left to the right and leaves everything else alone.",
        standard="The SmartPools job. It runs once a day by default, applies the rules and heeds the mark.",
        expert="SmartPools, SmartPoolsTree or FilePolicy job.")),
    _r("other", "shelf", "Some other group of disks", (37, 44, 20, 10), dict(
        novice="A third set of disks in the same system. In older versions files ended up here when the archive was full.",
        standard="Any other group with room. Spilled files land here if the mark is turned off, or if people write to a full archive.",
        expert="Spillover target.")),
    _r("hatch", "person", "Somebody who writes directly", (64, 2, 34, 9), dict(
        novice="A person or a program that saves files straight into a folder of the archive. The mark doesn't hold them up.",
        standard="Any writing that isn't the job's. It goes on until the archive is 100% full, and then it spills over.",
        expert="Client ingress. Not subject to the limit.")),
    _r("archive", "shelf", "Archive, 10 TB a square", (64, 15, 34, 39), dict(
        novice="The large, slow disks. It fills from the bottom. The dark squares at the top are kept back from the job, green ones are still open to it. Blue squares were filled before, yellow ones tonight, and orange ones are past the mark.",
        standard="The archive of 500 TB, filled from the bottom up. Blue was there, yellow came tonight, green is open to the job, dark is kept back from it, orange went past the mark.",
        expert="Archive tier, 500 TB. Dark is above the limit, orange is direct ingress above it."), grid=[5, 10]),
]

ANATOMY = IdeaAnatomy(
    id="transferlimits", name="PowerScale SmartPools transfer limits", tagline="A mark at which old files are no longer moved to the archive",
    height=56, left_caption="Fast and dear", right_caption="Slow and cheap",
    kind_labels={"setting": "what an administrator sets", "shelf": "groups of disks", "count": "a count, not a part", "tool": "the nightly job", "person": "people who write files"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company keeps its files on a storage system with fast, dear disks and slow, cheap ones. Every night a job carries old files from the fast disks to the slow ones. If the slow disks are full, it needs to know when to stop. Older versions "
               "didn't stop, and files ended up in places nobody had chosen. Now there is a mark at nine tenths. The job stops there, and the rest stays where it was. That is tidy, but the old files are still on the dear disks, and "
               "somebody has to notice.",
        plain="A storage system moves old files to cheaper disks at night. When those are 90% full it stops, and the rest stays on the dear disks. No file ends up in a strange place, but somebody has to notice what was left.",
        standard="PowerScale's SmartPools moves files between groups of disks by rule. Since OneFS 9.5 a transfer limit, 90% by default, stops it before the target is full. In the example 50 of 80 TB go to the archive and 30 stay on the "
                 "fast disks. Before, what didn't fit spilled over into another group. People who write directly are not held up by the limit.",
        technical="Transfer limits apply to SmartPools, SmartPoolsTree and FilePolicy jobs, per tier or node pool, 90% by default. Above it, policy moves stop and data stays in place. Direct ingress still fills to 100% and spills.",
        expert="OneFS 9.5 transfer limits: policy moves stop at 90%, backlog stays on the source tier. Ingress is unaffected."),
    stats=[Stat(label="Mark by default", value="90%"), Stat(label="Since", value="OneFS 9.5"), Stat(label="Job runs", value="once a day by default"), Stat(label="Holds for", value="the jobs that carry out rules"),
           Stat(label="Doesn't hold for", value="people who write directly"), Stat(label="In this story", value="archive of 500 TB, 80 TB waiting")],
)
