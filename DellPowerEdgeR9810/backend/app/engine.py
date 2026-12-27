"""Pure placement engine for the PowerEdge R9810.

``simulate()`` returns the deterministic trace of a one-socket server from no
AC to a workload running on it. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock; each ``PlacementState`` is plain data. ``cycle_cost`` marks
the long stage (memory training) so the UI dwells on it.

The twin's claim is that a memory access cannot cross a socket boundary on a
machine with one socket. That is true by construction, so asserting a zero
would prove nothing. The engine instead carries a small placement model
(``initial_placement``, ``migrate``, ``cross_socket_accesses_m``) that knows
nothing about this server: it takes a socket count, puts threads on sockets,
lets each thread's private memory land where the thread first ran, spreads a
shared pool across the sockets, and counts the accesses whose thread and
page end up on different sockets. The trace runs it twice: with this
machine's socket count, where it returns zero, and with two sockets, where
it does not. The tests feed it both.

What is sourced and what is not. Dell states: one socket, 2U, Diamond Rapids,
up to 192 cores, memory at up to 12,800 MT/s, available in 2027. Techzine
reports Intel stating 16 memory channels. Everything else here is the twin's:
the workload (160 threads, 768 GB, 70% of accesses to shared data), the
access rate, the watts, the seconds, the memory fitted, and the bring-up
order, which is a generic server's because Dell has published none for this
one. The two-socket counterfactual is a yardstick, not a Dell product.
"""

from __future__ import annotations

from fractions import Fraction

from twinkit import numa

from .leveling import L
from .models import (
    PlacementState,
    SncMode,
    SncResponse,
    SncState,
    SncWhatIf,
    YardstickPreset,
    YardstickResponse,
)

FANS = [f"fan-{i}" for i in range(1, 7)]
DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]
PSUS = ["psu-1", "psu-2"]
RISERS = ["riser-1", "riser-2"]
CPU = "cpu"

# --- the machine ---------------------------------------------------------
#: Dell: "single-socket". tests/test_engine.py checks this against the
#: number of processor regions in the anatomy.
SOCKETS = 1
#: Dell's footnote: Diamond Rapids "scales up to 192" cores (128 before).
CORES = 192
PREVIOUS_GENERATION_CORES_PER_SOCKET = 128
#: Techzine, reporting Intel at Hot Chips 2026.
MEMORY_CHANNELS = 16
#: Dell: memory "up to 12,800 MT/s, doubling" its 17th-generation servers.
MEMORY_MTS = 12_800
#: Illustrative: 16 modules of 64 GB. Dell publishes no capacity.
MEMORY_GB = 1_024

# --- the two-socket comparisons --------------------------------------------
#: The R770 (see DellPowerEdgeR770/): two sockets, up to 86 P-cores and
#: eight memory channels each, at up to 6,400 MT/s.
R770_SOCKETS = 2
R770_P_CORES_PER_SOCKET = 86
R770_CHANNELS_PER_SOCKET = 8
R770_MEMORY_MTS = 6_400
#: The counterfactual the trace runs beside this machine: the same total
#: cores and memory, split across two sockets.
CF_SOCKETS = 2
#: Illustrative count of links between one pair of sockets.
LINKS_PER_SOCKET_PAIR = 4

# --- the workload (all illustrative) ---------------------------------------
THREADS = 160
WORKLOAD_GB = 768
#: Memory accesses per thread per second, in millions.
ACCESSES_PER_THREAD_M = 40
#: Of every thousand accesses, how many go to data shared by all threads
#: (a database's buffer pool, say). The rest go to the thread's own memory.
SHARED_PERMILLE = 700
#: After load balancing, one thread in this many has been moved.
MIGRATE_EVERY = 5


def inter_socket_links(sockets: int) -> int:
    """Links joining processor sockets: one bundle per pair of sockets."""
    return LINKS_PER_SOCKET_PAIR * sockets * (sockets - 1) // 2


def numa_nodes(sockets: int) -> int:
    """NUMA nodes the firmware describes, with sub-NUMA clustering off and
    no CXL memory: one per socket."""
    return sockets


def initial_placement(threads: int, sockets: int) -> list[int]:
    """Which socket each thread starts on: the threads fill the sockets in
    equal blocks, as a scheduler spreading load would."""
    return [t * sockets // threads for t in range(threads)]


def migrate(running_on: list[int], sockets: int, every: int = MIGRATE_EVERY) -> list[int]:
    """Load balancing moves every ``every``-th thread to the next socket.
    With one socket the next socket is the same socket."""
    return [
        (s + 1) % sockets if t % every == 0 else s
        for t, s in enumerate(running_on)
    ]


def cross_socket_accesses_m(
    running_on: list[int],
    first_touched_on: list[int],
    sockets: int,
    shared_permille: int = SHARED_PERMILLE,
) -> int:
    """Memory accesses per second (millions) whose thread and page are on
    different sockets.

    Each thread's private memory stays on the socket where the thread first
    touched it (first-touch allocation). The shared pool is spread evenly
    across the sockets, so a thread finds ``(sockets - 1) / sockets`` of it
    on some other socket."""
    # The shares are ``twinkit.numa``'s spread rule (DCI-220), one thread
    # at a time: a thread that has moved finds its private memory far.
    shared = Fraction(shared_permille, 1000)
    total = 0
    for now, home in zip(running_on, first_touched_on):
        shares = numa.first_touch_shares(sockets, shared, migrated=int(now != home))
        total += shares[numa.FAR] * ACCESSES_PER_THREAD_M
    return int(total)


def workload_ledger(sockets: int, *, running: bool, migrated: bool) -> tuple[int, int]:
    """(accesses, cross-socket accesses), millions per second, for the
    twin's workload on a machine with ``sockets`` sockets."""
    if not running:
        return 0, 0
    home = initial_placement(THREADS, sockets)
    now = migrate(home, sockets) if migrated else home
    return THREADS * ACCESSES_PER_THREAD_M, cross_socket_accesses_m(now, home, sockets)


def _state(
    *,
    sockets_online: int = SOCKETS,
    described: bool = False,
    placed: bool = False,
    running: bool = False,
    migrated: bool = False,
    **fields,
) -> PlacementState:
    accesses, cross = workload_ledger(SOCKETS, running=running, migrated=migrated)
    cf_accesses, cf_cross = workload_ledger(CF_SOCKETS, running=running, migrated=migrated)
    return PlacementState(
        sockets_online=sockets_online,
        inter_socket_links=inter_socket_links(sockets_online),
        numa_nodes=numa_nodes(sockets_online) if described else 0,
        threads_placed=THREADS if placed else 0,
        memory_allocated_gb=WORKLOAD_GB if placed else 0,
        memory_accesses_m=accesses,
        cross_socket_accesses_m=cross,
        cf_sockets=CF_SOCKETS,
        cf_inter_socket_links=inter_socket_links(CF_SOCKETS),
        cf_numa_nodes=numa_nodes(CF_SOCKETS) if described else 0,
        cf_cross_socket_accesses_m=cf_cross,
        cf_cross_socket_percent=(100 * cf_cross // cf_accesses) if cf_accesses else 0,
        **fields,
    )


def simulate() -> list[PlacementState]:
    """The server's journey from no AC to a workload in steady state."""
    board = [CPU, *DIMMS]
    everything = ["drive-bay", *FANS, *board, *PSUS, *RISERS, "ocp-nic", "boss", "idrac"]
    return [
        _state(
            step=0,
            phase="off",
            label="Racked, no AC",
            description=L(
                novice=(
                    "The server is in its rack with the power cords out. "
                    "Look at the layout, front on the left. Drives, a wall "
                    "of fans, and then the main board. On most servers of "
                    "this size the board carries two processors, one above "
                    "the other in this view, each with its own memory "
                    "beside it. Here there is one processor, in the "
                    "middle, with memory above and below it, and all of "
                    "that memory belongs to it. At the back are two power "
                    "supplies and a row of cards. Dell has announced this "
                    "server but does not sell it yet, so the layout is "
                    "this project's drawing, not Dell's. Nothing is "
                    "powered and every counter reads zero."
                ),
                plain=(
                    "The R9810 is racked with no AC. Front to rear: the "
                    "drive bay, the fans, then a board with one processor "
                    "socket in the middle and four banks of memory, two "
                    "on each side of it. A two-socket server such as the "
                    "R770 would have a second processor here and a link "
                    "between the two. At the rear are two power supplies "
                    "with the risers, network card, boot module and "
                    "management controller between them. Dell has not "
                    "published a layout; this one is illustrative. Every "
                    "counter reads zero."
                ),
                standard=(
                    "The R9810 sits in its rack with no AC. Front to rear "
                    "it is a drive bay, a fan wall, and a board with one "
                    "processor socket on the centre line and sixteen "
                    "memory channels around it, drawn as four banks. The "
                    "R760 and R770 twins use the same canvas and put two "
                    "processors on it, each owning half the memory. This "
                    "drawing has no second processor and no link, because "
                    "the server has none: Dell describes it as "
                    "single-socket. The rest, the rear cards, the "
                    "supplies, the fan count, is a conventional 2U "
                    "arrangement standing in for a layout Dell has not "
                    "published. The server is announced for 2027. Every "
                    "counter reads zero."
                ),
                technical=(
                    "No AC. 2U, 1S: one Diamond Rapids socket on the "
                    "centre line, 16 memory channels in four banks, no "
                    "inter-socket link. Rear cards, PSUs and fan count are "
                    "a generic 2U stand-in; Dell has published no layout. "
                    "Announced, available 2027 per Dell. All counters 0."
                ),
                expert="No AC. 1S, 16 channels, no inter-socket link. Layout illustrative. All zero.",
            ),
            active_regions=[],
            sockets_online=0,
            channels_trained=0,
            memory_gb_online=0,
            cores_online=0,
            power_watts=0,
            fan_percent=0,
            elapsed_seconds=0,
        ),
        _state(
            step=1,
            phase="standby",
            label="AC applied: the management controller wakes",
            description=L(
                novice=(
                    "The power cords go in. A server's power supply has a "
                    "small output that is on whenever it is plugged in, "
                    "and that output runs one part: a small separate "
                    "computer whose job is to look after the server and "
                    "let an administrator reach it over the network. Dell "
                    "calls it iDRAC. It starts up while the processor, "
                    "memory, drives and fans stay off. Another simulation "
                    "in this collection, the one for the PowerEdge R770, "
                    "is about what this little computer checks before it "
                    "lets the main one start. This simulation is about "
                    "something else, so it moves on. The few watts shown "
                    "are an illustrative figure."
                ),
                plain=(
                    "AC is applied. The supplies' standby outputs come "
                    "live and the management controller, which Dell calls "
                    "iDRAC, boots on them. The processor, memory and fans "
                    "have no power yet. The R770 twin covers this stage "
                    "in detail: there the controller sits on its own card "
                    "and verifies the host firmware before the host gets "
                    "power. Dell has not said how the 18th generation "
                    "arranges this, so the step is kept short. About 15 W "
                    "(illustrative)."
                ),
                standard=(
                    "AC is applied and the supplies' standby outputs come "
                    "up. The management controller, iDRAC, boots on "
                    "standby power while the main rails stay off, as on "
                    "any PowerEdge. The R770 twin is built around this "
                    "stage: its controller is a separate card that "
                    "verifies the host firmware before the processor "
                    "board is energized. Dell has not published which "
                    "controller the 18th generation carries or how it is "
                    "packaged, so this twin shows the stage, draws about "
                    "15 W for it (illustrative), and does not claim a "
                    "sequence. No socket is out of reset and no channel "
                    "is trained."
                ),
                technical=(
                    "PSU standby outputs live; iDRAC boots on standby, "
                    "~15 W (illustrative). Main rails off. Controller "
                    "version and packaging for 18G unpublished; see the "
                    "R770 twin for the DC-SCM sequence. socketsOnline 0."
                ),
                expert="Standby rail up, iDRAC boots, ~15 W (illustrative). Host dark.",
            ),
            active_regions=[*PSUS, "idrac"],
            sockets_online=0,
            channels_trained=0,
            memory_gb_online=0,
            cores_online=0,
            power_watts=15,
            fan_percent=0,
            elapsed_seconds=60,
        ),
        _state(
            step=2,
            phase="poweron",
            label="Main rails up: one processor leaves reset",
            description=L(
                novice=(
                    "Someone presses the power button. The power supplies "
                    "switch on their large output, the fans start, and "
                    "the processor is released to begin work. Watch the "
                    "counter for sockets online. A socket is the seat a "
                    "processor sits in. The counter goes from zero to "
                    "one, and one is as high as it will ever go. On a "
                    "two-processor server this is the moment the two "
                    "processors also bring up the link between them and "
                    "agree which of them is in charge of starting the "
                    "machine. Here there is no link to bring up and "
                    "nobody to agree with. The counter for links between "
                    "sockets reads zero, and it is worked out from the "
                    "socket count, not typed in."
                ),
                plain=(
                    "The power-on request arrives. The main 12 V output "
                    "comes up, the voltage regulators sequence, the fans "
                    "start and the processor leaves reset. Sockets online "
                    "goes from 0 to 1. A two-socket server would now "
                    "train the links between its processors and pick one "
                    "as the boot processor; with one socket there is no "
                    "such link, and the inter-socket link count, computed "
                    "from the socket count, is 0. Draw is about 220 W "
                    "(illustrative)."
                ),
                standard=(
                    "The power-on request reaches the management "
                    "controller, the supplies' main output comes up, the "
                    "board's voltage regulators sequence, the fans start "
                    "and the processor is released from reset. "
                    "socketsOnline goes from 0 to 1 and stays there. On a "
                    "two-socket Xeon server this is also where the "
                    "inter-socket links are trained (Intel calls its link "
                    "UPI, Ultra Path Interconnect) and one processor is "
                    "chosen to run the boot firmware. Neither happens "
                    "here. interSocketLinks is computed as links per "
                    "pair times the number of socket pairs, and one "
                    "socket makes no pairs, so it is 0; the two-socket "
                    "counterfactual carried beside the trace shows 4 "
                    "(an illustrative count). Draw is about 220 W "
                    "(illustrative)."
                ),
                technical=(
                    "Main 12 V up, VRs sequence, fans start, the single "
                    "package leaves reset. socketsOnline 0 to 1. No UPI "
                    "training, no boot-processor selection. "
                    "interSocketLinks = links per pair x pairs = 0; "
                    "cfInterSocketLinks 4 (illustrative). ~220 W "
                    "(illustrative)."
                ),
                expert="Main rails, one package out of reset. No UPI to train. ~220 W (illustrative).",
            ),
            active_regions=[*PSUS, "idrac", CPU, *FANS],
            channels_trained=0,
            memory_gb_online=0,
            cores_online=0,
            power_watts=220,
            fan_percent=40,
            elapsed_seconds=66,
        ),
        _state(
            step=3,
            phase="train",
            label="Memory training: sixteen channels, one socket",
            description=L(
                novice=(
                    "The processor's first big job is to tune its memory. "
                    "Memory modules trade signals with the processor "
                    "billions of times a second, and at that speed the "
                    "right timing is different for every module and every "
                    "wire. So the server sends test patterns to each "
                    "module and adjusts until they come back clean. This "
                    "is the longest wait in the whole start-up, a few "
                    "minutes here (an illustrative figure). The processor "
                    "reaches its memory over sixteen separate paths "
                    "called channels. A two-processor server of the "
                    "previous design also has sixteen, but eight go to "
                    "each processor. Here all sixteen go to the one "
                    "processor, and Dell says they run twice as fast as "
                    "before. Having one processor does not make this wait "
                    "shorter. The same amount of memory has to be tuned "
                    "either way, and faster memory is harder to tune. The "
                    "playback pauses here on purpose."
                ),
                plain=(
                    "Memory training. The firmware calibrates signal "
                    "timing and voltage for every memory module until "
                    "reads and writes are clean at speed. All sixteen "
                    "channels belong to the one processor. Dell gives the "
                    "speed as up to 12,800 MT/s, double its previous "
                    "generation; the two-socket R770 has the same number "
                    "of channels, split eight and eight, at up to 6,400 "
                    "MT/s. Training is the longest stage, about three "
                    "minutes here (illustrative), and one socket does not "
                    "shorten it: the amount of memory is what counts. "
                    "The trace fits 1,024 GB (illustrative; Dell "
                    "publishes no capacity)."
                ),
                standard=(
                    "Memory training, the longest stage in the trace as "
                    "it is in the R760 and R770 twins. For every module "
                    "the firmware sweeps timing and reference-voltage "
                    "settings and keeps the ones that read back clean at "
                    "speed. What differs here is where the channels go. "
                    "Techzine reports Intel describing sixteen memory "
                    "channels on Diamond Rapids, and all sixteen "
                    "terminate on this server's one socket; the R770 "
                    "also has sixteen, eight per processor. Dell states "
                    "memory at up to 12,800 MT/s for the R9810, double "
                    "its 17th generation. It does not name the module "
                    "type or the slot count. Deleting a socket does not "
                    "shorten this stage: training time follows the "
                    "amount of memory and its speed, and a higher "
                    "transfer rate leaves less margin to find. The trace "
                    "takes about three minutes over 1,024 GB (both "
                    "illustrative). channelsTrained goes from 0 to 16."
                ),
                technical=(
                    "Per-DIMM timing and Vref sweeps across 16 channels, "
                    "all on one package, at up to 12,800 MT/s (Dell). "
                    "R770 for comparison: 2 x 8 channels at 6,400 MT/s. "
                    "Max cycleCost. ~180 s over 1,024 GB (both "
                    "illustrative); one socket does not shorten training. "
                    "Module type and slot count unpublished. "
                    "channelsTrained 0 to 16."
                ),
                expert="Memory training, 16 channels on one socket, ~180 s (illustrative). Longest stage.",
            ),
            active_regions=[*PSUS, "idrac", CPU, *DIMMS, *FANS],
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=0,
            power_watts=430,
            fan_percent=55,
            elapsed_seconds=246,
            cycle_cost=6,
        ),
        _state(
            step=4,
            phase="enumerate",
            label="PCIe enumeration: every card belongs to the one socket",
            description=L(
                novice=(
                    "With memory working, the processor goes looking for "
                    "everything plugged into it: the network card, the "
                    "boot drives, cards in the slots at the back, and the "
                    "drives at the front. Each one answers and is given "
                    "an address. In a two-processor server every one of "
                    "these devices is wired to one processor or the "
                    "other. A program running on the wrong processor "
                    "still reaches the device, but its data goes the long "
                    "way round through the other processor. People who "
                    "tune such servers keep lists of which slot belongs "
                    "to which processor. Here every device is wired to "
                    "the same processor, because there is only one. "
                    "Which devices this server offers is not yet public; "
                    "the ones lit are a typical set."
                ),
                plain=(
                    "The firmware enumerates PCIe: it walks every link "
                    "from the processor and assigns addresses to what it "
                    "finds. The risers, the network card, the boot module "
                    "and the front drives all answer. On a two-socket "
                    "server each slot is wired to one socket, and a "
                    "thread on the other socket reaches the card across "
                    "the inter-socket link. Here every PCIe lane starts "
                    "at the same processor, so every device is local to "
                    "every core. Dell says only 'with PCIe expansion'; "
                    "the devices lit are illustrative."
                ),
                standard=(
                    "The firmware enumerates PCIe. Every link from the "
                    "processor is trained and every device behind it "
                    "given an address: risers, the OCP network card, the "
                    "boot module, the drives on the front backplane. On "
                    "a two-socket server the lanes are divided between "
                    "the sockets, so each slot has a home socket, and "
                    "administrators pin a network card's interrupt and "
                    "worker threads to that socket to keep packets from "
                    "crossing the link. Here all the lanes root at one "
                    "package. Techzine reports Intel describing 128 "
                    "lanes of PCIe Gen6 on Diamond Rapids; Dell says "
                    "only that the R9810 comes 'with PCIe expansion' and "
                    "publishes no slot list, so the devices lit are a "
                    "typical set, not a configuration. Whatever the "
                    "list turns out to be, none of it can be on the "
                    "wrong socket."
                ),
                technical=(
                    "PCIe link training and enumeration: risers, OCP "
                    "NIC, boot module, NVMe backplane. All root ports on "
                    "one package, so no device has a remote socket and "
                    "no IRQ or worker affinity by socket is needed. "
                    "Intel via Techzine: 128 lanes Gen6. Dell: 'with "
                    "PCIe expansion', no slot list; devices shown are "
                    "illustrative."
                ),
                expert="PCIe enumeration; every root port on the one package. Device set illustrative.",
            ),
            active_regions=[
                *PSUS, "idrac", CPU, *RISERS, "ocp-nic", "boss", "drive-bay", *FANS,
            ],
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=0,
            power_watts=410,
            fan_percent=50,
            elapsed_seconds=270,
        ),
        _state(
            step=5,
            phase="topology",
            label="The firmware describes the machine: one socket, one node",
            description=L(
                novice=(
                    "Before it hands over to the operating system, the "
                    "start-up software writes a description of the "
                    "machine: how many processors, how many cores, how "
                    "much memory, and which memory is close to which "
                    "cores. On a two-processor server that last part is "
                    "a table saying this half of the memory is near "
                    "these cores, that half is near those, and going "
                    "from one half to the other costs extra. Each half "
                    "is called a node. The operating system reads the "
                    "table and tries to keep every program on the node "
                    "that holds its data. Here the table has one row. "
                    "One node, containing every core and all the "
                    "memory. There is one honest footnote. A very large "
                    "processor can be set, in its start-up options, to "
                    "present itself as several smaller nodes, and some "
                    "people do that on purpose. This simulation leaves "
                    "that option off. Dell has not said whether this "
                    "server offers it."
                ),
                plain=(
                    "The firmware publishes the machine's topology for "
                    "the operating system. NUMA (non-uniform memory "
                    "access) means memory is not all the same distance "
                    "from every core; the firmware's tables list the "
                    "nodes and the distances between them. A two-socket "
                    "server reports two nodes. This one reports one: "
                    "192 cores and all the memory, with no distance "
                    "table worth reading. One caveat: Intel's large "
                    "processors can be split by a firmware setting "
                    "called sub-NUMA clustering into several nodes "
                    "inside one socket. The twin models it off. Whether "
                    "the R9810 offers it is unpublished."
                ),
                standard=(
                    "The firmware builds the ACPI tables that tell the "
                    "operating system what shape the machine is. Two of "
                    "them carry the NUMA (non-uniform memory access) "
                    "picture: one lists which cores and which memory "
                    "ranges belong to which node, the other gives the "
                    "relative distance between nodes. A two-socket "
                    "server reports two nodes and a distance between "
                    "them, and everything above, the scheduler, the "
                    "allocator, the hypervisor, the database, makes "
                    "placement decisions from that. Here numaNodes goes "
                    "to 1: one node holding 192 cores and 1,024 GB. Two "
                    "limits on that claim. First, sub-NUMA clustering: "
                    "current Xeons can be configured in firmware to "
                    "present one socket as several nodes, because a "
                    "large package is not perfectly uniform inside. "
                    "Those nodes share a package and no inter-socket "
                    "link, and the option can be left off; the twin "
                    "leaves it off, and Dell has not said what the "
                    "R9810 offers. Second, memory added over CXL "
                    "(Compute Express Link) appears as a node with no "
                    "processors, which is the R7725 twin's subject and "
                    "is not modelled here."
                ),
                technical=(
                    "ACPI SRAT and SLIT built: numaNodes 1 (192 cores, "
                    "1,024 GB), cfNumaNodes 2. Caveats: sub-NUMA "
                    "clustering would split the package into several "
                    "nodes with no inter-socket hop between them; "
                    "modelled off, R9810 support unpublished. CXL "
                    "memory would add a CPU-less node (see the R7725 "
                    "twin); not modelled."
                ),
                expert="SRAT/SLIT: one node, 192 cores. SNC off (support unpublished). No CXL modelled.",
            ),
            active_regions=[*PSUS, "idrac", *board, *FANS],
            described=True,
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=0,
            power_watts=390,
            fan_percent=45,
            elapsed_seconds=276,
        ),
        _state(
            step=6,
            phase="boot",
            label="The operating system boots and counts one socket",
            description=L(
                novice=(
                    "The operating system loads from the small boot "
                    "drives at the back and reads the description it was "
                    "left. It brings all 192 cores into service and "
                    "notes that they belong to one processor. That "
                    "number matters to the people who pay for software. "
                    "Some software is priced by how many processors the "
                    "server has, and for that software this machine "
                    "counts as one where a two-processor server counts "
                    "as two. But a great deal of software is now priced "
                    "by the number of cores, and by that measure 192 "
                    "cores cost the same wherever they sit. Dell's "
                    "announcement makes its licence-saving claim for "
                    "other single-processor models, not for this one, "
                    "so treat any saving here as something to check "
                    "against the actual licence, not as a promise."
                ),
                plain=(
                    "The operating system boots from the boot module and "
                    "reads the topology. Cores online goes to 192, on "
                    "one socket. For software licensed per socket, this "
                    "server counts once where a two-socket server counts "
                    "twice. For software licensed per core, which now "
                    "includes most hypervisors and databases, it counts "
                    "192 either way. Dell's release claims lower "
                    "licensing costs for its single-socket R8815 and "
                    "R6815, not for the R9810. Draw is about 460 W "
                    "(illustrative)."
                ),
                standard=(
                    "The firmware hands over to the bootloader on the "
                    "boot module and the operating system comes up. It "
                    "reads the tables, brings 192 cores online and "
                    "builds its scheduling domains: with one node there "
                    "is no NUMA level in that hierarchy at all, so the "
                    "balancing logic that exists to weigh a thread's "
                    "load against its distance from its memory has "
                    "nothing to weigh. The socket count is also what "
                    "some licences read. Per-socket terms count this "
                    "machine once. Per-core terms, now the common case "
                    "for hypervisors, Windows Server and commercial "
                    "databases, count 192 cores regardless of how many "
                    "packages hold them, so one socket saves nothing "
                    "there. Dell's own release ties a licensing claim "
                    "to its single-socket AMD models and makes none for "
                    "the R9810. Draw is about 460 W (illustrative)."
                ),
                technical=(
                    "UEFI boot from the boot module; OS onlines 192 "
                    "cores, one package, one node, so no NUMA "
                    "scheduling domain. Licensing: per-socket terms "
                    "count 1; per-core terms count 192 regardless. Dell "
                    "makes its licensing claim for the R8815 and R6815 "
                    "only. ~460 W (illustrative)."
                ),
                expert="OS up: 192 cores, one package, no NUMA domain. Per-core licences unchanged. ~460 W (illustrative).",
            ),
            active_regions=[*PSUS, "idrac", *board, "boss", *FANS],
            described=True,
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=CORES,
            power_watts=460,
            fan_percent=45,
            elapsed_seconds=310,
        ),
        _state(
            step=7,
            phase="place",
            label="A workload is placed: 160 threads, 768 GB",
            description=L(
                novice=(
                    "Now a program starts: a database, say, with 160 "
                    "workers that each need a core, and 768 gigabytes of "
                    "data to hold in memory. (These numbers are made up "
                    "for the simulation.) The operating system gives "
                    "each worker a core. When a worker first uses a "
                    "piece of memory, the system hands it memory close "
                    "to wherever that worker happens to be running. On a "
                    "two-processor machine this is the moment that "
                    "decides how the program will perform for the rest "
                    "of its life. Eighty workers land on each processor, "
                    "each one's own data lands beside it, and the big "
                    "pool of data they all share ends up split, half on "
                    "each side. Every worker will find half of the "
                    "shared pool on the far side of the link. On this "
                    "machine the same rule runs and gives the only "
                    "answer it can: everything is on the one processor."
                ),
                plain=(
                    "A workload starts: 160 threads and 768 GB "
                    "(illustrative), with most of its accesses going to "
                    "data shared by all threads, as in a database buffer "
                    "pool. Memory is allocated first-touch: a page lands "
                    "on the node where the thread that first uses it is "
                    "running. On the two-socket counterfactual that "
                    "puts 80 threads and their private memory on each "
                    "socket and splits the shared pool between them. "
                    "Here the same model places everything on the one "
                    "node. Nothing is running yet, so the access "
                    "counters are still zero."
                ),
                standard=(
                    "A workload is started: 160 threads and 768 GB, with "
                    "70% of memory accesses going to data shared by all "
                    "threads and 30% to each thread's own (all "
                    "illustrative; the shape is a database with a large "
                    "buffer pool). The operating system places threads "
                    "on cores and allocates memory first-touch: a page "
                    "is taken from the node where the thread that first "
                    "writes it is running. The engine applies that rule "
                    "with a small model that takes the socket count as "
                    "its only knowledge of the hardware. With two "
                    "sockets, 80 threads start on each, their private "
                    "pages land beside them, and the shared pool, "
                    "filled by all of them, ends up spread across both. "
                    "With one socket the model's placement list is 160 "
                    "zeroes. On a two-socket machine an administrator "
                    "would now be choosing between binding the database "
                    "to one node, interleaving its memory, or running "
                    "one instance per socket. None of those choices "
                    "exists here. The access counters stay at zero "
                    "until the next step, when the workload runs."
                ),
                technical=(
                    "160 threads, 768 GB, 70/30 shared/private access "
                    "mix (illustrative). First-touch placement through "
                    "a model parameterized only by socket count: "
                    "2 sockets gives 80+80 threads, private pages "
                    "local, shared pool split evenly; 1 socket gives "
                    "one home for everything. No numactl binding, "
                    "interleave or per-socket instancing to decide. "
                    "threadsPlaced 160, memoryAllocatedGb 768."
                ),
                expert="160 threads, 768 GB placed first-touch (illustrative). One node: no placement policy to choose.",
            ),
            active_regions=[*PSUS, "idrac", *board, "drive-bay", *FANS],
            described=True,
            placed=True,
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=CORES,
            power_watts=540,
            fan_percent=50,
            elapsed_seconds=330,
        ),
        _state(
            step=8,
            phase="run",
            label="The workload runs: no access crosses a socket",
            description=L(
                novice=(
                    "The program runs. Its 160 workers read and write "
                    "memory about 6,400 million times a second between "
                    "them (an illustrative figure). Look at two "
                    "counters. The first is for this server: how many of "
                    "those requests had to travel from one processor to "
                    "memory owned by another. It reads zero. The second "
                    "is for the same program on a two-processor machine "
                    "of the same size. It reads 2,240 million a second, "
                    "35 in every 100, because each worker finds half of "
                    "the shared data on the far side. A request that "
                    "crosses takes longer than one that does not, and "
                    "the program slows by an amount that depends on the "
                    "machine. This simulation does not put a number on "
                    "that. The zero is not a typed-in zero. The same "
                    "sum is done for both machines, and with one "
                    "processor there is no far side for any request to "
                    "go to."
                ),
                plain=(
                    "The workload runs at about 6,400 million memory "
                    "accesses a second (illustrative). Cross-socket "
                    "accesses, those whose thread and page are on "
                    "different sockets, are 0 here. For the two-socket "
                    "counterfactual the same model gives 2,240 million "
                    "a second, 35% of the total: every thread finds "
                    "half of the shared pool on the other socket. A "
                    "remote access is slower than a local one by an "
                    "amount that varies with the platform; the twin "
                    "does not quantify it. The zero is computed by the "
                    "same function as the 35%, fed a different socket "
                    "count."
                ),
                standard=(
                    "The workload runs: 160 threads at 40 million "
                    "memory accesses a second each, 6,400 million in "
                    "all (illustrative). crossSocketAccessesM counts "
                    "the accesses whose thread and page sit on "
                    "different sockets, and it is 0. The counterfactual "
                    "beside it is the same workload through the same "
                    "function on two sockets: 2,240 million a second, "
                    "35%, because every thread finds half of the shared "
                    "pool on the other socket and 70% of its accesses "
                    "go to that pool. A remote access costs an extra "
                    "hop over the inter-socket link and competes for "
                    "that link's bandwidth; how much slower that is "
                    "depends on the platform and the workload, and the "
                    "twin puts no figure on it. What the twin does "
                    "claim is narrower and exact. The count is zero "
                    "here because the placement model has one socket "
                    "to put anything on, which is the server Dell "
                    "describes. Sixteen channels at up to 12,800 MT/s "
                    "then serve every core from the same place. Draw "
                    "is about 820 W (illustrative)."
                ),
                technical=(
                    "160 threads x 40 M accesses/s = 6,400 M/s "
                    "(illustrative). crossSocketAccessesM 0. "
                    "Counterfactual, same function with sockets=2: "
                    "2,240 M/s, 35% (half the shared pool is remote "
                    "for every thread; 70% of accesses hit the pool). "
                    "Remote-access penalty not quantified. All 16 "
                    "channels local to all 192 cores. ~820 W "
                    "(illustrative)."
                ),
                expert="6,400 M accesses/s, 0 cross-socket. 2S counterfactual: 35%. ~820 W (illustrative).",
            ),
            active_regions=[*PSUS, "idrac", *board, "ocp-nic", "drive-bay", *FANS],
            described=True,
            placed=True,
            running=True,
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=CORES,
            power_watts=820,
            fan_percent=70,
            elapsed_seconds=390,
        ),
        _state(
            step=9,
            phase="steady",
            label="Threads migrate; there is still nothing to cross",
            description=L(
                novice=(
                    "Over time the operating system shuffles workers "
                    "between cores to keep the load even. On a "
                    "two-processor machine that shuffling has a side "
                    "effect. A worker moved to the other processor "
                    "leaves its own data behind, and from then on has "
                    "to reach back across the link for it. In the "
                    "comparison machine one worker in five has been "
                    "moved, and the share of requests that cross rises "
                    "from 35 in 100 to 41. Operating systems have "
                    "machinery to notice this and move the data after "
                    "the worker, which helps and also costs time. On "
                    "this server workers are moved just the same, and "
                    "nothing changes, because every core is the same "
                    "distance from all the memory. The counter stays at "
                    "zero. That is the whole case for this machine. It "
                    "is not faster at crossing. It has nothing to "
                    "cross. What it gives up is the option to add a "
                    "second processor later."
                ),
                plain=(
                    "In steady state the scheduler moves threads "
                    "between cores to balance load. On two sockets a "
                    "thread moved to the other socket leaves its "
                    "private memory behind. With one thread in five "
                    "migrated (illustrative), the counterfactual's "
                    "cross-socket share rises from 35% to 41%. Automatic "
                    "NUMA balancing can migrate pages after threads, at "
                    "a cost. On the R9810 the same migrations happen "
                    "and the count stays 0: every core is equally near "
                    "all the memory. The trade is capacity. One socket "
                    "cannot become two."
                ),
                standard=(
                    "The scheduler balances load by moving threads "
                    "between cores, and the engine moves one thread in "
                    "five (illustrative). On two sockets a migrated "
                    "thread's private pages stay where they were first "
                    "touched, so all of its private accesses become "
                    "remote and the counterfactual's share rises from "
                    "35% to 41%, 2,624 million a second. Kernels answer "
                    "this with automatic NUMA balancing, which samples "
                    "accesses and migrates pages toward the threads "
                    "that use them; it works, and it spends processor "
                    "time and memory bandwidth doing so. Here the "
                    "identical migrations change nothing. "
                    "crossSocketAccessesM is 0 on this step as on every "
                    "step, and the machinery that would correct it has "
                    "no work. That is the argument for one socket, and "
                    "its limits belong beside it. The server tops out "
                    "at one processor's cores and memory; a two-socket "
                    "box of the same generation holds twice as much. "
                    "Sub-NUMA clustering, if offered and switched on, "
                    "would bring back nodes inside the package. "
                    "Per-core licences do not shrink. And none of this "
                    "can be measured yet: Dell says the R9810 will be "
                    "available in 2027."
                ),
                technical=(
                    "One thread in five migrated (illustrative). "
                    "Counterfactual: migrated threads' private pages "
                    "go remote, 35% to 41% (2,624 M/s); automatic NUMA "
                    "balancing would chase them at a cost. R9810: same "
                    "migrations, crossSocketAccessesM 0 on every step. "
                    "Limits: capacity is one package; SNC would "
                    "reintroduce nodes; per-core licences unchanged; "
                    "unmeasurable until 2027."
                ),
                expert="Migration: 2S counterfactual 35% to 41%; R9810 stays 0. One package is the ceiling.",
            ),
            active_regions=everything,
            described=True,
            placed=True,
            running=True,
            migrated=True,
            channels_trained=MEMORY_CHANNELS,
            memory_gb_online=MEMORY_GB,
            cores_online=CORES,
            power_watts=800,
            fan_percent=65,
            elapsed_seconds=450,
        ),
    ]


# --- sub-NUMA clustering (DCI-219) ------------------------------------------
# A firmware setting that splits the one socket into memory domains. The
# default trace above has it off; this is the same workload through the same
# placement function with domains where the sockets were. Neither Intel nor
# Dell has published which modes Diamond Rapids supports (see README), so
# the modes are data, marked to confirm.

SNC_MODES = {"off": 1, "snc2": 2, "snc4": 4}
#: Illustrative: what an access to another domain of the same die costs, as a
#: percentage of a near-domain access, and the slider's range.
FAR_DOMAIN_PERCENT = 115
FAR_DOMAIN_PERCENTS = list(range(105, 131))
MIGRATED_PERCENTS = list(range(0, 101, 5))
#: The migration step of the trace moves one thread in ``MIGRATE_EVERY``.
MIGRATED_PERCENT = 100 // MIGRATE_EVERY


def domain_latency(cross_share: Fraction, far_percent: int = FAR_DOMAIN_PERCENT) -> float:
    """``1 + x (r_d - 1)``: the mean access, as a multiple of a near one."""
    return float(numa.mean_cost(
        {numa.NEAR: 1 - cross_share, numa.FAR: cross_share},
        {
            numa.NEAR: numa.Tier("near-domain", 1),
            numa.FAR: numa.Tier("far-domain", Fraction(far_percent, 100)),
        },
    ))


def snc_off_latency(domains: int, far_percent: int = FAR_DOMAIN_PERCENT) -> float:
    """With SNC off every address is interleaved over all the channels, so
    the average access already pays ``(k - 1) / k`` of the far penalty."""
    return domain_latency(numa.interleaved_shares(domains)[numa.FAR], far_percent)


def domain_cross_share(
    domains: int, migrated: Fraction, shared_permille: int = SHARED_PERMILLE
) -> Fraction:
    """The share of accesses that leave the thread's own domain when a share
    ``migrated`` of the threads has moved."""
    return numa.first_touch_shares(
        domains, Fraction(shared_permille, 1000), migrated
    )[numa.FAR]


def break_even_percent(domains: int) -> float:
    """The migrated share at which SNC stops winning, ``(k - 1) / k``."""
    return float(100 * numa.interleaved_shares(domains)[numa.FAR])


def capacity_warning(workload_gb: int, domains: int) -> str:
    """Empty while each domain's share of the workload fits its memory."""
    share, room = workload_gb / domains, MEMORY_GB // domains
    if share <= room:
        return ""
    return (
        f"{workload_gb} GB puts {share:g} GB in each of {domains} domains, "
        f"over the {room} GB a domain holds."
    )


def what_if(domains: int) -> SncWhatIf:
    shares = [domain_cross_share(domains, Fraction(m, 100)) for m in MIGRATED_PERCENTS]
    return SncWhatIf(
        far_ratio_percents=FAR_DOMAIN_PERCENTS,
        migrated_percents=MIGRATED_PERCENTS,
        mean_latency=[
            [round(domain_latency(x, r), 5) for x in shares] for r in FAR_DOMAIN_PERCENTS
        ],
        snc_off_latency=[round(snc_off_latency(domains, r), 5) for r in FAR_DOMAIN_PERCENTS],
        cross_domain_percent=[float(100 * x) for x in shares],
    )


def snc_trace(mode: str) -> list[SncState]:
    """The default trace's steps with the socket split into domains."""
    k = SNC_MODES[mode]
    home = initial_placement(THREADS, k)
    states = []
    for base in simulate():
        running = base.memory_accesses_m > 0
        cross = latency = off = percent = None
        if k > 1:
            cross, latency, off, percent = 0, 0.0, 0.0, 0.0
            if running:
                now = migrate(home, k) if base.phase == "steady" else home
                cross = cross_socket_accesses_m(now, home, k)
                share = Fraction(cross, base.memory_accesses_m)
                percent = float(100 * share)
                latency = round(domain_latency(share), 5)
                off = round(snc_off_latency(k), 5)
        states.append(SncState(
            step=base.step,
            phase=base.phase,
            numa_nodes=numa_nodes(k) if base.numa_nodes else 0,
            domain_used_gb=[WORKLOAD_GB // k] * k if base.memory_allocated_gb else [],
            memory_accesses_m=base.memory_accesses_m,
            cross_socket_accesses_m=base.cross_socket_accesses_m,
            cross_domain_accesses_m=cross,
            cross_domain_percent=percent,
            mean_latency_multiple=latency,
            snc_off_latency_multiple=off,
        ))
    return states


def _domain_gbs(domains: int) -> float:
    """A domain's peak bus rate: its channels x MT/s x 8 bytes."""
    return MEMORY_CHANNELS // domains * MEMORY_MTS * 8 / 1000


def snc() -> SncResponse:
    return SncResponse(
        modes=[
            SncMode(
                id=mode,
                label={"off": "SNC off", "snc2": "SNC2", "snc4": "SNC4"}[mode],
                domains=k,
                cores_per_domain=CORES // k,
                channels_per_domain=MEMORY_CHANNELS // k,
                memory_per_domain_gb=MEMORY_GB // k,
                threads_per_domain=THREADS // k,
                bandwidth_per_domain_gbs=_domain_gbs(k),
                total_bandwidth_gbs=round(k * _domain_gbs(k), 1),
                break_even_percent=break_even_percent(k) if k > 1 else None,
                capacity_warning=capacity_warning(WORKLOAD_GB, k),
                trace=snc_trace(mode),
                what_if=what_if(k) if k > 1 else None,
            )
            for mode, k in SNC_MODES.items()
        ],
        far_ratio_percent=FAR_DOMAIN_PERCENT,
        migrated_percent=MIGRATED_PERCENT,
        note=L(
            novice=(
                "A setting in the server's firmware can split its one processor "
                "into two or four neighbourhoods, each with its own share of the "
                "memory. Some reads then cross from one neighbourhood to another. "
                "Crossing more does not mean waiting more: with the setting off, "
                "every program's data is already scattered over the whole chip. "
                "Intel and Dell have not said which of these settings exist on "
                "this processor, and the delay figure used here is a guess."
            ),
            standard=(
                "Sub-NUMA clustering splits the one socket into memory domains. "
                "Domain crossings appear, but with SNC off every address is "
                "already interleaved over all the channels, so the average "
                "access was paying most of the far penalty anyway. SNC wins "
                "while fewer than (k - 1) / k of the threads have moved away from "
                "their data. Which modes Diamond Rapids offers is to confirm; "
                "the far-domain ratio is illustrative. The model assumes a "
                "perfectly uniform interleave with SNC off and ignores L3 "
                "sharing."
            ),
            expert=(
                "SNC modes to confirm; r_d illustrative. SNC on: x far, SNC off: "
                "(k-1)/k far. Break-even at migration (k-1)/k. Uniform interleave "
                "assumed; L3 effects ignored."
            ),
        ),
    )


# --- what the zero is worth (TI-115) -----------------------------------------
# The two-socket yardstick with its two illustrative choices opened up: how
# much of the data all the threads share, and how many threads have moved.

#: Slider positions, in thousandths, for both the shared and migrated shares.
YARDSTICK_PERMILLES = list(range(0, 1001, 50))
#: Estimates, not measurements: (id, shared thousandths).
PRESET_SHARED_PERMILLE = {"vms": 50, "mixed": 400, "buffer-pool": SHARED_PERMILLE}


def yardstick(shared_permille: int, migrated_permille: int) -> tuple[Fraction, Fraction]:
    """The share of accesses that cross a socket, on one socket and on
    ``CF_SOCKETS`` sockets. On two that is ``s/2 + (1 - s) x m``; on one it
    is zero whatever the workload."""
    for value in (shared_permille, migrated_permille):
        if not 0 <= value <= 1000:
            raise ValueError(f"{value} is not between 0 and 1000 thousandths")
    migrated = Fraction(migrated_permille, 1000)
    one, two = (
        Fraction(domain_cross_share(sockets, migrated, shared_permille))
        for sockets in (SOCKETS, CF_SOCKETS)
    )
    return one, two


def yardstick_presets() -> list[YardstickPreset]:
    text = {
        "vms": ("Independent VMs", L(
            novice=(
                "Many small virtual computers on one server, each minding its "
                "own data. Very little is shared between them. An estimate."
            ),
            standard=(
                "Virtual machines that each keep to their own memory; a little "
                "is shared through the host. An estimate."
            ),
            expert="Near-private working sets. Estimate.",
        )),
        "mixed": ("Mixed", L(
            novice=(
                "Several kinds of program at once. Some read the same data and "
                "some do not. This figure is an estimate."
            ),
            standard="Some services share data and some do not. An estimate.",
            expert="Blended estate. Estimate.",
        )),
        "buffer-pool": ("Shared buffer pool", L(
            novice=(
                "A database whose workers all read one big shared store of "
                "data held in memory. An estimate, and the one the trace uses."
            ),
            standard=(
                "A database whose threads work out of one buffer pool. An "
                "estimate, and the figure the trace uses."
            ),
            expert="Buffer-pool dominated; the trace's value. Estimate.",
        )),
    }
    return [
        YardstickPreset(
            id=key,
            label=text[key][0],
            shared_percent=permille // 10,
            summary=text[key][1],
        )
        for key, permille in PRESET_SHARED_PERMILLE.items()
    ]


def yardstick_response() -> YardstickResponse:
    grid = [
        [yardstick(s, m) for s in YARDSTICK_PERMILLES] for m in YARDSTICK_PERMILLES
    ]
    return YardstickResponse(
        shared_percents=[s // 10 for s in YARDSTICK_PERMILLES],
        migrated_percents=[m // 10 for m in YARDSTICK_PERMILLES],
        one_socket_percent=[[float(100 * one) for one, _ in row] for row in grid],
        two_socket_percent=[[float(100 * two) for _, two in row] for row in grid],
        default_shared_percent=SHARED_PERMILLE // 10,
        default_migrated_percent=MIGRATED_PERCENT,
        presets=yardstick_presets(),
        pinning=L(
            novice=(
                "Keeping each program's threads next to their own memory, "
                "called pinning, can get rid of the crossings for data a "
                "program keeps to itself. It can never get rid of the "
                "crossings for data they all share."
            ),
            standard=(
                "Pinning can remove the private part and never the shared part."
            ),
            expert="Pinning zeroes (1-s)m; s/2 remains.",
        ),
        note=L(
            novice=(
                "The chart counts how many reads travel to the other processor. "
                "It does not say how much slower the server gets. The sharing "
                "figures and the workload are made up for illustration. The "
                "sum assumes shared data is spread evenly over both processors, "
                "and it ignores the processor's own fast stores, called caches, "
                "which would keep many shared reads from making the trip."
            ),
            standard=(
                "This is the share of accesses that cross, not a slowdown: the "
                "cost of a remote access is deliberately not quantified. Thread "
                "count, access rate and the presets are illustrative. The model "
                "spreads shared pages evenly over the sockets and ignores "
                "caches, which keep many shared reads off the link."
            ),
            expert=(
                "Cross share, not slowdown. Even shared-page spread, no caches. "
                "Inputs illustrative."
            ),
        ),
    )
