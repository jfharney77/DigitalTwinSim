"""Ranks on a PowerMax, drawn as three streams that run down into one field.

Two of the streams pass a gate. The first has none, and a needle that shows how
long it waits. No picture of Unisphere's screen was found that Dell shows in the
open, so nothing is compared here.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("bookings", "group", "Bookings: Diamond", (2, 2, 26, 29), dict(
        novice="The bank's payments and account balances. Somebody stands at a counter and waits for each of them, so they get the highest rank "
               "and have no gate to pass. The number is how many thousand requests they want to send in a second. Everything yellow belongs to them.",
        standard="A storage group for the bookings, ranked Diamond in this story. Its aim is an answer within 0.6 ms, and no gate stands in its way. The "
                 "number is what it asks for, in thousands of requests a second.",
        expert="OLTP storage group, Diamond SL, 0.6 ms target.")),
    _r("shop", "group", "Web shop: Silver", (33, 2, 20, 11), dict(
        novice="The bank's web shop. It may take a little longer. Everything blue belongs to it.",
        standard="A storage group ranked Silver: an aim of 3.6 ms, which is also the fastest it is answered.",
        expert="Silver SL: 3.6 ms target and floor.")),
    _r("unisphere", "screen", "Unisphere", (83, 2, 15, 11), dict(
        novice="The web page on which the people who look after the machine work. Here they put things in groups and give each group a rank from a list. That is all they "
               "do. The machine does the rest by itself.",
        standard="Unisphere for PowerMax, the management page. Ranks are chosen here for each group of volumes. Every half hour it also marks each ranked group as stable, "
                 "marginal or critical.",
        expert="Unisphere for PowerMax: SL assignment per SG; WLP compliance every 30 min.")),
    _r("archive", "group", "Old mail: Bronze", (57, 2, 20, 11), dict(
        novice="Last year's mail, and the copying of it. Nobody stands and waits for it, so it gets the lowest rank. Everything green belongs to it.",
        standard="A storage group ranked Bronze: an aim of 7.2 ms, which is also the fastest it is answered. In this story it runs a large copy.",
        expert="Bronze SL: 7.2 ms target and floor. Batch copy.")),
    _r("gate-silver", "gate", "Gate for Silver", (33, 19, 20, 12), dict(
        novice="A place where blue requests can be told to wait. It is drawn as a gate here, and in the machine it is a rule in the software. The number is how long an answer "
               "takes. The fuller the box, the longer the wait.",
        standard="Drawn here as a gate; in the array it is software that delays the answer. The number is the answer time for Silver. The box is full at about 18 ms, the "
                 "longest pause.",
        expert="Injected latency for Silver, scale to ~18 ms (5×)."), gauge="up"),
    _r("needle", "watch", "How long the bookings wait", (83, 19, 15, 12), dict(
        novice="The needle that everything hangs on. It shows how long the bookings wait for an answer. When the bar passes the middle, they wait longer than they were "
               "promised, and it turns orange.",
        standard="The answer time of the Diamond group. The middle of the bar is its aim of 0.6 ms. As it comes near, the array begins to hold the lower ranks back.",
        expert="Diamond response time, half scale = 0.6 ms target. Trigger for throttling lower SLs."), gauge="right"),
    _r("gate-bronze", "gate", "Gate for Bronze", (57, 19, 20, 12), dict(
        novice="The place where green requests are told to wait. When the bookings are in trouble, the wait gets longer. The fuller the box, the longer the wait. Even on "
               "a quiet night it is never quite empty.",
        standard="Drawn here as a gate; in the array it is software that delays the answer. The number is the answer time for Bronze, and the box is full at about 36 ms, the "
                 "longest pause. It never falls below 7.2 ms.",
        expert="Injected latency for Bronze, floor 7.2 ms, ceiling ~36 ms (5×)."), gauge="up"),
    _r("array", "array", "What the PowerMax can do in a second", (2, 37, 96, 18), dict(
        novice="All the work the storage machine can do. One small square is a thousand requests in a second. Yellow squares go to the bookings, blue ones to the shop, "
               "green ones to the old mail, and grey ones are not used.",
        standard="The array's ceiling as 400 squares of a thousand requests a second. Yellow is Diamond, blue Silver, green Bronze, grey unused. The ceiling is made up for "
                 "this story.",
        expert="Array capability, 400 cells of 1k IOPS. Illustrative ceiling."), grid=[40, 10]),
]

ANATOMY = IdeaAnatomy(
    id="unisphere-powermax", name="Unisphere for PowerMax", tagline="The screen on which a large storage array is told who comes first",
    height=57, left_caption="The work, highest rank first", right_caption="Where ranks are given and watched",
    kind_labels={"group": "groups of volumes", "screen": "management page", "gate": "places to wait", "watch": "answer time", "array": "the array"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A big company keeps all its data on one large storage machine, a PowerMax. Unisphere is the web page from which that machine is run. On it you can give every "
               "group of data a rank, from Diamond down to Bronze. As long as there is enough for all, ranks change little. When the machine is full, it can't work faster. "
               "It makes the lower ranks wait at a gate, so that the highest is still served on time. And Bronze has to wait a little even when the machine has nothing "
               "else to do.",
        plain="Unisphere is the web page that runs Dell's PowerMax storage machine. It gives groups of data a rank. When the machine is full, the low ranks are made to wait so "
              "that the high ones aren't. The lowest ranks wait a little even when it is empty.",
        standard="Unisphere for PowerMax gives each group of volumes on the array a rank with an aim: Diamond 0.6 ms, down to Bronze at 7.2. When a high rank comes near its "
                 "limit, the array lays a pause on every request of the lower ranks, longer and longer, until the high one is well again. Silver and Bronze also have a "
                 "floor. They are never answered faster than their aim, even on an idle array.",
        technical="Service levels per storage group. Contention is resolved by adding latency to lower levels, gradually, up to about five times their target. Silver "
                  "and Bronze have a lower limit equal to their target. Optimized stands outside the scheme.",
        expert="PowerMax SLs: Diamond 0.6, Platinum 0.8, Gold 1, Silver 3.6, Bronze 7.2 ms. Lower SLs throttled to ~5×; floors on Silver and Bronze; don't mix Optimized."),
    stats=[Stat(label="Ranks", value="Diamond, Platinum, Gold, Silver, Bronze, Optimized"), Stat(label="Diamond's aim", value="0.6 ms"),
           Stat(label="Silver's aim and floor", value="3.6 ms"), Stat(label="Bronze's aim and floor", value="7.2 ms"),
           Stat(label="Longest pause", value="about 5 times the held-back rank's aim"), Stat(label="Health check", value="every 30 minutes")],
)
