"""Pure lane-budget engine for the Dell PowerEdge R670.

``simulate()`` returns the deterministic trace of one R670 order: chassis,
riser configuration and processors, the lane map that follows, and a remote
read that shows where the bytes go. Same purity rule as every twin in this
repo: no FastAPI, no IO, no timers, no randomness.

The one idea is **the PCIe lane budget**: every NVMe drive, riser slot and
OCP card is wired to one processor's lanes. That decides whether an order
fits, and which bytes of a remote read must cross between the processors.

Sourced (Dell's R670 product pages, read 2026-12-10): 1U, two Xeon 6
processors; front E3.S chassis with up to 8, 16 or 20 drives and an option
of 2 rear E3.S Gen5 drives; Riser Config 5, "Rear 2x16 FH Slots (Gen5),
1x8/x16 OCP"; Riser Config 6, "Rear 2x16 LP Slots (Gen5), 1x16 OCP, 1x8/x16
OCP". Intel's ark pages: the 6787P and the 6780E each have 88 PCIe 5.0
lanes and scale to two sockets.

Third-party, labelled so: which processor each riser slot and OCP slot
rides, from a reseller's copy of Dell's riser table (search excerpt) and an
OCR copy of Dell's manual on ManualsLib. Dell numbers the processors 0 and 1.

Not published in anything read, and so the twin's assumptions, labelled in
the UI: four lanes per drive (Dell's R470 page lists both x2 and x4 E3.S
options for its sibling, so x4 is a choice, not a fact); which processor
each drive bay rides (the twin splits them evenly, ``socket=None`` keeps the
unpublished fact visible); no PCIe switch on the backplane; the network
card's line rate.

How data is placed against the cards is the reader's variable, not a
property of the hardware (``PLACEMENTS``): a second card stops the crossing
only if each card serves the drives on its own processor.

The arithmetic: a PCIe 5.0 lane runs 32 GT/s with 128b/130b encoding, so
x4 carries 32 x 4 x 128/130 / 8 = 15.75 GB/s each way.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import Device, LaneState, Placement, SocketLoad

# --- Published figures ---------------------------------------------------------
#: Intel ark, Xeon 6 6787P and 6780E: "Max # of PCI Express Lanes 88".
LANES_PER_SOCKET = 88
SOCKETS = 2
#: Dell product page: up to 20 front E3.S and 2 rear E3.S drives.
FRONT_BAYS = 20
REAR_BAYS = 2
#: Dell product page: the riser configurations' slot widths.
SLOT_LANES = 16
OCP_LANES = 16          # "1x8/x16 OCP": the twin fits it at x16

# --- PCIe 5.0 arithmetic ---------------------------------------------------------
GT_PER_LANE = 32.0
ENCODING = 128 / 130


def link_gbps(lanes: int) -> float:
    """One direction of a PCIe 5.0 link, GB/s: 32 GT/s x lanes x 128/130 / 8."""
    return GT_PER_LANE * lanes * ENCODING / 8


# --- The twin's assumptions ------------------------------------------------------
DRIVE_LANES = 4                  # unpublished for the R670: assumed
NIC_GBPS = 50.0                  # one 2 x 200 GbE OCP card, illustrative: 400 Gb/s / 8


#: Where a remote read's data sits relative to the network cards.
#: striped: every read touches every drive and requests land on any card.
#: aligned: each card serves only the drives on its own processor.
#: local: the data is kept on the processor of the one card there is.
PLACEMENTS: tuple[Placement, ...] = ("striped", "aligned", "local")


class Riser(NamedTuple):
    id: str
    name: str
    #: (region id, label, lanes, socket) for every slot it adds. Sockets are
    #: third-party (see the module docstring).
    slots: tuple[tuple[str, str, int, int, str], ...]


RISERS: dict[str, Riser] = {
    "rc5": Riser(
        "rc5",
        "Riser Config 5: 2 x16 full-height Gen5 + 1 x8/x16 OCP",
        (
            ("slot-1", "Slot 1, x16 FH", SLOT_LANES, 1, "slot"),
            ("slot-4", "Slot 4, x16 FH", SLOT_LANES, 0, "slot"),
            ("ocp-a", "OCP A, x8/x16", OCP_LANES, 0, "ocp"),
        ),
    ),
    "rc6": Riser(
        "rc6",
        "Riser Config 6: 2 x16 low-profile Gen5 + 1 x16 OCP + 1 x8/x16 OCP",
        (
            ("slot-1", "Slot 1, x16 LP", SLOT_LANES, 1, "slot"),
            ("slot-4", "Slot 4, x16 LP", SLOT_LANES, 0, "slot"),
            ("ocp-a", "OCP A, x8/x16", OCP_LANES, 0, "ocp"),
            ("ocp-b", "OCP B, x16", OCP_LANES, 1, "ocp"),
        ),
    ),
}


def bay_id(n: int) -> str:
    return f"bay-{n:02d}"


def rear_bay_id(n: int) -> str:
    return f"rear-bay-{n}"


def drive_ids(front: int = FRONT_BAYS, rear: int = REAR_BAYS) -> list[str]:
    return [bay_id(n) for n in range(1, front + 1)] + [rear_bay_id(n) for n in range(1, rear + 1)]


def _assumed_drive_socket(index: int, count: int) -> int:
    """The twin's placement: the first half of the drives on processor 0,
    the second half on processor 1. Dell publishes none."""
    return 0 if index < count // 2 else 1


def devices(front: int, rear: int, riser: str) -> list[Device]:
    """Every PCIe endpoint position of an order, with its lanes and socket."""
    ids = drive_ids(front, rear)
    out = [
        Device(
            id=d, kind="nvme", label=d.replace("-", " ").title(), lanes=DRIVE_LANES,
            socket=None, socket_basis="unpublished", lanes_basis="unpublished",
            assumed_socket=_assumed_drive_socket(i, len(ids)),
        )
        for i, d in enumerate(ids)
    ]
    for rid, label, lanes, socket, kind in RISERS[riser].slots:
        out.append(
            Device(
                id=rid, kind=kind, label=label, lanes=lanes, socket=socket,  # type: ignore[arg-type]
                socket_basis="third-party", lanes_basis="sourced", assumed_socket=socket,
            )
        )
    return out


def loads(devs: list[Device], sockets: int) -> list[SocketLoad]:
    """Lane demand against supply per fitted processor. ``demand_known``
    counts only devices whose processor is published; ``demand`` adds the
    drives on the twin's placement."""
    out = []
    for s in range(sockets):
        known = sum(d.lanes for d in devs if d.socket == s)
        demand = sum(d.lanes for d in devs if d.assumed_socket == s)
        out.append(SocketLoad(socket=s, supply=LANES_PER_SOCKET, demand_known=known,
                              demand=demand, spare=LANES_PER_SOCKET - demand))
    return out


def buildable(devs: list[Device], sockets: int) -> bool:
    """Every fitted processor carries no more lanes than it has, and no
    device rides a processor that is not fitted."""
    if sockets == 0:
        return False
    if any(d.assumed_socket >= sockets for d in devs):
        return False
    return all(l.demand <= l.supply for l in loads(devs, sockets))


class Flow(NamedTuple):
    drive_ceiling: float
    network_ceiling: float
    served: float
    cross: float
    cross_percent: float
    ratio: float
    idle: tuple[str, ...] = ()   # drives that take no part in the read


def flow(devs: list[Device], nic_sockets: tuple[int, ...], placement: Placement = "striped") -> Flow:
    """A remote read through the network cards, one entry of ``nic_sockets``
    per card, served at no more than the cards' line rate and the drives'
    link ceiling.

    Crossing = served x sum over cards (the card's share of requests x the
    share of a request's drives that sit on the other processor).

    ``striped`` spreads every read over all drives and hands requests to the
    cards evenly, so the sum is one half with drives split evenly, whether
    there is one card or one per processor. ``aligned`` lets each card serve
    only its own processor's drives, and ``local`` keeps the data beside the
    only card: both make the sum zero, and drives on a processor with no card
    take no part. ``local`` is refused with more than one card."""
    if placement not in PLACEMENTS:
        raise ValueError(f"unknown placement {placement!r}")
    if placement == "local" and len(nic_sockets) > 1:
        raise ValueError("local keeps the data beside the only card; this order has two")
    drives = [d for d in devs if d.kind == "nvme"]
    network = NIC_GBPS * len(nic_sockets)
    if not nic_sockets or not drives:
        return Flow(sum(link_gbps(d.lanes) for d in drives), network, 0.0, 0.0, 0.0, 0.0)
    if placement == "striped":
        serving = drives
    else:
        serving = [d for d in drives if d.assumed_socket in nic_sockets]
    drive_ceiling = sum(link_gbps(d.lanes) for d in serving)
    if placement == "striped":
        served = min(drive_ceiling, network)
        card_share = 1 / len(nic_sockets)
        crossing_share = sum(
            card_share * sum(1 for d in drives if d.assumed_socket != s) / len(drives)
            for s in nic_sockets
        )
    else:
        # Each processor's cards are fed by its own drives and no others.
        served = sum(
            min(NIC_GBPS * nic_sockets.count(s),
                sum(link_gbps(d.lanes) for d in serving if d.assumed_socket == s))
            for s in sorted(set(nic_sockets))
        )
        crossing_share = 0.0
    return Flow(drive_ceiling, network, served, served * crossing_share, 100 * crossing_share,
                drive_ceiling / network,
                tuple(d.id for d in drives if d not in serving))


def _r(x: float) -> float:
    return round(x, 2)


class Beat(NamedTuple):
    phase: str
    label: str
    description: str
    riser: str
    sockets: int
    nics: tuple[int, ...]
    run: bool
    regions: tuple[str, ...]
    cycle_cost: int = 1
    placement: Placement = "striped"


def _beats() -> list[Beat]:
    drives = tuple(drive_ids())
    return [
        Beat(
            "pick-chassis",
            "Twenty-two E3.S drives",
            L(
                novice=(
                    "We are ordering a server one rack unit tall, about 4.3 "
                    "centimetres. First choice: the front. We take Dell's "
                    "densest one, twenty slim flash drives of a shape called "
                    "E3.S across the front, plus two more at the back, 22 in "
                    "all. Every one of them talks to the processors over its "
                    "own little bundle of wires called PCIe lanes. The twin "
                    "assumes four lanes each, because Dell's documents do "
                    "not say."
                ),
                standard=(
                    "The order starts at the front: Dell's 20-bay E3.S "
                    "chassis plus the 2 rear E3.S Gen5 bays, 22 NVMe drives. "
                    "Each rides PCIe lanes to one processor. Dell does not "
                    "publish the lanes per bay; the twin assumes x4 (Dell "
                    "lists both x2 and x4 E3.S options on the sibling R470), "
                    "88 lanes in all."
                ),
                expert="20 front + 2 rear E3.S NVMe. Lanes per bay unpublished; assumed x4: 88 lanes.",
            ),
            "rc5", 0, (), False, drives,
        ),
        Beat(
            "pick-riser",
            "Riser Config 5: two x16 slots and one OCP slot",
            L(
                novice=(
                    "Next the back. Dell's standard choice gives two full "
                    "size card slots and one slot for a network card in a "
                    "standard shape called OCP. Each card slot takes sixteen "
                    "lanes. Add them up: the order now wants 136 lanes."
                ),
                standard=(
                    "Riser Config 5, Dell's default: \"Rear 2x16 FH Slots "
                    "(Gen5), 1x8/x16 OCP\". Two x16 slots and an OCP slot "
                    "fitted at x16: 48 more lanes. Demand is 22 x 4 + 2 x 16 "
                    "+ 16 = 136 lanes."
                ),
                expert="RC5: 2x16 FH + OCP x16. Demand 136 lanes.",
            ),
            "rc5", 0, (), False, ("slot-1", "slot-4", "ocp-a"),
        ),
        Beat(
            "pick-cpus",
            "Two Xeon 6 processors: 176 lanes",
            L(
                novice=(
                    "Now the processors. Each Xeon 6 brings 88 lanes, by "
                    "Intel's own figures, so two bring 176. The order wants "
                    "136, so there is room. But lanes cannot be pooled: each "
                    "device is wired to one processor, and that processor "
                    "has to have the lanes for it."
                ),
                standard=(
                    "Two Xeon 6 processors. Intel's ark lists 88 PCIe 5.0 "
                    "lanes for both the 6787P and the 6780E, so supply is "
                    "176 against a demand of 136. Lanes are not a pool: "
                    "every device is wired to one processor."
                ),
                expert="2 x 88 = 176 Gen5 lanes vs 136 demand. Lanes are per socket, not pooled.",
            ),
            "rc5", 2, (), False, ("cpu-0", "cpu-1"),
        ),
        Beat(
            "map-lanes",
            "Each device on one processor",
            L(
                novice=(
                    "Here is the wiring. A seller's copy of Dell's table says "
                    "card slot 4 and the network slot are wired to processor "
                    "0 and card slot 1 to processor 1. Dell's own pages could "
                    "not be read, so that is labelled as a third party's. For "
                    "the drives nobody says, so the twin puts half on each "
                    "processor and draws them in a different shade."
                ),
                standard=(
                    "The lane map. Slot 4 and the OCP slot ride processor 0 "
                    "and slot 1 processor 1, per a reseller's copy of Dell's "
                    "riser table (third-party; Dell's manual pages did not "
                    "load). Which processor each drive bay rides is not "
                    "published: the twin splits them 11 and 11, labelled as "
                    "its own placement."
                ),
                expert="Slot 4 + OCP A -> CPU0, slot 1 -> CPU1 (third-party). Bays: unpublished; twin splits 11/11.",
            ),
            "rc5", 2, (), False, ("cpu-0", "cpu-1", "slot-1", "slot-4", "ocp-a") + drives,
        ),
        Beat(
            "verdict",
            "It fits: 76 and 60 of 88 lanes",
            L(
                novice=(
                    "Does it fit? Processor 0 carries 44 lanes of drives, 16 "
                    "for slot 4 and 16 for the network slot: 76 of its 88. "
                    "Processor 1 carries 44 of drives and 16 for slot 1: 60. "
                    "Both fit, so the order can be built, on the twin's "
                    "placement of the drives."
                ),
                standard=(
                    "Verdict: buildable. Processor 0: 44 drive lanes + slot 4 "
                    "+ OCP A = 76 of 88. Processor 1: 44 + slot 1 = 60 of 88. "
                    "The drive half of each sum rests on the twin's "
                    "placement and x4 assumption."
                ),
                expert="CPU0 76/88, CPU1 60/88: buildable (drive share assumed).",
            ),
            "rc5", 2, (), False, ("cpu-0", "cpu-1"),
        ),
        Beat(
            "run-read",
            "Half the bytes cross between the processors",
            L(
                novice=(
                    "Now the server works as a storage node, sending data "
                    "from its drives out through its one network card. The "
                    "drives together could send at most 346.6 gigabytes a "
                    "second over their lanes. The network card, the twin's "
                    "example with two 200-gigabit ports, can send at most "
                    "50. So the network is the limit, about a seventh of what "
                    "the drives could read. And the card sits on processor "
                    "0, so every byte from the drives on processor 1 has to "
                    "cross the link between the processors first: half of "
                    "the 50, 25 gigabytes a second."
                ),
                standard=(
                    "A remote read through the one OCP card. Drive-side "
                    "ceiling: 22 x 15.754 GB/s = 346.6 GB/s. Network ceiling: "
                    "50 GB/s for an illustrative 2 x 200 GbE card. The box "
                    "serves at most 50 GB/s, about one seventh of what its "
                    "drives can read. The card rides processor 0, so the "
                    "half of the drives on processor 1 send their bytes "
                    "across UPI first: 25 GB/s, half of every served byte."
                ),
                expert=(
                    "Drive ceiling 346.6 GB/s vs NIC 50 GB/s (ratio 6.9). "
                    "NIC on CPU0, drives 11/11: 25 GB/s (50%) crosses UPI."
                ),
            ),
            "rc5", 2, (0,), True, ("ocp-a", "upi", "cpu-0", "cpu-1") + drives,
            4,
        ),
        Beat(
            "add-second-nic",
            "A second card, and each serves its own drives",
            L(
                novice=(
                    "Dell offers another back: Riser Config 6 swaps the big "
                    "card slots for low ones and adds a second network slot, "
                    "which the seller's table puts on processor 1. The second "
                    "card is only half of it. The software also has to hand "
                    "each request to the card on the same processor as the "
                    "data, so that each card sends only its own drives' data. "
                    "Arranged that way, nothing crosses, and the two cards "
                    "can send at most 100 gigabytes a second. The order now "
                    "wants 152 lanes, still under 176."
                ),
                plain=(
                    "Riser Config 6 adds a second network slot, on processor "
                    "1 by the seller's table. If the software also makes each "
                    "card send only the drives on its own processor, nothing "
                    "crosses between the processors, and the limit is 100 "
                    "gigabytes a second. Lanes asked for: 152 of 176."
                ),
                standard=(
                    "Riser Config 6: \"Rear 2x16 LP Slots (Gen5), 1x16 OCP, "
                    "1x8/x16 OCP\". The second OCP slot rides processor 1 "
                    "(third-party). Here each card serves only its own "
                    "processor's drives, which the software has to arrange: "
                    "then nothing crosses UPI and the network ceiling is 100 "
                    "GB/s. Demand rises to 152 of 176 lanes: 76 and 76."
                ),
                technical=(
                    "RC6 puts OCP B on processor 1 (third-party). With "
                    "socket-aligned placement, which the multipath stack has "
                    "to achieve by steering each request to the near port, "
                    "cross-socket traffic is 0 at a 100 GB/s ceiling. 152/176 "
                    "lanes, 76 per socket."
                ),
                expert="RC6: NIC per socket, aligned placement. 100 GB/s, 0% cross. 152/176 (76/76).",
            ),
            "rc6", 2, (0, 1), True, ("ocp-a", "ocp-b", "cpu-0", "cpu-1") + drives,
            2, "aligned",
        ),
        Beat(
            "stripe-both",
            "The same two cards, data striped: half still crosses",
            L(
                novice=(
                    "Same parts, different arrangement. Now every file is cut "
                    "into pieces spread over all 22 drives, and a request can "
                    "arrive at either network card. Whichever card gets it, "
                    "half of the pieces are on drives wired to the other "
                    "processor. So of the 100 gigabytes a second the two "
                    "cards send, 50 cross between the processors. That is "
                    "half, the same share as with one card: buying the second "
                    "card did not by itself change it."
                ),
                plain=(
                    "Same hardware, but the data is now spread over all 22 "
                    "drives and requests arrive on either card. Each card "
                    "still needs half of every request from the other "
                    "processor's drives: 50 of 100 gigabytes a second cross, "
                    "the same half as with one card."
                ),
                standard=(
                    "The same hardware with the data striped over all 22 "
                    "drives and requests arriving on either card: each card "
                    "finds half of every request on the other processor's "
                    "drives, so 50 GB/s of the 100 served cross UPI. That is "
                    "50%, as with one card. How much the UPI links can carry "
                    "is not modelled."
                ),
                technical=(
                    "Striped over 11/11 drives with requests split evenly "
                    "across OCP A and B: 0.5 x 0.5 + 0.5 x 0.5 = 0.5, so 50 "
                    "of 100 GB/s cross UPI, the same share as one NIC. UPI "
                    "capacity is not modelled."
                ),
                expert="Striped, 2 NICs: 50/100 GB/s cross (50%). UPI capacity unmodelled.",
            ),
            "rc6", 2, (0, 1), True, ("ocp-a", "ocp-b", "upi", "cpu-0", "cpu-1") + drives,
            2,
        ),
        Beat(
            "done",
            "The lane map and the data placement decide",
            L(
                novice=(
                    "So the order decides which processor each part hangs off "
                    "and whether the lanes add up. How much data crosses "
                    "between processors also depends on where the data is "
                    "kept. Spread over every drive, half crosses, with one "
                    "card or two. If each card sends only its own "
                    "processor's drives, nothing crosses, and the same is "
                    "true of one card with the data kept on its own "
                    "processor's drives, while the other drives wait. The "
                    "numbers on screen are for two cards, each sending its "
                    "own drives. The slot widths and lane counts are Dell's "
                    "and Intel's; the slot wiring is a third party's copy; "
                    "the drive wiring and the card speed are the twin's."
                ),
                plain=(
                    "The order fixes the wiring. Where the data is kept fixes "
                    "the crossing: half if it is spread over all drives, none "
                    "if each card sends only its own processor's drives. "
                    "Shown: two cards, each with its own drives. Slot widths "
                    "and lanes are Dell's and Intel's; slot wiring is a third "
                    "party's; drive wiring and card speed are the twin's."
                ),
                standard=(
                    "The order fixes the lane map; placement fixes the UPI "
                    "traffic. Striped data crosses at 50% with one card or "
                    "two; socket-aligned cards cross nothing, as does one "
                    "card with its data kept on its own socket, which leaves "
                    "the other drives idle. Shown: two aligned cards. Slot "
                    "widths and 88 lanes are Dell's and Intel's; "
                    "slot-to-processor wiring is third-party; drive lanes, "
                    "drive placement and the NIC rate are the twin's."
                ),
                technical=(
                    "Lane map from the order, UPI share from placement: "
                    "striped 50% (1 or 2 NICs), aligned 0%, local 0% with 11 "
                    "drives idle. Shown: aligned, 2 NICs. Sourced / "
                    "third-party / assumed as labelled."
                ),
                expert="Order -> lane map; placement -> UPI share. Sourced / third-party / assumed as labelled.",
            ),
            "rc6", 2, (0, 1), True, (), 1, "aligned",
        ),
    ]


def _state(step: int, phase: str, label: str, description: str, regions: list[str],
           devs: list[Device], riser_name: str, sockets: int, nics: tuple[int, ...],
           run: bool, cycle_cost: int = 1,
           placement: Placement = "striped") -> LaneState:
    """One state from one order: every number comes from ``loads``,
    ``buildable`` and ``flow``."""
    supply = LANES_PER_SOCKET * sockets
    demand = sum(d.lanes for d in devs)
    live = [d for d in devs if d.assumed_socket < sockets] if sockets else devs
    live_nics = tuple(n for n in nics if n < sockets)
    f = flow(live, live_nics, placement) if run else Flow(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    return LaneState(
        step=step,
        phase=phase,  # type: ignore[arg-type]
        label=label,
        description=description,
        active_regions=regions,
        chassis=f"{sum(1 for d in devs if d.id.startswith('bay-'))} x E3.S front + "
                f"{sum(1 for d in devs if d.id.startswith('rear-bay-'))} x E3.S rear",
        riser=riser_name,
        sockets_fitted=sockets,
        drives=sum(1 for d in devs if d.kind == "nvme"),
        devices=devs,
        loads=loads(devs, sockets),
        lanes_supply=supply,
        lanes_demand=demand,
        lanes_spare=supply - demand if sockets else 0,
        buildable=buildable(devs, sockets),
        dark_devices=[d.id for d in devs if sockets and d.assumed_socket >= sockets],
        nics=len(nics),
        drive_ceiling_gbps=_r(f.drive_ceiling),
        network_ceiling_gbps=_r(f.network_ceiling),
        served_gbps=_r(f.served),
        cross_socket_gbps=_r(f.cross),
        cross_socket_percent=_r(f.cross_percent),
        drive_to_network_ratio=_r(f.ratio),
        placement=placement if run else None,
        idle_drives=list(f.idle),
        cycle_cost=cycle_cost,
    )


def order(front: int, rear: int, riser: str, sockets: int, nics: int,
          placement: Placement = "striped") -> LaneState:
    """Any order on the same model: NICs fill OCP slots in order (OCP A on
    processor 0, then OCP B on processor 1, Riser Config 6 only)."""
    if riser not in RISERS:
        raise ValueError(f"unknown riser {riser!r}")
    ocps = [rid for rid, *_ in RISERS[riser].slots if rid.startswith("ocp")]
    if nics > len(ocps):
        raise ValueError(f"{RISERS[riser].name} has {len(ocps)} OCP slot(s), not {nics}")
    if not 0 <= front <= FRONT_BAYS or not 0 <= rear <= REAR_BAYS:
        raise ValueError("drive counts out of range")
    devs = devices(front, rear, riser)
    sock = {d.id: d.socket for d in devs}
    nic_sockets = tuple(sock[o] for o in ocps[:nics])  # type: ignore[misc]
    return _state(0, "done", "An order", "", [], devs, RISERS[riser].name, sockets,
                  nic_sockets, nics > 0, placement=placement)


def simulate() -> list[LaneState]:
    states = []
    for i, b in enumerate(_beats()):
        devs = devices(FRONT_BAYS, REAR_BAYS, b.riser)
        if i == 0:
            devs = [d for d in devs if d.kind == "nvme"]
        states.append(_state(i, b.phase, b.label, b.description, list(b.regions), devs,
                             RISERS[b.riser].name if i > 0 else "not chosen yet",
                             b.sockets, b.nics, b.run, b.cycle_cost, b.placement))
    return states
