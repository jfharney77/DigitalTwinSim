"""Availability of one edge site and the fleet (DCI-210). Pure.

A site is one node, two nodes, or two nodes with a witness. Each node fails at
rate 1/MTBF and is repaired in a mean time R (a visit, since nobody is on
site). The witness is reached over the WAN and is up a fraction ``a_w`` of the
time. The two-node-with-witness site is a six-state continuous-time Markov
chain over (nodes up: 2, 1, 0) x (witness reachable or not), solved exactly.
It is down when both nodes are down, or when one is down and the witness is
unreachable.

What Dell states and what the twin assumes, read 2026-12-12:

* NativeEdge 4.2 Administration Guide, "Clustering constraints": "2-node
  clusters require a deployed software-based quorum witness" and "Only one
  endpoint failure is permitted."
* Dell InfoHub, "Best practices for virtualization and clustering of Dell
  Distributed Private Cloud endpoints": an external witness preserves
  availability and prevents split-brain; one per cluster; it can be deployed
  on a Distributed Private Cloud endpoint, brownfield or vCenter environment,
  tolerates up to 200 ms of latency, and if it fails the cluster keeps running
  applications.
* Dell KB 000457924: manual installation of the witness node.

None of the three gives a vote count. **"2 of 3 votes" is this twin's
assumption**, the usual rule for two-node clusters. The two-node site without
a witness applies the same majority rule to two votes; Dell requires a
witness, so that configuration is a comparison, not a supported product.

MTBF, repair time, witness availability and outage length are estimates.
Sites are independent: a central witness shared by many sites would make WAN
outages correlated, which is not modelled.

https://www.dell.com/support/manuals/en-us/native-edge-or-solutions/nativeedge-admin-guide-4-2/clustering-constraints
https://www.dell.com/en-us/infohub/articles/best-practices-for-virtualization-and-clustering-of-dell-distributed-private-cloud-endpoints-white-paper
https://www.dell.com/support/kbdoc/en-us/000457924/dell-nativeedge-manual-witness-node-installation
"""

from __future__ import annotations

from .leveling import L
from .models import Availability, AvailabilityCase, AvailabilityLever, SourceLink

HOURS_PER_YEAR = 8760.0

#: Estimates, not Dell figures.
MTBF_HOURS = 100_000.0
REPAIR_HOURS = 72.0
WITNESS_AVAILABILITY = 0.999
WITNESS_OUTAGE_HOURS = 4.0
#: The twin's own fleet size.
SITES = 400

#: (nodes up, witness reachable)
STATES = ((2, True), (1, True), (0, True), (2, False), (1, False), (0, False))


def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(b)
    m = [row + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(n):
            if r != col and m[r][col]:
                f = m[r][col] / m[col][col]
                m[r] = [x - f * y for x, y in zip(m[r], m[col])]
    return [m[i][n] / m[i][i] for i in range(n)]


def site_chain(
    mtbf_h: float, repair_h: float, witness_avail: float, witness_mttr_h: float
) -> dict[tuple[int, bool], float]:
    """Steady state of the six-state chain."""
    lam, mu = 1.0 / mtbf_h, 1.0 / repair_h
    w_mu = 1.0 / witness_mttr_h
    w_lam = w_mu * (1.0 - witness_avail) / witness_avail
    index = {s: i for i, s in enumerate(STATES)}
    q = [[0.0] * 6 for _ in range(6)]

    def move(frm: tuple[int, bool], to: tuple[int, bool], rate: float) -> None:
        i, j = index[frm], index[to]
        q[i][j] += rate
        q[i][i] -= rate

    for w in (True, False):
        move((2, w), (1, w), 2 * lam)
        move((1, w), (0, w), lam)
        move((1, w), (2, w), mu)
        move((0, w), (1, w), 2 * mu)
    for n in (0, 1, 2):
        move((n, True), (n, False), w_lam)
        move((n, False), (n, True), w_mu)
    # pi Q = 0, with one balance equation replaced by sum(pi) = 1.
    a = [[q[i][j] for i in range(6)] for j in range(6)]
    a[5] = [1.0] * 6
    pi = _solve(a, [0.0] * 5 + [1.0])
    return dict(zip(STATES, pi))


def down_by_cause(pi: dict[tuple[int, bool], float]) -> tuple[float, float]:
    """(both nodes down, one node down and the witness unreachable)."""
    return pi[(0, True)] + pi[(0, False)], pi[(1, False)]


def first_order(mtbf_h: float, repair_h: float, witness_avail: float) -> float:
    u = repair_h / mtbf_h
    return u * u + 2 * u * (1 - witness_avail)


def one_node_down(mtbf_h: float, repair_h: float) -> float:
    return repair_h / (mtbf_h + repair_h)


def two_nodes_no_witness_down(mtbf_h: float, repair_h: float) -> float:
    """Two votes, strict majority: either node down stops the site."""
    return 1 - (1 - one_node_down(mtbf_h, repair_h)) ** 2


def site_hours(down: float, sites: int) -> float:
    """Site-hours of downtime a year across the fleet."""
    return down * HOURS_PER_YEAR * sites


def _with_witness(mtbf_h, repair_h, avail, mttr_h) -> tuple[float, float, float]:
    both, lone = down_by_cause(site_chain(mtbf_h, repair_h, avail, mttr_h))
    return both + lone, both, lone


def levers(
    mtbf_h: float, repair_h: float, avail: float, mttr_h: float, sites: int
) -> list[AvailabilityLever]:
    cases = (
        ("base", "As set", mtbf_h, repair_h, avail),
        ("link", "Witness unreachable a tenth as often", mtbf_h, repair_h, 1 - (1 - avail) / 10),
        ("repair-half", "Repair twice as fast", mtbf_h, repair_h / 2, avail),
        ("repair-third", "Repair three times as fast", mtbf_h, repair_h / 3, avail),
        ("mtbf-half", "Nodes fail twice as often", mtbf_h / 2, repair_h, avail),
    )
    out = []
    for case_id, label, m, r, a in cases:
        down = _with_witness(m, r, a, mttr_h)[0]
        out.append(
            AvailabilityLever(
                id=case_id,
                label=label,
                mtbf_hours=m,
                repair_hours=round(r, 2),
                witness_availability=round(a, 7),
                site_hours=site_hours(down, sites),
            )
        )
    return out


QUORUM_RULE = L(
    standard=(
        "A site with two nodes and a witness has three votes and needs two. "
        "Dell requires the witness for a two-node cluster and permits one "
        "endpoint failure; its pages do not state a vote count, so 2 of 3 is "
        "this twin's assumption."
    ),
    novice=(
        "Two servers cannot settle a disagreement between themselves, so a "
        "third, very small machine called a witness gets a say. The site keeps "
        "working while any two of the three can talk. Dell says a two-server "
        "cluster needs a witness. It does not say how the votes are counted, "
        "so the two-out-of-three rule used here is the twin's own assumption."
    ),
    expert="Assumed 2-of-3 majority; Dell mandates the witness, states no vote count.",
)

USE_CASE_NOTE = L(
    standard=(
        "Across 400 sites with nobody on them, a second node with a witness "
        "removes nearly all the downtime a single node would have. At the "
        "starting estimates, most of what remains is a node failing while "
        "the witness cannot be reached, "
        "so the witness's network link matters as much as the hardware. Where "
        "the witness runs matters too: one machine hosting many witnesses "
        "would let a single outage hit many sites at once. This estimate "
        "treats every site as independent."
    ),
    novice=(
        "There are 400 sites and no IT person at any of them. With one server, "
        "a broken server means the site is down until someone drives there. "
        "With two servers and a witness, the other server carries on. With the "
        "starting guesses, what is left over is mostly bad luck of one kind: a server breaks while the "
        "site also cannot reach its witness over the network. So the network "
        "line to the witness is worth looking after. If many sites shared one "
        "witness machine, one fault could affect them all, which this estimate "
        "does not count."
    ),
    expert=(
        "At the starting estimates the residual is dominated by node-down and "
        "witness-unreachable overlap. "
        "Independent sites; a shared witness host would correlate them."
    ),
)

VISITS_NOTE = L(
    standard=(
        "A second node does not remove visits, it doubles them: two nodes per "
        "site fail twice as often as one. While a node waits for its visit, the "
        "witness link is all that stands between that site and an outage."
    ),
    novice=(
        "Two servers break twice as often as one, so somebody still has to "
        "make repair trips, about twice as many. The difference is that the "
        "site keeps working while it waits, as long as it can reach its "
        "witness."
    ),
    expert="Visits scale with node count; exposed hours depend on the witness link.",
)

SOURCES = [
    SourceLink(
        label="Dell NativeEdge 4.2 Administration Guide: clustering constraints",
        url="https://www.dell.com/support/manuals/en-us/native-edge-or-solutions/nativeedge-admin-guide-4-2/clustering-constraints",
    ),
    SourceLink(
        label="Dell InfoHub: virtualization and clustering best practices (quorum witness)",
        url="https://www.dell.com/en-us/infohub/articles/best-practices-for-virtualization-and-clustering-of-dell-distributed-private-cloud-endpoints-white-paper",
    ),
    SourceLink(
        label="Dell KB 000457924: manual witness node installation",
        url="https://www.dell.com/support/kbdoc/en-us/000457924/dell-nativeedge-manual-witness-node-installation",
    ),
]


def build(
    *,
    mtbf_h: float = MTBF_HOURS,
    repair_h: float = REPAIR_HOURS,
    witness_avail: float = WITNESS_AVAILABILITY,
    witness_mttr_h: float = WITNESS_OUTAGE_HOURS,
    sites: int = SITES,
) -> Availability:
    down, both, lone = _with_witness(mtbf_h, repair_h, witness_avail, witness_mttr_h)
    pi = site_chain(mtbf_h, repair_h, witness_avail, witness_mttr_h)

    def case(case_id: str, label: str, d: float) -> AvailabilityCase:
        return AvailabilityCase(
            id=case_id,
            label=label,
            down_fraction=d,
            hours_per_site=round(d * HOURS_PER_YEAR, 4),
            site_hours=site_hours(d, sites),
        )

    one_node_up = pi[(1, True)] + pi[(1, False)]
    return Availability(
        mtbf_hours=mtbf_h,
        repair_hours=repair_h,
        witness_availability=witness_avail,
        witness_outage_hours=witness_mttr_h,
        sites=sites,
        cases=[
            case("one-node", "One node", one_node_down(mtbf_h, repair_h)),
            case(
                "two-no-witness",
                "Two nodes, no witness",
                two_nodes_no_witness_down(mtbf_h, repair_h),
            ),
            case("two-witness", "Two nodes and a witness", down),
        ],
        causes=[
            case("both-down", "Both nodes down", both),
            case("witness-unreachable", "One node down, witness unreachable", lone),
        ],
        first_order_down=first_order(mtbf_h, repair_h, witness_avail),
        repair_visits_per_year=round(2 * sites * HOURS_PER_YEAR / mtbf_h, 1),
        exposed_site_hours=round(site_hours(one_node_up, sites), 0),
        levers=levers(mtbf_h, repair_h, witness_avail, witness_mttr_h, sites),
        quorum_rule=QUORUM_RULE,
        visits_note=VISITS_NOTE,
        use_case_note=USE_CASE_NOTE,
        sources=SOURCES,
    )
