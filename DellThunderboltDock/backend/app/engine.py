"""Pure plug-in engine for the Dell Pro Thunderbolt 5 Smart Dock (SD25TB5).

``simulate()`` returns the deterministic trace of one plug-in: a powered dock
with no host, the cable going in, 5 V, the USB Power Delivery contract climbing
its ladder, the Thunderbolt 5 link training, the tunnels opening, displays
lighting, Ethernet coming up, and steady use. Same purity rule as every twin in
this repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock.

Two ledgers are run over every step and ``tests/test_engine.py`` recomputes
both:

* power: ``adapter == host + downstream + dock``. The adapter's DC output goes
  to the laptop, to the dock's downstream ports, or stays in the dock as its
  own draw and conversion loss. Nothing else.
* bandwidth: what the tunnels carry host-to-dock fits in the link's down
  capacity, and what flows back fits in its up capacity.

The contract ladder is real: the voltages and the 5 A cable limit are the USB
Power Delivery 3.1 standard's, the 240 W and 300 W figures are Dell's for this
dock. The watts a laptop actually draws, the dock's own draw, the stream
rates and the timings are illustrative. Dell does not publish the voltage and
current of its step beyond 240 W, so the twin carries ``None`` there.

The one idea is ``cables_to_host``: 0 until the attach, 1 ever after. The
wattage the laptop gets is whatever the handshake on that one cable decides.
"""

from __future__ import annotations

from .leveling import L
from .models import DockState, HostContract

#: The AC adapter's rating (Dell).
ADAPTER_RATING_W = 330.0

#: The cable current limit USB Power Delivery allows (5 A, with a cable rated
#: for it).
PD_MAX_AMPS = 5.0

#: Standard Power Range tops out at 20 V; Extended Power Range adds three
#: fixed voltages (USB PD 3.1).
SPR_VOLTS = 20.0
EPR_VOLTS = (28.0, 36.0, 48.0)

#: Dell's figures for this dock: up to 300 W to Dell systems, up to 240 W to
#: non-Dell systems.
DELL_HOST_W = 300.0
STANDARD_CEILING_W = EPR_VOLTS[-1] * PD_MAX_AMPS  # 240.0

#: Per-port power budgets from Dell's product page, in watts.
DOWNSTREAM_PORT_BUDGETS_W = {
    "usb-a-1": 4.5,
    "usb-a-2": 4.5,
    "usb-a-3": 4.5,
    "usb-a-4": 4.5,
    "usb-c-data": 15.0,
    "usb-c-mfdp": 7.5,
    "tb5-down-1": 15.0,
    "tb5-down-2": 15.0,
}
DOWNSTREAM_BUDGET_W = sum(DOWNSTREAM_PORT_BUDGETS_W.values())  # 70.5

#: Thunderbolt 5 link modes, Gb/s (Intel): symmetric, and Bandwidth Boost.
LINK_SYMMETRIC = (80.0, 80.0)
LINK_BOOST = (120.0, 40.0)

#: One uncompressed 4K 120 Hz 10-bit stream, Gb/s. Illustrative round figure
#: (3840 x 2160 x 120 x 30 bits is 29.9 Gb/s before blanking).
DISPLAY_4K120_GBPS = 32.0

#: What the laptop in the trace asks for under load. Illustrative.
HOST_DEMAND_W = 280.0

#: The fan runs when the dock's own dissipation reaches this. Illustrative.
FAN_ON_W = 15.0

DISPLAY_OUTPUTS = ["dp-1", "dp-2", "hdmi", "usbc-dp"]


def contract_for(host: str) -> tuple[str, float | None, float | None, float]:
    """The contract a class of laptop ends up with: (mode, volts, amps, watts).

    The ladder is the standard's except for the top rung, which is Dell's and
    whose voltage and current are not published.
    """
    if host == "dell-300":
        return ("dell-extended", None, None, DELL_HOST_W)
    if host == "epr-48v":
        return ("epr", 48.0, PD_MAX_AMPS, 48.0 * PD_MAX_AMPS)
    if host == "epr-36v":
        return ("epr", 36.0, PD_MAX_AMPS, 36.0 * PD_MAX_AMPS)
    if host == "epr-28v":
        return ("epr", 28.0, PD_MAX_AMPS, 28.0 * PD_MAX_AMPS)
    if host == "spr-20v":
        return ("spr", SPR_VOLTS, PD_MAX_AMPS, SPR_VOLTS * PD_MAX_AMPS)
    raise ValueError(f"unknown host class {host!r}")


def dock_overhead_watts(host_watts: float) -> float:
    """The dock's own draw with everything running: electronics plus a
    conversion loss that grows with what it passes to the host. Illustrative."""
    return round(4.0 + 0.05 * host_watts, 3)


_HOST_ROWS = [
    ("dell-300", "Dell Pro Max laptop with Thunderbolt 5 (2025 or later)",
     "Dell's figure: up to 300 W to Dell systems. Voltage and current not published."),
    ("epr-48v", "Non-Dell laptop that accepts 48 V (USB PD 3.1 EPR)",
     "Dell's figure: up to 240 W to non-Dell systems; 48 V x 5 A is the standard's ceiling."),
    ("epr-36v", "Laptop whose EPR input stops at 36 V",
     "USB PD 3.1 EPR fixed voltage: 36 V x 5 A."),
    ("epr-28v", "Laptop whose EPR input stops at 28 V",
     "USB PD 3.1 EPR fixed voltage: 28 V x 5 A."),
    ("spr-20v", "Laptop without EPR (Standard Power Range only)",
     "USB PD Standard Power Range: 20 V x 5 A."),
]


def host_contracts(
    demand_watts: float = HOST_DEMAND_W, downstream_watts: float = 16.5
) -> list[HostContract]:
    """The honest contrast: the same dock, the same load, five kinds of
    laptop. Each row's ledger closes the same way the trace's does."""
    rows: list[HostContract] = []
    for host, label, basis in _HOST_ROWS:
        mode, volts, amps, watts = contract_for(host)
        delivered = min(demand_watts, watts)
        rows.append(
            HostContract(
                host=host,
                label=label,
                pd_mode=mode,
                contract_volts=volts,
                contract_amps=amps,
                contract_watts=watts,
                demand_watts=demand_watts,
                delivered_watts=delivered,
                shortfall_watts=round(demand_watts - delivered, 3),
                adapter_watts=round(
                    delivered + downstream_watts + dock_overhead_watts(delivered), 3
                ),
                basis=basis,
            )
        )
    return rows


_POWERED = ["adapter", "power-stage"]
_ATTACHED = ["host", "host-cable", "pd-controller", *_POWERED]


def _steps() -> list[dict]:
    """The plug-in as a list of moments, before the ledgers are run."""
    return [
        dict(
            phase="idle",
            label="Dock on mains power, nothing plugged in",
            description=L(
                novice=(
                    "The dock sits on a desk with its power brick plugged into "
                    "the wall and no laptop attached. It is not switched off. "
                    "A small controller inside is awake, and so is a Wi-Fi "
                    "radio the dock uses only to talk to its owner's IT "
                    "department, which is how Dell says the dock can receive "
                    "settings and firmware updates with no computer connected. "
                    "A keyboard and a webcam are already plugged into the dock "
                    "and get a trickle of power. The whole thing draws about "
                    "four watts, a figure this twin made up to be plausible. "
                    "The counter to watch reads zero: cables to a laptop."
                ),
                plain=(
                    "The dock is on mains power with no laptop attached. Its "
                    "controller and its management Wi-Fi radio are awake: "
                    "Dell says a Pro Smart Dock can be configured and updated "
                    "over Wi-Fi without a PC connected. A keyboard and a "
                    "webcam are plugged in and held in suspend. The adapter "
                    "supplies about 4 W (illustrative). Cables to host: zero."
                ),
                standard=(
                    "The dock is on mains power with no host attached. Its "
                    "controller and its management Wi-Fi radio are awake, "
                    "which is the 'smart' in the name: Dell states that Pro "
                    "Smart Docks can be configured, deployed and updated over "
                    "Wi-Fi without a PC connected, through the Dell Device "
                    "Management Console. A keyboard and a webcam sit on the "
                    "USB ports in suspend, and Dell says the ports are "
                    "powered with or without a host. The 330 W adapter is "
                    "supplying about 4 W (illustrative). The host port is "
                    "cold: no voltage on its power pins until something is "
                    "detected there. Cables to host: 0."
                ),
                technical=(
                    "No host. Dock MCU and management WLAN up (Dell: OTA "
                    "config and firmware via Device Management Console with "
                    "no PC attached). USB devices suspended. Adapter ~4 W "
                    "(illustrative). Upstream VBUS cold. cablesToHost = 0."
                ),
                expert=(
                    "Idle, no host. MCU + mgmt WLAN up, VBUS cold, ~4 W "
                    "(illustr.). cablesToHost = 0."
                ),
            ),
            active_regions=[*_POWERED, "mgmt"],
            cables=0, mode="none", volts=None, amps=None, contract=0.0,
            host=0.0, down=1.0, dock=3.0,
            link=(0.0, 0.0), display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=1000, cost=1,
        ),
        dict(
            phase="attach",
            label="Cable in — two small wires find the attach and the orientation",
            description=L(
                novice=(
                    "The dock's one cable goes into the laptop. A USB-C plug "
                    "fits either way up, so the first job is to work out which "
                    "way it went in. Two small wires in the plug, called the "
                    "configuration channel or CC wires, do this. The dock "
                    "gently pulls them up towards a voltage and the laptop "
                    "pulls them down; when the dock sees one of them pulled "
                    "down, it knows a laptop is there and which way round the "
                    "plug is. Until that moment the power pins in the dock's "
                    "plug carry nothing at all, which is why a loose USB-C "
                    "plug is safe to touch. From here on the counter reads "
                    "one cable, and it never reads two."
                ),
                plain=(
                    "The dock's cable goes into the laptop. USB-C plugs are "
                    "reversible, so the two CC (configuration channel) wires "
                    "settle the orientation first: the dock pulls them up, "
                    "the laptop pulls them down, and whichever wire the dock "
                    "sees pulled down tells it a device is attached and "
                    "which way the plug sits. Until then the power pins are "
                    "dead. Nothing has been negotiated yet. Cables to host: "
                    "one, and it stays one."
                ),
                standard=(
                    "The dock's attached cable goes into the laptop. Before "
                    "any power or data moves, the two CC (configuration "
                    "channel) wires in the USB-C connector do their work. "
                    "The dock, as the power source, holds a pull-up resistor "
                    "(Rp) on each; the laptop, as the sink, holds a "
                    "pull-down (Rd). The dock sees one CC wire drop, waits "
                    "out a debounce interval, and now knows two things: a "
                    "sink is attached, and which way up the plug is. Only "
                    "then does it switch on VBUS, the power pins, which "
                    "were cold until now. Nothing has been negotiated; the "
                    "contract reads 0 W. Cables to host: 1, from here to "
                    "the end of the trace."
                ),
                technical=(
                    "Attach. Source Rp vs sink Rd on CC1/CC2; debounce, "
                    "then attach and orientation are known. VBUS was cold "
                    "(USB-C never energises an empty receptacle). No "
                    "contract. cablesToHost = 1 from this step on."
                ),
                expert=(
                    "Rp/Rd on CC, debounce, orientation. VBUS still cold. "
                    "cablesToHost = 1."
                ),
            ),
            active_regions=[*_ATTACHED, "mgmt"],
            cables=1, mode="none", volts=None, amps=None, contract=0.0,
            host=0.0, down=1.0, dock=3.0,
            link=(0.0, 0.0), display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=150, cost=1,
        ),
        dict(
            phase="vsafe",
            label="5 V first — the default before any contract",
            description=L(
                novice=(
                    "Now the dock switches on power, but only the safest "
                    "amount: five volts, the same gentle voltage every USB "
                    "port has offered for decades. It does not matter that "
                    "this dock can deliver sixty times more. Every USB-C "
                    "connection starts here, so that a phone, a mouse or a "
                    "powerful laptop can all be plugged into the same socket "
                    "without harm. At five volts the most a cable may carry "
                    "is fifteen watts, enough to wake a laptop with a flat "
                    "battery. The dock also knows its own cable is built "
                    "for heavy current, which will matter in a moment. "
                    "Anything more than this has to be asked for."
                ),
                plain=(
                    "The dock turns VBUS on at 5 V, the default every USB-C "
                    "source starts from, whatever it is capable of. The "
                    "strength of its CC pull-up advertises how much current "
                    "the laptop may take without asking: up to 3 A, so 15 W. "
                    "The laptop draws a few watts. Because the host cable is "
                    "attached to the dock, the dock already knows it is "
                    "rated for 5 A and 48 V. More than 15 W needs a "
                    "contract."
                ),
                standard=(
                    "The dock turns VBUS on at 5 V. Every USB-C source starts "
                    "here regardless of what it can do, and the value of its "
                    "CC pull-up advertises the current a sink may draw "
                    "without negotiating: at most 3 A, so 15 W. The laptop "
                    "takes a few watts, enough to run its own power "
                    "delivery controller even with a flat battery. One thing "
                    "is already settled: the host cable is attached to the "
                    "dock (83 cm, per Dell), so the dock knows its rating. "
                    "With a detachable cable this is where the source would "
                    "question the cable's e-marker chip, because anything "
                    "above 3 A or 20 V needs a cable built for it. "
                    "Everything beyond 15 W has to be requested, in "
                    "messages sent over the CC wire."
                ),
                technical=(
                    "vSafe5V. Rp advertises up to 3 A: 15 W implicit, no "
                    "contract yet. Host draws ~7.5 W (illustrative). Cable "
                    "is attached to the dock, so its 5 A / 48 V rating is "
                    "known without an e-marker query. PD messaging starts "
                    "on CC."
                ),
                expert=(
                    "vSafe5V, Rp 3 A = 15 W implicit. Attached 5 A EPR "
                    "cable. PD on CC next."
                ),
            ),
            active_regions=[*_ATTACHED, "mgmt"],
            cables=1, mode="default-5v", volts=5.0, amps=3.0, contract=15.0,
            host=7.5, down=1.0, dock=3.5,
            link=(0.0, 0.0), display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=300, cost=1,
        ),
        dict(
            phase="contract",
            label="First contract — 20 V, 5 A, 100 W",
            description=L(
                novice=(
                    "The dock and the laptop now talk, using short digital "
                    "messages sent along one of those small CC wires. This "
                    "conversation is called USB Power Delivery. The dock "
                    "goes first and lists what it can offer. The laptop picks "
                    "one offer and asks for it. The dock agrees, raises the "
                    "voltage, and says when it is ready. The result is called "
                    "a contract. The first contract cannot go above twenty "
                    "volts at five amps, which is one hundred watts, because "
                    "that is the top of the ordinary range every modern "
                    "USB-C charger and laptop understands. The laptop starts "
                    "charging. A contract is a ceiling, not a delivery: the "
                    "laptop may draw less, never more."
                ),
                plain=(
                    "USB Power Delivery (PD) messages now run over the CC "
                    "wire. The dock sends its list of offers, the laptop "
                    "requests one, the dock accepts, changes the voltage and "
                    "signals ready. That agreement is the contract. The "
                    "first one must be in the Standard Power Range, which "
                    "stops at 20 V and 5 A: 100 W. The laptop draws about "
                    "95 W (illustrative). The contract is a ceiling; the "
                    "laptop decides how much of it to use."
                ),
                standard=(
                    "USB Power Delivery (PD) is a message protocol on the CC "
                    "wire. The dock sends Source_Capabilities, its list of "
                    "voltage and current offers; the laptop answers with a "
                    "Request for one of them; the dock replies Accept, "
                    "moves VBUS to the new voltage, and sends PS_RDY when "
                    "it is stable. That is an explicit contract. The first "
                    "one is always made in the Standard Power Range (SPR), "
                    "whose top rung is 20 V at 5 A: 100 W. The laptop starts "
                    "charging and draws about 95 W (illustrative). Two "
                    "things are worth holding on to. The contract is a "
                    "ceiling, and the sink chooses its draw beneath it. And "
                    "the sink chose the rung: the dock offers, the laptop "
                    "asks."
                ),
                technical=(
                    "PD on CC: Source_Capabilities, Request, Accept, "
                    "PS_RDY. First explicit contract is SPR: 20 V x 5 A = "
                    "100 W. Host draws ~95 W (illustrative). Contract is a "
                    "ceiling; the sink selects the offer."
                ),
                expert=(
                    "SPR contract, 20 V / 5 A / 100 W. Host ~95 W "
                    "(illustr.)."
                ),
            ),
            active_regions=[*_ATTACHED],
            cables=1, mode="spr", volts=20.0, amps=5.0, contract=100.0,
            host=95.0, down=1.0, dock=7.0,
            link=(0.0, 0.0), display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=400, cost=2,
        ),
        dict(
            phase="contract",
            label="Extended Power Range — 48 V, 5 A, 240 W",
            description=L(
                novice=(
                    "One hundred watts is not enough for a large laptop "
                    "working hard, so the laptop asks to go further. A newer "
                    "part of the USB standard, called Extended Power Range, "
                    "allows up to forty-eight volts. Higher voltage is how "
                    "more power gets down a thin cable: the current stays at "
                    "five amps, which is all the cable may carry, and the "
                    "voltage does the climbing. Forty-eight volts times five "
                    "amps is 240 watts, and that is as far as the standard "
                    "goes. Because forty-eight volts deserves more care, "
                    "the laptop has to keep sending a small 'still here' "
                    "message; if those stop, the dock drops back to the "
                    "ordinary range on its own. Any brand of laptop built "
                    "for this can get 240 watts from this dock, by Dell's "
                    "own figure."
                ),
                plain=(
                    "The laptop asks to enter Extended Power Range (EPR), "
                    "the part of USB PD 3.1 that goes above 20 V. The dock "
                    "checks that it, the laptop and the cable are all EPR "
                    "capable, then offers the higher fixed voltages: 28, 36 "
                    "and 48 V. Current stays at 5 A, the cable's limit, so "
                    "48 V gives 240 W, the standard's ceiling. The laptop "
                    "must send keep-alive messages or the dock falls back to "
                    "the standard range. Dell quotes up to 240 W for "
                    "non-Dell systems, which is this rung."
                ),
                standard=(
                    "A hundred watts will not hold a workstation laptop "
                    "under load, so the laptop asks for Extended Power "
                    "Range (EPR), which USB PD 3.1 added above the old 20 V "
                    "limit. It sends an EPR_Mode entry request; the dock "
                    "confirms that source, sink and cable are all "
                    "EPR-capable and then sends a second capabilities list "
                    "with the three EPR fixed voltages, 28, 36 and 48 V. "
                    "The current limit does not move: 5 A is what a USB-C "
                    "cable may carry, so the voltage does the climbing and "
                    "48 V x 5 A = 240 W is the standard's ceiling. EPR is "
                    "held open deliberately: the sink must send a "
                    "keep-alive at intervals, and if they stop the source "
                    "drops back to SPR. This is the rung a non-Dell laptop "
                    "stops on. Dell's figure for this dock is up to 240 W "
                    "to non-Dell systems; a laptop whose input accepts only "
                    "36 V or 28 V stops at 180 W or 140 W."
                ),
                technical=(
                    "EPR_Mode entry: source, sink and cable all EPR-"
                    "capable, then EPR_Source_Capabilities with 28/36/48 V "
                    "fixed. 5 A cable limit holds, so 48 V x 5 A = 240 W, "
                    "the PD 3.1 ceiling. EPR_KeepAlive required or the "
                    "source exits to SPR. Dell: up to 240 W non-Dell. Host "
                    "draws ~230 W (illustrative)."
                ),
                expert=(
                    "EPR entry, 48 V / 5 A / 240 W: the standard's ceiling "
                    "and the non-Dell rung. Keep-alive held."
                ),
            ),
            active_regions=[*_ATTACHED],
            cables=1, mode="epr", volts=48.0, amps=5.0, contract=240.0,
            host=230.0, down=1.0, dock=12.0,
            link=(0.0, 0.0), display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=500, cost=2,
        ),
        dict(
            phase="contract",
            label="Dell's step beyond the standard — up to 300 W",
            description=L(
                novice=(
                    "Here the dock does something the USB standard does not "
                    "describe. Because the laptop on the cable is one of "
                    "Dell's own recent workstation models, the dock raises "
                    "its offer once more, to as much as 300 watts. That is "
                    "Dell's figure, and it applies only to Dell computers; "
                    "a laptop from another maker would have stopped at the "
                    "previous step with 240 watts from the very same dock. "
                    "Dell does not publish how the two recognise each other, "
                    "or what voltage and current they use, so this twin "
                    "shows those two numbers as not published and does not "
                    "guess. What it can say is that the laptop now draws "
                    "about 280 watts through one cable, and that the "
                    "handshake, not the socket, decided that number."
                ),
                plain=(
                    "The dock recognises a Dell laptop and goes one step "
                    "past the standard: up to 300 W, Dell's figure, for "
                    "Dell systems only. How the dock and laptop identify "
                    "each other, and the voltage and current they settle "
                    "on, are not published, so the twin shows them as "
                    "unknown. Simple arithmetic shows why it cannot be an "
                    "ordinary EPR offer: 300 W at 48 V would be 6.25 A, "
                    "more than the 5 A the standard allows. The laptop "
                    "draws about 280 W (illustrative)."
                ),
                standard=(
                    "The last rung is not in the standard. Dell states that "
                    "this dock delivers up to 300 W to Dell systems and up "
                    "to 240 W to non-Dell systems; a Dell channel briefing "
                    "narrows the 300 W case to 2025-and-later Dell Pro Max "
                    "laptops with Thunderbolt 5. The dock has recognised "
                    "such a laptop and raises the ceiling to 300 W. What "
                    "Dell does not publish is how: neither the "
                    "identification step nor the voltage and current of the "
                    "result. The arithmetic says only that it is not a "
                    "plain EPR offer, since 300 W at 48 V would need "
                    "6.25 A and the standard's cable limit is 5 A. The twin "
                    "therefore shows the contract as 300 W with volts and "
                    "amps not published, and invents nothing. The laptop "
                    "draws about 280 W (illustrative). Same dock, same "
                    "cable, same socket: the handshake decided the wattage."
                ),
                technical=(
                    "Dell-only rung: up to 300 W (Dell's figure; non-Dell "
                    "stays at 240 W). Mechanism, voltage and current "
                    "unpublished: 300 W / 48 V = 6.25 A > 5 A, so it is "
                    "not a standard EPR PDO. contractVolts and "
                    "contractAmps are null. Host draws ~280 W "
                    "(illustrative)."
                ),
                expert=(
                    "Dell rung, 300 W; V and A unpublished (null). "
                    "Non-Dell stays at 240 W."
                ),
            ),
            active_regions=[*_ATTACHED],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=1.0, dock=14.0,
            link=(0.0, 0.0), display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=300, cost=2,
        ),
        dict(
            phase="link",
            label="The Thunderbolt 5 link trains — 80 Gb/s each way",
            description=L(
                novice=(
                    "Power is settled, so now for data. The same cable has "
                    "four pairs of high-speed wires, and the laptop and the "
                    "dock have to learn how to talk across them at full "
                    "speed. They send each other test patterns and adjust "
                    "their transmitters and receivers until the signal "
                    "arrives cleanly. This is called link training. When it "
                    "finishes, the cable carries eighty gigabits every "
                    "second in each direction, Intel's figure for "
                    "Thunderbolt 5 and twice what the previous generation "
                    "managed. Nothing useful is flowing yet; the road is "
                    "open but empty. On a real desk the power and data "
                    "conversations overlap in time; the twin shows them one "
                    "after the other so each can be read. The dock is now "
                    "warm enough that its small fan starts."
                ),
                plain=(
                    "Now data. The cable's four high-speed lanes are trained: "
                    "the Thunderbolt 5 routers in the laptop and the dock "
                    "exchange patterns and tune their equalisers until the "
                    "link is clean. Thunderbolt 5 then runs two lanes each "
                    "way at 40 Gb/s, so 80 Gb/s in each direction (Intel). "
                    "No tunnel is open yet, so the link is up and empty. In "
                    "reality power and data bring-up overlap; the twin "
                    "draws them in sequence. The dock's fan starts."
                ),
                standard=(
                    "With power settled, the data path comes up. PD "
                    "messages on the CC wire also select the data mode, "
                    "and both ends enter USB4, the standard Thunderbolt 5 "
                    "is built on. The Thunderbolt 5 router in the dock and "
                    "the one in the laptop then train the link: they "
                    "exchange known patterns over the cable's four "
                    "high-speed lanes and tune their equalisation until "
                    "each lane carries 40 Gb/s cleanly. Two lanes run in "
                    "each direction, so the link stands at 80 Gb/s down "
                    "and 80 Gb/s up (Intel's figures). Nothing is "
                    "tunnelled yet. On real hardware the power ladder and "
                    "this training overlap in time; the twin draws them in "
                    "sequence so each can be read. The dock is now passing "
                    "280 W and dissipating about 15 W itself "
                    "(illustrative), and its fan starts."
                ),
                technical=(
                    "USB4 entry via PD, then lane training and "
                    "equalisation on four lanes at 40 Gb/s. Symmetric mode: "
                    "2 + 2 lanes, 80/80 Gb/s (Intel). No tunnels yet. "
                    "Drawn after the PD ladder; in practice they overlap. "
                    "Dock dissipation ~15 W (illustrative): fan on."
                ),
                expert=(
                    "USB4 v2 link up, 2+2 lanes, 80/80 Gb/s. No tunnels. "
                    "Fan on."
                ),
            ),
            active_regions=[*_ATTACHED, "tb-router", "fan"],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=1.0, dock=15.0,
            link=LINK_SYMMETRIC, display=0.0, usb=0.0, pcie=0.0, eth=0.0, up=0.0,
            displays=0, eth_mbps=0, duration=800, cost=3,
        ),
        dict(
            phase="tunnels",
            label="Tunnels open — DisplayPort, USB 3 and PCIe share one link",
            description=L(
                novice=(
                    "A monitor cable, a USB cable and the kind of connection "
                    "a fast storage drive uses are three different "
                    "languages. Thunderbolt's trick is to wrap each of them "
                    "in its own envelope and send all the envelopes down "
                    "the same wires, then unwrap them at the far end. Each "
                    "wrapped stream is called a tunnel. The laptop's "
                    "software now opens one tunnel for screens, one for "
                    "ordinary USB devices and one for fast devices such as "
                    "drives. The keyboard and the webcam plugged into the "
                    "dock wake up and appear on the laptop, and they draw a "
                    "little more power from the dock now that they are "
                    "working. The amount of data is tiny so far."
                ),
                plain=(
                    "Thunderbolt carries other protocols inside its own "
                    "packets; each is a tunnel. The laptop's connection "
                    "manager opens tunnels for DisplayPort, for USB 3 and "
                    "for PCIe (PCI Express, the bus fast storage uses), all "
                    "on the one trained link. The dock's USB hub appears to "
                    "the laptop, and the keyboard and webcam leave suspend "
                    "and enumerate. They draw about 4.5 W from the dock "
                    "(illustrative). Very little data is flowing yet."
                ),
                standard=(
                    "A Thunderbolt link does not carry DisplayPort, USB or "
                    "PCIe natively; it carries its own packets, and wraps "
                    "each of those protocols inside them. Each wrapped "
                    "stream is a tunnel. The connection manager, software "
                    "on the laptop, now maps the dock's router and opens "
                    "the tunnels this dock needs: DisplayPort for the "
                    "monitor outputs, USB 3 for the hub, and PCIe (PCI "
                    "Express, the bus fast storage uses) for the downstream "
                    "Thunderbolt ports. The hub appears, the keyboard and "
                    "the webcam leave suspend and enumerate, and they now "
                    "draw about 4.5 W from the dock's port rails "
                    "(illustrative). The bandwidth ledger starts here: "
                    "every tunnel's traffic is counted against the same "
                    "80 Gb/s, because there is only one link to count it "
                    "against."
                ),
                technical=(
                    "Connection manager enumerates the dock router and "
                    "sets up DP, USB3 and PCIe tunnels. Hub and USB "
                    "devices enumerate; downstream draw ~4.5 W "
                    "(illustrative). Tunnelled ~0.5 Gb/s of 80. One link, "
                    "one ledger."
                ),
                expert=(
                    "DP/USB3/PCIe tunnels up; hub enumerates. ~0.5 of "
                    "80 Gb/s."
                ),
            ),
            active_regions=[*_ATTACHED, "tb-router", "usb-hub", "fan"],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=4.5, dock=15.5,
            link=LINK_SYMMETRIC, display=0.0, usb=0.5, pcie=0.0, eth=0.0, up=0.5,
            displays=0, eth_mbps=0, duration=600, cost=2,
        ),
        dict(
            phase="displays",
            label="Two displays light — 64 of 80 Gb/s is pixels",
            description=L(
                novice=(
                    "This is the part you actually sit and wait for. Each "
                    "monitor has to tell the laptop what it is and what "
                    "pictures it can show, and then the dock and the "
                    "monitor have to tune their own connection, much as "
                    "the laptop and dock did a moment ago. That takes a "
                    "second or two per screen, far longer than the whole "
                    "power conversation took. Then the pictures appear. "
                    "Two sharp, fast monitors are now running, and pixels "
                    "are heavy: each screen needs about 32 gigabits every "
                    "second, so the two together use 64 of the 80 "
                    "available. Screens are by far the largest thing this "
                    "cable carries. The power did not change at all."
                ),
                plain=(
                    "The slow step. Each monitor reports its identity and "
                    "modes (EDID), then the dock's DisplayPort output "
                    "trains its own link to the monitor. That takes a "
                    "second or more per screen, much longer than the whole "
                    "PD negotiation. Two 4K 120 Hz monitors light. "
                    "Uncompressed 10-bit, each stream is about 32 Gb/s "
                    "(illustrative), so displays use 64 of the link's "
                    "80 Gb/s. Displays are most of what the cable carries."
                ),
                standard=(
                    "The stage you wait for, and the twin's longest dwell. "
                    "Each monitor is discovered through the DisplayPort "
                    "tunnel, reports what it is and what modes it supports "
                    "(its EDID), and then the dock's output trains its own "
                    "DisplayPort link to that monitor. A second or two per "
                    "screen is normal, which is longer than the entire "
                    "power handshake took. Two 4K 120 Hz monitors light "
                    "on the DisplayPort outputs. Sent uncompressed at 10 "
                    "bits per colour, each stream is about 32 Gb/s (an "
                    "illustrative round figure), so pixels now occupy 64 "
                    "of the link's 80 Gb/s down. That is the proportion to "
                    "remember: on a dock, the displays are the bandwidth. "
                    "The power ledger has not moved; the contract was "
                    "settled long before the first frame."
                ),
                technical=(
                    "DP tunnel: hot-plug, EDID, then DP link training per "
                    "output. Longest dwell. 2 x 4K120 10-bit uncompressed "
                    "at ~32 Gb/s each (illustrative) = 64 of 80 Gb/s down. "
                    "Power ledger unchanged."
                ),
                expert=(
                    "2 x 4K120 up, 64/80 Gb/s down. Max dwell: DP "
                    "training."
                ),
            ),
            active_regions=[*_ATTACHED, "tb-router", "usb-hub", "dp-1", "dp-2", "fan"],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=4.5, dock=16.5,
            link=LINK_SYMMETRIC, display=2 * DISPLAY_4K120_GBPS, usb=0.5,
            pcie=0.0, eth=0.0, up=0.5,
            displays=2, eth_mbps=0, duration=2500, cost=5,
        ),
        dict(
            phase="displays",
            label="A third display — Bandwidth Boost turns the link to 120 / 40",
            description=L(
                novice=(
                    "A third monitor is plugged in, and the sums stop "
                    "working: three screens need 96 gigabits a second and "
                    "the cable carries 80 in each direction. Thunderbolt 5 "
                    "has an answer. Of the cable's four fast lanes, two "
                    "have been pointing towards the dock and two back "
                    "towards the laptop. Pictures only travel one way, so "
                    "the link turns one of the returning lanes around. Now "
                    "three lanes carry 120 gigabits a second towards the "
                    "dock and one lane carries 40 back. Intel calls this "
                    "Bandwidth Boost. Nothing was added; the total is the "
                    "same 160 as before, shared out differently. The third "
                    "screen lights, and the price is a narrower road back "
                    "to the laptop."
                ),
                plain=(
                    "A third 4K 120 Hz monitor would bring displays to "
                    "96 Gb/s, more than the 80 Gb/s the link carries each "
                    "way. Thunderbolt 5 answers with Bandwidth Boost "
                    "(Intel): one of the two returning lanes is turned "
                    "around, giving three lanes down at 120 Gb/s and one "
                    "up at 40 Gb/s. The four lanes still total 160 Gb/s. "
                    "The third display lights on the HDMI output. The cost "
                    "is that everything coming back to the laptop now "
                    "shares 40 Gb/s."
                ),
                standard=(
                    "A third 4K 120 Hz monitor goes onto the HDMI output, "
                    "and three uncompressed streams come to 96 Gb/s, more "
                    "than the 80 Gb/s the link carries each way. "
                    "Thunderbolt 5's answer is Bandwidth Boost, Intel's "
                    "name for the asymmetric mode of USB4 version 2. The "
                    "link has four lanes of 40 Gb/s; instead of two each "
                    "way, it turns one around, so three lanes carry "
                    "120 Gb/s towards the dock and one carries 40 Gb/s "
                    "back. Capacity is conserved, not created: 80 + 80 "
                    "and 120 + 40 are both 160. Displays now take 96 of "
                    "120 Gb/s down. The trade is on the return path, where "
                    "a webcam, a drive being read and incoming network "
                    "traffic must now share 40 Gb/s instead of 80. (A "
                    "fourth display, which Dell lists as supported, would "
                    "need compression; the twin stops at three.)"
                ),
                technical=(
                    "3 x 32 = 96 Gb/s > 80, so the link goes asymmetric "
                    "(USB4 v2; Intel: Bandwidth Boost): 3 lanes down, 1 "
                    "up, 120/40 Gb/s. Sum conserved at 160. Displays 96 "
                    "of 120 down; upstream shares 40. Third stream on "
                    "HDMI."
                ),
                expert=(
                    "Third 4K120: asymmetric 120/40, sum still 160. "
                    "Displays 96/120."
                ),
            ),
            active_regions=[
                *_ATTACHED, "tb-router", "usb-hub", "dp-1", "dp-2", "hdmi", "fan",
            ],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=4.5, dock=17.0,
            link=LINK_BOOST, display=3 * DISPLAY_4K120_GBPS, usb=0.5,
            pcie=0.0, eth=0.0, up=0.5,
            displays=3, eth_mbps=0, duration=1500, cost=3,
        ),
        dict(
            phase="network",
            label="Ethernet up — 2.5 GbE, with the laptop's own address",
            description=L(
                novice=(
                    "The dock has a socket for a wired network cable, and "
                    "the network chip behind it now agrees a speed with the "
                    "office switch: 2.5 gigabits a second. There is a "
                    "wrinkle that matters in offices. Every network chip "
                    "has its own permanent address, called a MAC address, "
                    "and many company networks only admit addresses they "
                    "know. If the dock used its own address, the network "
                    "would see the dock, not the person's laptop. So the "
                    "dock can borrow the laptop's address instead, a "
                    "feature Dell calls MAC address pass-through. The "
                    "network now sees this laptop, whichever desk it is "
                    "plugged in at. The dock also reports in to its "
                    "management service."
                ),
                plain=(
                    "The dock's Ethernet controller negotiates 2.5 Gb/s "
                    "with the switch and appears to the laptop through the "
                    "link. With MAC address pass-through, a feature Dell "
                    "lists for this dock, the port uses the laptop's "
                    "system MAC address in place of the dock's own, so a "
                    "network that admits known machines sees the laptop at "
                    "any desk. Dell also lists Wake-on-LAN and PXE boot "
                    "through the dock. A backup to a server starts and "
                    "fills the port."
                ),
                standard=(
                    "The dock's Ethernet controller negotiates 2.5 Gb/s "
                    "with the switch and reaches the laptop through one of "
                    "the tunnels; Dell does not publish whether it sits on "
                    "the USB or the PCIe side, so the twin counts its "
                    "traffic as its own line in the ledger. The feature "
                    "that matters in an office is MAC address "
                    "pass-through: every network controller has its own "
                    "hardware (MAC) address, and a network that admits "
                    "only known addresses would otherwise see the dock "
                    "instead of the person. With pass-through the port "
                    "presents the laptop's system address. Dell lists "
                    "Wake-on-LAN and PXE network boot through the dock as "
                    "well. A backup to a file server begins and fills the "
                    "port at 2.5 Gb/s, a rounding error beside the "
                    "displays. The dock's management controller checks in "
                    "with the Dell Device Management Console."
                ),
                technical=(
                    "2.5GBASE-T autonegotiated; controller reached through "
                    "the link (USB or PCIe side unpublished, so carried as "
                    "its own ledger line). MAC address pass-through, "
                    "Wake-on-LAN, PXE per Dell. 2.5 Gb/s of traffic: "
                    "99 of 120 Gb/s down in use. Management check-in."
                ),
                expert=(
                    "2.5 GbE up, MAC pass-through. 99/120 Gb/s down."
                ),
            ),
            active_regions=[
                *_ATTACHED, "tb-router", "usb-hub", "dp-1", "dp-2", "hdmi",
                "ethernet", "mgmt", "fan",
            ],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=4.5, dock=17.5,
            link=LINK_BOOST, display=3 * DISPLAY_4K120_GBPS, usb=0.5,
            pcie=0.0, eth=2.5, up=0.6,
            displays=3, eth_mbps=2500, duration=2000, cost=2,
        ),
        dict(
            phase="steady",
            label="Steady — everything on one cable",
            description=L(
                novice=(
                    "Everything is running. A fast external drive on one of "
                    "the dock's own Thunderbolt sockets is receiving a "
                    "backup, three monitors are lit, the network is busy, "
                    "and the laptop is working hard while charging. Look at "
                    "the two sets of sums. For power: the brick supplies "
                    "about 314 watts, of which 280 go to the laptop, 16.5 "
                    "to the things plugged into the dock, and 18 stay in "
                    "the dock as its own running cost. Those three add up "
                    "to the first number exactly. Only the last 18 watts "
                    "warm the dock; the rest leaves again. For data: the "
                    "screens, the drive, the network and the USB devices "
                    "together use about 110 of the 120 gigabits a second "
                    "available. And the counter still reads one cable."
                ),
                plain=(
                    "Steady state under load. An NVMe drive on a downstream "
                    "Thunderbolt 5 port takes a backup at about 10.8 Gb/s "
                    "over the PCIe tunnel. Power ledger: adapter 314.5 W = "
                    "laptop 280 + downstream ports 16.5 + dock 18 (all "
                    "illustrative). Only the dock's 18 W becomes heat in "
                    "the dock. Bandwidth ledger: 96 display + 10.8 PCIe + "
                    "2.5 Ethernet + 0.5 USB = 109.8 of 120 Gb/s down. "
                    "Cables to host: one."
                ),
                standard=(
                    "Steady state under load, and both ledgers on show. An "
                    "NVMe drive on one of the downstream Thunderbolt 5 "
                    "ports takes a backup at about 10.8 Gb/s through the "
                    "PCIe tunnel and draws 12 W from its port. Power: the "
                    "adapter supplies 314.5 W, which is the laptop's 280 W "
                    "plus 16.5 W to the downstream ports plus 18 W for the "
                    "dock itself, exactly. Of those, only the dock's 18 W "
                    "becomes heat inside the dock; a 330 W adapter does "
                    "not make a 330 W heater, because most of what goes in "
                    "comes out again down a cable. Bandwidth: 96 Gb/s of "
                    "displays, 10.8 of PCIe, 2.5 of Ethernet and 0.5 of "
                    "USB come to 109.8 of the 120 Gb/s the boosted link "
                    "carries down. All of it, and the 280 W, on the one "
                    "cable the counter has been showing since the attach. "
                    "The watts and rates are illustrative; the identities "
                    "are checked on every step."
                ),
                technical=(
                    "Under load. Power: 314.5 = 280 host + 16.5 downstream "
                    "+ 18.0 dock, under the 330 W rating; dock heat = 18 W "
                    "only. Bandwidth down: 96 + 10.8 + 2.5 + 0.5 = 109.8 "
                    "of 120 Gb/s; up 1.6 of 40. cablesToHost = 1. Figures "
                    "illustrative, identities asserted."
                ),
                expert=(
                    "314.5 W = 280 + 16.5 + 18. 109.8/120 Gb/s down. One "
                    "cable."
                ),
            ),
            active_regions=[
                *_ATTACHED, "tb-router", "usb-hub", "dp-1", "dp-2", "hdmi",
                "ethernet", "tb-down", "fan",
            ],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=280.0, down=16.5, dock=18.0,
            link=LINK_BOOST, display=3 * DISPLAY_4K120_GBPS, usb=0.5,
            pcie=10.8, eth=2.5, up=1.6,
            displays=3, eth_mbps=2500, duration=5000, cost=2,
        ),
        dict(
            phase="steady",
            label="Battery full — the draw falls, the contract stays",
            description=L(
                novice=(
                    "An hour and a half later the laptop's battery is full "
                    "and the heavy job has finished. The laptop now takes "
                    "about 95 watts, a third of what it took before. "
                    "Nobody renegotiated anything. The agreement is still "
                    "for up to 300 watts; the laptop is simply using less "
                    "of it, the way a tap that can run fast is not always "
                    "turned fully on. The power brick supplies less, the "
                    "dock runs cooler, and its fan stops. The screens, the "
                    "network and the drive carry on exactly as before. The "
                    "dock tells its management service that all is well. "
                    "One cable went in at the start, and one cable is "
                    "still all there is."
                ),
                plain=(
                    "Ninety minutes on, the battery is full and the load has "
                    "eased: the laptop draws about 95 W. The contract is "
                    "unchanged at 300 W, because a contract is a ceiling "
                    "and the sink sets the draw. Adapter output falls to "
                    "120.25 W, the dock's own share to under 9 W, and the fan "
                    "stops. Displays, Ethernet and the drive continue. The "
                    "management controller reports to the Dell Device "
                    "Management Console."
                ),
                standard=(
                    "Ninety minutes later the battery is full and the "
                    "workload has eased, so the laptop draws about 95 W. "
                    "Nothing was renegotiated: the contract still reads "
                    "300 W, because a contract is a ceiling the source "
                    "must be ready to honour, and the sink decides the "
                    "draw from moment to moment. The ledger follows the "
                    "draw, not the contract. The adapter now supplies "
                    "120.25 W, the dock's own share falls to under 9 W, and the "
                    "fan stops. The displays, the network and the drive "
                    "are untouched, since the bandwidth ledger never "
                    "depended on the wattage. The management controller "
                    "reports firmware version and status to the Dell "
                    "Device Management Console, where an administrator can "
                    "set a firmware policy for the whole fleet (Dell's "
                    "description). One cable throughout."
                ),
                technical=(
                    "Battery full: host ~95 W under an unchanged 300 W "
                    "contract (ceiling, not draw). Adapter 120.25 = 95 + "
                    "16.5 + 8.75; dock below fan threshold, fan off. "
                    "Bandwidth ledger unchanged. Management check-in to "
                    "the Device Management Console."
                ),
                expert=(
                    "Host 95 W, contract still 300 W. 120.25 = 95 + 16.5 + "
                    "8.75. Fan off."
                ),
            ),
            active_regions=[
                *_ATTACHED, "tb-router", "usb-hub", "dp-1", "dp-2", "hdmi",
                "ethernet", "tb-down", "mgmt",
            ],
            cables=1, mode="dell-extended", volts=None, amps=None, contract=300.0,
            host=95.0, down=16.5, dock=8.75,
            link=LINK_BOOST, display=3 * DISPLAY_4K120_GBPS, usb=0.5,
            pcie=10.8, eth=2.5, up=1.6,
            displays=3, eth_mbps=2500, duration=5_400_000, cost=2,
        ),
    ]


def simulate() -> list[DockState]:
    """The plug-in as pure data, with both ledgers run over it."""
    states: list[DockState] = []
    elapsed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        down, up = s["link"]
        tunnelled = s["display"] + s["usb"] + s["pcie"] + s["eth"]
        states.append(
            DockState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                cables_to_host=s["cables"],
                pd_mode=s["mode"],
                contract_volts=s["volts"],
                contract_amps=s["amps"],
                contract_watts=s["contract"],
                adapter_watts=round(s["host"] + s["down"] + s["dock"], 3),
                host_watts=s["host"],
                downstream_watts=s["down"],
                dock_watts=s["dock"],
                link_down_gbps=down,
                link_up_gbps=up,
                bandwidth_boost=(down, up) == LINK_BOOST,
                display_gbps=s["display"],
                usb_gbps=s["usb"],
                pcie_gbps=s["pcie"],
                ethernet_gbps=s["eth"],
                tunnelled_gbps=round(tunnelled, 3),
                upstream_gbps=s["up"],
                displays_lit=s["displays"],
                ethernet_mbps=s["eth_mbps"],
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
