"""Pure fabric engine for the PowerSwitch Z9964F-ON.

``simulate()`` returns the deterministic trace of one Tomahawk 6 switch
coming up and then the two-tier fabric its radix makes possible. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers — the
frontend owns the playback clock, and each ``FabricState`` is plain data.

The one idea is arithmetic, so the arithmetic lives here as small pure
functions the tests pin directly:

* A non-blocking folded Clos built from radix-``k`` switches reaches
  ``k * (k/2)**(t-1)`` endpoints in ``t`` tiers: ``k`` in one tier,
  ``k**2 / 2`` in two, ``k**3 / 4`` in three. Every switch below the top
  tier spends half its ports down and half up; the top tier spends all of
  them down.
* At 200 Gb/s per link, the Z9964F-ON's Tomahawk 6 (102.4 Tb/s) has radix
  512, so two tiers reach 131,072 endpoints. A 51.2 Tb/s chip at the same
  link speed has radix 256, so two tiers stop at 32,768 and anything bigger
  needs a third.
* Switches for ``N`` endpoints in ``t`` tiers: ``2N/k`` per lower tier and
  ``N/k`` on top, so ``(2t - 1) N / k`` when it divides evenly (ceil per
  tier otherwise). Links: ``N`` per tier boundary, so ``t * N``. Worst-case
  switch hops: up and back down, ``2t - 1``.
* Optics are counted as one transceiver end per link end, per 200 Gb/s
  link: ``2 * t * N``. Real builds gang eight 200 Gb/s links into one 1.6T
  OSFP module and run some endpoint links on copper; that changes the
  absolute count, not which fabric needs more.
* Maximum fabric switch power multiplies the switch count by Dell's
  published maximum per switch (Z9964F-ON 4,987 W; Z9864F-ON 2,848 W, from
  Dell's networking quick reference guide). It is a nameplate ceiling, not
  an operating draw, and excludes the optics themselves.

Timings are illustrative; the counts are computed, not asserted.
"""

from __future__ import annotations

from .leveling import L
from .models import Arithmetic, FabricState

# --- the constants -----------------------------------------------------------

LINK_GBPS = 200
SWITCH_TBPS = 102.4
CF_SWITCH_TBPS = 51.2
#: 102.4 Tb/s / 200 Gb/s = 512 ports (Tomahawk 6: 512 x 200G SerDes).
RADIX = 512
#: 51.2 Tb/s / 200 Gb/s = 256 ports (a Tomahawk 5-class chip, Dell Z9864F-ON).
CF_RADIX = 256
#: Dell quick reference guide (Aug 2026), maximum power per switch.
SWITCH_MAX_WATTS = 4_987
CF_SWITCH_MAX_WATTS = 2_848

#: The endpoint counts the trace builds, in order: the first pod, the
#: counterfactual's two-tier ceiling, past it, and our own ceiling.
BUILD_OUT = (16_384, 32_768, 65_536, 131_072)

LEAVES = [f"leaf-l{i}" for i in range(1, 9)]
SPINES = [f"spine-s{i}" for i in range(1, 5)]
PODS = [f"pod-p{i}" for i in range(1, 9)]
GHOST = "ghost-tier"


# --- the arithmetic ----------------------------------------------------------


def radix_for(chip_tbps: float, link_gbps: int) -> int:
    """Ports a chip presents when every port runs at ``link_gbps``."""
    return int(round(chip_tbps * 1000 / link_gbps))


def max_endpoints(radix: int, tiers: int) -> int:
    """Non-blocking folded-Clos ceiling: ``radix * (radix/2)**(tiers-1)``."""
    if tiers < 1:
        return 0
    return radix * (radix // 2) ** (tiers - 1)


def tiers_needed(radix: int, endpoints: int) -> int:
    """The fewest tiers whose ceiling covers ``endpoints``."""
    if endpoints <= 0:
        return 0
    tiers = 1
    while max_endpoints(radix, tiers) < endpoints:
        tiers += 1
    return tiers


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def switches_needed(radix: int, tiers: int, endpoints: int) -> int:
    """Switches in a non-blocking ``tiers``-tier Clos for ``endpoints``."""
    if tiers <= 0 or endpoints <= 0:
        return 0
    if tiers == 1:
        return 1
    lower = _ceil_div(2 * endpoints, radix)  # half the ports down, half up
    top = _ceil_div(endpoints, radix)        # all ports down
    return lower * (tiers - 1) + top


def links_needed(tiers: int, endpoints: int) -> int:
    """One link per endpoint at every tier boundary (non-blocking)."""
    return tiers * endpoints


def optics_needed(tiers: int, endpoints: int) -> int:
    """A transceiver at each end of every 200 Gb/s link."""
    return 2 * links_needed(tiers, endpoints)


def max_hops(tiers: int) -> int:
    """Worst-case switches a packet crosses: up to the top and back down."""
    return 2 * tiers - 1 if tiers > 0 else 0


def max_kw(switches: int, watts_each: int) -> int:
    """Summed nameplate maximum, in kW, rounded half up."""
    return (switches * watts_each + 500) // 1000


ARITHMETIC = Arithmetic(
    radix=RADIX,
    cf_radix=CF_RADIX,
    link_gbps=LINK_GBPS,
    two_tier_ceiling=max_endpoints(RADIX, 2),
    cf_two_tier_ceiling=max_endpoints(CF_RADIX, 2),
    switch_max_watts=SWITCH_MAX_WATTS,
    cf_switch_max_watts=CF_SWITCH_MAX_WATTS,
)


def _fabric(endpoints: int) -> dict[str, int]:
    """Both fabrics' counters for ``endpoints`` 200 Gb/s endpoint ports."""
    t = tiers_needed(RADIX, endpoints)
    cf_t = tiers_needed(CF_RADIX, endpoints)
    sw = switches_needed(RADIX, t, endpoints)
    cf_sw = switches_needed(CF_RADIX, cf_t, endpoints)
    return dict(
        tiers=t,
        endpoints_reachable=endpoints,
        max_hops=max_hops(t),
        switches_used=sw,
        optics_used=optics_needed(t, endpoints),
        fabric_max_kw=max_kw(sw, SWITCH_MAX_WATTS),
        cf_tiers=cf_t,
        cf_max_hops=max_hops(cf_t),
        cf_switches=cf_sw,
        cf_optics=optics_needed(cf_t, endpoints),
        cf_fabric_max_kw=max_kw(cf_sw, CF_SWITCH_MAX_WATTS),
    )


_DARK = _fabric(0)


def _fabric_regions(endpoints: int) -> list[str]:
    """The fabric as drawn, plus the ghost tier whenever the counterfactual
    fabric would need it at this scale."""
    lit = [*SPINES, "optics-band", *LEAVES, *PODS]
    if tiers_needed(CF_RADIX, endpoints) >= 3:
        lit = [GHOST, *lit]
    return lit


def simulate() -> list[FabricState]:
    """One switch from dark to radix 512, then the two-tier fabric it builds."""
    n0, n1, n2, n3 = BUILD_OUT
    return [
        FabricState(
            step=0,
            phase="off",
            label="Racked and cabled, dark",
            description=L(
                novice=(
                    "A new network switch sits in a rack, switched off. A "
                    "switch is the box that passes data between computers; in "
                    "an AI data center it passes data between thousands of "
                    "GPUs, the chips that train AI models. This one, the Dell "
                    "PowerSwitch Z9964F-ON, is built around a single chip that "
                    "can move 102.4 terabits every second. The question this "
                    "twin asks is not how fast it is but what that speed lets "
                    "you leave out. Hold on to that; the answer is a whole "
                    "layer of the network."
                ),
                plain=(
                    "A Z9964F-ON sits racked and cabled, dark. It is one "
                    "switch built on one chip, Broadcom's Tomahawk 6, which "
                    "moves 102.4 terabits per second. That capacity can be "
                    "spent two ways: on a few very fast ports, or on many "
                    "slower ones. Spent on many, it changes the shape of the "
                    "whole network around it, and that is what the rest of "
                    "this trace shows."
                ),
                standard=(
                    "A PowerSwitch Z9964F-ON sits racked and cabled, dark: "
                    "3U of air-cooled switch (the Z9964FL-ON is the 2U direct "
                    "liquid-cooled version) around one Broadcom Tomahawk 6 "
                    "ASIC with 102.4 Tb/s of switching capacity. Dell "
                    "announced both at SC25 in November 2025 for global "
                    "availability in the second half of 2026. The capacity "
                    "can be cut into 64 ports of 1.6 Tb/s or 512 ports of "
                    "200 Gb/s. The second cut is the one that matters here, "
                    "because the number of ports on a switch, its radix, "
                    "decides how many tiers a fabric needs."
                ),
                technical=(
                    "Z9964F-ON (3U, air; Z9964FL-ON 2U ORv3, DLC), Broadcom "
                    "Tomahawk 6, 102.4 Tb/s, 512 x 200G-class SerDes. Port "
                    "modes up to 64 x 1.6TbE, 128 x 800GbE, 256 x 400GbE, "
                    "512 x 200GbE. The trace runs one switch to radix 512, "
                    "then sizes a non-blocking Clos with it against a "
                    "radix-256 counterfactual. Dark."
                ),
                expert=(
                    "Z9964F-ON, TH6 102.4T. Radix 512 at 200G vs 256 for "
                    "51.2T. Dark."
                ),
            ),
            active_regions=[],
            breakout_ports=0,
            elapsed_seconds=0,
            **_DARK,
        ),
        FabricState(
            step=1,
            phase="power",
            label="Power and cooling up",
            description=L(
                novice=(
                    "Power arrives. The switch's power supplies come on and its "
                    "fans start to push air through the box; the liquid-cooled "
                    "version pumps coolant over the chip instead. A chip this "
                    "busy makes a lot of heat, and Dell lists up to about five "
                    "kilowatts for the air-cooled model at full tilt, as much "
                    "as a couple of electric ovens. Nothing is being switched "
                    "yet; the main chip is still held asleep."
                ),
                plain=(
                    "The power supplies energize and the fans spin up (the "
                    "liquid-cooled FL version runs coolant over the chip "
                    "instead). Dell lists a maximum of 4,987 W for the "
                    "air-cooled switch, which is why cooling comes before "
                    "anything else. The Tomahawk 6 chip is powered but held "
                    "in reset."
                ),
                standard=(
                    "The redundant power supplies energize and the fans spin "
                    "up; on the Z9964FL-ON a direct-liquid-cooling loop "
                    "carries the ASIC's heat away instead. Dell's quick "
                    "reference guide lists 4,987 W maximum for the air-cooled "
                    "switch and 4,207 W for the liquid-cooled one. The "
                    "Tomahawk 6 is powered and held in reset while the "
                    "control CPU starts."
                ),
                technical=(
                    "PSUs up (1+1 on the air model, DC busbar on the FL), fans "
                    "or DLC loop up. Dell maximums: 4,987 W (F), 4,207 W "
                    "(FL). ASIC in reset, control plane CPU booting."
                ),
                expert="PSU/fans or DLC up; 4,987 W max (F). ASIC in reset.",
            ),
            active_regions=["chassis"],
            breakout_ports=0,
            elapsed_seconds=10,
            **_DARK,
        ),
        FabricState(
            step=2,
            phase="nos",
            label=L(
                standard="Enterprise SONiC boots and takes the ASIC",
                novice="The switch's operating system (SONiC) starts and takes charge of the chip",
            ),
            description=L(
                novice=(
                    "The switch starts its operating system, the software that "
                    "runs it, much as a laptop starts Windows. This one is "
                    "called SONiC, an open-source system first written for "
                    "large cloud data centers; Dell sells a supported version "
                    "of it. SONiC wakes the big switching chip and loads its "
                    "instructions. The switch is now awake, but its ports are "
                    "not yet set up, and that setup is the interesting part."
                ),
                plain=(
                    "Enterprise SONiC Distribution by Dell Technologies boots. "
                    "SONiC is an open-source network operating system that "
                    "began in hyperscale clouds; Dell's distribution adds "
                    "support and validation. It takes the Tomahawk 6 out of "
                    "reset and programs it. The switch is up, but its ports "
                    "have not been told what speed to run at."
                ),
                standard=(
                    "Enterprise SONiC Distribution by Dell Technologies boots "
                    "on the control CPU. SONiC (Software for Open Networking "
                    "in the Cloud) is the open-source network operating "
                    "system that began at Microsoft Azure; it talks to the "
                    "ASIC through a hardware abstraction layer, so the same "
                    "NOS runs on many vendors' silicon. It brings the "
                    "Tomahawk 6 out of reset and loads its tables. Dell's "
                    "guide lists SONiC as this switch's operating system, "
                    "with no OS10 option."
                ),
                technical=(
                    "Enterprise SONiC boots: containerized services, SAI "
                    "(Switch Abstraction Interface) to the TH6 SDK, ASIC out "
                    "of reset, tables loaded. SONiC is the only NOS Dell "
                    "lists for the Z9964 series."
                ),
                expert="Enterprise SONiC up, SAI to TH6, ASIC out of reset.",
            ),
            active_regions=["chassis", "asic", "nos"],
            breakout_ports=0,
            elapsed_seconds=180,
            cycle_cost=3,
            **_DARK,
        ),
        FabricState(
            step=3,
            phase="breakout",
            label="64 cages broken out to 512 ports of 200G: radix 512",
            description=L(
                novice=(
                    "Now comes the decision that shapes everything after it. "
                    "The front of the switch has 64 sockets, each able to "
                    "carry 1.6 terabits a second. Each socket can instead be "
                    "split eight ways, into eight separate 200-gigabit "
                    "connections. Split them all and the switch has 512 "
                    "connections, called ports. Think of it as trading 64 "
                    "wide motorways for 512 ordinary roads: the same total "
                    "traffic, but a switch with 512 roads can connect directly "
                    "to many more places. The number of ports is called the "
                    "radix, and it is the number to watch."
                ),
                plain=(
                    "SONiC configures breakout: each of the 64 OSFP224 cages "
                    "(the sockets on the front, each 1.6 Tb/s) is split into "
                    "eight 200 Gb/s ports, for 512 in all. Same 102.4 Tb/s, "
                    "cut finer. The count of ports on a switch is its radix, "
                    "and radix, more than speed, decides how many switches "
                    "a big network needs and how many layers they stack in."
                ),
                standard=(
                    "SONiC applies the breakout: each of the 64 OSFP224 "
                    "cages, 1.6 Tb/s built from eight 200G-class lanes, "
                    "becomes eight 200 Gb/s ports, so the switch presents "
                    "512 ports. The capacity is unchanged; what changes is "
                    "the radix, the number of distinct neighbours the switch "
                    "can connect to. A 51.2 Tb/s switch cut to the same "
                    "200 Gb/s gets 256. The rest of the trace is what that "
                    "factor of two does to a fabric, and it is more than a "
                    "factor of two."
                ),
                technical=(
                    "Breakout 64 x 1.6T (OSFP224, 8 x 212.5G PAM4 lanes) to "
                    "512 x 200GbE. Radix k = 102.4T / 200G = 512; a 51.2T "
                    "chip at 200G gives k = 256. Other supported modes: "
                    "128 x 800G, 256 x 400G, 512 x 100G."
                ),
                expert="512 x 200G breakout: k = 512 (51.2T: k = 256).",
            ),
            active_regions=["asic", "ports", "nos"],
            breakout_ports=RADIX,
            elapsed_seconds=240,
            cycle_cost=2,
            **_DARK,
        ),
        FabricState(
            step=4,
            phase="linktrain",
            label="512 lanes train, and every one must pass",
            description=L(
                novice=(
                    "Each of the 512 ports now has to agree with the device at "
                    "the other end of its cable how to send signals cleanly, a "
                    "process called link training. At 200 gigabits a second "
                    "the signals are so fast that every connection needs its "
                    "own careful tuning, and a switch with 512 connections has "
                    "512 to tune. This is the slowest step in the whole trace, "
                    "and it shows the honest price of a high port count: fewer "
                    "switches overall, but each one carries many more cables, "
                    "and every one of them has to work. The same training is "
                    "happening on every switch in the network at once."
                ),
                plain=(
                    "All 512 ports train their links: each lane's transmitter "
                    "and receiver tune their equalization until the error rate "
                    "is acceptable. At 200 Gb/s per lane the margins are thin, "
                    "so this is the longest stage, and it is the honest cost "
                    "of high radix. Fewer switches, but each has 512 links to "
                    "bring up and keep healthy. Every switch in the fabric is "
                    "doing the same."
                ),
                standard=(
                    "All 512 ports train. Each lane runs 200G-class PAM4 "
                    "signalling (four voltage levels per symbol), and each end "
                    "of each link tunes its equalizers until the bit error "
                    "rate is inside what forward error correction can repair. "
                    "This is the longest stage in the trace, and it is where "
                    "high radix pays: the fabric needs fewer switches, but "
                    "every switch terminates 512 links, and a flapping lane "
                    "anywhere is somebody's job to find. Leaves and spines "
                    "across the fabric train in parallel."
                ),
                technical=(
                    "Link training on 512 lanes: 212.5G PAM4, TX/RX "
                    "equalization, FEC margin checks, per-link. Longest stage "
                    "(unique max cycleCost). Cost of radix: 512 link ends per "
                    "switch to train, cable and monitor; fabric-wide in "
                    "parallel."
                ),
                expert=(
                    "512 x 212.5G PAM4 lanes train; unique max dwell. Radix "
                    "trades switches for link ends per box."
                ),
            ),
            active_regions=["asic", "ports", "optics-band", *SPINES, *LEAVES],
            breakout_ports=RADIX,
            elapsed_seconds=540,
            cycle_cost=6,
            **_DARK,
        ),
        FabricState(
            step=5,
            phase="fabric",
            label="SmartFabric Manager builds a two-tier Clos",
            description=L(
                novice=(
                    "With the links working, Dell's SmartFabric Manager, a "
                    "program that sets up and watches the whole network, wires "
                    "the switches into their jobs. Some become leaves: each "
                    "leaf connects to a group of GPU servers below it. The "
                    "rest become spines: every leaf connects to every spine. "
                    "That gives two layers, called tiers, and any GPU can "
                    "reach any other by going up to a spine and back down. "
                    "This first build joins 16,384 GPU network ports using 96 "
                    "switches."
                ),
                plain=(
                    "SmartFabric Manager for SONiC applies a blueprint: "
                    "switches take leaf or spine roles, every leaf links to "
                    "every spine, and routing is configured. This is a Clos "
                    "network (after Charles Clos, who described it for "
                    "telephone exchanges): two tiers, and any endpoint reaches "
                    "any other through one spine. The first pod joins 16,384 "
                    "endpoint ports (200 Gb/s NIC ports) on 96 switches. A "
                    "51.2T chip could still do this in two tiers too, with "
                    "192 switches."
                ),
                standard=(
                    "SmartFabric Manager for SONiC applies a Dell AI factory "
                    "blueprint: switches take leaf or spine roles, every leaf "
                    "uplinks to every spine, and the routing is configured. "
                    "The result is a two-tier non-blocking Clos, in which "
                    "each leaf spends half its ports on endpoints and half on "
                    "spines, so no link is oversubscribed. The first pod "
                    "joins 16,384 endpoint ports (200 Gb/s NIC ports) with 64 "
                    "leaves and 32 spines, 96 switches. At this size a 51.2T "
                    "chip also manages two tiers, with twice the switches; "
                    "the tiers have not diverged yet."
                ),
                technical=(
                    "SFM blueprint: roles, leaf-spine full mesh, BGP underlay. "
                    "Non-blocking two-tier Clos: 256 down / 256 up per leaf. "
                    "N = 16,384: 64 leaves + 32 spines = 96 (k = 512) vs 192 "
                    "(k = 256), both 2 tiers, 3 hops, 65,536 link ends each."
                ),
                expert=(
                    "SFM builds 2-tier Clos. N = 16,384: 96 switches vs 192; "
                    "tiers equal."
                ),
            ),
            active_regions=["manager", *_fabric_regions(n0)],
            breakout_ports=RADIX,
            elapsed_seconds=172_800,
            cycle_cost=4,
            **_fabric(n0),
        ),
        FabricState(
            step=6,
            phase="scale",
            label="32,768 endpoints: the 51.2T chip's two-tier ceiling",
            description=L(
                novice=(
                    "The data center grows to 32,768 GPU network ports. Our "
                    "network is still two tiers, now with 192 switches. This "
                    "is exactly the most that a network built from the older, "
                    "half-as-capable chip could join in two tiers: with only "
                    "256 connections per switch, two tiers top out at "
                    "256 times 256, divided by two. One more GPU and that "
                    "older network would need a third layer of switches."
                ),
                plain=(
                    "The fabric grows to 32,768 endpoints on 192 switches, "
                    "still two tiers. That number is not arbitrary: it is the "
                    "two-tier ceiling of a radix-256 switch, 256 x 256 / 2. "
                    "The 51.2T fabric (384 switches) is exactly full. Past "
                    "here, it needs a third tier; ours does not."
                ),
                standard=(
                    "SmartFabric Manager adds leaves and spines as pods "
                    "arrive: 32,768 endpoints on 128 leaves and 64 spines. "
                    "This is the two-tier ceiling of a radix-256 switch, "
                    "k squared over 2 = 256 x 256 / 2 = 32,768. The "
                    "counterfactual 51.2T fabric has 384 switches and no "
                    "spine port left for another leaf. Ours has used a "
                    "quarter of its ceiling."
                ),
                technical=(
                    "N = 32,768 = 256^2/2: the k = 256 two-tier ceiling, "
                    "reached exactly (384 switches). k = 512: 128 leaves + 64 "
                    "spines = 192, 25% of its 131,072 ceiling."
                ),
                expert="N = 32,768 = 256²/2. CF full at 384; ours 192, 25% used.",
            ),
            active_regions=["manager", *_fabric_regions(n1)],
            breakout_ports=RADIX,
            elapsed_seconds=2_592_000,
            cycle_cost=2,
            **_fabric(n1),
        ),
        FabricState(
            step=7,
            phase="scale",
            label="65,536 endpoints: the lower-radix fabric needs a third tier",
            description=L(
                novice=(
                    "The data center doubles again, to 65,536 GPU network "
                    "ports. Here the two designs split. Ours is still two "
                    "tiers, with 384 switches. The older-chip design has run "
                    "out of room in two tiers, so it must add a third layer "
                    "on top, drawn here as the dashed ghost row. That costs "
                    "it 1,280 switches, more than three times as many, and "
                    "its longest path now crosses five switches instead of "
                    "three."
                ),
                plain=(
                    "At 65,536 endpoints the designs diverge. Ours: two "
                    "tiers, 384 switches, three hops worst case. The 51.2T "
                    "design has passed its two-tier ceiling and needs a "
                    "third tier (the ghost row lights): 1,280 switches, five "
                    "hops, and 50% more link ends, because every packet that "
                    "crosses the top has one more tier boundary to cross."
                ),
                standard=(
                    "65,536 endpoints, and the designs diverge. Ours stays "
                    "at two tiers: 256 leaves and 128 spines, 384 switches, "
                    "at most three switch hops. The radix-256 design has "
                    "passed its two-tier ceiling and must add a third tier, "
                    "lit here as the ghost row: 512 edge, 512 aggregation "
                    "and 256 core switches, 1,280 in all, five hops worst "
                    "case, and three tier boundaries' worth of links instead "
                    "of two. Doubling the radix did not halve the switch "
                    "count; it removed a tier."
                ),
                technical=(
                    "N = 65,536 > 32,768: k = 256 needs t = 3 (ceiling "
                    "256^3/4 = 4,194,304): 5N/k = 1,280 switches, 3N links, "
                    "5 hops. k = 512: 3N/k = 384, 2N links, 3 hops."
                ),
                expert="N = 65,536: CF t = 3, 1,280 sw, 5 hops; ours t = 2, 384, 3.",
            ),
            active_regions=["manager", *_fabric_regions(n2)],
            breakout_ports=RADIX,
            elapsed_seconds=5_184_000,
            cycle_cost=2,
            **_fabric(n2),
        ),
        FabricState(
            step=8,
            phase="scale",
            label="Two tiers, not three: 131,072 endpoints on 768 switches",
            description=L(
                novice=(
                    "This is the idea the switch is built around. The network "
                    "now joins 131,072 GPU network ports, and it is still only "
                    "two layers deep: 768 switches, and any GPU reaches any "
                    "other through at most three switches. That is the most a "
                    "two-layer network of these switches can hold, 512 times "
                    "512, divided by two. Built from the older chip, the same "
                    "network needs three layers and 2,560 switches, and its "
                    "longest path crosses five. Fewer switches also means "
                    "fewer optical cables and less electricity. The faster "
                    "chip did not just do the same job with fewer boxes; it "
                    "removed a whole layer."
                ),
                plain=(
                    "131,072 endpoints on two tiers: 512 leaves and 256 "
                    "spines, 768 switches, at most three hops. That is exactly "
                    "the radix-512 ceiling, 512 x 512 / 2. The 51.2T design "
                    "needs three tiers and 2,560 switches (70% more boxes "
                    "avoided here), 786,432 link ends against our 524,288 "
                    "(a third fewer), and five hops. Summed at Dell's listed "
                    "maximums, 3.8 MW of switches against 7.3 MW. Radix "
                    "removed a tier."
                ),
                standard=(
                    "The one idea, in numbers. 131,072 endpoints, exactly "
                    "the two-tier ceiling of a radix-512 switch (512 x 512 / "
                    "2), on 512 leaves and 256 spines: 768 switches, every "
                    "pair of endpoints at most three switch hops apart. The "
                    "radix-256 design needs three tiers and 2,560 switches, "
                    "so this build uses 70% fewer, 524,288 link ends against "
                    "786,432 (a third fewer, counted per 200 Gb/s link end), "
                    "and five hops instead of three. At Dell's listed maximum "
                    "per switch, that is about 3.8 MW of switches against "
                    "7.3 MW. Dell's own figures for the same comparison are "
                    "66.7% fewer switches and 40% fewer optics, under "
                    "assumptions it has not published."
                ),
                technical=(
                    "N = 131,072 = 512^2/2. k = 512, t = 2: 512 leaves + 256 "
                    "spines = 768, 2N links (524,288 ends), 3 hops, 3,830 kW "
                    "nameplate max. k = 256, t = 3: 2,560 switches, 3N links "
                    "(786,432 ends), 5 hops, 7,291 kW. -70% switches, -33% "
                    "link ends (Dell claims -66.7% / -40%)."
                ),
                expert=(
                    "N = 512²/2 = 131,072: 768 sw, t = 2, 3 hops vs 2,560, "
                    "t = 3, 5 hops. -70% sw, -33% ends."
                ),
            ),
            active_regions=["manager", *_fabric_regions(n3)],
            breakout_ports=RADIX,
            elapsed_seconds=7_776_000,
            cycle_cost=2,
            **_fabric(n3),
        ),
        FabricState(
            step=9,
            phase="steady",
            label="Steady: any endpoint to any other in three hops",
            description=L(
                novice=(
                    "The network is finished and carrying traffic. Every GPU "
                    "can send to any other through at most three switches: up "
                    "to a leaf, over a spine, down to a leaf. The management "
                    "software has finished building and stepped out of the "
                    "way; it is not in the path of any data. Adding one more "
                    "GPU port now would need a third layer even with this "
                    "switch, so this is the ceiling. Dell says fabrics can go "
                    "past 100,000 GPUs this way, and this build has passed "
                    "that mark in two layers."
                ),
                plain=(
                    "Steady state: 131,072 endpoints, two tiers, three hops "
                    "worst case. SmartFabric Manager has stepped out of the "
                    "data path. One more endpoint would need a third tier "
                    "even at radix 512, so this is the ceiling of one plane. "
                    "Dell describes multi-plane designs past 100,000 GPUs: a "
                    "GPU with several NIC ports puts one in each plane, and "
                    "each plane is a fabric like this one."
                ),
                standard=(
                    "Steady state. 131,072 endpoints, two tiers, and any "
                    "endpoint reaches any other in at most three switch hops "
                    "(leaf, spine, leaf); SmartFabric Manager built the "
                    "fabric and is not in any packet's path. One more "
                    "endpoint would need a third tier even here, so this is "
                    "one plane's ceiling. Dell's claim of fabrics past "
                    "100,000 accelerators rests on this arithmetic plus "
                    "multi-plane designs, in which a GPU's NIC ports each "
                    "join a separate plane like this one."
                ),
                technical=(
                    "Steady: N = 131,072, t = 2, 3 hops, SFM off the data "
                    "path. N + 1 forces t = 3 at k = 512. Beyond one plane: "
                    "multi-plane (one 200G NIC port per plane per GPU), "
                    "which is how Dell and Broadcom state 100,000+ XPUs "
                    "two-tier."
                ),
                expert=(
                    "Steady, one plane at ceiling. >100k XPUs via "
                    "multi-plane 2-tier."
                ),
            ),
            active_regions=_fabric_regions(n3),
            breakout_ports=RADIX,
            elapsed_seconds=7_779_600,
            cycle_cost=1,
            **_fabric(n3),
        ),
    ]
