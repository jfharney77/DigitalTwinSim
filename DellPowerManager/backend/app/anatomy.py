"""A rack behind a fuse, the program that hands out limits, and what it costs, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("servers", "servers", "Twenty places in the rack, one column each", (2, 2, 66, 32), dict(
        novice="Each column is one server, and each small square is 50 watts. Yellow is what it draws now. Blue is kept for it and not used. Orange is what it asks for "
               "and is not given. A dark column is an empty place.",
        standard="One column for each server, 50 W to a square, up to 900 W. Yellow is drawn, blue is promised and idle, orange is wanted and refused.",
        expert="Per-node draw (yellow), cap headroom (blue), shed demand (orange). 50 W a cell."), grid=[20, 18]),
    _r("fuse", "feed", "The fuse: 12,000 W", (78, 2, 20, 32), dict(
        novice="Everything the fuse can carry, as a glass that fills from the bottom. Each square is 100 watts. When the servers want more than the glass holds, the fuse opens "
               "and the rack goes dark.",
        standard="The rack's one feed, 100 W to a square, filled from the bottom: drawn, then promised and idle, then promised to nobody.",
        expert="Feed budget, 100 W a cell: drawn, reserved, free."), grid=[6, 20]),
    _r("rule-one", "rule", "First rule", (2, 39, 18, 6.5), dict(
        novice="A rule somebody wrote in Power Manager. It covers every server in the rack and says that none may draw more than 600 watts.",
        standard="The first power policy: 600 W for every server in the rack.",
        expert="Static policy A: 600 W per node, whole group.")),
    _r("rule-two", "rule", "Second rule", (2, 47.5, 18, 6.5), dict(
        novice="A later rule for the same servers. It gives the ten busy ones 750 watts and the other ten 450.",
        standard="The second power policy: 750 W for the ten busy servers and 450 W for the rest.",
        expert="Static policy B: 750 W for ten, 450 W for ten.")),
    _r("manager", "manager", "Power Manager", (26, 39, 17, 15), dict(
        novice="The program that this page is about. It runs on a separate computer, holds the rules, and tells every server its limit. If two rules cover the same server, "
               "it uses the lower one.",
        standard="Dell's add-on to the OpenManage Enterprise console. It holds the rules and sends each server its limit. Where rules overlap, the lowest counts.",
        expert="OME plug-in. Policy store; the most restrictive cap is applied.")),
    _r("limiters", "controller", "A controller in every server", (49, 39, 19, 15), dict(
        novice="A small computer inside each server, called iDRAC. It knows the limit and makes the server work more slowly when it would draw too much.",
        standard="The iDRAC in each server. It receives the limit, and the server lowers its own speed to stay under it. It needs an Enterprise or Datacenter license.",
        expert="iDRAC power cap; node throttles itself. Enterprise or Datacenter license.")),
    _r("books", "work", "Closing the month's books", (78, 39, 20, 15), dict(
        novice="Not a part of the product. It stands for the work the ten busy servers do on the last day of the month, and it shows who pays for the limits.",
        standard="Drawn here, not a part. The month-end work of the ten busy servers, which runs more slowly when they are held back.",
        expert="Illustrative workload: ten nodes at peak on month end.")),
]

ANATOMY = IdeaAnatomy(
    id="power-manager", name="OpenManage Enterprise Power Manager", tagline="A program that holds every server to a limit, so that more of them fit behind one fuse",
    height=56, left_caption="Rules", right_caption="Power",
    kind_labels={"servers": "servers", "feed": "power feed", "rule": "rules", "manager": "the program", "controller": "controllers in the servers",
                 "work": "the work, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Servers in a rack share one fuse. To be safe, people keep enough power for every server to run flat out, although that hardly ever happens. So a "
               "rack is \"full\" while nearly half of its power lies idle. Power Manager gives every server a limit, and the server keeps it. Then you only have to keep that "
               "much power for each, and more servers fit. The price comes on the day when all are busy: each gets less than it wants and works more slowly.",
        plain="Racks are planned as if every server ran flat out, so much of the power is never used. Power Manager holds each server to a limit. More servers then "
              "fit behind the same fuse, and on busy days each of them works a little more slowly.",
        standard="Whoever plans a rack divides the fuse by the most a server can draw. Here that is 12,000 W by 900 W: thirteen servers, with nearly half of the power idle. "
                 "Power Manager holds each server to 600 W, and twenty fit. No power has been made. At the end of the month ten servers want 900 W and "
                 "get 600 W. And if two rules cover a server, the lower one counts.",
        technical="Policy-based power capping through iDRAC. Provisioning by cap (600 W) and not by nameplate (900 W) lifts density from 13 to 20 nodes on 12 kW. "
                  "Contention shows up as throttling. Overlapping policies resolve to the lowest cap.",
        expert="12 kW feed: 13 nodes by nameplate, 20 at a 600 W cap. min() over policies. Paid in clocks at peak."),
    stats=[Stat(label="Behind the fuse", value="12,000 W (illustrative)"), Stat(label="One server", value="up to 900 W, mostly 500 W (illustrative)"),
           Stat(label="Planned by the label", value="13 servers"), Stat(label="Held to 600 W", value="20 servers"),
           Stat(label="Two rules on one server", value="the lower limit counts"), Stat(label="Needs in the server", value="iDRAC Enterprise or Datacenter")],
)
