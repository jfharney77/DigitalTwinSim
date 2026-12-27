"""Pure power-on engine for the PowerEdge R770.

``simulate()`` returns the deterministic trace of what happens inside a
DC-MHS server from no AC to a running operating system. Same purity rule as
every other twin in this repo: no FastAPI, no IO, no timers, no randomness.
The frontend owns the playback clock; each ``PowerOnState`` is plain data.
``cycle_cost`` marks the long stage (DDR5 memory training) so the UI dwells
on it.

The storytelling beat that separates this twin from the R760's: the
management controller is a separate module, and the trace keeps a power
ledger by module to show it. For four steps the only watts in the machine are
the DC-SCM's. iDRAC10 boots there, verifies the host firmware, and identifies
the fitted modules, all with the host processor module (HPM) dark. The hero
counter, ``unverified_host_watts``, is computed from that ledger on every
step and exists to be zero.

What is sourced and what is not: Dell documents that iDRAC10 sits on the
DC-SCM, that the DC-SCM also holds the BIOS, and that a hardware root of
trust secures the boot. The step-by-step order here (verification, then
inventory, then main rails) is this twin's reading of that design, not a
published Dell sequence, and every wattage and timing is illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import PowerOnState
from .training import DEFAULT, Population, training_cycle_cost, training_seconds

FANS = [f"fan-{i}" for i in range(1, 7)]
CPUS = ["cpu-1", "cpu-2"]
DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]
PSUS = ["psu-1", "psu-2"]
RISERS = ["riser-1", "riser-2"]
SCM = ["dc-scm", "dc-sci"]

#: The replaceable modules iDRAC10 identifies, as the region ids that draw
#: each one. The HPM is one module drawn as seven regions (its processors and
#: memory banks are part of the board); the DC-SCI is a connector, not a
#: module, so it is not listed.
MODULES: dict[str, list[str]] = {
    "hpm": ["hpm-stem", *CPUS, *DIMMS],
    "dc-scm": ["dc-scm"],
    "psu-1": ["psu-1"],
    "psu-2": ["psu-2"],
    "ocp-nic": ["ocp-nic"],
    "boss": ["boss"],
    "riser-1": ["riser-1"],
    "riser-2": ["riser-2"],
    "backplane": ["drive-bay"],
    **{fan: [fan] for fan in FANS},
}
MODULE_COUNT = len(MODULES)  # 15

#: Illustrative ceiling for the DC-SCM on standby power.
SCM_MAX_WATTS = 25


#: When the main rails come up, in seconds after AC.
POWERON_AT = 92


def unverified_host_watts(host_watts: int, firmware_verified: bool) -> int:
    """Watts the host draws while its firmware has not been verified.

    The hero counter. It is the host's draw whenever verification has not
    happened, so a trace that energized the HPM early would show it."""
    return 0 if firmware_verified else host_watts


def _state(
    *,
    scm: int,
    host: int = 0,
    peripheral: int = 0,
    verified: bool,
    **fields,
) -> PowerOnState:
    return PowerOnState(
        scm_watts=scm,
        host_watts=host,
        peripheral_watts=peripheral,
        power_watts=scm + host + peripheral,
        firmware_verified=verified,
        unverified_host_watts=unverified_host_watts(host, verified),
        **fields,
    )


def _training_prose(pop: Population, warm: bool) -> str:
    """The training step for a build other than the default (DCI-260)."""
    seconds = training_seconds(pop, warm)
    kind = "single-rank" if pop.ranks_per_dimm == 1 else "dual-rank"
    fitted = f"{pop.dimms} {kind} DIMMs"
    ranks = pop.ranks_per_channel
    if warm:
        return L(
            novice=(
                "The processors normally tune the memory here, which is the "
                "longest wait in the start-up. This time the same "
                f"{pop.dimms} memory modules are in the same slots as before, "
                "so the server loads the settings it saved last time and "
                f"checks them. That takes about {seconds} seconds, an "
                "estimate. If someone had changed a module, the saved "
                "settings would be no use and the full wait would return."
            ),
            standard=(
                f"The memory is unchanged ({fitted}), so the firmware reuses "
                "the training results it saved instead of sweeping every "
                f"rank again: about {seconds} s against "
                f"{training_seconds(pop)} s for a full run. Both are "
                "estimates. Changing a DIMM makes the saved results "
                "invalid, and the next boot trains in full."
            ),
            expert=f"{fitted}, saved training reused, ~{seconds} s (estimate).",
        )
    return L(
        novice=(
            "The processors' first big job is to tune the memory, sending "
            "test patterns to each module and adjusting the timing until "
            f"they come back clean. This build has {pop.dimms} modules. The "
            "processors work on all 16 memory channels at once, but the "
            "groups of chips on one channel, called ranks, take turns. "
            f"Here each channel has {ranks}, so the wait is about {seconds} "
            "seconds, an estimate. A server with more ranks on each channel "
            "waits longer."
        ),
        standard=(
            f"DDR5 training with {fitted}. The 16 channels train in "
            "parallel and the ranks on a channel train one after another, "
            f"so the {ranks} on each channel set the time: about {seconds} s "
            f"against {training_seconds()} s for 32 dual-rank DIMMs. Both "
            "are estimates. Host draw is kept at the default build's 420 W."
        ),
        expert=f"{fitted}, {ranks} per channel, ~{seconds} s (estimate).",
    )


def _os_prose(seconds: int) -> str:
    """The last step for a build other than the default."""
    return L(
        novice=(
            "The operating system is running and the server is doing its "
            f"job, {seconds} seconds after the cords went in (an estimate). "
            "The management card is still running too, on its own power, as "
            "it has been since the second step. If the main computer "
            "crashed, the card would carry on and could start it again."
        ),
        standard=(
            f"The operating system is running {seconds} s after AC, an "
            "estimate that depends on the memory fitted. iDRAC10 carries on "
            "on the standby rail, as it has since the second step. 15 "
            "modules were identified, and the firmware was verified before "
            "the first host watt. Only the training time changed with the "
            "memory; the watts are still the default build's."
        ),
        expert=f"OS up at ~{seconds} s (estimate). iDRAC10 on standby.",
    )


def simulate(
    population: Population = DEFAULT, warm: bool = False
) -> list[PowerOnState]:
    """The server's journey from no AC to a running OS, as pure data.

    The memory fitted decides how long the training step takes
    (``app/training.py``), and every later time follows from it. ``warm``
    reuses saved training results."""
    trained = POWERON_AT + training_seconds(population, warm)
    trace = _timeline(trained, training_cycle_cost(population, warm))
    if training_seconds(population, warm) == training_seconds():
        return trace
    trace[6] = trace[6].model_copy(
        update={"description": _training_prose(population, warm)}
    )
    trace[-1] = trace[-1].model_copy(
        update={"description": _os_prose(trace[-1].elapsed_seconds)}
    )
    return trace


def _timeline(trained: int, training_cost: int) -> list[PowerOnState]:
    """Every step, with memory training finished at ``trained`` seconds."""
    everything = [
        "drive-bay", *FANS, *CPUS, *DIMMS, "hpm-stem", *PSUS, *RISERS,
        "ocp-nic", "boss", *SCM,
    ]
    return [
        _state(
            step=0,
            phase="off",
            label="Racked, no AC",
            description=L(
                novice=(
                    "The server is in its rack with the power cords "
                    "unplugged. Look at how it is laid out, front on the "
                    "left. Drives, then a wall of fans, then a large board "
                    "with two processors and their memory. At the back are "
                    "two power supplies in the corners, and between them a "
                    "row of cards that slide in from the rear. One of those "
                    "cards, labelled DC-SCM, is a complete small computer "
                    "whose only job is to manage this server. In older "
                    "servers it was a chip on the big board. Here it is a "
                    "separate part, and that is what the next steps are "
                    "about. Nothing is powered."
                ),
                plain=(
                    "The R770 is racked with no AC. Front to rear: the "
                    "drive bay, six fans, then the host processor module "
                    "(HPM), the board with two Xeon 6 processors and 32 "
                    "memory slots. Between the two rear power supplies sit "
                    "the plug-in parts: risers, a network card, the boot "
                    "module, and the DC-SCM, the card that carries the "
                    "iDRAC10 management controller. In the R760 that "
                    "controller was soldered to the motherboard. Nothing "
                    "is powered."
                ),
                standard=(
                    "The R770 sits in its rack with no AC. Front to rear "
                    "it is a drive bay, six fans, and the host processor "
                    "module (HPM): two Xeon 6 sockets and 32 DDR5 slots on "
                    "a T-shaped board whose stem runs back between two "
                    "power supplies. Into that stem plug the risers, an "
                    "OCP NIC, the BOSS boot module, and the DC-SCM, the "
                    "card that carries iDRAC10. In the R760 the management "
                    "controller was a chip on the motherboard; here it is "
                    "a module joined to the board by one standard "
                    "connector, the DC-SCI. Every counter reads zero."
                ),
                technical=(
                    "No AC. DC-MHS layout: backplane, six fans, T-shaped "
                    "HPM (2S Xeon 6, 32 DDR5), stem between the PSUs "
                    "carrying M-XIO risers, OCP NIC 3.0, BOSS-N1 DC-MHS and "
                    "the DC-SCM (iDRAC10) on the DC-SCI. All ledger terms "
                    "zero."
                ),
                expert="No AC. HPM, DC-SCM on DC-SCI, M-XIO risers, two PSUs. All zero.",
            ),
            active_regions=[],
            scm=0,
            verified=False,
            modules_identified=0,
            fan_percent=0,
            elapsed_seconds=0,
        ),
        _state(
            step=1,
            phase="standby",
            label="AC applied: standby power reaches the DC-SCM alone",
            description=L(
                novice=(
                    "The power cords go in. A power supply has two "
                    "outputs: a large one that runs the whole server, and "
                    "a very small one that is on whenever the cord is "
                    "plugged in. Only the small one is live now. It feeds "
                    "one part: the management card. A few watts, about "
                    "what a night light uses (an illustrative figure). The "
                    "processors, the memory, the drives and the fans get "
                    "nothing. The server's front panel would show it as "
                    "off, and in the sense that matters to its owner it "
                    "is, but one small computer inside has just been "
                    "given power."
                ),
                plain=(
                    "AC is applied. Each supply's standby output comes "
                    "live; the main 12 V output stays off. Standby power "
                    "crosses the board to the DC-SCI connector and wakes "
                    "the DC-SCM, about 8 W here (illustrative). Nothing "
                    "else draws anything: no processor, no memory, no fan. "
                    "The server is off as far as its workload is "
                    "concerned, and its management card has power."
                ),
                standard=(
                    "AC is applied and each supply's standby output comes "
                    "up; the main 12 V output stays off. The standby rail "
                    "runs across the HPM as plain copper to the DC-SCI and "
                    "powers the DC-SCM, about 8 W in this trace "
                    "(illustrative). The ledger shows the split the "
                    "architecture makes: SCM watts are the only nonzero "
                    "term. Host watts, the HPM's main rails feeding "
                    "processors and memory, are zero, and so are the "
                    "peripherals. Every server with a management "
                    "controller wakes it on standby; what is different "
                    "here is that the thing waking is a separate module "
                    "with a published interface."
                ),
                technical=(
                    "PSU standby outputs live, main 12 V off. Standby "
                    "rail to the DC-SCM via the DC-SCI, ~8 W "
                    "(illustrative). scmWatts is the only nonzero ledger "
                    "term; hostWatts and peripheralWatts are 0."
                ),
                expert="Standby rail up, ~8 W to the DC-SCM via DC-SCI. Host and peripherals 0 W.",
            ),
            active_regions=[*PSUS, *SCM],
            scm=8,
            verified=False,
            modules_identified=0,
            fan_percent=0,
            elapsed_seconds=2,
        ),
        _state(
            step=2,
            phase="scm",
            label="iDRAC10 boots on the DC-SCM",
            description=L(
                novice=(
                    "The management card starts itself up, like a phone "
                    "being switched on. It has its own processor, its own "
                    "memory and its own software, called iDRAC10. Before "
                    "it runs any of that software it checks the software's "
                    "digital signature against a key fixed into the chip "
                    "when it was made, so a tampered copy would be "
                    "refused. This fixed starting point is called a root "
                    "of trust. Starting up takes a minute or so (an "
                    "illustrative figure). During that minute the power "
                    "button does nothing, because the part that would "
                    "answer it is still starting."
                ),
                plain=(
                    "iDRAC10 boots on the DC-SCM. It is a small computer "
                    "in its own right: Dell describes a Nuvoton chip with "
                    "four cores and 2 GB of memory, running software built "
                    "on the open-source OpenBMC project. It starts from a "
                    "hardware root of trust, meaning each stage of its own "
                    "firmware is checked against a key fixed in silicon "
                    "before it runs. This takes about a minute here "
                    "(illustrative). Until it finishes, the server cannot "
                    "be powered on. The host board is still dark."
                ),
                standard=(
                    "iDRAC10 boots on the DC-SCM. Dell's support article "
                    "describes the hardware: Nuvoton Arbel silicon, four "
                    "64-bit cores at 1 GHz, 2 GB of DDR4, and firmware "
                    "built on OpenBMC with Dell's own additions. It starts "
                    "from a hardware root of trust, so each stage of its "
                    "own firmware is verified against a key anchored in "
                    "silicon before it executes. The boot takes about a "
                    "minute in this trace (illustrative), and it is a real "
                    "cost of putting management first: the power button "
                    "does nothing until the controller that answers it is "
                    "up. SCM draw rises to about 15 W (illustrative). The "
                    "HPM has no part in any of this."
                ),
                technical=(
                    "iDRAC10 (Nuvoton Arbel, 4x 64-bit cores at 1 GHz, "
                    "2 GB DDR4, OpenBMC-based) boots from its hardware "
                    "root of trust, verifying its own firmware chain. "
                    "~60 s, ~15 W (both illustrative). Host power-on is "
                    "not possible until it is up. hostWatts 0."
                ),
                expert="iDRAC10 boots from its RoT, ~60 s, ~15 W (illustrative). HPM dark.",
            ),
            active_regions=[*PSUS, *SCM],
            scm=15,
            verified=False,
            modules_identified=0,
            fan_percent=0,
            elapsed_seconds=62,
        ),
        _state(
            step=3,
            phase="verify",
            label="Host firmware verified before the host gets power",
            description=L(
                novice=(
                    "Now the management card does the thing this "
                    "simulation is about. The big board will need startup "
                    "software of its own, called the BIOS. That software "
                    "is stored on the management card's side of the "
                    "connector. The card reads it and checks its digital "
                    "signature, the same kind of check it made on itself. "
                    "If the copy had been altered, the card would not let "
                    "the server start with it. Look at the counters while "
                    "this happens. The big board is drawing zero watts. "
                    "The processors have never run a single instruction, "
                    "and the software they will run first has already "
                    "been checked by something else."
                ),
                plain=(
                    "iDRAC10 verifies the host firmware. Dell says the "
                    "DC-SCM holds the BIOS as well as the management "
                    "controller, so the image the processors will run "
                    "first is on the card's side of the connector, where "
                    "the root of trust can read it and check its "
                    "signature. This happens with the host board "
                    "unpowered: host watts are zero, and the counter for "
                    "watts drawn by an unverified host stays at zero. "
                    "From here on the firmware-verified flag is set."
                ),
                standard=(
                    "With the host still dark, iDRAC10's root of trust "
                    "verifies the firmware the host is about to run. "
                    "Dell's support article says the DC-SCM holds the BIOS "
                    "and control logic as well as iDRAC10, so the image "
                    "the processors will execute first sits on the "
                    "management side of the DC-SCI, readable and "
                    "checkable before a single host rail is up. That is "
                    "the practical meaning of the modular split: the "
                    "module that decides whether the server may start "
                    "is not the module being started. The ledger shows "
                    "it. SCM watts about 18, host watts 0, and "
                    "unverifiedHostWatts, the host's draw while its "
                    "firmware is unchecked, is zero here as on every "
                    "step. Dell documents the root of trust and where the "
                    "BIOS lives; the order drawn here is this twin's "
                    "reading of that design."
                ),
                technical=(
                    "RoT on the DC-SCM verifies the host BIOS image, which "
                    "per Dell resides on the DC-SCM. firmwareVerified "
                    "false to true with hostWatts 0; unverifiedHostWatts "
                    "0. ~18 W SCM (illustrative). Sequence is the twin's "
                    "reading; Dell publishes the parts, not this timeline."
                ),
                expert="RoT verifies host BIOS on the DC-SCM. Verified, host still 0 W.",
            ),
            active_regions=[*PSUS, *SCM],
            scm=18,
            verified=True,
            modules_identified=0,
            fan_percent=0,
            elapsed_seconds=74,
        ),
        _state(
            step=4,
            phase="inventory",
            label="iDRAC10 identifies every module",
            description=L(
                novice=(
                    "Before starting the big board, the management card "
                    "asks every part of the server what it is. Each "
                    "replaceable part carries a tiny memory chip holding "
                    "its name, model and serial number, and that chip can "
                    "be read on the trickle of standby power without "
                    "switching the part on. The card reads fifteen of "
                    "them here: the processor board, itself, two power "
                    "supplies, the network card, the boot module, two "
                    "riser boards, the drive board and six fans. This is "
                    "how a server made of separate parts knows what it "
                    "has been built from today."
                ),
                plain=(
                    "iDRAC10 identifies the fitted modules. Each one "
                    "carries a small identity memory (a FRU record: field "
                    "replaceable unit) that can be read over low-speed "
                    "management buses on standby power, without "
                    "energizing the part. The count goes from 0 to 15: "
                    "the HPM, the DC-SCM, two supplies, the OCP NIC, the "
                    "BOSS module, two risers, the drive backplane and six "
                    "fans. Host watts are still zero. Reading everything "
                    "before power-on is this twin's illustration; Dell "
                    "does not publish the exact order."
                ),
                standard=(
                    "iDRAC10 walks the sideband buses and identifies "
                    "every module. Each replaceable part carries a FRU "
                    "(field replaceable unit) record, a small memory "
                    "holding its identity, readable over I2C-class "
                    "management buses on standby power. The count goes "
                    "from 0 to 15: the HPM, the DC-SCM itself, two "
                    "supplies, the OCP NIC, the BOSS module, two risers, "
                    "the drive backplane and six fans. In a server built "
                    "from modules this step is how the controller learns "
                    "what it is managing, and it is what lets it refuse a "
                    "build that will not work, such as fans too small for "
                    "the processors. Host watts remain zero. That the "
                    "whole inventory completes before power-on is "
                    "illustrative; Dell does not publish the order."
                ),
                technical=(
                    "FRU and sensor inventory over the standby sidebands: "
                    "modulesIdentified 0 to 15 (HPM, DC-SCM, 2 PSU, OCP "
                    "NIC, BOSS, 2 risers, backplane, 6 fans). hostWatts "
                    "0. Completing inventory before main rails is "
                    "illustrative."
                ),
                expert="FRU inventory on standby: 15 modules. Host 0 W. Order illustrative.",
            ),
            active_regions=[
                *SCM, *PSUS, "hpm-stem", "ocp-nic", "boss", *RISERS,
                "drive-bay", *FANS,
            ],
            scm=20,
            verified=True,
            modules_identified=MODULE_COUNT,
            fan_percent=0,
            elapsed_seconds=86,
        ),
        _state(
            step=5,
            phase="poweron",
            label="Main rails up: the HPM is energized",
            description=L(
                novice=(
                    "Someone presses the power button, or sends the same "
                    "request over the network. The request goes to the "
                    "management card, which tells the power supplies to "
                    "switch on their large output. For the first time the "
                    "big board has power. Its voltage regulators come up "
                    "in a set order, the six fans start, and the two "
                    "processors are released to begin work. The power "
                    "drawn jumps from about 20 watts to a few hundred "
                    "(illustrative figures). The first software the "
                    "processors run is the copy that was checked two "
                    "steps ago."
                ),
                plain=(
                    "A power-on request arrives, from the button or over "
                    "the network, and iDRAC10 acts on it. The supplies' "
                    "main 12 V output turns on, the HPM's voltage "
                    "regulators sequence up, the fans start, and the two "
                    "processors come out of reset. Host watts go from 0 "
                    "to about 180 and the peripherals to about 60 "
                    "(illustrative). The firmware the processors fetch "
                    "first is the image verified earlier."
                ),
                standard=(
                    "A power-on request reaches iDRAC10, from the front "
                    "button or over Redfish, and the DC-SCM asserts power "
                    "enable across the DC-SCI. The supplies' main 12 V "
                    "output comes up, the HPM's own sequencing logic "
                    "brings its voltage regulators up in order, the fan "
                    "wall starts, and the processors are released from "
                    "reset. This is the first step on which host watts "
                    "are nonzero: about 180 W, with about 60 W of "
                    "peripherals (illustrative). The division of labour "
                    "is the DC-MHS one: the module decides, the board "
                    "sequences its own rails. Because firmwareVerified "
                    "was already true, unverifiedHostWatts stays zero."
                ),
                technical=(
                    "Power enable asserted from the DC-SCM over DC-SCI; "
                    "PSU main 12 V up; HPM sequences its VRs; fans start; "
                    "CPUs out of reset. hostWatts 0 to ~180, "
                    "peripheralWatts ~60 (illustrative). "
                    "unverifiedHostWatts 0."
                ),
                expert="Power enable over DC-SCI, main 12 V, VRs sequence, CPUs out of reset. ~260 W.",
            ),
            active_regions=[*PSUS, *SCM, "hpm-stem", *CPUS, *FANS],
            scm=20,
            host=180,
            peripheral=60,
            verified=True,
            modules_identified=MODULE_COUNT,
            fan_percent=40,
            elapsed_seconds=POWERON_AT,
        ),
        _state(
            step=6,
            phase="post",
            label="DDR5 memory training",
            description=L(
                novice=(
                    "The processors' first big job is to tune the memory. "
                    "Memory modules exchange signals with the processor "
                    "billions of times a second, and at that speed the "
                    "exact timing differs for every slot, every module "
                    "and every wire. So the server sends test patterns to "
                    "each module and adjusts the timing until they come "
                    "back clean. With 32 slots this is the longest wait "
                    "in the whole start-up, a couple of minutes here (an "
                    "illustrative figure, and more with more memory). "
                    "Nothing has gone wrong when a server sits on a blank "
                    "screen at this point. The playback dwells here on "
                    "purpose."
                ),
                plain=(
                    "POST (power-on self-test) begins with memory "
                    "training. Each of the 32 DDR5 slots has to be "
                    "calibrated: the firmware sends test patterns and "
                    "adjusts signal timing and voltage per module until "
                    "reads and writes are clean at up to 6,400 MT/s. It "
                    "is the longest stage of a server boot, about two "
                    "minutes here (illustrative; it grows with capacity). "
                    "Fans rise as the processors work. The management "
                    "card watches from its side of the connector."
                ),
                standard=(
                    "POST (power-on self-test) starts with DDR5 memory "
                    "training, the longest stage in the trace, as it was "
                    "in the R760 twin. Each Xeon 6 has eight memory "
                    "channels and the server has 32 slots; for every "
                    "module the firmware sweeps timing and voltage "
                    "settings and keeps the ones that read back clean at "
                    "speed, up to 6,400 MT/s. It takes about two minutes "
                    "here (illustrative) and scales with the amount "
                    "fitted. Modularity does not shorten it: the "
                    "processors and memory are one module, and training "
                    "is physics between a socket and its DIMMs. Host "
                    "draw rises to about 420 W and fans to 55% "
                    "(illustrative). iDRAC10 follows progress over the "
                    "DC-SCI."
                ),
                technical=(
                    "DDR5 training across 16 channels, 32 slots, up to "
                    "6,400 MT/s: per-DIMM timing and Vref sweeps. Max "
                    "cycleCost; ~120 s (illustrative, scales with "
                    "capacity). hostWatts ~420, fans 55%. iDRAC10 "
                    "monitors POST over the DC-SCI."
                ),
                expert="DDR5 training, 32 slots, ~120 s (illustrative). Longest stage. ~420 W host.",
            ),
            active_regions=[*PSUS, *SCM, "hpm-stem", *CPUS, *DIMMS, *FANS],
            scm=20,
            host=420,
            peripheral=110,
            verified=True,
            modules_identified=MODULE_COUNT,
            fan_percent=55,
            elapsed_seconds=trained,
            cycle_cost=training_cost,
        ),
        _state(
            step=7,
            phase="post",
            label="PCIe enumeration across the M-XIO risers",
            description=L(
                novice=(
                    "With memory working, the processors go looking for "
                    "everything attached to them: the network card, the "
                    "boot module, cards in the riser slots, and the "
                    "drives at the front. Each one answers and is given "
                    "an address. The cables and connectors these signals "
                    "travel over follow the same published standards as "
                    "the management card's connector, which is why a "
                    "riser is a part that can be swapped for a different "
                    "one. The management card already knew these parts "
                    "were fitted. Now the main computer knows too."
                ),
                plain=(
                    "The firmware enumerates PCIe: it walks every link "
                    "from the processors and assigns addresses to what it "
                    "finds. The risers reach the HPM over M-XIO, DC-MHS's "
                    "standard connector for PCIe peripherals; the OCP "
                    "NIC, the BOSS module and the NVMe drives at the "
                    "front answer too. iDRAC10 identified these parts on "
                    "standby power; now the host sees them as devices. "
                    "Peripheral draw rises to about 160 W (illustrative) "
                    "as drives and cards come up."
                ),
                standard=(
                    "The firmware enumerates PCIe. Every link from the "
                    "two processors is trained and every device behind it "
                    "given an address: cards on the risers, which reach "
                    "the HPM over M-XIO connectors; the OCP NIC; the "
                    "BOSS-N1 module; and the NVMe drives on the front "
                    "backplane. Two views of the machine now agree. "
                    "iDRAC10 identified these modules on the sidebands "
                    "before power-on, by what they said they were; the "
                    "host now finds them in-band, by what answers on the "
                    "bus. Peripheral draw rises to about 160 W as drives "
                    "and cards come out of reset, and the processors ease "
                    "to about 380 W (illustrative)."
                ),
                technical=(
                    "PCIe link training and enumeration: M-XIO risers, "
                    "OCP NIC 3.0, BOSS-N1, NVMe backplane. In-band device "
                    "tree now matches the sideband inventory. "
                    "peripheralWatts ~160, hostWatts ~380 (illustrative)."
                ),
                expert="PCIe enumeration over M-XIO, OCP, BOSS, backplane. ~560 W total.",
            ),
            active_regions=[
                *PSUS, *SCM, "hpm-stem", *CPUS, *RISERS, "ocp-nic", "boss",
                "drive-bay", *FANS,
            ],
            scm=20,
            host=380,
            peripheral=160,
            verified=True,
            modules_identified=MODULE_COUNT,
            fan_percent=50,
            elapsed_seconds=trained + 24,
        ),
        _state(
            step=8,
            phase="boot",
            label="UEFI boots from the BOSS-N1 mirror",
            description=L(
                novice=(
                    "The startup software has finished its checks. Its "
                    "last job is to find the operating system and hand "
                    "over to it. The operating system lives on a small "
                    "module at the back holding two solid-state drives "
                    "that keep identical copies, so that if one fails the "
                    "server still starts. Keeping it there leaves every "
                    "drive slot at the front free for data. The handover "
                    "is itself checked: the startup software will only "
                    "start an operating system loader that carries a "
                    "trusted signature."
                ),
                plain=(
                    "POST is done. UEFI, the firmware's boot stage, loads "
                    "the operating system's bootloader from the BOSS-N1 "
                    "module: two M.2 NVMe drives in a hardware mirror, "
                    "separate from the front data drives. With Secure "
                    "Boot on, the loader's signature is checked before it "
                    "runs, continuing the chain that began on the "
                    "management card. Draw is about 640 W in total "
                    "(illustrative)."
                ),
                standard=(
                    "POST completes and UEFI (the Unified Extensible "
                    "Firmware Interface, the firmware's boot environment) "
                    "loads the bootloader from the BOSS-N1 mirror: two "
                    "M.2 NVMe drives in hardware RAID 1 on a DC-MHS card, "
                    "kept apart from the data drives at the front. With "
                    "Secure Boot enabled the loader is signature-checked "
                    "before it runs, so the chain that started in the "
                    "DC-SCM's root of trust now runs through verified "
                    "firmware to a verified loader. Host draw is about "
                    "450 W and peripherals about 170 W (illustrative)."
                ),
                technical=(
                    "UEFI boot from BOSS-N1 (2x M.2 NVMe, hardware "
                    "RAID 1, DC-MHS card). Secure Boot extends the chain "
                    "from the DC-SCM RoT through the verified BIOS to the "
                    "loader. hostWatts ~450, peripheralWatts ~170 "
                    "(illustrative)."
                ),
                expert="UEFI boot from BOSS-N1 RAID 1, Secure Boot. ~640 W.",
            ),
            active_regions=[
                *PSUS, *SCM, "hpm-stem", *CPUS, *DIMMS, "boss", *FANS,
            ],
            scm=20,
            host=450,
            peripheral=170,
            verified=True,
            modules_identified=MODULE_COUNT,
            fan_percent=50,
            elapsed_seconds=trained + 50,
        ),
        _state(
            step=9,
            phase="os",
            label="Operating system up; iDRAC10 keeps watching",
            description=L(
                novice=(
                    "The operating system is running and the server is "
                    "doing its job, about five minutes after the cords "
                    "went in (an illustrative figure). Everything is lit. "
                    "The management card is still running too, on its own "
                    "power, as it has been since the second step. It "
                    "reads temperatures, sets fan speeds and answers its "
                    "own network port. If the main computer crashed or "
                    "was shut down, the card would carry on and could "
                    "start it again. Look at the counters one last time. "
                    "Fifteen parts identified, and at no point did the "
                    "big board draw power before its startup software "
                    "had been checked."
                ),
                plain=(
                    "The operating system is up, about five minutes "
                    "after AC (illustrative). The whole machine is lit, "
                    "settled at about 520 W for a mid-size build under "
                    "light load. iDRAC10 runs on, on standby power: "
                    "reading sensors, steering the fans, serving its web "
                    "console and Redfish API on its own port. It stays "
                    "up when the host goes down. Final counters: 15 "
                    "modules identified, firmware verified, and zero "
                    "watts ever drawn by an unverified host."
                ),
                standard=(
                    "The operating system is running, about five minutes "
                    "after AC in this illustrative timeline, most of it "
                    "the management boot and memory training. The whole "
                    "machine is lit and settled near 520 W for a mid-size "
                    "build under light load (illustrative). iDRAC10 "
                    "carries on as it has since the second step, on the "
                    "standby rail: reading sensors, closing the fan loop, "
                    "serving its console and Redfish API on its own port, "
                    "and able to power the host down and up again without "
                    "going down itself. The counters hold the argument: "
                    "15 modules identified, firmware verified before the "
                    "first host watt, and unverifiedHostWatts zero on "
                    "every step. The same HPM and the same DC-SCM also "
                    "build the front-I/O version of this server, with "
                    "the cards moved to the cold aisle. With management on "
                    "a card behind a standard connector, that becomes a "
                    "question of where the modules go."
                ),
                technical=(
                    "OS up at ~t+300 s (illustrative); ~520 W light load. "
                    "iDRAC10 continues on standby: sensors, fan control, "
                    "Redfish, host power control. Final: "
                    "modulesIdentified 15, firmwareVerified true, "
                    "unverifiedHostWatts 0 on every step. Same HPM and "
                    "DC-SCM serve rear- and front-I/O builds."
                ),
                expert="OS up, ~520 W. iDRAC10 on standby. 15 modules, verified, 0 unverified watts.",
            ),
            active_regions=everything,
            scm=20,
            host=340,
            peripheral=160,
            verified=True,
            modules_identified=MODULE_COUNT,
            fan_percent=35,
            elapsed_seconds=trained + 88,
        ),
    ]
