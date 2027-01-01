"""Three lists of the same 400 machines side by side, and what is made of them below."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("backup-list", "list", "Known to the backup program", (2, 2, 29, 35), dict(
        novice="The backup program's own list, one square for each machine. Green was copied last night, orange was tried and failed. A dark square is a machine that "
               "isn't on this list. The program itself can't show you those.",
        standard="The machines the backup program was told about. Green succeeded, orange failed, and dark squares are machines without any job. They are drawn here because the "
                 "reader may know what the program doesn't.",
        expert="Configured backup clients. Dark cells have no job and no record."), grid=[20, 20]),
    _r("vmware-list", "list", "Known to VMware", (35.5, 2, 29, 35), dict(
        novice="The list kept by the software that runs the firm's virtual machines. Blue squares are names on it. They turn yellow when the comparison shows that no "
               "backup exists.",
        standard="The virtual machines of the main site, as VMware lists them. Each has the same place as in the backup list. Yellow means that no backup exists for it.",
        expert="vCenter inventory of the main site. Yellow: no matching backup client."), grid=[20, 20]),
    _r("inventory", "list", "The firm's own inventory", (69, 2, 29, 35), dict(
        novice="A list of everything the firm owns, kept by the people who pay for it. The Advisor only sees it if somebody hands it over.",
        standard="The company's register of equipment, often called a CMDB. Loading it into the Advisor takes a report that somebody builds, as a paper on Dell's site describes.",
        expert="CMDB export, joined to the discovered clients in a custom report."), grid=[20, 20]),
    _r("report", "report", "The morning's backup report", (2, 43, 23, 10), dict(
        novice="A share of the jobs that were tried last night. It can say 100% while many machines have no copy.",
        standard="Successful jobs divided by all jobs. A machine without a job changes neither figure.",
        expert="Job success rate: clients without jobs are not in the denominator."), gauge="right"),
    _r("advisor", "advisor", "Data Protection Advisor", (32, 43, 36, 10), dict(
        novice="The product on this page. It reads lists from many programs, lays them side by side and says what doesn't match. It has eyes and no hands: it copies nothing "
               "and repairs nothing.",
        standard="Collects from backup programs of several makers and from VMware, and reports on what it finds. It makes no backup and changes no rule in the backup programs.",
        expert="Collectors, a datastore, reports and alerts across vendors. Read-only towards the backup software.")),
    _r("branch", "branch", "A branch office", (75, 43, 23, 10), dict(
        novice="A small office with ten machines. Nobody at the main site has them on a list, so nobody misses them.",
        standard="Ten machines run by a second VMware that nobody connected. They appear in no list the Advisor has, until the inventory is loaded.",
        expert="Ten VMs under a vCenter that isn't a DPA source."), grid=[10, 1]),
]

ANATOMY = IdeaAnatomy(
    id="data-protection-advisor", name="Data Protection Advisor", tagline="A program that compares who should have a backup with who has one",
    height=55, left_caption="What the backup program sees", right_caption="What the firm owns",
    kind_labels={"list": "lists of machines", "report": "the backup program's report", "advisor": "the product", "branch": "a forgotten office"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Every night a firm copies the data of its machines, and every morning a report says how many copies worked. The report can only count what was tried. A machine that "
               "nobody put on the list isn't tried, doesn't fail, and isn't mentioned. Data Protection Advisor fetches a second list, from the software that runs the "
               "machines, and lays the two side by side. Whatever is on one and missing from the other has no copy. It can only compare lists that somebody gives it.",
        plain="A backup report counts the copies that were tried. A machine nobody listed is never tried, so it never fails. This program compares the backup list with "
              "other lists of machines and names the ones that are missing.",
        standard="Data Protection Advisor collects from backup programs of several makers and from VMware. Laying the lists side by side shows machines that have never had a "
                 "backup. In this twin 30 of them stand behind a report of 100%. Ten more, in a branch, stay unnoticed until the firm's own inventory is added.",
        technical="DPA joins backup clients against vCenter inventory, and against a CMDB through a custom report. Success rate is per job, so unconfigured machines never "
                  "lower it. In the example 360 of 400 machines are covered at a 100% success rate.",
        expert="Coverage against success rate: 100% of jobs, 90% of machines. DPA finds the gap in whatever sources you connect, and only there."),
    stats=[Stat(label="Reads from", value="Dell's and other makers' backup programs, and VMware"), Stat(label="Changes in them", value="none"),
           Stat(label="Newest version listed", value="19.12 SP3"), Stat(label="Machines in this story", value="400, invented"),
           Stat(label="Settings collected", value="twice a day unless changed")],
)
