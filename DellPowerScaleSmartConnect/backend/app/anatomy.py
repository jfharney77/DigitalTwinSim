"""600 callers above, four nodes with their addresses below them, and one store of files under all four."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, NODES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_NODE = dict(
    novice="One of the four boxes that hand out files. All four can reach every file.",
    standard="One PowerScale node. It serves the whole store, like the other three.",
    expert="OneFS node, full namespace.")
_DOORS = dict(
    novice="The addresses at which this node can be reached, like the numbers on its doors. A blue square is its own. A yellow one has come from a node that failed.",
    standard="The network addresses this node answers to. Blue ones are its own, yellow ones have moved here from a failed node.",
    expert="Pool addresses on this node: own blue, failed over yellow.")
_LOAD = dict(
    novice="How many computers this node is serving. Green is an ordinary day, yellow is more than that, and orange is twice as many.",
    standard="Callers on this node. The bar is full at 300, which is twice the ordinary load.",
    expert="Client count, bar full at 2 × steady state.")

_X = [2 + 25 * i for i in range(NODES)]
REGIONS = [
    _r("name", "dns", "SmartConnect", (2, 2, 46, 9), dict(
        novice="The part of the store that answers when a computer asks where it lives. It gives each one a different address.",
        standard="SmartConnect: the cluster's own name server. It picks an address for each caller, in turn unless told otherwise.",
        expert="SmartConnect service IP and delegated DNS zone.")),
    _r("pool", "pool", "Addresses in all", (52, 2, 21, 9), dict(
        novice="How many addresses there are to give out. It doesn't change when a node fails. They only move.",
        standard="The pool of addresses. Its size stays the same when a node fails.",
        expert="IP pool size.")),
    _r("cut-off", "ledger", "Windows writers cut off", (77, 2, 21, 9), dict(
        novice="A count drawn for this page, not a part. It is the number of people who were writing to a file from Windows at the moment when their address moved.",
        standard="Drawn here, not a part: Windows sessions that broke during a write in this step.",
        expert="SMB writers reset by this step's address moves.")),
    _r("callers", "client", "Computers that want files, 10 to a square", (2, 15.5, 96, 9), dict(
        novice="All the computers that use the store. Each square stands for ten. The ones that just had to change to another node are yellow.",
        standard="The 600 callers, ten to a square. Yellow ones have just been moved to another node.",
        expert="600 clients, 10 per cell; moved ones yellow."), grid=[60, 1]),
    *[_r(f"node-{i + 1}", "node", f"Node {i + 1}", (_X[i], 30, 21, 21.5), _NODE) for i in range(NODES)],
    *[_r(f"doors-{i + 1}", "ports", "Its addresses", (_X[i] + 1.2, 33.2, 18.6, 9), _DOORS, grid=[6, 1], parent=f"node-{i + 1}") for i in range(NODES)],
    *[_r(f"load-{i + 1}", "ledger", "Callers", (_X[i] + 1.2, 43.4, 18.6, 7), _LOAD, gauge="right", parent=f"node-{i + 1}") for i in range(NODES)],
    _r("store", "files", "One store of files, open to every node", (2, 54, 96, 4), dict(
        novice="The files themselves. They are spread over all the nodes, and each node can reach every one of them.",
        standard="The one file system that all nodes share. This is why a caller can be moved without losing any files.",
        expert="OneFS single namespace.")),
]

ANATOMY = IdeaAnatomy(
    id="smartconnect", name="PowerScale SmartConnect", tagline="The part of a file store that decides which node each computer talks to",
    height=60, left_caption="Callers above, files below", right_caption="Four nodes side by side",
    kind_labels={"dns": "SmartConnect", "pool": "a number of addresses", "ledger": "a count, not a part", "client": "callers", "node": "nodes", "ports": "addresses", "files": "the files"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A big store for files is made of several boxes, and people should not have to know which one to ask. So there is one name for all of them, and a doorman, SmartConnect, who sends each caller to a "
               "different box. The clever part shows when a box fails. Its address moves to another box and all its callers follow. If each box has only one address, the whole crowd arrives in one place. If each "
               "has three, the crowd breaks into three small groups that go to three places. The extra addresses are of no use on any other day.",
        plain="SmartConnect gives one name to a store made of four nodes and sends each caller to a different one. When a node fails, its addresses move to the others and the callers follow. With one address "
              "for each node they all land on one neighbour. With three they split up.",
        standard="SmartConnect is the name server inside a PowerScale cluster. It answers each caller with the address of a different node, and it moves a failed node's addresses to the living ones. In "
                 "Dell's example, four nodes with one address each leave one node with 300 callers after a failure. With three each, every node has 200. The moves have a price: they break Windows "
                 "sessions, so shares that are written to from Windows want fixed addresses.",
        technical="Delegated DNS with round robin, connection, throughput or CPU policies. Dynamic pools fail addresses over. N × (N − 1) addresses split a failed node's clients evenly over the N − 1 survivors.",
        expert="SmartConnect dynamic pool sizing: 4 addresses give 300/150/150 on failover, 12 give 200/200/200."),
    stats=[Stat(label="Kind of product", value="a part of PowerScale's software, OneFS"), Stat(label="In this story", value="4 nodes, 600 callers"), Stat(label="Addresses in Dell's example", value="4 × 3 = 12"),
           Stat(label="How callers are shared out", value="in turn, by default"), Stat(label="Other ways", value="by connections, traffic or processor use"), Stat(label="Windows writing", value="wants fixed addresses")],
)
