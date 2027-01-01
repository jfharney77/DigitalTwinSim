"""Two clouds with the company between them, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("microsoft", "cloud", "Microsoft's cloud", (2, 2, 38, 50), dict(
        novice="Data centres that belong to Microsoft. The company's mailboxes really live here. Microsoft protects them against broken machines, and it follows its own rules "
               "about when a mailbox is deleted.",
        standard="Microsoft 365, where the mailboxes live. It is well protected against broken hardware, and it deletes what no licence covers.",
        expert="Microsoft 365 tenant: production data, licence-bound lifecycle.")),
    _r("mailboxes", "mail", "Mailboxes, ten to a square", (4, 6, 34, 28), dict(
        novice="A thousand mailboxes, one for each employee. One square is ten of them. Green ones are in use, orange ones wait to be deleted, and dark ones are deleted. The "
               "bottom row belongs to the branch that closes.",
        standard="1,000 mailboxes, ten to a square: green in use, orange held for 30 days, dark deleted. The bottom row is the 100 who leave.",
        expert="1,000 Exchange Online mailboxes; bottom row is the leavers."), parent="microsoft", grid=[10, 10]),
    _r("sand-glass", "clock", "30-day sand glass", (4, 37, 16, 12), dict(
        novice="Not a part you can see anywhere. It stands for Microsoft's rule that a mailbox is held for 30 days after its licence is withdrawn. In that time it can still be "
               "brought back.",
        standard="Drawn here, not a part: the 30 days for which Microsoft holds a mailbox without a licence.",
        expert="Drawn: the 30-day window after licence removal."), parent="microsoft", gauge="right"),
    _r("licences", "fee", "One licence per person", (22, 37, 16, 12), dict(
        novice="A payment that the company makes to Microsoft for every single employee. Without it, that employee's mailbox isn't kept.",
        standard="Paid to Microsoft for each person. Take one away and that person's 30 days begin.",
        expert="Per-user Microsoft 365 licence."), parent="microsoft"),
    _r("office", "office", "The company", (45, 37, 10, 12), dict(
        novice="The company whose mail this is. Its computer department pays both bills: one for every person on the left, and one for all the copies on the right.",
        standard="The customer. Its IT department cancels licences on the left and renews, or doesn't renew, the contract on the right.",
        expert="Customer IT: licence admin and backup subscriber.")),
    _r("backup-cloud", "cloud", "The backup's own cloud", (60, 2, 38, 50), dict(
        novice="Other data centres, which belong to Amazon. The backup service runs there and is sold by Dell. It is made by a firm called Druva. Nothing that Microsoft deletes "
               "is deleted here.",
        standard="The service's platform in Amazon's cloud, sold by Dell and run by Druva. It has no tie to Microsoft's licences.",
        expert="Druva-run SaaS on AWS, resold by Dell.")),
    _r("copies", "copy", "Copies, ten to a square", (62, 6, 34, 28), dict(
        novice="A copy of every mailbox, renewed once a day. The squares match those on the left. Yellow ones are the only copy that is left anywhere.",
        standard="A copy of every mailbox, made once a day unless the company sets it otherwise. Yellow marks mail that exists nowhere else.",
        expert="Daily snapshots per user; yellow is preserved users with no source."), parent="backup-cloud", grid=[10, 10]),
    _r("contract", "fee", "One contract for all copies", (62, 37, 16, 12), dict(
        novice="A single payment for the whole backup. When it stops, there are 30 days to fetch the copies free of charge, and 30 more against payment. Then all of them are deleted.",
        standard="One subscription for all copies. When it ends, Dell's terms give 30 days to fetch the data for free and 30 more for a price, and then it is deleted.",
        expert="Backup subscription; 30 days free retrieval, 30 paid, then deletion."), parent="backup-cloud"),
    _r("keeping-rule", "rule", "Keeping rule", (80, 37, 16, 12), dict(
        novice="The company's own decision on how long copies are kept. In this story it is ten years. It holds for as long as the contract does.",
        standard="How long copies are kept, set by the customer. For people who have left it can delete by itself after 30 to 7,305 days.",
        expert="Customer retention; auto-delete of preserved users 30 to 7,305 days."), parent="backup-cloud"),
]

ANATOMY = IdeaAnatomy(
    id="backup-services", name="PowerProtect Backup Services", tagline="A service that copies a company's cloud mail into another cloud",
    height=54, left_caption="Where the mail is used", right_caption="Where the copy is kept",
    kind_labels={"cloud": "somebody's data centres", "mail": "mailboxes", "clock": "a rule, not a part", "fee": "what is paid", "office": "the customer",
                 "copy": "copies", "rule": "the customer's setting"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many companies rent their mail from Microsoft. The mail is very safe there, as long as the company pays for each person who uses it. When somebody leaves, the company "
               "stops paying, and 30 days later Microsoft deletes that person's mail. This service, sold by Dell, keeps a copy in another firm's data centres. The copy stays when the "
               "mailbox goes. It has a price of its own: when the company stops paying for the copies, those are deleted as well.",
        plain="A backup for mail that a company rents from Microsoft. Microsoft deletes a leaver's mail 30 days after the company stops paying for that person. The copy in the other "
              "cloud stays, until the company stops paying for the copies too.",
        standard="PowerProtect Backup Services copies Microsoft 365 data to a cloud of its own, once a day. Microsoft deletes a mailbox 30 days after its licence is withdrawn, and "
                 "the copy doesn't notice. What ends the copy is the customer's keeping rule, or the end of the backup contract.",
        technical="SaaS backup for Microsoft 365 and others, run by Druva on AWS and sold by Dell. Leavers become preserved users and keep their snapshots after Microsoft's 30-day purge. "
                  "Retention is bounded by policy and by the subscription, with 30 days of free retrieval at its end.",
        expert="M365 backup on Druva's AWS platform. Survives the 30-day licence purge; does not survive its own lapse."),
    stats=[Stat(label="Microsoft holds a mailbox", value="30 days after the licence"), Stat(label="How often it is copied", value="once a day by default"),
           Stat(label="Copies can be fetched", value="30 days after the contract ends"), Stat(label="Covers", value="mail, files, chats, laptops, servers"),
           Stat(label="Runs on", value="Amazon's cloud"), Stat(label="Made by", value="Druva, sold by Dell")],
)
