"""The promises above, the disks below, drawn to roughly the same scale.

The top row is as large against the tank as 500 TB is against 200. A folder's
level is how much of its limit is used.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("team", "client", "100 in one team", (2, 2, 10, 18), dict(
        novice="The folders of a hundred people who work on the same project, drawn as one glass. The top edge is their limit of 500 gigabytes each. "
               "How high the glass is filled is how much of it they use.",
        standard="A hundred people of one project, 50 TB of promises. The level is the average use against the limit of 500 GB.",
        expert="100 user directories, 500 GB hard each."), gauge="up"),
    _r("others", "client", "900 other people, 500 GB promised to each", (14, 2, 84, 18), dict(
        novice="The folders of the other nine hundred people, drawn as one wide glass. The top edge is the limit. The empty part is what was promised to them and is "
               "not used.",
        standard="The other 900 people, 450 TB of promises. The level is their average use against 500 GB each. The empty part is promised and not backed by disks.",
        expert="900 user directories, 450 TB thin."), gauge="up"),
    _r("tank", "storage", "The disks: one square, one terabyte", (2, 28, 32, 22), dict(
        novice="The real disks, 200 terabytes. It fills from the bottom. Yellow is files, blue is the extra data that saves the files when a disk breaks, and dark is "
               "free. The row of folders above is drawn two and a half times as large, because that much more was promised.",
        standard="The cluster's 200 TB, one square each, filling from the bottom: files in yellow, protection in blue, free space dark. Drawn to roughly the "
                 "same scale as the promises above.",
        expert="200 TB physical: data, FEC, free."), grid=[25, 8]),
    _r("bell", "monitor", "Alarm at 75 percent", (39, 30, 16, 9.5), dict(
        novice="An automatic warning. It goes off when three quarters of the disks are used, which is the level it stands at beside the tank.",
        standard="An alert on the whole cluster at 75 percent, as in Dell's example. It is the only thing here that watches the sum.",
        expert="Cluster capacity alert at 75%.")),
    _r("administrator", "operator", "The person who runs it", (60, 30, 16, 9.5), dict(
        novice="The one who gets the warning and can order more disks. Not a part of the product.",
        standard="The storage administrator, drawn here because the time they have is what counts. Not a part.",
        expert="Storage admin. Not a component.")),
    _r("bay", "node", "Room for more", (39, 41.8, 16, 8.2), dict(
        novice="An empty place beside the disks. When new boxes are put in here, the big disk simply gets bigger, and nobody has to move their files.",
        standard="Where new nodes will join. A PowerScale cluster grows while it runs, and the folders stay where they are.",
        expert="Scale-out headroom; nodes join online.")),
    _r("on-order", "node", "New nodes", (60, 41.8, 16, 8.2), dict(
        novice="The boxes that have been ordered and have not come yet. The eight weeks are made up for this story.",
        standard="Ordered and not here yet. The delivery time of eight weeks is invented.",
        expert="Procurement lead time, illustrative.")),
    _r("over-limit", "policy", "SmartQuotas: people over their limit", (81, 26, 17, 11), dict(
        novice="The software that checks the folders, one at a time. This is its answer to the only question it asks of a folder: is it over its line?",
        standard="SmartQuotas checks every folder against its own limit. This is how many are over it. The sum of all folders is not part of the question.",
        expert="Domains in violation. Enforced per domain, never per sum.")),
    _r("folder-says", "policy", "Left, says a colleague's folder", (81, 39, 17, 11), dict(
        novice="What one of the nine hundred sees when they look at how much room they have: the limit minus what they use. It says nothing about the disks.",
        standard="Users can be shown the room under their own limit. It is worked out from the limit, so it does not know whether the disks are full.",
        expert="Quota-derived free space as the client sees it.")),
]

ANATOMY = IdeaAnatomy(
    id="smartquotas", name="PowerScale SmartQuotas", tagline="Limits for the folders on a shared storage cluster",
    height=52, left_caption="Above: what was promised. Below: what is there", right_caption="What people are told",
    kind_labels={"client": "folders", "storage": "the disks", "monitor": "the alarm", "operator": "a person, not a part", "node": "more disks", "policy": "limits"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="PowerScale is a big shared disk for a whole organization, made of several boxes. SmartQuotas is its software for limits: it says how much each person "
               "may keep. The limits can add up to more than the disk holds. Here a thousand people are promised 500 gigabytes each, and there is room for less "
               "than a third of that. As a rule nobody notices, because most people use little. But if a few people take all they were promised, the disk is full for "
               "everyone, and not one person has done anything wrong.",
        plain="SmartQuotas sets how much each person may keep on a shared PowerScale cluster. The limits may add up to more than the disks hold. That saves money "
              "for as long as most people use little. When some of them use all of it, the disks are full for everybody and no limit has been broken.",
        standard="SmartQuotas limits what a person, group or folder may use on a PowerScale cluster. The limits may promise more than was bought: in Dell's own "
                 "example 500 TB on 200. Every limit is kept, and the cluster can still be full, because no limit watches the sum. The alarm at 75 percent does, "
                 "and what matters then is whether new disks arrive before the rest is used.",
        technical="Hard, soft and advisory quotas per directory, user or group, enforced at write time. Overcommit is allowed: 500 TB of hard quotas on 200 TB "
                  "raw. Exhaustion is a pool condition with no quota in violation, so the control is the capacity alert and the lead time for nodes.",
        expert="Thin provisioning by quota, 2.5 to 1. Enforcement is per domain; the pool can hit zero with no violations. Watch the 75% alert against lead time."),
    stats=[Stat(label="Promised", value="1,000 × 500 GB = 500 TB"), Stat(label="Bought", value="200 TB"), Stat(label="Room for files", value="160 TB, as drawn here"),
           Stat(label="Alarm", value="at 75 percent"), Stat(label="Kinds of limit", value="hard, soft, advisory"),
           Stat(label="Most quotas", value="500,000 in a cluster")],
)
