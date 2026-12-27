"""The daisy chain's arithmetic: what a picture needs, what its DisplayPort
connection reserves on a Thunderbolt cable, and which of two models of the
chain reproduces the table in Dell's user's guide. Pure: no IO, no clock.

Two models (DCI-237 asks that neither be assumed):

* **Tunnels.** A Thunderbolt host opens one DisplayPort tunnel per monitor
  and both ride the 40 Gb/s cable. A tunnel reserves its DisplayPort link's
  payload, ``rate x lanes x 8/10`` (the Linux kernel's Thunderbolt driver,
  read 2026-12-19). A host that is not Thunderbolt has no tunnels, and a
  second cable that is not Thunderbolt cannot carry one.
* **One MST link.** The laptop sends one DisplayPort 1.4 link, 25.92 Gb/s,
  and the first monitor splits it. Any host that sends DisplayPort could do
  that, over any cable that carries DisplayPort.

``GUIDE_TABLE`` is Dell's table, transcribed. ``pick_model()`` returns the
model that reproduces every row and raises if neither does.
"""

from __future__ import annotations

from dataclasses import dataclass

TUNNEL_URL = "https://raw.githubusercontent.com/torvalds/linux/master/drivers/thunderbolt/tunnel.c"

#: A Thunderbolt 3 or 4 cable, Gb/s in each direction (Dell's guide lists the
#: monitor's port at 40 Gbps).
LINK_GBPS = 40.0
#: One DisplayPort 1.4 link at its fastest, payload Gb/s (4 lanes of HBR3).
DP14_GBPS = 25.92

WIDTH, HEIGHT = 3440, 1440

#: Pixel clocks from the preset timing table in Dell's user's guide, MHz.
CLOCK_MHZ: dict[int, float] = {120: 666.1, 100: 538.4, 60: 319.8}

NOT_SUPPORTED = "Not supported"
FULL = "3440 x 1440 at 120 Hz"


def stream_gbps(refresh_hz: int, bits_per_colour: int) -> float:
    """One uncompressed picture on a DisplayPort link, Gb/s: the guide's pixel
    clock, three samples a pixel, this many bits a sample."""
    return CLOCK_MHZ[refresh_hz] * 3 * bits_per_colour / 1e3


@dataclass(frozen=True)
class Connection:
    """One DisplayPort link configuration a tunnel can carry."""

    label: str
    rate_gbps: float
    lanes: int

    @property
    def payload_gbps(self) -> float:
        """After 8b/10b coding, which the tunnel removes (tunnel.c)."""
        return round(self.rate_gbps * self.lanes * 8 / 10, 2)


#: The 8b/10b rows of the kernel's ``dp_bw[]`` table that matter here,
#: narrowest first.
CONNECTIONS: tuple[Connection, ...] = (
    Connection("4 lanes of HBR (2.7 Gb/s)", 2.7, 4),
    Connection("2 lanes of HBR3 (8.1 Gb/s)", 8.1, 2),
    Connection("4 lanes of HBR2 (5.4 Gb/s)", 5.4, 4),
    Connection("4 lanes of HBR3 (8.1 Gb/s)", 8.1, 4),
)


def connection_for(gbps: float) -> Connection | None:
    """The narrowest DisplayPort 1.4 connection that carries this picture."""
    for c in CONNECTIONS:
        if c.payload_gbps >= gbps:
            return c
    return None


def reserved_gbps(refresh_hz: int, bits_per_colour: int) -> float:
    c = connection_for(stream_gbps(refresh_hz, bits_per_colour))
    if c is None:
        raise ValueError("no DisplayPort 1.4 connection carries this picture")
    return c.payload_gbps


def two_tunnels_fit(refresh_hz: int, bits_per_colour: int) -> bool:
    """Whether two such pictures, each on its own tunnel, fit the cable."""
    c = connection_for(stream_gbps(refresh_hz, bits_per_colour))
    return c is not None and 2 * c.payload_gbps <= LINK_GBPS


def left_for_data_gbps(reserved: float) -> float:
    """The cable less the tunnels' reservations. An upper bound: Thunderbolt
    spends some of the cable on its own framing, which the twin does not count."""
    return round(LINK_GBPS - reserved, 2)


@dataclass(frozen=True)
class GuideCase:
    """One row of the daisy-chain table in Dell's user's guide (Rev. A01)."""

    id: str
    host: str          # "thunderbolt" or "usb-c"
    host_label: str    # Dell's words
    second_cable: str  # "thunderbolt" or "usb-c"
    primary: str
    secondary: str


GUIDE_TABLE: tuple[GuideCase, ...] = (
    GuideCase("tbt-tbt", "thunderbolt", "TBT4 or TBT3", "thunderbolt", FULL, FULL),
    GuideCase("tbt-usbc", "thunderbolt", "TBT4 or TBT3", "usb-c", FULL, NOT_SUPPORTED),
    GuideCase("usbc-tbt", "usb-c", "USB-C (MFDP)", "thunderbolt", FULL, NOT_SUPPORTED),
    GuideCase("usbc-usbc", "usb-c", "USB-C (MFDP)", "usb-c", FULL, NOT_SUPPORTED),
)

#: The depth the guide's bandwidth table lists on every row.
GUIDE_BITS = 8


def tunnel_model(host: str, second_cable: str) -> tuple[str, str]:
    """(primary, secondary) if each monitor has its own DisplayPort tunnel."""
    if host != "thunderbolt" or second_cable != "thunderbolt":
        return FULL, NOT_SUPPORTED
    return (FULL, FULL) if two_tunnels_fit(120, GUIDE_BITS) else (FULL, NOT_SUPPORTED)


def mst_model(host: str, second_cable: str, compressed: bool = False) -> tuple[str, str]:
    """(primary, secondary) if one DisplayPort 1.4 link is split between the
    monitors. Host and cable make no difference to it. ``compressed`` allows
    DSC, which Dell's guide does not mention for this monitor; with it the
    first row is reproduced and the three "Not supported" rows still are not."""
    for hz in (120, 60):
        if compressed or 2 * stream_gbps(hz, GUIDE_BITS) <= DP14_GBPS:
            both = f"3440 x 1440 at {hz} Hz"
            return both, both
    return FULL, NOT_SUPPORTED


MODELS = {"tunnel": tunnel_model, "mst": mst_model}


def agreement(name: str) -> list[bool]:
    model = MODELS[name]
    return [model(c.host, c.second_cable) == (c.primary, c.secondary) for c in GUIDE_TABLE]


def pick_model() -> str:
    """The model that reproduces every row of Dell's table."""
    winners = [name for name in MODELS if all(agreement(name))]
    if len(winners) != 1:
        raise ValueError(f"expected one model to reproduce Dell's table, got {winners}")
    return winners[0]


def share_hub(left: float, ethernet_ask: float, usb_ask: float) -> tuple[float, float]:
    """(ethernet, usb) delivered from what the pictures leave. The twin's own
    rule, not Dell's: the network port is served first and the USB copy takes
    what remains."""
    ethernet = min(ethernet_ask, left)
    usb = min(usb_ask, round(left - ethernet, 2))
    return round(ethernet, 2), round(usb, 2)
