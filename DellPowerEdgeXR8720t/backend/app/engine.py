"""Pure cell-site bring-up engine for the PowerEdge XR8720t.

``simulate()`` returns the deterministic trace of a Cloud RAN cell site
coming up on one sled, from no DC to sectors on air. Same purity rule as
every other twin in this repo: no FastAPI, no IO, no timers, no randomness.
The frontend owns the playback clock; each ``CellSiteState`` is plain data.
``cycle_cost`` marks the long stage (the clock locking to the network) so the
UI dwells on it.

Three counters carry the argument and none of them is typed in:

``servers_per_site`` is ``servers_needed(SITE, SLED)``: the site's port and
core demand divided into one sled's capacity, rounded up, whichever is
larger. The sled's capacity (24 ports, 72 cores) is Dell's. The site's
demand is illustrative, chosen inside the 16 to 24 ports Dell's blog says
demanding sites need. The same function returns 2 for a sled with half the
ports, and 2 for the 40-core processor option, and the tests check both.

``accelerator_cards`` is counted from ``FITTED_CARDS``, the cards in the
drawn build. Both are Ethernet cards, so the count is 0.

``unsynced_sectors`` is the number of sectors transmitting while the clock
is not locked, computed from the two fields it depends on.

What is sourced and what is not: Dell documents the parts (the processor
with vRAN Boost, the port count, the E830 adapters with PTP and SyncE, the
timing connectors). The bring-up order here is this twin's reading of how a
distributed unit is commonly brought up, not a published Dell sequence, and
the sector count, the site's demand and every wattage and timing are
illustrative.
"""

from __future__ import annotations

from . import fronthaul as fh
from .leveling import L
from .models import CellSiteState, SiteArithmetic

FANS = [f"fan-{i}" for i in range(1, 5)]
DIMMS = ["dimm-a", "dimm-b"]
OCP_CARDS = ["ocp-1", "ocp-2"]
EMBEDDED = "ports-embedded"
ALWAYS_ON = ["power-in", "mgmt"]

#: SFP28 cages per port-bearing region (Dell's product page).
PORTS_PER_REGION: dict[str, int] = {EMBEDDED: 8, "ocp-1": 8, "ocp-2": 8}

#: The cards fitted in the drawn build, by what they do. A build with a
#: separate layer-1 accelerator would list it here.
FITTED_CARDS: dict[str, str] = {"ocp-1": "ethernet", "ocp-2": "ethernet"}
ACCELERATOR_ROLE = "layer1-accelerator"

#: One XR8720t in the network-optimized build with the 72-core processor
#: (Dell's figures).
SLED = {"ports": sum(PORTS_PER_REGION.values()), "cores": 72}

#: The 40-core (HCC) processor option, same ports (Dell lists up to 40).
SLED_HCC = {"ports": SLED["ports"], "cores": 40}

#: The unnamed previous generation, from Dell's blog: this sled has "double
#: the ports and more than double the cores". Half the ports is 12; 32 cores
#: is this twin's figure, consistent with "more than double" (72 / 32 = 2.25).
PREVIOUS_SLED = {"ports": SLED["ports"] // 2, "cores": 32}

#: An illustrative three-sector site. None of these is a Dell figure.
SITE = {
    "sectors": 3,
    "radios_per_sector": 6,
    "transport_ports": 2,       # midhaul/backhaul, which also carry timing
    "cores_per_sector": 16,     # layer 1 and layer 2, dedicated
    "shared_cores": 6,          # operating system, platform, management
    "carrier_mhz": 100,         # DCI-239: what each radio's link carries
    "streams_per_radio": 4,     # spatial streams on the fronthaul
    "bfp_bits": 9,              # block floating point width, one common choice
}

#: Illustrative ceiling for iDRAC alone on standby power.
STANDBY_MAX_WATTS = 25

#: Both shared chassis supplies are 1,400 W (Dell); the sled must fit one.
PSU_WATTS = 1400


def radio_peak_gbps(site: dict[str, int]) -> float:
    """One radio's fronthaul with every symbol full (DCI-239, an estimate)."""
    return fh.radio_gbps(
        site["streams_per_radio"],
        bw_mhz=site["carrier_mhz"],
        bfp_bits=site["bfp_bits"],
    )


def ports_per_radio(site: dict[str, int]) -> int:
    """1 for the twin's site, because a 4-stream radio fits one port. A
    demand with no stream count (``reach.pooled_demand``) already counts
    links, so each entry is one port."""
    if "streams_per_radio" not in site:
        return 1
    return fh.ports_for(radio_peak_gbps(site))


def fronthaul_peak_gbps(site: dict[str, int]) -> float:
    """All of the site's radios together."""
    return site["sectors"] * site["radios_per_sector"] * radio_peak_gbps(site)


def fronthaul_ports_needed(site: dict[str, int]) -> int:
    """Ports for the radios: each takes as many as its traffic fills."""
    return site["sectors"] * site["radios_per_sector"] * ports_per_radio(site)


def ports_needed(site: dict[str, int]) -> int:
    return fronthaul_ports_needed(site) + site["transport_ports"]


def cores_needed(site: dict[str, int]) -> int:
    return site["sectors"] * site["cores_per_sector"] + site["shared_cores"]


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def servers_needed(site: dict[str, int], sled: dict[str, int]) -> int:
    """Sleds a site needs: enough ports and enough cores, whichever asks
    for more. The hero counter is this function applied to SITE and SLED."""
    return max(
        _ceil_div(ports_needed(site), sled["ports"]),
        _ceil_div(cores_needed(site), sled["cores"]),
        1,
    )


def accelerator_cards(cards: dict[str, str]) -> int:
    """Fitted cards whose job is layer-1 acceleration."""
    return sum(1 for role in cards.values() if role == ACCELERATOR_ROLE)


def unsynced_sectors(
    sectors_on_air: int, timing_locked: bool, within_budget: bool = False
) -> int:
    """Sectors transmitting while the clock is neither locked nor, in
    holdover, still inside its time-error budget (DCI-144). A trace that put
    a carrier on air early, or kept one on air past the budget, would show it
    here."""
    return 0 if (timing_locked or within_budget) else sectors_on_air


def site_arithmetic() -> SiteArithmetic:
    """The sum behind ``servers_per_site``, as data for the UI."""
    radio = radio_peak_gbps(SITE)
    return SiteArithmetic(
        sectors=SITE["sectors"],
        fronthaul_ports_needed=fronthaul_ports_needed(SITE),
        transport_ports_needed=SITE["transport_ports"],
        ports_needed=ports_needed(SITE),
        cores_needed=cores_needed(SITE),
        sled_ports=SLED["ports"],
        sled_cores=SLED["cores"],
        servers_per_site=servers_needed(SITE, SLED),
        previous_ports=PREVIOUS_SLED["ports"],
        previous_cores=PREVIOUS_SLED["cores"],
        previous_servers_per_site=servers_needed(SITE, PREVIOUS_SLED),
        hcc_cores=SLED_HCC["cores"],
        hcc_servers_per_site=servers_needed(SITE, SLED_HCC),
        note=(
            "The sled's 24 ports and 72 cores are Dell's figures. The site "
            "(3 sectors, 6 radios each, 16 cores per sector) is "
            "illustrative; Dell publishes no sector count. The previous "
            "sled is unnamed by Dell: 12 ports is half of 24, and 32 cores "
            "is this twin's figure, consistent with Dell's 'more than "
            "double the cores'."
        ),
        carrier_mhz=SITE["carrier_mhz"],
        streams_per_radio=SITE["streams_per_radio"],
        bfp_bits=SITE["bfp_bits"],
        radio_peak_gbps=round(radio, 2),
        port_gbps=fh.PORT_GBPS,
        busiest_port_percent=round(
            100 * radio / ports_per_radio(SITE) / fh.PORT_GBPS, 1
        ),
        fronthaul_rows=fh.rows(SITE["carrier_mhz"]),
        fronthaul_note=fh.NOTE,
        fronthaul_sources=fh.SOURCES,
    )


def _state(
    *,
    locked: bool,
    sectors: int = 0,
    **fields,
) -> CellSiteState:
    return CellSiteState(
        timing_locked=locked,
        sectors_on_air=sectors,
        unsynced_sectors=unsynced_sectors(sectors, locked),
        accelerator_cards=accelerator_cards(FITTED_CARDS),
        servers_per_site=servers_needed(SITE, SLED),
        fronthaul_peak_gbps=(
            round(fronthaul_peak_gbps(SITE), 1) if fields["fronthaul_links_up"] else None
        ),
        **fields,
    )


def simulate() -> list[CellSiteState]:
    """The cell site's journey from no DC to sectors on air, as pure data."""
    fronthaul = fronthaul_ports_needed(SITE)
    cores = SLED["cores"]
    sectors = SITE["sectors"]
    everything = [
        "timing", *OCP_CARDS, EMBEDDED, "mgmt", *DIMMS, "cores",
        "vran-boost", "m2", *FANS, "power-in",
    ]
    return [
        _state(
            step=0,
            phase="off",
            label="Sled seated, no DC",
            description=L(
                novice=(
                    "The server is in place in a cabinet at the foot of a "
                    "phone mast, with no power yet. Look at how it is laid "
                    "out, front on the left. Every socket a cable goes into "
                    "is on the front: 24 network ports in three groups of "
                    "eight, a few small round connectors for clock signals "
                    "at the top, and the management ports at the bottom. "
                    "Behind them is one large processor with memory on "
                    "either side. Inside the processor's outline is a "
                    "smaller block labelled vRAN Boost. In earlier designs "
                    "that was a separate card. At the back are four fans and "
                    "the power connection. There is no power supply in the "
                    "sled itself; it comes from the cabinet it slides into. "
                    "Nothing is running."
                ),
                plain=(
                    "The XR8720t sled is seated in its XR8000r chassis with "
                    "no DC applied. Front to rear: the front face holds the "
                    "timing connectors, two network cards and the embedded "
                    "ports (24 SFP28 ports in all) and the management "
                    "ports. Behind them sits one Xeon 6 SoC between two "
                    "banks of memory, with the vRAN Boost accelerator "
                    "inside the processor package where older builds had a "
                    "card. Fans and the power feed from the chassis are at "
                    "the rear. Every counter reads zero except the two that "
                    "describe the build: no accelerator cards, one server "
                    "for the site."
                ),
                standard=(
                    "The sled is seated in the XR8000r chassis with no DC. "
                    "Front to rear it is a face of connectors (SMA timing "
                    "connectors, two OCP network cards and the embedded "
                    "ports for 24 SFP28 in all, and the iDRAC ports), then "
                    "one Xeon 6 SoC flanked by two banks of four DDR5 "
                    "slots, then four fan modules and the DC feed from the "
                    "chassis's shared supplies. The vRAN Boost accelerator "
                    "is drawn inside the processor's outline, and the build "
                    "has no PCIe slot where a separate accelerator would "
                    "go. Two counters are already settled, because they "
                    "describe the build and not the moment. Accelerator "
                    "cards is counted from the fitted cards and is 0. "
                    "Servers per site is computed from an illustrative "
                    "three-sector site (20 ports and 54 cores) against the "
                    "sled's 24 ports and 72 cores, and is 1."
                ),
                technical=(
                    "No DC. Network-optimized sled: SMA ePPS/GNSS, 8 "
                    "embedded SFP28, two 8-port DSFF OCP cards (E830), "
                    "iDRAC ports on the front; one Xeon 6 SoC with "
                    "integrated vRAN Boost, 8 DDR5; four fan modules; DC "
                    "from the chassis. acceleratorCards 0 (counted from "
                    "fitted cards), serversPerSite 1 (20 ports and 54 cores "
                    "of illustrative demand against 24 and 72)."
                ),
                expert="No DC. 24x SFP28 front, Xeon 6 SoC with vRAN Boost. Cards 0, servers 1.",
            ),
            active_regions=[],
            power_watts=0,
            fan_percent=0,
            cores_online=0,
            frequency_locked=False,
            locked=False,
            fronthaul_links_up=0,
            phy_running=False,
            elapsed_seconds=0,
        ),
        _state(
            step=1,
            phase="power",
            label="DC applied: iDRAC wakes on standby power",
            description=L(
                novice=(
                    "Power is switched on at the cabinet. Phone sites run "
                    "on 48-volt direct current, the same kind of power a "
                    "battery gives, because the site's backup is a bank of "
                    "batteries and this way the equipment runs straight "
                    "from them. The cabinet's two power supplies feed the "
                    "sled through the connector at the back. Only one "
                    "small part wakes: the management controller, a tiny "
                    "computer whose job is to let an engineer far away "
                    "switch the server on, watch it and repair its "
                    "software. It takes about a minute to start and draws "
                    "about as much as a small lamp. Both figures are "
                    "illustrative. Nobody has to be at the mast for any of "
                    "what follows."
                ),
                plain=(
                    "The chassis gets -48 V DC, the standard telecom supply "
                    "backed by the site's batteries. Its two shared 1,400 W "
                    "supplies feed the sled through the rear connector. On "
                    "standby power only iDRAC, the management controller, "
                    "wakes; it boots in about a minute and draws about "
                    "12 W (both illustrative). The processor, memory and "
                    "fans have nothing yet. From here an operator can "
                    "reach the sled remotely, which matters at a site "
                    "nobody visits."
                ),
                standard=(
                    "The chassis is fed -48 V DC and its two shared 1,400 W "
                    "supplies come up. The sled has no supply of its own; "
                    "standby power reaches it through the rear connector "
                    "and wakes iDRAC, the management controller, which "
                    "boots in about a minute at about 12 W (both "
                    "illustrative). Nothing else draws power. This step is "
                    "the same in any PowerEdge, and it matters more here "
                    "than in a data hall: a cell site is unattended, so "
                    "every later step is either automatic or driven "
                    "through this controller. The R770 twin in this repo "
                    "shows the newer design in which the controller is a "
                    "separate card and verifies the firmware before the "
                    "host gets power; Dell's page for this sled lists a "
                    "silicon root of trust and signed firmware, and the "
                    "twin does not draw that sequence again."
                ),
                technical=(
                    "-48 VDC to the chassis; two shared 1,400 W PSUs up; "
                    "standby rail to the sled. iDRAC boots, ~60 s, ~12 W "
                    "(illustrative). Host rails off, fans 0%. Silicon root "
                    "of trust and signed firmware are listed by Dell; that "
                    "sequence is the R770 twin's subject, not drawn here."
                ),
                expert="-48 VDC, chassis PSUs up, iDRAC on standby, ~12 W (illustrative). Host off.",
            ),
            active_regions=[*ALWAYS_ON],
            power_watts=12,
            fan_percent=0,
            cores_online=0,
            frequency_locked=False,
            locked=False,
            fronthaul_links_up=0,
            phy_running=False,
            elapsed_seconds=60,
        ),
        _state(
            step=2,
            phase="boot",
            label="Main power and memory training",
            description=L(
                novice=(
                    "The management controller switches the main computer "
                    "on. The fans start, and the processor begins by "
                    "tuning its memory. Memory modules trade signals with "
                    "the processor billions of times a second, and at that "
                    "speed the exact timing is a little different for every "
                    "slot, so the server sends test patterns to each module "
                    "and adjusts until they come back clean. With eight "
                    "modules that takes a minute or two here, an "
                    "illustrative figure. In a big data-center server this "
                    "is the longest wait of the whole start-up. Here it is "
                    "not, and the step that takes longer is coming."
                ),
                plain=(
                    "iDRAC powers the host on. The fans start, the Xeon 6 "
                    "SoC comes out of reset and begins POST (power-on "
                    "self-test), most of which is DDR5 memory training: "
                    "calibrating signal timing for each of the eight "
                    "modules. That takes about 90 seconds here "
                    "(illustrative). All 72 cores come up. Power rises to "
                    "about 180 W (illustrative). In the R770 twin memory "
                    "training is the longest stage; this sled has a "
                    "quarter of the slots, and a longer wait later."
                ),
                standard=(
                    "iDRAC asserts power-on, the fan modules start, and the "
                    "Xeon 6 SoC begins POST (power-on self-test). Most of "
                    "POST is DDR5 training: for each of the eight modules "
                    "the firmware sweeps timing and voltage settings and "
                    "keeps the ones that read back clean at speed. With "
                    "eight slots, one per memory channel, that is about 90 "
                    "seconds in this trace (illustrative), against the two "
                    "minutes the R770 twin spends on 32. The 72 cores come "
                    "online and the sled draws about 180 W (illustrative). "
                    "Nothing on the front face is in use yet except the "
                    "management port. A distributed unit is a server "
                    "first, and it boots like one."
                ),
                technical=(
                    "Power-on from iDRAC; fans 40%; POST with DDR5 "
                    "training, 8 DIMMs at 1DPC, ~90 s (illustrative). "
                    "coresOnline 0 to 72. ~180 W (illustrative). No data "
                    "port in use."
                ),
                expert="Host on, DDR5 training x8, ~90 s, ~180 W (illustrative). 72 cores up.",
            ),
            active_regions=[*ALWAYS_ON, "cores", *DIMMS, *FANS],
            power_watts=180,
            fan_percent=40,
            cores_online=cores,
            frequency_locked=False,
            locked=False,
            fronthaul_links_up=0,
            phy_running=False,
            elapsed_seconds=150,
        ),
        _state(
            step=3,
            phase="boot",
            label="Real-time OS and DU software load",
            description=L(
                novice=(
                    "The server loads its operating system from a small "
                    "solid-state drive inside it. This is a special kind of "
                    "operating system, called real-time, that can promise "
                    "a task will run within a few millionths of a second "
                    "of when it is due. Radio signals do not wait, so the "
                    "promise matters. On top of it the server starts the "
                    "software that will make it part of the phone network. "
                    "That software, called a distributed unit, comes from "
                    "a radio company such as Ericsson or Samsung, not from "
                    "Dell. The software is loaded, and it does nothing on "
                    "the radio side yet, because it has no reliable clock."
                ),
                plain=(
                    "The firmware hands over to a real-time Linux on the "
                    "M.2 drive; Dell lists Wind River, Red Hat, SUSE and "
                    "Ubuntu options. A container platform starts and "
                    "pulls up the distributed unit (DU) software, which "
                    "comes from a RAN vendor (Dell's release quotes "
                    "Ericsson and Samsung). Most cores are set aside for "
                    "the DU's real-time threads. The software is loaded "
                    "and idle: it cannot start radio work until the clock "
                    "is locked. About 240 W (illustrative)."
                ),
                standard=(
                    "UEFI boots a real-time Linux from the internal M.2 "
                    "drive (Dell lists Wind River, Red Hat Enterprise "
                    "Linux, SUSE and Ubuntu, with real-time variants), and "
                    "a container platform brings up the distributed unit "
                    "(DU) software. The DU is the RAN vendor's code, not "
                    "Dell's; the release carries statements from Ericsson "
                    "and Samsung about running theirs on this sled. The "
                    "platform isolates most of the 72 cores for the DU's "
                    "real-time threads and leaves a few for the operating "
                    "system. The DU is loaded and waiting. It will not "
                    "configure a cell until it has a clock it can trust, "
                    "and that is the next phase. The sled draws about "
                    "240 W (illustrative)."
                ),
                technical=(
                    "UEFI boot from M.2 NVMe into an RT kernel; CaaS up; "
                    "DU pods scheduled on isolated cores. No cell "
                    "configured: the DU waits on timing. ~240 W "
                    "(illustrative). OS list per Dell; DU from the RAN "
                    "vendor."
                ),
                expert="RT Linux from M.2, CaaS, DU pods on isolated cores, waiting on sync. ~240 W.",
            ),
            active_regions=[*ALWAYS_ON, "cores", *DIMMS, "m2", *FANS],
            power_watts=240,
            fan_percent=45,
            cores_online=cores,
            frequency_locked=False,
            locked=False,
            fronthaul_links_up=0,
            phy_running=False,
            elapsed_seconds=240,
        ),
        _state(
            step=4,
            phase="timing",
            label="Frequency lock over SyncE",
            description=L(
                novice=(
                    "Now the server sets its clock, and it does it in two "
                    "stages. The first is about speed. Every computer "
                    "clock is driven by a tiny crystal that ticks a little "
                    "fast or slow, and drifts with temperature. Two of the "
                    "network ports are linked back to the phone company's "
                    "network, and the signal arriving on them carries a "
                    "very steady beat that traces back to an atomic clock. "
                    "The server's network hardware listens to that beat "
                    "and adjusts its own crystal until the two tick at "
                    "exactly the same rate. This takes about a minute "
                    "here, an illustrative figure. The clock now runs at "
                    "the right speed, and it does not yet show the right "
                    "time."
                ),
                plain=(
                    "Timing starts with frequency. Two of the embedded "
                    "ports carry the transport links toward the operator's "
                    "network. Those links run SyncE (Synchronous Ethernet), "
                    "in which the line's own bit clock is traceable to a "
                    "reference clock upstream. The sled's network hardware "
                    "recovers that clock and steers its oscillator to it, "
                    "so the sled now ticks at the network's rate. About a "
                    "minute here (illustrative). Frequency is locked; "
                    "phase and time of day are not, so the timing-locked "
                    "flag is still false."
                ),
                standard=(
                    "The sled is a timing follower: it takes time from the "
                    "network and does not originate it. Two of the embedded "
                    "SFP28 ports carry the transport links (midhaul and "
                    "backhaul), and the lock begins there with SyncE "
                    "(Synchronous Ethernet). In SyncE the physical line "
                    "clock of the Ethernet link is itself traceable to a "
                    "primary reference upstream, so the sled's network "
                    "hardware can recover it and discipline its local "
                    "oscillator to the same frequency. That takes about a "
                    "minute in this trace (illustrative). Dell's release "
                    "names SyncE, PTP and PTM support on the Intel E830 "
                    "adapter and calls the function a hardware-enhanced "
                    "timing follower. frequencyLocked turns true. "
                    "timingLocked does not: the clock ticks at the right "
                    "rate and still does not know what time it is. The "
                    "alternative Dell offers is a GNSS antenna on the "
                    "front SMA connector; this trace uses the network."
                ),
                technical=(
                    "SyncE on the transport ports: line clock recovered, "
                    "local oscillator disciplined; frequencyLocked false "
                    "to true, ~60 s (illustrative). timingLocked false: "
                    "syntonized, not yet phase-aligned. Follower role, "
                    "E830, PTP/PTM/SyncE per Dell. GNSS on the SMA input "
                    "is the alternative source."
                ),
                expert="SyncE on transport ports: syntonized, ~60 s (illustrative). Phase not yet locked.",
            ),
            active_regions=[*ALWAYS_ON, "cores", *FANS, EMBEDDED, "timing"],
            power_watts=250,
            fan_percent=45,
            cores_online=cores,
            frequency_locked=True,
            locked=False,
            fronthaul_links_up=0,
            phy_running=False,
            elapsed_seconds=300,
        ),
        _state(
            step=5,
            phase="timing",
            label="Phase and time lock over PTP",
            description=L(
                novice=(
                    "The second stage is about the time itself. The server "
                    "trades messages with a master clock elsewhere in the "
                    "network. Each message is stamped with the time it "
                    "left and the time it arrived, and the stamps are made "
                    "by the network port's own circuitry at the instant "
                    "the signal passes, not by software a moment later. "
                    "From many such exchanges the server works out how far "
                    "off its clock is and how long the cable delay is, and "
                    "nudges its clock, again and again, until the error is "
                    "a tiny fraction of a millionth of a second. This is "
                    "the longest wait in the whole start-up, about five "
                    "minutes here, an illustrative figure. It cannot be "
                    "hurried, because a clock is only trusted after it has "
                    "been seen to hold steady. The mast needs this "
                    "because neighbouring masts take turns to transmit and "
                    "to listen, thousands of times a second. A mast with "
                    "the wrong time talks during its neighbours' turn to "
                    "listen. So the rule is strict: no radio transmits "
                    "until this step is done. The playback dwells here on "
                    "purpose."
                ),
                plain=(
                    "With frequency settled, the sled locks phase and time "
                    "using PTP (Precision Time Protocol). It exchanges "
                    "time-stamped messages with a grandmaster clock in the "
                    "operator's network; the stamps are taken in hardware "
                    "at the port, which is what the E830 adapter's timing "
                    "support is for. A control loop steers the sled's "
                    "clock until the offset is small and stays small. This "
                    "is the longest stage in the trace, about five minutes "
                    "here (illustrative). When it finishes, timing-locked "
                    "turns true. Until then the DU will not put a carrier "
                    "on air, because in a TDD network (one where masts "
                    "share a frequency by taking turns) a mast with the "
                    "wrong time interferes with its neighbours."
                ),
                standard=(
                    "With frequency locked, the sled aligns phase and time "
                    "of day over PTP (Precision Time Protocol, IEEE 1588). "
                    "It exchanges time-stamped messages with a grandmaster "
                    "in the operator's network, and the stamps are taken "
                    "in hardware at the port, so software scheduling "
                    "delay does not enter the measurement. A servo steers "
                    "the sled's clock on each exchange and declares lock "
                    "only after the offset has stayed inside its bound for "
                    "a while. This is the longest stage in the trace, "
                    "about five minutes here (illustrative), and it is the "
                    "honest cost of putting a radio network on a server: "
                    "a data-center server never waits for this. The reason "
                    "is TDD (time-division duplex). Neighbouring cells "
                    "share spectrum by alternating transmit and receive "
                    "slots, and the usual budget is about a microsecond "
                    "and a half of error between any two cells (a general "
                    "figure for 5G TDD, not one from Dell). A cell outside "
                    "it transmits into its neighbours' receive slot. "
                    "timingLocked turns true at the end of this step and "
                    "not before, and sectors on air is still 0. That the "
                    "DU holds every carrier until lock is standard "
                    "practice and this twin's reading; Dell does not "
                    "publish a sequence."
                ),
                technical=(
                    "PTP (IEEE 1588) follower on the transport ports with "
                    "hardware timestamps at the E830; SyncE-assisted. "
                    "Servo converges, lock declared after holding inside "
                    "bound: timingLocked false to true. Max cycleCost; "
                    "~300 s (illustrative). TDD budget of roughly 1.5 us "
                    "between cells is general 5G background, not a Dell "
                    "figure. sectorsOnAir 0; unsyncedSectors 0."
                ),
                expert="PTP follower, hardware timestamps, servo lock ~300 s (illustrative). Longest stage. Locked.",
            ),
            active_regions=[*ALWAYS_ON, "cores", *FANS, EMBEDDED, "timing"],
            power_watts=250,
            fan_percent=45,
            cores_online=cores,
            frequency_locked=True,
            locked=True,
            fronthaul_links_up=0,
            phy_running=False,
            elapsed_seconds=600,
            cycle_cost=6,
        ),
        _state(
            step=6,
            phase="fronthaul",
            label="Fronthaul links to the radios come up",
            description=L(
                novice=(
                    "With the clock right, the server reaches out to the "
                    "radios. Each radio on the mast is joined to the "
                    "server by its own optical fibre, plugged into one of "
                    "the front ports. This site has three directions of "
                    "coverage, called sectors, with six radios each, so "
                    "eighteen fibres. Those numbers are an example, not "
                    "Dell's. Sixteen go to the two network cards and two "
                    "to the built-in ports. All eighteen links come up, "
                    "and the server passes its clock along each one so the "
                    "radios share its time. This is where the port count "
                    "matters. A server with twelve ports could not hold "
                    "eighteen fibres, and the site would need a second "
                    "one."
                ),
                plain=(
                    "The fronthaul links come up: the fibre links between "
                    "the DU and the radio units on the mast. The "
                    "illustrative site has three sectors of six radios, so "
                    "18 links, 16 on the two OCP cards and 2 on the "
                    "embedded ports, with 2 more embedded ports on "
                    "transport and 4 spare. The sled now distributes its "
                    "locked time to the radios over these links. This is "
                    "the step the port count decides: 20 ports in use fit "
                    "in the sled's 24. Half as many ports would mean a "
                    "second server. Power rises to about 290 W as the "
                    "optical modules come up (illustrative)."
                ),
                standard=(
                    "The fronthaul comes up: the Ethernet links, carrying "
                    "the O-RAN split's sampled radio data, between the DU "
                    "and the radio units on the mast. The illustrative "
                    "site is three sectors of six radio units, so 18 "
                    "links: 16 on the two OCP cards and 2 on the embedded "
                    "ports, beside the 2 transport links, with 4 ports "
                    "spare. In the common arrangement the radios take "
                    "their time from the DU over these same links, which "
                    "is why they are brought into use only after the DU "
                    "itself is locked. Servers per site is decided here "
                    "as much as anywhere: the site needs 20 ports and the "
                    "sled has 24. Dell's blog puts demanding sites at 16 "
                    "to 24 ports and says this sled has double its "
                    "predecessor's; the same site on 12 ports computes to "
                    "two servers. Vodafone's statement in Dell's release "
                    "names fronthaul port capacity beside single-server "
                    "DU consolidation. The radios-per-sector figure is "
                    "illustrative. About 290 W (illustrative)."
                ),
                technical=(
                    "18 fronthaul links up (3 sectors x 6 RUs, "
                    "illustrative): 16 on the OCP cards, 2 embedded; 2 "
                    "transport; 4 spare of 24. DU distributes time to the "
                    "RUs over fronthaul (common O-RAN arrangement, general "
                    "background). ports needed 20 <= 24; the same demand "
                    "on 12 ports gives 2 servers. ~290 W (illustrative)."
                ),
                expert="18 fronthaul links up on 24 ports, time distributed to RUs. ~290 W (illustrative).",
            ),
            active_regions=[
                *ALWAYS_ON, "cores", *FANS, EMBEDDED, *OCP_CARDS, "timing",
            ],
            power_watts=290,
            fan_percent=50,
            cores_online=cores,
            frequency_locked=True,
            locked=True,
            fronthaul_links_up=fronthaul,
            phy_running=False,
            elapsed_seconds=630,
        ),
        _state(
            step=7,
            phase="layer1",
            label="Layer 1 starts on the cores and vRAN Boost",
            description=L(
                novice=(
                    "The signal-processing software starts. Its job is to "
                    "turn data into the exact shape of radio wave each "
                    "antenna should send, and to turn received waves back "
                    "into data, thousands of times a second. The hardest "
                    "part is error correction: adding carefully designed "
                    "extra bits so a phone can rebuild a message even when "
                    "the signal is weak and noisy, and undoing that on the "
                    "way back. Ordinary processor cores can do it, slowly. "
                    "So the processor has a dedicated circuit for it, the "
                    "block labelled vRAN Boost, and it lights up now. In "
                    "earlier servers that circuit was on a separate card "
                    "in a slot. Here it is part of the processor, and has "
                    "been in Intel's radio processors since the generation "
                    "before this one. The counter for accelerator cards "
                    "reads zero. The radios are still silent."
                ),
                plain=(
                    "The DU starts layer 1, the physical layer: the signal "
                    "processing that turns data into radio samples and "
                    "back. The heaviest part, forward error correction, is "
                    "handed to Intel vRAN Boost, an accelerator inside the "
                    "Xeon 6 SoC. Older Cloud RAN servers used a PCIe "
                    "accelerator card for this; the count of such cards "
                    "here is 0, taken from the list of fitted cards. Intel "
                    "integrated the accelerator one processor generation "
                    "earlier, so this sled inherits it. Cells are "
                    "configured and not yet transmitting. Power rises to "
                    "about 380 W (illustrative)."
                ),
                standard=(
                    "The DU starts layer 1 (the physical layer, or PHY) on "
                    "its isolated cores. Layer 1 is the per-antenna signal "
                    "processing, and its most expensive piece is forward "
                    "error correction, the encoding and decoding that lets "
                    "a receiver recover data from a noisy channel. That "
                    "work goes to Intel vRAN Boost, which lights now "
                    "inside the processor outline. Cloud RAN servers "
                    "before it carried the accelerator on a PCIe card. "
                    "acceleratorCards is 0, counted from the fitted cards, "
                    "both of which are Ethernet cards, and the "
                    "network-optimized build has no PCIe slot to put one "
                    "in. Credit goes where it is due: Intel moved the "
                    "accelerator into the processor in the previous "
                    "generation, so what this sled adds is not the "
                    "integration but enough cores and ports beside it for "
                    "the whole DU. Cells are configured and silent. About "
                    "380 W (illustrative). What the accelerator offloads "
                    "is general background; the Intel documents this twin "
                    "sought could not be opened."
                ),
                technical=(
                    "PHY up on isolated cores; FEC offloaded to integrated "
                    "vRAN Boost. phyRunning true. acceleratorCards 0 "
                    "(FITTED_CARDS: two Ethernet OCP cards; no PCIe slot "
                    "in this build). Integration dates from the previous "
                    "Xeon generation. Cells configured, carriers off. "
                    "~380 W (illustrative)."
                ),
                expert="PHY up, FEC on integrated vRAN Boost, no card. Carriers off. ~380 W (illustrative).",
            ),
            active_regions=[
                *ALWAYS_ON, "cores", "vran-boost", *DIMMS, *FANS, EMBEDDED,
                *OCP_CARDS, "timing",
            ],
            power_watts=380,
            fan_percent=60,
            cores_online=cores,
            frequency_locked=True,
            locked=True,
            fronthaul_links_up=fronthaul,
            phy_running=True,
            elapsed_seconds=690,
        ),
        _state(
            step=8,
            phase="onair",
            label="Sectors on air",
            description=L(
                novice=(
                    "The mast goes live. All three sectors begin "
                    "transmitting, and phones nearby can connect. It is "
                    "about twelve minutes since the power came on, an "
                    "illustrative figure, and five of those minutes were "
                    "spent waiting for the clock. Everything in the "
                    "drawing is lit, and it is all one server. Look at the "
                    "counters. Accelerator cards: zero, because that "
                    "circuit is inside the processor. Servers at this "
                    "site: one, worked out from what the site needs and "
                    "what one sled holds. Sectors that transmitted before "
                    "the clock was right: zero. Two cautions. The three "
                    "sectors are an example, because Dell does not publish "
                    "how many one sled can carry. And one sled being "
                    "enough here depends on the largest processor, with 72 "
                    "cores; with the 40-core one the same sum gives two."
                ),
                plain=(
                    "The three sectors go on air, about twelve minutes "
                    "after DC (illustrative), five of them spent on the "
                    "timing lock. The whole sled is lit and settles near "
                    "430 W (illustrative). Final counters: accelerator "
                    "cards 0, servers per site 1, unsynced sectors 0, "
                    "timing locked. Two limits on the claim. The sector "
                    "count is illustrative; Dell publishes none. And one "
                    "sled is enough for this site only with the 72-core "
                    "processor: the same site on the 40-core option "
                    "computes to two sleds, and a reseller's copy of "
                    "Dell's guide says the 64- and 72-core parts were not "
                    "available at initial launch."
                ),
                standard=(
                    "The DU enables its carriers and the three sectors go "
                    "on air, about twelve minutes after DC in this "
                    "illustrative timeline, five of them the timing lock. "
                    "The whole sled is lit, near 430 W (illustrative), "
                    "well inside one of the chassis's 1,400 W supplies. "
                    "The counters hold the argument. acceleratorCards is "
                    "0. serversPerSite is 1: the site's 20 ports and 54 "
                    "cores fit in 24 and 72. unsyncedSectors is 0 on "
                    "every step, because timingLocked turned true two "
                    "steps before the first carrier. The claim has edges, "
                    "and the twin states them. Dell publishes no "
                    "sectors-per-sled figure, so the three here are "
                    "illustrative. The single-server claim is Dell's own, "
                    "footnoted to its internal analysis. One sled is "
                    "enough for this site only with the 72-core part; on "
                    "the 40-core option the same sum gives two, and a "
                    "reseller's copy of Dell's guide says the larger parts "
                    "were not available at initial launch. And TELUS's "
                    "statement in the same release describes running a "
                    "complete DU on a dual-sled configuration. The chassis "
                    "has a second bay either way; Dell's example fills it "
                    "with an XR8620t for edge and AI software."
                ),
                technical=(
                    "Carriers enabled: sectorsOnAir 0 to 3 (illustrative) "
                    "at ~t+720 s; ~430 W (illustrative), under one "
                    "1,400 W PSU. Final: acceleratorCards 0, "
                    "serversPerSite 1 (20/24 ports, 54/72 cores), "
                    "unsyncedSectors 0 throughout, lock two steps before "
                    "first carrier. Same demand on 40 cores or 12 ports "
                    "gives 2. No Dell sectors-per-sled figure; "
                    "single-server claim per Dell's internal analysis."
                ),
                expert="3 sectors on air (illustrative), ~430 W. Cards 0, servers 1, unsynced 0.",
            ),
            active_regions=everything,
            power_watts=430,
            fan_percent=65,
            cores_online=cores,
            frequency_locked=True,
            locked=True,
            sectors=sectors,
            fronthaul_links_up=fronthaul,
            phy_running=True,
            elapsed_seconds=720,
        ),
    ]
