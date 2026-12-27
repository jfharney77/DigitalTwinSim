"""Pure plug-in engine for the Dell Pro Dock WD25 (DCI-202).

The USB-C sibling of the SD25TB5: one cable again, but the pictures travel as
DisplayPort Alt Mode on two of the cable's lanes, shared by every screen
through the dock's multi-stream hub. So the lane count sets the pixels, where
on Thunderbolt 5 the handshake set the watts.

Two ledgers close on every step:

* power: ``adapter == host + downstream + dock``, under the 130 W adapter;
* pixels: ``stream_gbps <= stream_budget_gbps`` (lanes x 8.1 x 0.8 x 63/64),
  and USB plus Ethernet fit the 10 Gb/s data beside the lanes.

Dell's figures and the arithmetic's sources are in ``docks.py``. Every watt
drawn, the data rates and the timings are illustrative. Which monitors a
person plugs in, and in what order, is the twin's story.
"""

from __future__ import annotations

from .docks import (
    DSC_RATIO,
    FHD60,
    SXGA60,
    TABLE,
    WD25,
    Mode,
    display_fit,
    mode_gbps,
    stream_budget_gbps,
)
from .leveling import L
from .models import DisplayFitRow, HostContract, Wd25State

#: What the dock's own electronics and conversion take. Illustrative; the
#: split of the 30 W left beside a 100 W laptop is not published.
def dock_overhead_watts(host_watts: float) -> float:
    return round(4.0 + 0.05 * host_watts, 3)


#: The contract each class of laptop gets (Dell's watts; 20 V is the USB
#: Power Delivery Standard Power Range).
def contract_for(host: str) -> tuple[str, float, float, float]:
    if host == "dell":
        return ("spr", 20.0, 5.0, WD25.dell_host_w)
    if host == "other":
        return ("spr", 20.0, 4.8, WD25.other_host_w)
    raise ValueError(f"unknown host class {host!r}")


#: What the laptop draws under load in the trace. Illustrative, and below
#: both contracts so the same story runs on either.
HOST_LOAD_W = 90.0

_OUTPUTS = ["dp-1", "dp-2", "hdmi", "usbc-dp"]


def host_contracts(demand_watts: float = 100.0, downstream_watts: float = 16.5) -> list[HostContract]:
    rows = []
    for host, key, label, basis in (
        ("wd25-dell", "dell", "Dell commercial laptop", "Dell's figure: 100 W with the 130 W adapter. 20 V x 5 A."),
        ("wd25-other", "other", "Laptop from another maker", "Dell's figure: 96 W with the 130 W adapter. 20 V x 4.8 A."),
    ):
        mode, volts, amps, watts = contract_for(key)
        delivered = min(demand_watts, watts)
        rows.append(
            HostContract(
                host=host, label=label, pd_mode=mode, contract_volts=volts,
                contract_amps=amps, contract_watts=watts,
                demand_watts=demand_watts, delivered_watts=delivered,
                shortfall_watts=round(demand_watts - delivered, 3),
                adapter_watts=round(delivered + downstream_watts + dock_overhead_watts(delivered), 3),
                basis=basis,
            )
        )
    return rows


def fit_rows() -> list[DisplayFitRow]:
    rows = []
    for r in TABLE:
        modes = [r.mode] * r.screens
        two = display_fit(WD25, modes, dsc=r.dsc)
        rows.append(
            DisplayFitRow(
                screens=r.screens, mode=r.mode.name, timing=r.mode.timing,
                dsc=r.dsc, pixel_clock_mhz=r.mode.pixel_clock_mhz,
                need_gbps=two.need_gbps,
                fits_two_lanes=two.fits,
                fits_four_lanes=display_fit(WD25, modes, dsc=r.dsc, lanes=4).fits,
                dell=r.dell,
            )
        )
    return rows


def _refusal(current: list[Mode], asked: list[Mode]) -> str:
    """Why the dock cannot light ``asked``; empty if it can."""
    fit = display_fit(WD25, asked)
    reasons = []
    if not fit.fits_outputs:
        reasons.append("the dock drives at most four screens")
    if not fit.fits_bandwidth:
        reasons.append(f"it needs {fit.need_gbps:.2f} Gb/s and two lanes give {fit.budget_gbps:.2f}")
    return "; ".join(reasons)


def simulate_wd25(host: str = "dell") -> list[Wd25State]:
    """The WD25's plug-in as pure data."""
    mode, volts, amps, watts = contract_for(host)
    load = min(HOST_LOAD_W, watts)
    base = ["adapter", "power-stage"]
    attached = ["host", "host-cable", "pd-controller", *base]
    data = [*attached, "mst-hub"]

    def screens(n: int) -> list[str]:
        return _OUTPUTS[:n]

    three_fhd = [FHD60] * 3
    four_fhd = [FHD60] * 4
    four_sxga = [SXGA60] * 4
    five_sxga = [SXGA60] * 5
    refused_fhd = _refusal(three_fhd, four_fhd)
    refused_five = _refusal(four_sxga, five_sxga)

    # Each row: phase, label, prose, lit regions, contract (mode, V, A, W),
    # watts (host, downstream), lanes, screens lit, USB and Ethernet Gb/s,
    # refusal, milliseconds, dwell.
    none = ("none", None, None, 0.0)
    five_v = ("default-5v", 5.0, 3.0, 15.0)
    full = (mode, volts, amps, watts)

    def row(phase, label, description, regions, contract, host_w, down_w, *,
            lanes=0, lit=(), usb=0.0, eth=0.0, refused="", ms=300, cost=1, cables=1):
        return dict(
            phase=phase, label=label, description=description, regions=regions,
            contract=contract, host=host_w, down=down_w, lanes=lanes,
            lit=list(lit), usb=usb, eth=eth, refused=refused, ms=ms, cost=cost,
            cables=cables,
        )

    rows = [
        row("idle", "WD25 on mains power, nothing plugged in", L(
            novice="This is Dell's smaller, cheaper dock. Its power brick is rated at 130 watts, less than half of the other dock's. Nothing is plugged into its cable yet, so the plug at the end carries no power at all.",
            standard="The Pro Dock WD25 sits on the desk with its 130 W adapter and no laptop. It is the USB-C sibling of the Thunderbolt 5 dock: the same one-cable idea, a different thing setting the limits. The host plug is cold until something is detected on it.",
            expert="WD25 idle, 130 W adapter, VBUS cold, cablesToHost = 0.",
        ), base, none, 0.0, 1.0, cables=0, ms=1000),
        row("attach", "Cable in: the CC wires find the attach", L(
            novice="The dock's one cable goes into the laptop. Two small wires in the plug work out that something is there and which way up the plug went. From now on the count of cables reads one.",
            standard="The attached 0.9 m cable goes into the laptop. The CC wires detect the sink and the plug's orientation before VBUS is switched on. Cables to host: 1.",
            expert="Attach on CC, orientation known, VBUS still cold.",
        ), attached, none, 0.0, 1.0, ms=150),
        row("vsafe", "5 V first, the default before any contract", L(
            novice="The dock switches on five volts, the gentle level every USB port has always given. Anything more has to be asked for.",
            standard="VBUS comes up at 5 V, 15 W at most, as on any USB-C source. The contract is negotiated on the CC wire next.",
            expert="vSafe5V, 15 W implicit.",
        ), attached, five_v, 7.5, 1.0),
        row("contract", f"The power contract: 20 V, {amps:g} A, {watts:g} W", L(
            novice=f"The laptop and the dock agree on {watts:g} watts. A Dell work laptop gets 100 watts from this dock and another maker's gets 96. There is no higher rung here: the brick is only 130 watts, and what is not given to the laptop has to run the dock and everything plugged into it.",
            standard=f"USB Power Delivery agrees {watts:g} W at 20 V. Dell states 100 W to Dell computers and 96 W to others with the 130 W adapter. There is no Extended Power Range step: 130 W less a 100 W laptop leaves 30 W for the dock and its ports, whose published budgets alone add to {WD25.downstream_budget_w:g} W. How Dell shares that out is not published.",
            expert=f"SPR 20 V x {amps:g} A = {watts:g} W. 30 W left beside a 100 W host; port budgets total {WD25.downstream_budget_w:g} W; arbitration unpublished.",
        ), attached, full, load, 1.0),
        row("link", "DisplayPort Alt Mode takes two of the lanes", L(
            novice="Now the cable changes job. A USB-C cable has four fast wire pairs, called lanes. This dock takes two of them for pictures and leaves the other two for data. Everything that will ever appear on any screen has to fit through those two.",
            standard="The host switches the port into DisplayPort Alt Mode on two lanes. At HBR3 each lane carries 8.1 Gb/s raw and 6.48 after coding; shared through the dock's multi-stream hub, the two give 12.76 Gb/s to streams. Dell's guide prints the split as HBR3 x 2 lanes, 12.9 Gbps.",
            expert="DP Alt Mode, 2 x HBR3; 12.76 Gb/s of MST slots (Dell: 12.9).",
        ), data, full, load, 2.0, lanes=2),
        row("tunnels", "USB at 10 Gb/s comes up on the other lanes", L(
            novice="The other two lanes start carrying ordinary USB at up to 10 billion bits a second, for the keyboard, drives and the network.",
            standard="USB 3.2 Gen 2 comes up beside the DisplayPort lanes at 10 Gb/s. Unlike the Thunderbolt dock there is no tunnelling and no sharing between the two: pictures cannot borrow from data.",
            expert="USB 3.2 Gen 2, 10 Gb/s, beside 2-lane DP. No tunnels.",
        ), [*data, "usb-hub"], full, load, 9.0, lanes=2, usb=0.2),
        row("displays", "First screen: Full HD at 60 Hz", L(
            novice="One monitor lights up. It uses about a quarter of what the two picture lanes can carry.",
            standard=f"One FHD stream at 60 Hz reserves {mode_gbps(FHD60):.2f} Gb/s of the 12.76.",
            expert="1 x FHD60, 3.34 Gb/s.",
        ), [*data, "usb-hub", *screens(1)], full, load, 9.0, lanes=2, lit=[FHD60], usb=0.2, ms=900),
        row("displays", "Second screen", L(
            novice="A second monitor lights. Each screen takes its own slice of the same two lanes.",
            standard="A second FHD stream doubles the reservation: the hub divides one link between screens.",
            expert="2 x FHD60, 6.69 Gb/s.",
        ), [*data, "usb-hub", *screens(2)], full, load, 9.0, lanes=2, lit=[FHD60] * 2, usb=0.2, ms=900),
        row("displays", "Third screen: Dell's three Full HD row", L(
            novice="A third monitor lights. Three ordinary high-definition screens is what Dell's table allows for three.",
            standard=f"Three FHD streams reserve {3 * mode_gbps(FHD60):.2f} Gb/s. This is Dell's triple-display row.",
            expert="3 x FHD60, 10.03 Gb/s: Dell's triple row.",
        ), [*data, "usb-hub", *screens(3)], full, load, 9.0, lanes=2, lit=three_fhd, usb=0.2, ms=900),
        row("displays", "A fourth Full HD screen is refused", L(
            novice=f"A fourth screen of the same kind is plugged in and stays dark. It is not a fault and the socket is free: there is simply not enough room on two lanes. {refused_fhd.capitalize()}.",
            standard=f"A fourth FHD screen at 60 Hz stays dark: {refused_fhd}. The output exists; the lanes are full.",
            expert=f"4 x FHD60 refused: {refused_fhd}.",
        ), [*data, "usb-hub", *screens(3)], full, load, 9.0, lanes=2, lit=three_fhd, usb=0.2, refused=refused_fhd, ms=200),
        row("displays", "All four at 1280 x 1024: Dell's quad row", L(
            novice="To get four screens, every one is turned down to a smaller picture. Now all four fit. This is what Dell's own table says four screens get.",
            standard=f"All four drop to 1280 x 1024 at 60 Hz, {4 * mode_gbps(SXGA60):.2f} Gb/s together, which is the quad row in Dell's user's guide. Dell's family brochure prints 1280 x 720 for the same row; both fit. This is the wait a person notices: every monitor re-reads the link.",
            expert="4 x SXGA60, 10.43 Gb/s (guide; brochure says 720p). Longest stage.",
        ), [*data, "usb-hub", *screens(4)], full, load, 9.0, lanes=2, lit=four_sxga, usb=0.2, ms=2500, cost=6),
        row("displays", "A fifth screen is refused", L(
            novice="Someone tries a fifth screen, daisy-chained from one of the monitors. The dock will not drive it: it handles four at most, and the lanes could not carry it at this setting either.",
            standard=f"A fifth screen is refused: {refused_five}. The bandwidth reason depends on the timing the monitor asks for; the four-screen limit does not.",
            expert=f"5th stream refused: {refused_five}.",
        ), [*data, "usb-hub", *screens(4)], full, load, 9.0, lanes=2, lit=four_sxga, usb=0.2, refused=refused_five, ms=200),
        row("network", "2.5 Gb Ethernet, carried over the USB side", L(
            novice="The wired network comes up. It travels with the USB data, so it takes nothing from the screens.",
            standard="The 2.5 GbE port comes up with MAC address pass-through where the laptop supports it. The cable carries only DisplayPort and USB, so Ethernet rides the USB side and costs the screens nothing.",
            expert="2.5 GbE on the USB side; display budget untouched.",
        ), [*data, "usb-hub", "ethernet", *screens(4)], full, load, 9.0, lanes=2, lit=four_sxga, usb=0.2, eth=2.5),
        row("steady", "A desk behind one USB-C cable", L(
            novice="Everything runs: the laptop charges, four small screens show, a drive is copying files. One cable still. The limit a person met today was not the charger but the two lanes.",
            standard="Four screens, a backup to a USB drive, the network and the laptop's power on one cable. The limit met today was pixels, set by two DisplayPort lanes; the watts were settled once, at the contract.",
            expert="Steady: 4 x SXGA60, USB backup, 2.5 GbE; lanes bind, not watts.",
        ), [*data, "usb-hub", "ethernet", *screens(4)], full, load, 15.0, lanes=2, lit=four_sxga, usb=6.0, eth=1.0, ms=1000),
    ]

    states: list[Wd25State] = []
    elapsed = 0
    for i, r in enumerate(rows):
        elapsed += r["ms"]
        pd, v, a, contract = r["contract"]
        lanes = r["lanes"]
        budget = round(stream_budget_gbps(lanes), 3) if lanes else 0.0
        stream = round(sum(mode_gbps(m) for m in r["lit"]), 3)
        usb_up = r["usb"] > 0 or r["eth"] > 0
        data_gbps = WD25.usb_data_gbps if usb_up else 0.0
        host_w, down_w = r["host"], r["down"]
        dock_w = dock_overhead_watts(host_w)
        states.append(
            Wd25State(
                step=i, phase=r["phase"], label=r["label"],
                description=r["description"], active_regions=r["regions"],
                cables_to_host=r["cables"], pd_mode=pd, contract_volts=v,
                contract_amps=a, contract_watts=contract,
                adapter_watts=round(host_w + down_w + dock_w, 3),
                host_watts=host_w, downstream_watts=down_w, dock_watts=dock_w,
                # Laptop to dock: the stream slots plus the USB data rate.
                link_down_gbps=round(budget + data_gbps, 3),
                link_up_gbps=data_gbps, bandwidth_boost=False,
                display_gbps=stream, usb_gbps=r["usb"], pcie_gbps=0.0,
                ethernet_gbps=r["eth"],
                tunnelled_gbps=stream + r["usb"] + r["eth"],  # unrounded: the viz ledger sums the bands
                upstream_gbps=round(r["usb"] * 0.5 + r["eth"] * 0.5, 3),
                displays_lit=len(r["lit"]), ethernet_mbps=2500 if r["eth"] else 0,
                elapsed_ms=elapsed, cycle_cost=r["cost"],
                dp_lanes=lanes, stream_gbps=stream, stream_budget_gbps=budget,
                refused=r["refused"],
            )
        )
    return states


WD25_NOTES: list[str] = [
    L(standard="Dell's user's guide states the two-lane split (HBR3 x 2 lanes, 12.9 Gbps). The 12.76 Gb/s here also takes off the multi-stream slot Dell's figure keeps."),
    L(standard="Dell's guide gives 12.8 Gb/s as the minimum for one 4K screen at 60 Hz, a little above 12.76, and asks for the monitor's multi-stream setting to be off for that row. Reading the two together is this twin's inference."),
    L(standard="The guide's four-screen row is 1280 x 1024; Dell's family brochure, as recorded for this twin, prints 1280 x 720. Both fit two lanes."),
    L(standard="The DSC rows assume 3:1 compression. They fit at that ratio; so would some sets Dell does not list, such as three 4K screens, so compression arithmetic alone does not give Dell's upper limits."),
    L(standard="Dell's guide limits computers with Qualcomm processors to two screens, and lists a smaller DSC table for certain Intel Core Ultra processors."),
]
