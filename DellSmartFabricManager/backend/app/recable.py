"""A recabling plan from the mismatch table (DCI-159). Pure.

The manager reads, for every leaf port, the spine port its cable reaches, and
refuses to push until every link matches the blueprint. It names the fault;
it does not say which cable to move first. In a rack the order matters: a
cable end in a technician's hand is a dark port, and a leaf with every port
dark is a rack cut off from the fabric.

The theory is the cycle decomposition of a permutation. A cable is named by
its spine end, which does not move; only leaf ends move. If the cable seen at
leaf port ``p`` is the one the blueprint puts at port ``q``, draw ``p -> q``
("the cable at p belongs at q"). Every port has at most one cable and every
cable belongs at most at one port, so the edges form disjoint

* **cycles**: cables swapped among themselves (the trace's fault is one
  2-cycle, ``l3-s2 <-> l4-s1``), and
* **chains**: a run that ends at an empty port, or at a cable the blueprint
  puts nowhere (it reaches the wrong spine port; a leaf-end move cannot fix
  it, so the plan marks it "needs a cable" instead of inventing one).

**The procedure, stated because it is one of several.** For a cycle
``p0 -> p1 -> ... -> p(L-1) -> p0``: unplug ``p0``'s cable and hold it; then
for each next port, unplug its cable and plug the held one in; finally plug
the last held cable into ``p0``. Every misplaced end moves once (``L``
moves), at most two ends are out at a time, and the start port is dark for
the whole cycle. Counted as swaps a cycle is ``L - 1``, so ``n`` misplaced
ends in ``c`` cycles need ``n - c`` swaps. A chain is worked from its open
end so every plug lands in an empty port. Technicians also swap by pulling
both ends of a pair at once; that procedure has other exposure and is not
modelled.

**The start port is a choice.** For each cycle every start is tried (``L``
is at most the number of leaf ports) and ranked by the most leaves left with
no uplink at any moment, then by the number of (action, leaf) pairs where a
leaf reaches only one spine. Ties go to the first port in blueprint order.
Whether a leaf goes dark depends only on the cycle itself (every port outside
the cycle stays plugged), so choosing per cycle is choosing for the plan.

Everything here reads the manager's *reading* (``obs_*``), never the
``cabled_*`` truth the manager cannot see.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import RecableMove, RecableStart, RecablingPlan

Cable = tuple[str, str]  # (spine, spine port): the end that does not move

PROCEDURE = (
    "Hold one end: unplug the start port's cable and hold it, then at each next "
    "port unplug its cable and plug the held one in; the last cable goes into "
    "the start port. Chains run from their open end, so every plug lands in an "
    "empty port. One procedure of several; the exposure shown is this one's."
)

NEEDS_A_CABLE = "needs a cable"


@dataclass(frozen=True)
class Cabling:
    """What the manager knows: where each leaf port's cable should go, where
    its last reading says it goes (None: nothing seen on the port), and which
    leaf each port is on. Ports the blueprint leaves unused have no entry in
    ``blueprint``."""

    blueprint: dict[str, Cable]
    seen: dict[str, Cable | None]
    leaf: dict[str, str]


def from_links(links: list) -> Cabling:
    """The manager's view from the trace's links (dicts or ``LinkState``)."""
    def get(link, key, model_key):
        return link[key] if isinstance(link, dict) else getattr(link, model_key)

    blueprint, seen, leaf = {}, {}, {}
    for link in links:
        port = get(link, "id", "id")
        blueprint[port] = (get(link, "bp_spine", "blueprint_spine"), get(link, "bp_port", "blueprint_port"))
        spine = get(link, "obs_spine", "observed_spine")
        seen[port] = None if spine is None else (spine, get(link, "obs_port", "observed_port"))
        leaf[port] = get(link, "leaf", "leaf")
    return Cabling(blueprint, seen, leaf)


def cable_name(cable: Cable) -> str:
    return f"{cable[0]} {cable[1]}"


def misplacement(c: Cabling) -> dict[str, str | None]:
    """``p -> q`` for every port whose cable is not the blueprint's: ``q`` is
    the port the cable belongs at, None if the blueprint puts it nowhere."""
    home = {cable: port for port, cable in c.blueprint.items()}
    out: dict[str, str | None] = {}
    for port, cable in c.seen.items():
        if cable is None or c.blueprint.get(port) == cable:
            continue
        out[port] = home.get(cable)
    return out


def decompose(m: dict[str, str | None]) -> tuple[list[list[str]], list[list[str]]]:
    """Cycles and chains, each as its ports in edge order. A chain's last
    element is the open end it runs into: an empty port, or None for a cable
    that belongs nowhere. Ordered by length, then by first port."""
    order = {p: i for i, p in enumerate(sorted(m))}
    targets = {q for q in m.values() if q is not None}
    chains: list[list[str]] = []
    seen: set[str] = set()
    for head in sorted(p for p in m if p not in targets):
        chain = [head]
        seen.add(head)
        nxt = m[head]
        while nxt is not None and nxt in m:
            chain.append(nxt)
            seen.add(nxt)
            nxt = m[nxt]
        chain.append(nxt)  # an empty port, or None
        chains.append(chain)
    cycles: list[list[str]] = []
    for start in sorted(m):
        if start in seen:
            continue
        cycle, p = [], start
        while p not in seen:
            seen.add(p)
            cycle.append(p)
            p = m[p]
        cycles.append(cycle)
    cycles.sort(key=lambda cy: (len(cy), order[cy[0]]))
    chains.sort(key=lambda ch: (len(ch), ch[0]))
    return cycles, chains


# --- carrying out the plan on a model of the ports -----------------------------


class _Rack:
    """Which cable is plugged into each leaf port right now, with a running
    count of plugged cables per (leaf, spine) so exposure is cheap."""

    def __init__(self, c: Cabling):
        self.c = c
        self.plugged: dict[str, Cable | None] = dict(c.seen)
        self.held: list[Cable] = []
        self.leaves = sorted(set(c.leaf.values()))
        self.count: dict[str, dict[str, int]] = {leaf: {} for leaf in self.leaves}
        for port, cable in self.plugged.items():
            if cable is not None:
                self._add(port, cable, 1)

    def _add(self, port: str, cable: Cable, delta: int) -> None:
        row = self.count[self.c.leaf[port]]
        n = row.get(cable[0], 0) + delta
        if n:
            row[cable[0]] = n
        else:
            del row[cable[0]]

    def exposure(self) -> tuple[list[str], list[str]]:
        dark = [leaf for leaf in self.leaves if not self.count[leaf]]
        one = [leaf for leaf in self.leaves if len(self.count[leaf]) == 1]
        return dark, one

    def act(self, action: str, port: str, note: str | None = None) -> "_Move":
        if action in ("unplug", "remove"):
            cable = self.plugged[port]
            assert cable is not None, f"nothing to unplug at {port}"
            self.plugged[port] = None
            self._add(port, cable, -1)
            if action == "unplug":
                self.held.append(cable)
        else:
            assert self.plugged[port] is None, f"{port} is not empty"
            cable = self.held.pop(0)
            self.plugged[port] = cable
            self._add(port, cable, 1)
        dark, one = self.exposure()
        return _Move(action, port, cable, note, len(self.held), dark, one)


@dataclass
class _Move:
    action: str
    port: str
    cable: Cable
    note: str | None
    ends_out: int
    dark: list[str]
    one: list[str]

    def model(self, c: Cabling) -> RecableMove:
        return RecableMove(
            action=self.action, port=self.port, leaf=c.leaf[self.port],
            cable=cable_name(self.cable), note=self.note, ends_out=self.ends_out,
            leaves_with_no_uplink=self.dark, leaves_one_spine_from_isolation=self.one,
        )


def _run_cycle(rack: _Rack, cycle: list[str]) -> list[_Move]:
    moves = [rack.act("unplug", cycle[0])]
    for port in cycle[1:]:
        moves.append(rack.act("unplug", port))
        moves.append(rack.act("plug", port))
    moves.append(rack.act("plug", cycle[0]))
    return moves


def _run_chain(rack: _Rack, chain: list[str]) -> list[_Move]:
    *ports, end = chain
    moves: list[_Move] = []
    if end is None:
        # The last cable reaches no blueprint port: take it out.
        moves.append(rack.act("remove", ports[-1], NEEDS_A_CABLE))
        end = ports[-1]
        ports = ports[:-1]
    for port in reversed(ports):
        moves.append(rack.act("unplug", port))
        moves.append(rack.act("plug", end))
        end = port
    if ports and rack.c.blueprint.get(ports[0]) is not None:
        # The chain's head is left empty and its own cable is not on any leaf.
        moves[-2].note = NEEDS_A_CABLE
    return moves


def _rotate(cycle: list[str], start: str) -> list[str]:
    i = cycle.index(start)
    return cycle[i:] + cycle[:i]


def _score(moves: list[_Move]) -> tuple[int, int]:
    return (
        max((len(m.dark) for m in moves), default=0),
        sum(len(m.one) for m in moves),
    )


def _copy(rack: _Rack) -> _Rack:
    other = _Rack.__new__(_Rack)
    other.c, other.leaves = rack.c, rack.leaves
    other.plugged = dict(rack.plugged)
    other.held = list(rack.held)
    other.count = {leaf: dict(row) for leaf, row in rack.count.items()}
    return other


@dataclass
class RawPlan:
    """The plan before it is dressed as wire models (the exhaustive test
    runs 40,320 of these)."""

    misplaced: int
    cycles: list[list[str]]
    chains: list[list[str | None]]
    starts: list[tuple[list[str], str, tuple[int, int], list[str]]]
    moves: list[_Move]


def plan_raw(c: Cabling) -> RawPlan:
    m = misplacement(c)
    cycles, chains = decompose(m)
    rack = _Rack(c)
    moves: list[_Move] = []
    starts = []
    ordered_cycles = []
    for cycle in cycles:
        tried = []
        for start in sorted(cycle):
            rotated = _rotate(cycle, start)
            tried.append((_score(_run_cycle(_copy(rack), rotated)), start, rotated))
        best_score, best_start, best = min(tried, key=lambda t: (t[0], t[1]))
        starts.append((best, best_start, best_score, [s for score, s, _ in tried if score[0] > 0]))
        ordered_cycles.append(best)
        moves.extend(_run_cycle(rack, best))
    for chain in chains:
        moves.extend(_run_chain(rack, chain))
    return RawPlan(len(m), ordered_cycles, chains, starts, moves)


def plan(c: Cabling) -> RecablingPlan:
    raw = plan_raw(c)
    return RecablingPlan(
        misplaced_ends=raw.misplaced,
        cycles=raw.cycles,
        chains=[[p if p is not None else "(nowhere)" for p in ch] for ch in raw.chains],
        cable_moves=sum(1 for mv in raw.moves if mv.action in ("plug", "remove")),
        swaps=raw.misplaced - len(raw.cycles),
        starts=[
            RecableStart(
                cycle=cycle, start=start,
                worst_dark_leaves=score[0], one_spine_actions=score[1],
                avoids_dark_leaf=score[0] == 0, starts_that_darken_a_leaf=darkening,
            )
            for cycle, start, score, darkening in raw.starts
        ],
        moves=[mv.model(c) for mv in raw.moves],
        procedure=PROCEDURE,
    )


def plan_from_links(links: list) -> RecablingPlan:
    return plan(from_links(links))


def apply(c: Cabling, p: "RecablingPlan | RawPlan") -> dict[str, Cable | None]:
    """Replay a plan's actions on the reading; returns what each port holds
    at the end. For tests: every plug must land in an empty port."""
    rack = _Rack(c)
    for mv in p.moves:
        rack.act(mv.action, mv.port, mv.note)
    return rack.plugged
