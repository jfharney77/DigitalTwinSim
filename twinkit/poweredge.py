"""What every PowerEdge chassis twin shares: models, geometry and the power-on.

``DellPowerEdgeR760`` was written by hand and stays as it is. The twins built
from it in December 2026 differ in the machine, not in the pattern, so the
pattern lives here once:

* the wire models (the R760's, plus :class:`LivePicture` and :class:`Ledger`);
* :class:`Trace`, which turns parts outlined on Dell's own top-down picture into
  both the picture's hotspots and the drawing's blocks, so the drawing's layout
  is read off the picture and the two cannot disagree about where a part is;
* :func:`poweron`, the twelve steps from AC to a running operating system that
  every PowerEdge goes through, worded from a :class:`Chassis`;
* :func:`describe`, what each kind of part is, at three reading levels.

A twin adds what is true of that machine alone: its ``Chassis``, its parts, the
act that follows the power-on and carries the product's one idea, its options
and its tour. Pure: no clock, no IO, no web framework. The component's own
``L`` is passed in, so prose registers with the twin that shows it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal

from pydantic import Field

from .models import CamelModel
from .viz import Viz

RegionKind = Literal["storage", "cooling", "cpu", "memory", "power", "expansion", "management", "board"]

#: The seven phases of a power-on, in order. A twin's own act adds one more.
POWERON_PHASES = ("off", "standby", "bmc", "poweron", "post", "boot", "os")

#: Servers a live picture may be loaded from (docs/IMAGE_PIPELINE.md).
LIVE_PICTURE_HOSTS = ("dl.dell.com",)


# ---------------------------------------------------------------------------
# wire models
# ---------------------------------------------------------------------------

class PhotoHotspot(CamelModel):
    region_id: str
    points: list[tuple[float, float]]


class Photo(CamelModel):
    """A licensed file this site serves. ``credit`` is always rendered."""

    url: str
    caption: str
    credit: str
    hotspots: list[PhotoHotspot] | None = None


class LiveSpot(CamelModel):
    """One part outlined on the vendor's picture, with the vendor's name for it."""

    region_id: str
    points: list[tuple[float, float]]
    callout: int | None = None
    vendor_name: str | None = None
    note: str | None = None


class LivePicture(CamelModel):
    """The vendor's own picture, shown from the vendor's server, never copied.

    ``live`` marks it for the image scan: this address is meant to be remote.
    """

    live: Literal[True] = True
    id: str
    label: str
    image_url: str
    page_url: str
    page_label: str
    width: int
    height: int
    front: Literal["left", "bottom", "angled"]
    caption: str
    credit: str
    hotspots: list[LiveSpot]


class ChassisRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    photo: Photo | None = None
    z: float | None = None
    height: float | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class ChassisAnatomy(CamelModel):
    id: str
    name: str
    vendor: str = "Dell Technologies"
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[ChassisRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None
    live_pictures: list[LivePicture] = Field(default_factory=list)


class LedgerRow(CamelModel):
    label: str
    value: float
    note: str = ""


class Ledger(CamelModel):
    """A sum the act keeps: the rows add to ``total``, on every step."""

    title: str
    unit: str
    rows: list[LedgerRow]
    total_label: str
    total: float
    #: ``arithmetic`` follows from published counts; ``illustrative`` is a
    #: typical value chosen for this twin. The page prints which.
    basis: Literal["arithmetic", "illustrative"]


class PowerOnState(CamelModel):
    step: int
    phase: str
    label: str
    description: str
    active_regions: list[str]
    power_watts: int
    fan_percent: int = Field(ge=0, le=100)
    elapsed_seconds: int
    cycle_cost: int = 1
    ledger: Ledger | None = None


class PowerOnResponse(CamelModel):
    intro: str = ""
    #: Name of the phase that carries this machine's own act, and its title.
    act_phase: str = ""
    act_title: str = ""
    trace: list[PowerOnState]
    viz: Viz | None = None


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


def ledger(title: str, unit: str, rows: Iterable[tuple], total_label: str,
           basis: Literal["arithmetic", "illustrative"]) -> Ledger:
    """A ledger whose total is computed from its rows, never typed."""
    made = [LedgerRow(label=r[0], value=r[1], note=r[2] if len(r) > 2 else "") for r in rows]
    return Ledger(title=title, unit=unit, rows=made, total_label=total_label,
                  total=round(sum(r.value for r in made), 3), basis=basis)


# ---------------------------------------------------------------------------
# the machine
# ---------------------------------------------------------------------------

_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 6: "six", 8: "eight"}


def word(n: int) -> str:
    return _WORDS.get(n, str(n))


@dataclass(frozen=True)
class Chassis:
    """The facts the shared prose and the shared trace are worded from."""

    short: str                      # "R750"
    units: int                      # rack units
    sockets: int                    # processors fitted at power-on
    cpu: str                        # "3rd-generation Intel Xeon Scalable"
    cpu_limit: str                  # "up to 40 cores and 270 W each"
    memory: str                     # "DDR4"
    dimms: int                      # slots present at power-on
    channels: int                   # memory channels per socket
    dimm_limit: str                 # "up to 8 TB"
    fans: int                       # fan modules
    fan_note: str                   # "six hot-swap fans"
    bay: str                        # "up to 24 2.5-inch drives"
    psu: str                        # "800 to 2,400 W"
    idrac: str                      # "iDRAC9"
    boot: str                       # "a BOSS-S2 card"
    raid: str                       # "a PERC 11 controller"
    network: str                    # "an OCP 3.0 card"
    #: Region ids by role, so the shared steps light the right blocks.
    roles: dict[str, tuple[str, ...]] = field(default_factory=dict)
    #: Host watts at each shared step, and the seconds each step takes.
    watts: tuple[int, ...] = ()
    seconds: tuple[int, ...] = ()

    def r(self, *names: str) -> list[str]:
        out: list[str] = []
        for n in names:
            out.extend(i for i in self.roles.get(n, ()) if i not in out)
        return out


# ---------------------------------------------------------------------------
# geometry: one tracing, two uses
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Part:
    """A part of the machine.

    ``pic`` is its outline on Dell's picture, in the pixels it was traced in: a
    box ``(x0, y0, x1, y1)`` or a list of points. ``box`` places it on the
    drawing, ``(x, y, w, h)`` in map units; without one, the drawing's block is
    worked out from ``pic``. A part with no ``pic`` cannot be seen there.
    """

    id: str
    kind: RegionKind
    label: str
    pic: Any = None
    box: tuple[float, float, float, float] | None = None
    callout: int | None = None
    vendor: str | None = None
    note: str | None = None
    desc: str | None = None


@dataclass(frozen=True)
class Trace:
    """How a picture was traced: the picture's edges and the chassis's, in pixels."""

    frame: tuple[float, float, float, float]
    chassis: tuple[float, float, float, float]
    front: Literal["left", "bottom", "angled"]
    map_width: float = 100.0
    map_height: float = 54.0
    inset: float = 0.25

    def points(self, pic: Any) -> list[tuple[float, float]]:
        x0, y0, x1, y1 = self.frame
        if isinstance(pic, tuple) and len(pic) == 4 and not isinstance(pic[0], (tuple, list)):
            a, b, c, d = pic
            raw = [(a, b), (c, b), (c, d), (a, d)]
        else:
            raw = [tuple(p) for p in pic]
        return [(round((x - x0) / (x1 - x0), 4), round((y - y0) / (y1 - y0), 4)) for x, y in raw]

    def block(self, pic: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        """The drawing's block for a box on the picture, front turned to the left."""
        cx0, cy0, cx1, cy1 = self.chassis
        a, b, c, d = pic
        if self.front == "bottom":
            u0, u1 = (cy1 - d) / (cy1 - cy0), (cy1 - b) / (cy1 - cy0)
            v0, v1 = (a - cx0) / (cx1 - cx0), (c - cx0) / (cx1 - cx0)
        else:
            u0, u1 = (a - cx0) / (cx1 - cx0), (c - cx0) / (cx1 - cx0)
            v0, v1 = (b - cy0) / (cy1 - cy0), (d - cy0) / (cy1 - cy0)
        lo = lambda v, m: max(0.0, v * m) + self.inset  # noqa: E731
        x, y = lo(u0, self.map_width), lo(v0, self.map_height)
        w = min(self.map_width, u1 * self.map_width) - self.inset - x
        h = min(self.map_height, v1 * self.map_height) - self.inset - y
        return round(x, 2), round(y, 2), round(w, 2), round(h, 2)


def build_regions(parts: Iterable[Part], trace: Trace, describe_part: Callable[[Part], str]) -> list[ChassisRegion]:
    out = []
    for p in parts:
        if p.box is not None:
            x, y, w, h = p.box
        else:
            if p.pic is None or not isinstance(p.pic, tuple):
                raise ValueError(f"{p.id}: a part with no box needs a rectangular outline to be placed from")
            x, y, w, h = trace.block(p.pic)
        out.append(ChassisRegion(id=p.id, kind=p.kind, label=p.label, x=x, y=y, w=w, h=h,
                                 description=p.desc or describe_part(p)))
    return out


def build_spots(parts: Iterable[Part], trace: Trace) -> list[LiveSpot]:
    return [LiveSpot(region_id=p.id, points=trace.points(p.pic), callout=p.callout,
                     vendor_name=p.vendor, note=p.note)
            for p in parts if p.pic is not None]


# ---------------------------------------------------------------------------
# what each kind of part is
# ---------------------------------------------------------------------------

def describe(L: Callable[..., str], c: Chassis, role: str) -> str:
    """A part's description at levels 1, 3 and 5, worded for this machine."""
    many = "processors" if c.sockets > 1 else "processor"
    text = {
        "bay": dict(
            novice=f"The slots across the front of the {c.short}, where its drives slide in: {c.bay}. Drives keep "
                   "data when the power is off, and these can be pulled out and replaced from the front while the server "
                   "keeps running.",
            standard=f"The front drive bay: {c.bay}. Drives are hot-swap, so one can be replaced from the cold aisle with "
                     "the system running.",
            expert=f"Front bay, {c.bay}. Hot-swap."),
        "backplane": dict(
            novice="The circuit board standing behind the drives. Every drive plugs into it, and cables carry its "
                   "signals to the storage controller or straight to a processor.",
            standard="The backplane, the board every front drive plugs into. It carries power to the drives and routes "
                     "each one to the RAID controller or to processor PCIe lanes.",
            expert="Drive backplane: power, plus routing to the PERC or to CPU lanes."),
        "fan": dict(
            novice=f"Part of the row of fans behind the drives ({c.fan_note}). They pull cool air in through the front and "
                   "push it over the memory and the processors to the back. The small management computer sets their "
                   "speed, and if one stops the others speed up to cover for it.",
            standard=f"Part of the fan row: {c.fan_note}, moving air front to rear over memory, {many} and cards. "
                     f"{c.idrac} sets the speed from the thermal sensors, and the rest speed up when one fails.",
            expert=f"{c.fan_note.capitalize()}, front to rear, {c.idrac}-controlled; survivors compensate."),
        "cpu": dict(
            novice=f"A place for one processor, the chip that does the computing, under a block of metal fins that "
                   f"carries its heat away. The {c.short} takes {c.cpu} chips, {c.cpu_limit}. The fins have no fan of "
                   "their own; the row of fans at the front moves all the air.",
            standard=f"A processor socket under a passive heat sink. The {c.short} takes {c.cpu} processors, "
                     f"{c.cpu_limit}. The fan row at the front moves all the air.",
            expert=f"{c.cpu}, {c.cpu_limit}, passive heat sink on the fan row."),
        "dimm": dict(
            novice=f"A group of slots for memory sticks, the server's working space. The machine has {c.dimms} slots in "
                   f"all, {c.dimm_limit}. Each processor is wired to the slots beside it, so a slot only works when the "
                   "processor it belongs to is fitted.",
            standard=f"A bank of {c.memory} slots. There are {c.dimms} in all, on {c.channels} channels per processor, "
                     f"{c.dimm_limit}. A slot only works when its own processor is fitted, and the banks lie along the "
                     "airflow.",
            expert=f"{c.memory}, {c.dimms} slots, {c.channels} channels per socket, {c.dimm_limit}. Socket-local."),
        "psu": dict(
            novice=f"One of two power supplies. It turns the electricity from the wall into the low voltage the parts "
                   f"use. Sizes run {c.psu}. With both fitted and each on its own circuit, either one can keep the "
                   "server running by itself.",
            standard=f"One of two hot-swap power supplies, {c.psu}. Run as a redundant pair on separate feeds, either can "
                     f"carry the configured load. Its standby output keeps {c.idrac} awake whenever a cord is in.",
            expert=f"Hot-swap PSU, {c.psu}, 1+1 when sized for it. Standby rail feeds {c.idrac}."),
        "raid": dict(
            novice=f"The storage controller: {c.raid}. It looks after a group of drives as a team, for example by keeping "
                   "a second copy so that one failed drive loses nothing.",
            standard=f"The storage controller: {c.raid}. It presents the drives behind it as protected volumes and "
                     "rebuilds one onto a replacement after a failure.",
            expert=f"{c.raid}: RAID, cache, rebuild."),
        "boot": dict(
            novice=f"The start-up drive: {c.boot}. It holds the operating system on two small memory sticks that copy "
                   "each other, so all the front slots stay free for data.",
            standard=f"The boot device: {c.boot}. Two M.2 drives in a hardware mirror hold the operating system, which "
                     "leaves the front bays for data.",
            expert=f"{c.boot}: mirrored M.2 boot pair."),
        "idrac": dict(
            novice=f"The {c.idrac}, a small separate computer that runs whenever the server is plugged in, even when it is "
                   "switched off. Administrators use it to turn the server on, see its screen and check its health from "
                   "anywhere. It is a chip on the main board, too small to pick out in Dell's picture.",
            standard=f"{c.idrac}, the management controller. It runs on standby power whenever a cord is in, takes the "
                     "inventory, sets the fans, and offers remote console, power control and health. It is a chip on the "
                     "system board that Dell's picture does not label.",
            expert=f"{c.idrac} on standby power: inventory, thermals, remote console. Not labelled in Dell's figure."),
        "board": dict(
            novice="The main circuit board. Everything else plugs into it: processors, memory, cards and the cables from "
                   "the drives.",
            standard="The system board: sockets, memory channels, PCIe connectors and the management controller, with "
                     "connectors along it for risers and drive cables.",
            expert="System board: sockets, DIMM channels, riser and cable connectors, BMC."),
        "riser": dict(
            novice="A small upright board that turns add-in cards on their side so they fit in a flat server. Network "
                   "cards, storage cards and, in some builds, graphics cards go here.",
            standard="A PCIe riser: it lays expansion cards parallel to the board. Which slots exist depends on the riser "
                     "chosen at order time and on which processor it is wired to.",
            expert="PCIe riser; slot count and width set by the riser config and its owning socket."),
        "network": dict(
            novice=f"The network connection: {c.network}. It is a small swappable card, so faster networking does not use "
                   "up one of the bigger card slots.",
            standard=f"The network mezzanine: {c.network}. It gives the server its data ports without taking a PCIe slot.",
            expert=f"{c.network}; no riser slot used."),
        "shroud": dict(
            novice="A plastic cover shaped like a set of tunnels. It makes the air go through the processors' metal fins "
                   "and the memory instead of round them. Taking it off for long while the server runs makes it overheat.",
            standard="The air shroud: moulded ducts that send the fans' air through the heat sinks and memory rather than "
                     "past them. The system is only cooled as designed with it in place.",
            expert="Air shroud: ducts flow through heat sinks and DIMMs. Required for rated cooling."),
    }[role]
    return L(**text)


_ROLE_BY_ID = {"bay": "bay", "backplane": "backplane", "perc": "raid", "boss": "boot", "shroud": "shroud", "board": "board",
               "idrac": "idrac", "ocp": "network", "ndc": "network"}
_ROLE_BY_KIND = {"cooling": "fan", "cpu": "cpu", "memory": "dimm", "power": "psu", "expansion": "riser", "board": "board"}


def describer(L: Callable[..., str], c: Chassis) -> Callable[[Part], str]:
    """What a part is, from its id or else its kind. A part this cannot place
    must carry its own ``desc``."""
    def one(p: Part) -> str:
        role = _ROLE_BY_ID.get(p.id) or _ROLE_BY_KIND.get(p.kind)
        if role is None:
            raise ValueError(f"{p.id}: no shared description fits; give the part a desc")
        return describe(L, c, role)
    return one


# ---------------------------------------------------------------------------
# the power-on
# ---------------------------------------------------------------------------

_DWELL_BANDS = ((5, 1), (18, 2), (45, 3), (75, 4), (100, 5))


def dwell_ticks(seconds: int) -> int:
    """How long the page holds a step: weakly increasing in its duration."""
    for limit, ticks in _DWELL_BANDS:
        if seconds <= limit:
            return ticks
    return 6


def stamp(states: Iterable[tuple[dict, int]]) -> list[PowerOnState]:
    """Number the steps and run the clock: each is given with its own duration."""
    out, clock = [], 0
    for i, (fields, seconds) in enumerate(states):
        clock += seconds
        out.append(PowerOnState(step=i, elapsed_seconds=clock, cycle_cost=dwell_ticks(seconds), **fields))
    return out


def poweron(L: Callable[..., str], c: Chassis) -> list[tuple[dict, int]]:
    """AC to a running operating system, as ``(fields, seconds)`` pairs.

    The order is the one every PowerEdge follows. Watts and seconds come from
    the chassis and are typical values, not measurements.
    """
    n = word(c.sockets)
    cpus = "both processors" if c.sockets == 2 else ("the processor" if c.sockets == 1 else f"all {n} processors")
    owns = "Each processor tunes its own slots" if c.sockets > 1 else "The processor tunes every slot"
    steps = [
        ("off", "AC connected", dict(
            novice=f"The power cords go into the {c.short}. Nothing seems to happen: no lights, no fans. The power supplies "
                   "have noticed there is electricity at the wall.",
            plain=f"The cords go into the {c.short}. It looks dead, but the power supplies have detected mains voltage.",
            standard=f"Both cords go into the {c.short}. Fans still, LEDs dark. The power supplies have detected line "
                     "voltage and nothing else is awake.",
            technical="AC present at the supplies. Main rails off, no fans, no measurable load.",
            expert="AC present; mains rails off."), []),
        ("standby", "Standby power comes up", dict(
            novice="The power supplies switch on a small trickle of power. It feeds only the parts that must never sleep, so "
                   "a server that is plugged in is never completely off.",
            plain="The supplies bring up a small standby feed for the parts that never sleep. The main power stays off.",
            standard=f"The supplies raise the standby rail, enough for {c.idrac} and its helpers. The main 12 V rail stays "
                     "off, so the processors and drives are still dark.",
            technical=f"Standby rail up for {c.idrac} and the power sequencer; main 12 V still off.",
            expert="Standby rail up; 12 V main off."), c.r("psu")),
        ("bmc", f"{c.idrac} starts", dict(
            novice=f"A small separate computer inside the server, called {c.idrac}, starts first. It has its own chip and its "
                   "own software, and it will decide whether the big machine may switch on.",
            plain=f"The management controller, {c.idrac}, boots its own small system before the server itself can start.",
            standard=f"{c.idrac} boots its own firmware from its own flash. From here an administrator can reach the server "
                     "over the network even though the host is off.",
            technical=f"{c.idrac} boots independently on standby power; out-of-band access is live with the host off.",
            expert=f"{c.idrac} up on standby; OOB live."), c.r("idrac", "psu")),
        ("bmc", "Hardware inventory", dict(
            novice=f"The {c.idrac} walks through the machine and writes down what it finds: which drives, which fans, which "
                   "power supplies. The server itself is still switched off.",
            plain=f"With the host still off, {c.idrac} lists the drives, fans, supplies and cards it can see.",
            standard=f"{c.idrac} reads the backplane, fans, supplies and cards over low-speed management buses and checks "
                     "that the configuration is one it can cool and power. The host is still off.",
            technical="Sideband inventory of backplane, fans, PSUs and cards; power and thermal limits set from it.",
            expert="Sideband inventory; power and thermal limits derived."),
         c.r("idrac", "backplane", "psu", "raid", "boot")),
        ("poweron", "Main power on", dict(
            novice="Someone presses the button, or clicks it from another city. The power supplies now give full power, and "
                   "the main board wakes up.",
            plain="The power button, real or remote, brings up the main supply and the system board wakes.",
            standard=f"The power button, physical or through {c.idrac}, brings up the main 12 V rail. The regulators on the "
                     f"board follow in a fixed order before {cpus} may leave reset.",
            technical="12 V main up; board regulators sequence before the sockets may leave reset.",
            expert="12 V main up; VR sequencing."), c.r("psu", "board")),
        ("poweron", "Fans to full speed", dict(
            novice=f"All the fans jump to full speed with a roar. Nothing has measured the temperature yet, so the safe guess "
                   f"is as much air as possible. The {c.short} has {c.fan_note}.",
            plain="Every fan runs flat out for a moment, because no temperature has been read yet. Then they settle.",
            standard=f"The fans ({c.fan_note}) go to full speed until the thermal sensors have been read, then fall back to "
                     "what the inventory calls for. It is the loudest moment of the start.",
            technical="Fans at 100% until closed-loop thermal control takes over.",
            expert="Fans 100% pending closed loop."), c.r("fans", "shroud")),
        ("post", "Processors start, UEFI runs", dict(
            novice=f"Now {cpus} wake{'s' if c.sockets == 1 else ''} and run{'s' if c.sockets == 1 else ''} the first "
                   "program, called UEFI. Its signature is checked first, so a tampered copy would not be allowed to start.",
            plain=f"{cpus.capitalize()} leave{'s' if c.sockets == 1 else ''} reset and start the UEFI firmware, whose "
                  "signature is checked before it runs.",
            standard=f"{cpus.capitalize()} leave{'s' if c.sockets == 1 else ''} reset. The first firmware is verified against "
                     "a key held in hardware before it runs, and only then does the self-test begin.",
            technical="Sockets out of reset; firmware verified from the hardware root of trust; POST begins.",
            expert="Reset release; RoT-verified UEFI; POST."), c.r("cpus", "board")),
        ("post", f"{c.memory} memory training", dict(
            novice=f"The longest wait of the start-up. Memory runs so fast that the timing has to be tuned for every single "
                   f"stick, in this machine, today. {owns}. There are {c.dimms} of them here.",
            plain=f"The slowest part of starting. The timing of each of the {c.dimms} memory slots is measured and tuned.",
            standard=f"The longest step of the start. {owns}: the memory controller finds a working timing for each of the "
                     f"{c.dimms} {c.memory} slots, on {c.channels} channels per processor. More modules take longer.",
            technical=f"{c.memory} training across {c.dimms} slots, {c.channels} channels per socket. Dominates POST and "
                      "scales with population.",
            expert=f"{c.memory} training, {c.dimms} slots; dominates POST."), c.r("cpus", "dimms")),
        ("post", "PCIe devices found", dict(
            novice="The processors look down every connection to see what is attached: network cards, storage cards, fast "
                   "drives. Each one is given an address.",
            plain="Each PCIe connection is checked, and every card and fast drive found is given an address.",
            standard="Links to risers, network card, storage controller and NVMe drives are trained and given resources. A "
                     "card wired to an empty socket is never found.",
            technical="PCIe link training and enumeration across risers, network, PERC and NVMe.",
            expert="PCIe training and enumeration."), c.r("cpus", "risers", "network", "raid")),
        ("post", "Storage gets ready", dict(
            novice="The storage controller wakes the drives and checks that no data is missing from the group it looks after.",
            plain="The storage controller starts, spins up or wakes the drives, and checks its volumes.",
            standard=f"Storage comes up: {c.raid} imports its volumes, and spinning drives are started in turn so that they do "
                     "not all draw their start current at once.",
            technical="Controller init, volume import, staggered spin-up of any hard drives.",
            expert="Volume import; staggered spin-up."), c.r("raid", "backplane", "bay", "boot")),
        ("boot", "Operating system loads", dict(
            novice=f"The start-up program hands over to the operating system, which is read from {c.boot}.",
            plain=f"UEFI passes control to the operating system on {c.boot}.",
            standard=f"UEFI checks the loader's signature and passes control to the operating system on {c.boot}.",
            technical="Secure Boot hand-off to the OS loader on the boot device.",
            expert="Secure Boot hand-off."), c.r("boot", "cpus", "dimms")),
        ("os", "Running", dict(
            novice=f"The {c.short} is up. The fans have slowed to a hum and the machine is waiting for work.",
            plain=f"The {c.short} is running and idle. The fans have settled.",
            standard=f"The operating system is running and nearly idle. {c.idrac} now holds the fans at the lowest speed the "
                     "sensors allow.",
            technical="OS up, light load, fans in closed loop.",
            expert="OS up; closed-loop thermals."), c.r("cpus", "dimms", "network")),
    ]
    if not (len(steps) == len(c.watts) == len(c.seconds)):
        raise ValueError(f"{c.short}: {len(steps)} shared steps need as many watts and seconds")
    fan = (0, 0, 0, 0, 20, 100, 55, 45, 40, 40, 35, 30)
    return [
        (dict(phase=phase, label=label, description=L(**prose), active_regions=lit, power_watts=c.watts[i], fan_percent=fan[i]),
         c.seconds[i])
        for i, (phase, label, prose, lit) in enumerate(steps)
    ]


def poweron_seconds(c: Chassis) -> int:
    """How long this machine takes from the power button to a running system."""
    return sum(c.seconds[4:])


def act_step(L: Callable[..., str], phase: str, label: str, seconds: int, lit: list[str], watts: int, fan: int,
             prose: dict[str, str], book: Ledger | None = None) -> tuple[dict, int]:
    """One step of a machine's own act, in the same shape ``poweron`` returns."""
    return (dict(phase=phase, label=label, description=L(**prose), active_regions=lit, power_watts=watts,
                 fan_percent=fan, ledger=book), seconds)


# ---------------------------------------------------------------------------
# short constructors for the hand-written catalogs and build sheets
# ---------------------------------------------------------------------------

def option(id: str, name: str, summary: str, details: str) -> CatalogOption:
    return CatalogOption(id=id, name=name, summary=summary, details=details)


def category(id: str, name: str, blurb: str, limits: str, region_ids: list[str], *options: CatalogOption) -> CatalogCategory:
    return CatalogCategory(id=id, name=name, blurb=blurb, limits=limits, region_ids=region_ids, options=list(options))


def item(category_id: str, option_id: str, qty: int, rationale: str) -> UseCaseItem:
    return UseCaseItem(category_id=category_id, option_id=option_id, qty=qty, rationale=rationale)


def case(id: str, title: str, summary: str, narrative: list[str], config: list[UseCaseItem],
         outcomes: list[tuple[str, str]]) -> UseCase:
    return UseCase(id=id, title=title, summary=summary, narrative=narrative, config=config,
                   outcomes=[Stat(label=a, value=b) for a, b in outcomes])


def management(c: Chassis) -> CatalogCategory:
    """The management licence menu, the same across this family."""
    return category(
        "management", "Management", f"{c.idrac} is on the board in every {c.short}. What is bought is the licence that decides "
        "how much of it can be used.", "One licence per server", c.r("idrac"),
        option("idrac-express", f"{c.idrac} Express", "Health, inventory and basic remote control.",
               "Web page, alerts, firmware updates and power control over the network. No remote screen, so a machine that "
               "will not boot needs somebody in front of it."),
        option("idrac-enterprise", f"{c.idrac} Enterprise", "Adds the remote screen and remote installation media.",
               "Remote console and virtual media: an operating system can be installed on a new server from a desk. The usual "
               "choice for a data centre nobody sits in."),
        option("idrac-datacenter", f"{c.idrac} Datacenter", "Adds streamed telemetry and finer thermal control.",
               "Streams sensor readings to a monitoring system instead of waiting to be asked, and gives more control over "
               "fan behaviour. Bought for fleets."))
