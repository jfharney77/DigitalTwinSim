"""A field of 400 machines in the middle, the rule that says whom to save on the left, and what comes of it on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, IN_ALL, RUNS_AT
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("list", "catalog", "Plan by a list of names", (2, 2, 20, 16), dict(
        novice="The first way to tell the service whom to save: tick each machine by hand. The list knows only the machines that were there on that day.",
        standard="A plan in which the machines are picked one by one. It covers exactly those, until somebody edits it.",
        expert="Resource-based protection plan.")),
    _r("word", "policy", "Plan by a word on the label", (2, 22, 20, 16), dict(
        novice="The second way: name a word. Every machine with this word on its label is saved, whoever made it and whenever. In a cloud such a label is called a tag.",
        standard="A plan that names a tag. Every machine that carries it belongs to the plan, new ones too. The word has to match, and on Amazon's cloud that includes capital letters.",
        expert="Tag-based protection plan, exact key and value on AWS.")),
    _r("timetable", "scheduler", "The timetable", (2, 42, 20, 10), dict(
        novice=f"When the service goes over the field. Here it's at {RUNS_AT} o'clock every night. A new machine is saved at the next of these times, not at the moment it is made.",
        standard=f"The schedule of the plan, here 0{RUNS_AT}:00 every night. A machine that is added during the day is first saved at the next run.",
        expert="Plan schedule. First snapshot at next run.")),
    _r("field", "cloud", "Machines in the cloud", (28, 2, 44, 50), dict(
        novice="One small square for each machine. Green was saved last night. Orange is running and wasn't saved. Dark means that the machine doesn't exist yet.",
        standard=f"{IN_ALL} virtual machines, one square each: green saved last night, orange running and not saved, dark not there yet. Databases and disks can be protected in the same way.",
        expert="Resource inventory across accounts. Green covered, orange uncovered, dark not yet provisioned."), grid=[20, 20]),
    _r("snapshots", "snapshot", "Last night's snapshots", (78, 2, 20, 22), dict(
        novice="The pictures of the disks, kept in the same cloud. From one of them a machine can be brought back as it was that night. The service also deletes them when their time is up.",
        standard="Snapshots, made by the cloud's own means and deleted when the plan says so. Copies can go to another region or into a Data Domain.",
        expert="Cloud-native snapshots with plan retention, cross-region copy, DDVE tiering."), gauge="up"),
    _r("left-out", "report", "Report: who isn't saved", (78, 28, 20, 11), dict(
        novice="A report that has to be ordered. It lists the machines that no plan means. It is the only paper in this story that shows the mistake.",
        standard="The report named Unprotected Resources. It can be scheduled, and it lists what no plan covers at that moment.",
        expert="Scheduled \"Unprotected Resources\" report.")),
    _r("nightly-report", "report", "Report: what went wrong", (78, 43, 20, 9), dict(
        novice="Lists the jobs of the night and those that failed. A machine that nobody meant to save has no job, so it can't fail and isn't in here.",
        standard="The result of the jobs that were started. A machine outside every plan has no job and doesn't show up.",
        expert="Job status. Blind to resources out of scope.")),
]

ANATOMY = IdeaAnatomy(
    id="csm", name="PowerProtect Cloud Snapshot Manager", tagline="An online service that backs up machines in a cloud",
    height=54, left_caption="The rule: whom to save", right_caption="What comes of it",
    kind_labels={"catalog": "a list", "policy": "a rule", "scheduler": "timetable", "cloud": "machines in the cloud", "snapshot": "snapshots", "report": "reports"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Companies rent computers from Amazon, Microsoft or Google, and new ones appear every day. Somebody has to back them up. If that person keeps a list, the list is always behind. This service from Dell "
               "works by labels: everything that carries a certain word is saved every night, even a machine that was made this afternoon by somebody who has never heard of backup. But the word has "
               "to be right. A machine with a typing mistake on its label isn't refused, and no alarm goes off. It is simply not meant.",
        plain="An online service that backs up rented computers in a cloud. You give it a word, and it saves every machine with that word on its label, new ones too. A machine with a misspelled label is left out, and nobody is told.",
        standard="Cloud Snapshot Manager is an online service that takes and deletes snapshots in the clouds of Amazon, Microsoft and Google. A plan can name its machines one by one, or by a tag. With a tag, new machines "
                 "join by themselves and are saved at the next run. A machine with a wrong tag is outside the plan, and the nightly report shows no error. A separate report lists the ones left out.",
        technical="SaaS control plane for cloud-native snapshots across AWS, Azure and GCP. Tag-based plans enroll resources dynamically. Tag matching is case sensitive on AWS and not on Azure. Uncovered resources appear "
                  "only in the Unprotected Resources report.",
        expert="Agentless snapshot orchestration, scope by tag. Silent exclusion on mis-tag; schedule the unprotected report."),
    stats=[Stat(label="Clouds", value="Amazon, Microsoft, Google"), Stat(label="A plan goes by", value="names, or a tag"), Stat(label="A new machine is saved", value="at the next run"),
           Stat(label="Capital letters", value="count on Amazon, not on Microsoft"), Stat(label="To install", value="nothing, it's an online service"), Stat(label="Trial", value="90 days, free")],
)
