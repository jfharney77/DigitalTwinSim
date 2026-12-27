"""Pure power-on sequence engine for the PowerEdge R760.

``simulate()`` returns the deterministic trace of what happens inside the
server from the moment the AC cords are connected until the operating system
is running. Same purity rule as the GPU app's engine: no FastAPI, no IO, no
timers — the frontend owns the playback clock, and each ``PowerOnState`` is
plain data the renderer consumes. ``cycle_cost`` is how long the UI dwells
on a step, and it is **derived from the step's own duration** (see
``_dwell_ticks``) rather than hand-set, so playback can never linger longer
on a short stage than on a long one — a reader watching Run and reading the
"this step takes" counter sees one story, not two.

``elapsed_seconds`` is stamped at the END of each step, so a step's duration
is its stamp minus the previous step's (memory training: t+70 → t+180, the
largest gap in the trace — pinned in ``tests/test_engine.py``).

Timing (``elapsed_seconds``) and power draw are illustrative but plausible
for a dual-socket 2U machine; per the project's scope guardrails, favor a
correct mental model over measured numbers.
"""

from __future__ import annotations

from .leveling import L
from .models import PowerOnState

INTRO = L(
    novice=(
        "A server does not simply switch on. When you plug it in, a small "
        "helper computer inside it (Dell calls it iDRAC) wakes up first, while "
        "the server itself stays off. Only after that helper has looked the "
        "machine over can the main server power up, test itself, get its "
        "memory ready, find the devices plugged into it, and start its "
        "operating system. Play the trace and watch each stage light up the "
        "hardware it runs on."
    ),
    plain=(
        "From wall power to a running operating system: a rack server never "
        "goes straight from cold to booting. Standby power wakes a small "
        "management computer (iDRAC) first. Only then can the main server, "
        "the host, power on, run its self-test (POST), tune its memory, "
        "discover its PCIe devices, and hand off to an operating system. Play "
        "the trace and watch each stage light up the hardware it runs on."
    ),
    standard=(
        "From AC to a running OS: a 2U server never goes straight from cold "
        "to booting — standby power wakes a small management computer (iDRAC) "
        "first, and only then can the host power on, train its memory, "
        "enumerate PCIe, and hand off to an OS. Play the trace and watch each "
        "stage light up the hardware it runs on."
    ),
    technical=(
        "AC to a running OS. Standby brings up iDRAC before the host can "
        "power on; the host then sequences rails, runs POST (memory training, "
        "PCIe enumeration, storage init), and hands off to the OS. Play the "
        "trace to see which hardware each stage touches."
    ),
    expert=(
        "AC to OS: standby, iDRAC, host rails, POST (DDR5 training, PCIe "
        "enumeration, storage init), boot hand-off. Each step lights the "
        "hardware it touches."
    ),
)

_FANS = [f"fan-{i}" for i in range(6)]
_DIMMS = ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"]


# Dwell ticks by step duration, in seconds. Weakly increasing, so the UI can
# never linger longer on a short stage than on a long one; the top band is
# reserved for memory training, the one stage that runs into the minutes.
_DWELL_BANDS = ((5, 1), (18, 2), (45, 3), (75, 4), (100, 5))
_MAX_DWELL = 6


def _dwell_ticks(seconds: int) -> int:
    """How many playback ticks a step of this length holds the screen."""
    for limit, ticks in _DWELL_BANDS:
        if seconds <= limit:
            return ticks
    return _MAX_DWELL


COLD_BOOT = "cold-boot"
WARM_REBOOT = "warm-reboot"
DIMM_SWAP = "reboot-after-dimm-swap"


def simulate(scenario: str | None = None) -> list[PowerOnState]:
    """The R760's journey from AC plug-in to a running OS, as pure data.

    ``scenario`` selects a restart path instead (``WARM_REBOOT`` or
    ``DIMM_SWAP``); ``None`` or ``COLD_BOOT`` is the cold power-on.

    ``cycle_cost`` is filled in here from each step's duration, so dwell and
    the on-screen clock agree by construction."""
    if scenario is None or scenario == COLD_BOOT:
        states = _states()
    elif scenario == WARM_REBOOT:
        states = _warm_states()
    elif scenario == DIMM_SWAP:
        states = _dimm_swap_states()
    else:
        raise ValueError(f"unknown scenario {scenario!r}")
    previous = 0
    out: list[PowerOnState] = []
    for state in states:
        ticks = _dwell_ticks(state.elapsed_seconds - previous)
        previous = state.elapsed_seconds
        out.append(state.model_copy(update={"cycle_cost": ticks}))
    return out


def _states() -> list[PowerOnState]:
    """The steps themselves; ``cycle_cost`` is derived by ``simulate()``."""
    return [
        PowerOnState(
            step=0,
            phase="off",
            label="AC connected",
            description=L(
                novice=(
                    "Both power cords are plugged in. To all appearances nothing "
                    "happens — the fans are still, the lights are off, and the "
                    "machine draws no measurable power. But the power supplies have "
                    "noticed that there is voltage at the wall, and they are about "
                    "to wake the one part of this server that never really sleeps."
                ),
                plain=(
                    "Both power cords are connected. Nothing appears to happen — "
                    "fans still, LEDs dark, no measurable draw. But the power "
                    "supplies have detected line voltage and are about to wake the "
                    "one subsystem that never truly sleeps."
                ),
                standard=(
                    "Both power cords are plugged in. Nothing appears to happen "
                    "— fans are still, LEDs dark, zero measurable draw. But the "
                    "power supplies have detected line voltage and are about to "
                    "wake the one subsystem that never really sleeps."
                ),
                technical=(
                    "AC present at both PSUs. No fans, no LEDs, negligible draw — "
                    "but line voltage is detected and the management domain is "
                    "about to come up."
                ),
                expert=(
                    "AC present. Zero apparent activity; PSUs detect line voltage "
                    "and the management domain wakes."
                ),
            ),
            active_regions=[],
            power_watts=0,
            fan_percent=0,
            elapsed_seconds=0,
        ),
        PowerOnState(
            step=1,
            phase="standby",
            label="Standby rail up",
            description=L(
                novice=(
                    "Each power supply brings up a small trickle of standby power — "
                    "a few watts, routed through a distribution board. The main "
                    "power that feeds the processors and drives stays off. This "
                    "trickle is the reason a plugged-in server is never truly "
                    "switched off: it powers the management computer, the power "
                    "button circuit, and the ability to be woken over the network."
                ),
                plain=(
                    "Each PSU brings up a small 12 V standby rail — a trickle feed "
                    "of a few watts, routed through the power distribution board. "
                    "The main rails that feed CPUs and drives stay off. This "
                    "standby rail is why a plugged-in server is never truly off: it "
                    "powers the management controller, the power button circuit, "
                    "and wake-on-LAN."
                ),
                standard=(
                    "Each PSU brings up a small 12 V standby rail — a trickle "
                    "feed, a few watts, routed through the power distribution "
                    "board. The main rails that feed CPUs and drives stay off. "
                    "This standby rail is why a plugged-in server is never "
                    "truly off: it powers the management controller, the power "
                    "button circuit, and wake-on-LAN."
                ),
                technical=(
                    "PSUs bring up the 12 V standby rail through the PDB — a few "
                    "watts. Main rails remain down. Standby is what makes a "
                    "plugged-in server never genuinely off: it feeds the BMC, the "
                    "power button circuit, and wake-on-LAN."
                ),
                expert=(
                    "12 V standby up through the PDB, main rails down. Standby "
                    "feeds BMC, power button circuit, WOL."
                ),
            ),
            active_regions=["psu1", "psu2", "pdb"],
            power_watts=15,
            fan_percent=0,
            elapsed_seconds=2,
        ),
        PowerOnState(
            step=2,
            phase="bmc",
            label="iDRAC boots",
            description=L(
                novice=(
                    "That standby power wakes the management controller — a small "
                    "always-on computer with its own storage, its own operating "
                    "system, and its own network port, sitting inside the server. "
                    "It starts up in under a minute. The server itself is still "
                    "'off', and yet you can already log into that controller's web "
                    "console over the network from anywhere."
                ),
                plain=(
                    "The standby rail wakes iDRAC9, the baseboard management "
                    "controller — a small always-on ARM computer with its own flash "
                    "storage, operating system, and network port. It boots its "
                    "embedded Linux in under a minute. The host server is still "
                    "'off', yet you can already log into iDRAC's web console over "
                    "the network."
                ),
                standard=(
                    "The standby rail wakes iDRAC9 (integrated Dell Remote "
                    "Access Controller), the baseboard management controller — "
                    "a small always-on ARM computer with its own flash storage, "
                    "operating system, and network port. It boots its embedded "
                    "Linux in under a minute. The host server is still 'off', "
                    "yet you can already log into iDRAC's web console over the "
                    "network."
                ),
                technical=(
                    "Standby wakes iDRAC9 — an always-on ARM SoC with dedicated "
                    "flash, OS, and NIC. Embedded Linux up in under a minute. The "
                    "host remains powered off while its management console is "
                    "already network-reachable."
                ),
                expert=(
                    "iDRAC9 up on standby: dedicated SoC, flash, OS, NIC. Console "
                    "reachable with the host still off."
                ),
            ),
            active_regions=["idrac"],
            power_watts=20,
            fan_percent=0,
            elapsed_seconds=10,
        ),
        PowerOnState(
            step=3,
            phase="bmc",
            label="Hardware inventory",
            description=L(
                novice=(
                    "Before the server ever powers on, the management controller "
                    "walks the whole chassis over low-speed side channels that work "
                    "without the main processors: it reads every memory module's "
                    "serial number, asks the drive backplane what is installed, "
                    "checks both power supplies' capacity and firmware, and maps "
                    "the temperature sensors it will later use to drive the fans."
                ),
                plain=(
                    "Before the host ever powers on, iDRAC walks the chassis over "
                    "sideband buses — I2C and PMBus, low-speed management links "
                    "that work without the CPUs. It reads every DIMM's serial "
                    "number, queries the drive backplane, checks both PSUs' "
                    "capacity and firmware, and maps the thermal sensors it will "
                    "later use to drive the fans."
                ),
                standard=(
                    "Before the host ever powers on, iDRAC walks the chassis "
                    "over sideband buses (I2C and PMBus — low-speed management "
                    "links that work without the CPUs): it reads every DIMM's "
                    "serial number, queries the drive backplane, checks both "
                    "PSUs' capacity and firmware, and maps the thermal sensors "
                    "it will later use to drive the fans."
                ),
                technical=(
                    "Pre-power inventory over sideband — I2C/I3C and PMBus, functional "
                    "with the CPUs down. Per-DIMM serials, backplane enumeration, "
                    "PSU capacity and firmware, and the thermal sensor map that "
                    "will drive fan control."
                ),
                expert=(
                    "Sideband inventory pre-power (I2C/I3C, PMBus): DIMM serials, "
                    "backplane, PSU capacity/firmware, thermal sensor map."
                ),
            ),
            active_regions=["idrac", "board", "backplane", "psu1", "psu2"],
            power_watts=22,
            fan_percent=0,
            elapsed_seconds=45,
        ),
        PowerOnState(
            step=4,
            phase="poweron",
            label="Power on · main rails",
            description=L(
                novice=(
                    "The power button is pressed — or an administrator clicks Power "
                    "On in the management console from anywhere in the world, "
                    "because the physical button is just another input to that "
                    "controller. The controller tells the power supplies to enable "
                    "their main output, and the distribution board sequences "
                    "current out to the system board, the drive backplane, the "
                    "fans, and the expansion slots."
                ),
                plain=(
                    "The power button is pressed — or an admin clicks Power On in "
                    "iDRAC from anywhere in the world; the button is just another "
                    "input to the management controller. iDRAC signals the PSUs to "
                    "enable their main 12 V output, and the power distribution "
                    "board sequences current to the system board, backplane, fans, "
                    "and risers."
                ),
                standard=(
                    "The power button is pressed — or an admin clicks Power On "
                    "in iDRAC from anywhere in the world; the button is just "
                    "another input to the management controller. iDRAC signals "
                    "the PSUs to enable their main 12 V output, and the power "
                    "distribution board sequences current out to the system "
                    "board, backplane, fans, and risers."
                ),
                technical=(
                    "Power-on asserted, whether by front-panel button or remotely "
                    "through iDRAC — the button is one input among several to the "
                    "BMC. PSUs enable main 12 V; the PDB sequences to system board, "
                    "backplane, fans, and risers."
                ),
                expert=(
                    "Power-on asserted (panel or BMC-remote). Main 12 V enabled; "
                    "PDB sequences board, backplane, fans, risers."
                ),
            ),
            active_regions=["pdb", "psu1", "psu2"],
            power_watts=80,
            fan_percent=10,
            elapsed_seconds=60,
        ),
        PowerOnState(
            step=5,
            phase="poweron",
            label="Fans to full — the jet-engine moment",
            description=L(
                novice=(
                    "All six fans slam to full speed — the roar every data-centre "
                    "technician knows. It is deliberate. Until the firmware has "
                    "actually read the temperature sensors, the only safe "
                    "assumption is maximum airflow. A few seconds later, once the "
                    "management controller's thermal control takes over, the speeds "
                    "drop to whatever the readings actually justify."
                ),
                plain=(
                    "Every fan jumps to full speed — the roar anyone who has stood "
                    "in a data centre will recognise. It is intentional. Until the "
                    "firmware has actually read the thermal sensors, maximum "
                    "airflow is the only safe assumption to make. A few seconds "
                    "later iDRAC's thermal management takes over and the speeds "
                    "fall back to whatever the sensor readings genuinely justify."
                ),
                standard=(
                    "All six fans slam to 100% — the roar every datacenter tech "
                    "knows. It is deliberate: until the firmware has read the "
                    "thermal sensors, the safe assumption is maximum airflow. "
                    "Once iDRAC's thermal management takes over a few seconds "
                    "later, speeds drop to whatever the sensors actually "
                    "justify."
                ),
                technical=(
                    "Fans to 100% by design — with no validated sensor data yet, "
                    "maximum airflow is the only safe default. iDRAC's thermal loop "
                    "assumes control within seconds and speeds fall to the "
                    "sensor-justified level."
                ),
                expert=(
                    "Fans to 100% — safe default absent validated sensor data. "
                    "Thermal loop assumes control within seconds."
                ),
            ),
            active_regions=_FANS,
            power_watts=300,
            fan_percent=100,
            elapsed_seconds=63,
        ),
        PowerOnState(
            step=6,
            phase="poweron",
            label="CPU power sequencing",
            description=L(
                novice=(
                    "Voltage regulators on the board bring the processor supplies "
                    "up in a strict order — core, cache, and input/output each "
                    "settling within tight limits before the next may rise. A "
                    "modern server processor can draw over 300 watts at less than "
                    "one volt, which means hundreds of amps. Getting this order "
                    "wrong destroys silicon, so dedicated hardware logic enforces "
                    "it rather than software."
                ),
                plain=(
                    "Voltage regulators on the system board step the CPU supplies "
                    "up in strict order — core, cache, and I/O rails each within "
                    "tight tolerances before the next may rise. A modern Xeon can "
                    "draw over 300 W at under one volt, meaning hundreds of amps; "
                    "getting this wrong kills silicon, so dedicated sequencing "
                    "logic, not software, enforces it on both sockets."
                ),
                standard=(
                    "Voltage regulators on the system board step the CPU "
                    "supplies up in strict order — core, cache, and I/O rails "
                    "each within tight tolerances before the next may rise. A "
                    "modern Xeon can draw over 300 W at under one volt, i.e. "
                    "hundreds of amps; getting this wrong kills silicon, so "
                    "dedicated sequencing logic, not software, enforces it on "
                    "both sockets."
                ),
                technical=(
                    "VRs sequence the CPU rails in fixed order — core, cache, I/O — "
                    "each settling within tolerance before the next. >300 W at "
                    "sub-1 V is hundreds of amps, and mis-sequencing is "
                    "destructive, so dedicated hardware logic enforces the order on "
                    "both sockets rather than firmware."
                ),
                expert=(
                    "VR sequencing: core, cache, I/O in order, per-rail tolerance "
                    "gated. >300 W at sub-1 V; hardware-enforced because "
                    "mis-sequencing is destructive."
                ),
            ),
            active_regions=["cpu1", "cpu2", "board"],
            power_watts=180,
            fan_percent=60,
            elapsed_seconds=66,
        ),
        PowerOnState(
            step=7,
            phase="post",
            label="CPUs out of reset · UEFI starts",
            description=L(
                novice=(
                    "The processors are allowed to start running. The first thing "
                    "they run is a small start-up program stored on a chip on the "
                    "main board. This start-up software is called UEFI, and its "
                    "job is to get the hardware ready before any operating system "
                    "exists. It begins by checking the machine piece by piece. "
                    "Engineers call that check POST, short for power-on self-test, "
                    "which is the name of this phase. The server's main memory is "
                    "not usable yet, so preparing it is the next job."
                ),
                plain=(
                    "Reset is released and CPU 1 fetches its first instructions "
                    "from a SPI flash chip on the system board — the UEFI firmware, "
                    "successor to the classic BIOS. POST, the Power-On Self-Test, "
                    "begins. There is no usable RAM yet, so the firmware runs with "
                    "the CPU's own cache configured as temporary memory: "
                    "cache-as-RAM."
                ),
                standard=(
                    "Reset is released and CPU 1 fetches its first instructions "
                    "from a SPI flash chip on the system board — the UEFI "
                    "firmware (successor to the classic BIOS; Dell's is built "
                    "on it). POST, the Power-On Self-Test, begins. There is no "
                    "usable RAM yet, so the firmware runs with the CPU's own "
                    "cache configured as temporary memory ('cache-as-RAM')."
                ),
                technical=(
                    "Reset deasserted; CPU 1 fetches from SPI flash into UEFI. POST "
                    "begins with no initialized DRAM, so the firmware executes in "
                    "cache-as-RAM until the memory controllers are trained."
                ),
                expert=(
                    "Reset deasserted, CPU 1 fetches UEFI from SPI. POST runs "
                    "cache-as-RAM pending DRAM init."
                ),
            ),
            active_regions=["cpu1", "cpu2", "board"],
            power_watts=220,
            fan_percent=55,
            elapsed_seconds=70,
        ),
        PowerOnState(
            step=8,
            phase="post",
            label="DDR5 memory training",
            description=L(
                novice=(
                    "The longest part of the start-up. Each processor's memory "
                    "controller tunes every memory module: it sweeps the signal "
                    "timing and voltage on each electrical lane to find settings "
                    "that work reliably at these very high speeds. The margins are "
                    "far too fine to fix in advance, so the machine measures them "
                    "itself. On the mid-range machine these numbers describe, that "
                    "takes the ~110 seconds on the counter; a server with all 32 "
                    "memory slots filled can sit here for minutes on its first "
                    "start, apparently doing nothing at all. The results are "
                    "saved, so later starts are much quicker."
                ),
                plain=(
                    "The longest POST stage. Each CPU's memory controller trains "
                    "every DIMM: sweeping signal timing and voltage per lane to "
                    "find reliable settings at 4800–5600 MT/s, because at those "
                    "speeds the margins are too fine to hardcode. The ~110 s on "
                    "the counter is the mid-range fill these numbers describe; a "
                    "fully loaded 32-DIMM machine can sit here for minutes on "
                    "first boot, apparently doing nothing. Results are cached, so "
                    "later boots are much faster."
                ),
                standard=(
                    "The longest POST stage. Each CPU's memory controller "
                    "'trains' every DIMM: it sweeps signal timing and voltage "
                    "per lane to find reliable settings at 4800–5600 MT/s — "
                    "at those speeds the margins are too fine to hardcode. The "
                    "~110 s on the counter is the mid-range fill these numbers "
                    "describe; a fully loaded 32-DIMM machine can sit here for "
                    "minutes on first boot, apparently doing nothing. Results "
                    "are cached, so later boots are much faster."
                ),
                technical=(
                    "Max-dwell stage. Per-DIMM training: the memory controllers "
                    "sweep timing and voltage per lane to find reliable operating "
                    "points at 4800–5600 MT/s, since margins at those rates are "
                    "board- and part-specific and cannot be hardcoded. ~110 s at "
                    "the mid-range fill on the counter; a 32-DIMM configuration "
                    "can take minutes on a cold first boot. Results are cached "
                    "for subsequent boots."
                ),
                expert=(
                    "Max dwell: per-lane DDR5 timing/voltage sweep at 4800–5600 "
                    "MT/s. Margins are board-specific, not hardcodable. ~110 s at "
                    "the mid-range fill shown, minutes at 32 DIMMs; cached "
                    "thereafter."
                ),
            ),
            active_regions=_DIMMS + ["cpu1", "cpu2"],
            power_watts=260,
            fan_percent=50,
            elapsed_seconds=180,
        ),
        PowerOnState(
            step=9,
            phase="post",
            label="PCIe enumeration",
            description=L(
                novice=(
                    "The start-up software now finds out what is plugged in. It "
                    "checks every connector on the server's expansion bus, called "
                    "PCIe, and makes a list: the add-in cards, the network card, "
                    "the controller that runs the drives, and the small module the "
                    "server starts from. Making that list is what 'enumeration' "
                    "means. Each device gets its own address so the processors can "
                    "reach it. The operating system will be handed this finished "
                    "list later, so it does not have to search again."
                ),
                plain=(
                    "The firmware walks the PCIe fabric (Gen4 and Gen5 links) and discovers every "
                    "device: cards on the risers, the OCP 3.0 network mezzanine, "
                    "the PERC RAID controller by the backplane, and the BOSS-N1 "
                    "boot module. Each is assigned memory windows and interrupts — "
                    "the address map the OS will inherit."
                ),
                standard=(
                    "The firmware walks the PCIe fabric (Gen4 and Gen5 links) and discovers "
                    "every device: cards on the risers, the OCP 3.0 network "
                    "mezzanine, the PERC RAID controller by the backplane, and "
                    "the BOSS-N1 boot module. Each device is assigned memory "
                    "windows and interrupts — the address map the OS will "
                    "inherit."
                ),
                technical=(
                    "PCIe (Gen4/Gen5) enumeration across risers, the OCP 3.0 mezzanine, "
                    "the PERC controller, and the BOSS-N1 module. BAR allocation "
                    "and interrupt assignment produce the address map the OS "
                    "inherits wholesale."
                ),
                expert=(
                    "PCIe Gen4/5 enumeration: risers, OCP 3.0 NIC, PERC, BOSS-N1. BAR "
                    "and interrupt allocation; the OS inherits the map."
                ),
            ),
            active_regions=["riser1", "riser2", "ocp", "perc", "boss"],
            power_watts=280,
            fan_percent=45,
            elapsed_seconds=195,
        ),
        PowerOnState(
            step=10,
            phase="post",
            label="Storage init · staggered spin-up",
            description=L(
                novice=(
                    "The storage controller runs its own firmware, checks its "
                    "battery-backed cache, and verifies its disk arrays. Any "
                    "spinning disks are started in staggered groups, because a disk "
                    "motor draws a large surge of current as it spins up and "
                    "twenty-four starting at once could exceed the very power "
                    "budget the supplies were sized for. Builds with only "
                    "solid-state drives clear this stage quickly."
                ),
                plain=(
                    "The PERC RAID controller runs its own firmware, checks its "
                    "battery-backed cache, and verifies its RAID volumes. Spinning "
                    "drives start in staggered groups — a motor draws a large "
                    "inrush current, and 24 disks starting at once could trip the "
                    "very power budget the PSUs were sized for. SSD-only builds "
                    "clear this quickly."
                ),
                standard=(
                    "The PERC (PowerEdge RAID Controller) runs its own "
                    "firmware, checks its battery-backed cache, and verifies "
                    "its RAID volumes. Spinning drives are started in staggered "
                    "groups — a motor draws a large inrush current, and 24 "
                    "disks starting at once could trip the very power budget "
                    "the PSUs were sized for. SSD-only builds clear this stage "
                    "quickly."
                ),
                technical=(
                    "PERC firmware init, battery-backed cache validation, RAID "
                    "volume verification. Rotational media spin up in staggered "
                    "groups because inrush across 24 spindles would exceed the PSU "
                    "budget. All-flash configurations pass through quickly."
                ),
                expert=(
                    "PERC init, BBU cache check, RAID verify. Staggered spin-up "
                    "bounds inrush against the PSU budget; all-flash skips it."
                ),
            ),
            active_regions=["perc", "backplane"],
            power_watts=340,
            fan_percent=45,
            elapsed_seconds=215,
        ),
        PowerOnState(
            step=11,
            phase="post",
            label="POST complete",
            description=L(
                novice=(
                    "The power-on self-test, POST, passes: the logo appears on the console with the "
                    "prompt to enter setup, and the management controller records "
                    "the milestone. The temperature picture is now fully known, so "
                    "the fans settle from their initial roar to a managed thirty "
                    "percent or so. Every component the operating system will use "
                    "has been found, tested, and mapped."
                ),
                plain=(
                    "The self-test passes. The Dell logo appears on the console "
                    "with the prompt to press F2 for setup, and iDRAC records the "
                    "milestone in its log. Because the temperature picture is now "
                    "completely known, the fans come down from their opening roar "
                    "to a managed thirty percent or so. Every component the "
                    "operating system is going to use has been found, tested, and "
                    "given an address."
                ),
                standard=(
                    "Self-test passes: the Dell logo is on the console with the "
                    "F2 System Setup prompt, and iDRAC logs the milestone. The "
                    "thermal picture is now fully known, so the fans settle to "
                    "a managed ~30%. Every component the OS will use has been "
                    "found, tested, and mapped."
                ),
                technical=(
                    "POST complete: console shows the setup prompt and iDRAC logs "
                    "the milestone. With the thermal picture resolved, fans settle "
                    "to ~30% under managed control. The full device inventory is "
                    "discovered, tested, and mapped."
                ),
                expert=(
                    "POST complete, milestone logged. Fans settle to ~30% under "
                    "thermal control. Inventory discovered, tested, mapped."
                ),
            ),
            active_regions=["board", "idrac"],
            power_watts=250,
            fan_percent=30,
            elapsed_seconds=225,
        ),
        PowerOnState(
            step=12,
            phase="boot",
            label="UEFI boot manager",
            description=L(
                novice=(
                    "The start-up software, UEFI, reads its configured boot order "
                    "(the list of places to look for an operating system) and hands control "
                    "to the boot device: a dedicated module holding two small "
                    "solid-state sticks mirrored in hardware. Booting from that "
                    "module keeps all twenty-four front drive bays free for actual "
                    "data, and either half of the mirror can fail without losing "
                    "the operating system."
                ),
                plain=(
                    "The firmware consults the boot order it was configured with "
                    "and passes control to the boot device — the BOSS-N1 module, "
                    "which holds two small M.2 solid-state drives mirrored by "
                    "hardware. Booting from there leaves all 24 front bays "
                    "available for actual data, and either half of the mirror can "
                    "die without taking the operating system with it."
                ),
                standard=(
                    "The firmware reads its boot order and hands control to "
                    "the boot device: the BOSS-N1 module and its two M.2 NVMe "
                    "sticks in a hardware RAID-1 mirror. Booting from BOSS "
                    "keeps all 24 front bays free for data, and either mirror "
                    "half can fail without losing the OS."
                ),
                technical=(
                    "UEFI boot manager resolves boot order to the BOSS-N1 module — "
                    "two M.2 NVMe devices in hardware RAID-1. Dedicating boot to "
                    "BOSS keeps all 24 front bays available for data and tolerates "
                    "single-device failure without OS loss."
                ),
                expert=(
                    "Boot manager hands off to BOSS-N1 (2× M.2 NVMe, HW RAID-1). "
                    "Front bays stay free for data; single-device tolerant."
                ),
            ),
            active_regions=["boss"],
            power_watts=245,
            fan_percent=28,
            elapsed_seconds=230,
        ),
        PowerOnState(
            step=13,
            phase="boot",
            label="Operating system loads",
            description=L(
                novice=(
                    "The operating system is copied from the mirrored boot module "
                    "into main memory and starts running. It takes over both "
                    "processors and all the memory that was tuned earlier. Then it "
                    "works through the list of devices the start-up software made "
                    "and switches each one on for real use: the drives show up as "
                    "disks, and the network card gets a connection. From here the "
                    "operating system runs the server, and the start-up software's "
                    "job is over."
                ),
                plain=(
                    "The bootloader loads the operating system or hypervisor kernel "
                    "from the mirrored boot module into main memory. The kernel "
                    "starts both processors and all the memory that was just "
                    "trained, then attaches drivers to the inventory the firmware "
                    "handed it: RAID volumes turn into disks the system can use, "
                    "the network card gets its interfaces, and any accelerators "
                    "find their drivers."
                ),
                standard=(
                    "The bootloader pulls the OS or hypervisor kernel off the "
                    "BOSS mirror into DRAM. The kernel brings up both sockets "
                    "and all trained memory, then binds drivers to the "
                    "inventory UEFI handed over — PERC volumes become block "
                    "devices, the OCP NIC gets its interfaces, any GPUs attach "
                    "to their drivers."
                ),
                technical=(
                    "Bootloader loads the OS or hypervisor kernel from the BOSS "
                    "mirror into DRAM. The kernel enumerates both sockets and the "
                    "trained memory map, then binds drivers against the "
                    "UEFI-supplied inventory: PERC volumes to block devices, OCP "
                    "NIC to interfaces, accelerators to their drivers."
                ),
                expert=(
                    "Kernel loaded from BOSS into DRAM; both sockets and trained "
                    "memory up. Drivers bound against the UEFI inventory."
                ),
            ),
            active_regions=["boss", "cpu1", "cpu2"] + _DIMMS,
            power_watts=310,
            fan_percent=32,
            elapsed_seconds=260,
        ),
        PowerOnState(
            step=14,
            phase="os",
            label="Steady state",
            description=L(
                novice=(
                    "The system is up and serving. A two-processor machine idles at "
                    "around 250 watts with fans near a quarter speed, both rising "
                    "with load under the management controller's thermal control. "
                    "That controller keeps watching from the side — sensors, logs, "
                    "remote console — exactly as it has since about ten seconds "
                    "after the cords went in. The management plane was running "
                    "before the server was, and it never stops."
                ),
                plain=(
                    "The operating system is up and serving traffic. A two-socket "
                    "R760 sits at roughly 250 W when idle with its fans around a "
                    "quarter speed, both figures rising with load under iDRAC's "
                    "thermal control. iDRAC carries on watching from the side — "
                    "sensors, logs, remote console — exactly as it has since about "
                    "ten seconds after the cords went in. The management plane "
                    "started before the server and does not stop when it does."
                ),
                standard=(
                    "The OS is up and serving. A dual-socket R760 idles around "
                    "250 W with fans near 25%, both climbing with load under "
                    "iDRAC's thermal control. iDRAC keeps watching out-of-band "
                    "— sensors, logs, remote console — exactly as it has since "
                    "ten seconds after the cords went in: the management plane "
                    "was running before the server, and it never stops."
                ),
                technical=(
                    "Steady state: OS serving, ~250 W idle at ~25% fan under iDRAC "
                    "thermal control, both scaling with load. Out-of-band "
                    "monitoring continues unchanged from ten seconds after AC — the "
                    "management plane preceded the host and outlives every host "
                    "power cycle."
                ),
                expert=(
                    "Steady: ~250 W idle, ~25% fan under BMC thermal control. "
                    "Out-of-band watch unchanged since AC — management precedes and "
                    "outlives the host."
                ),
            ),
            active_regions=["cpu1", "cpu2", "idrac"] + _FANS,
            power_watts=250,
            fan_percent=25,
            elapsed_seconds=290,
        ),
    ]


# --- restart paths (TI-103) --------------------------------------------------
#
# A restart's clock starts when the restart is asked for, so its last stamp is
# the time out of service. Every second below is an estimate. Hands-on time
# with the case open is not counted: the clock only runs while the machine
# itself is doing something (or having its cords pulled).

_CPUS = ["cpu1", "cpu2"]


def _step(
    step: int,
    phase: str,
    label: str,
    seconds: int,
    regions: list[str],
    watts: int,
    fans: int,
    description: str,
) -> PowerOnState:
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=regions,
        power_watts=watts,
        fan_percent=fans,
        elapsed_seconds=seconds,
    )


def _warm_states() -> list[PowerOnState]:
    """A warm reboot: the host resets, the rails and iDRAC stay up.

    iDRAC is in every step's regions because it never restarts on this path."""
    return [
        _step(
            0, "shutdown", "Reboot requested", 0,
            ["idrac"] + _CPUS + _DIMMS, 250, 25,
            L(
                novice=(
                    "Someone asks the server to restart, usually after installing "
                    "updates. The power cords stay in and the small management "
                    "computer, iDRAC, carries on running. From this moment the "
                    "server is counted as out of service, and the clock starts."
                ),
                plain=(
                    "A restart is requested, typically to finish a software patch. "
                    "AC stays connected and iDRAC, the management controller, is "
                    "not restarted. The server counts as out of service from here, "
                    "so the clock starts at zero."
                ),
                standard=(
                    "A reboot is requested, typically to finish a patch. AC stays "
                    "connected, the power supplies keep running and iDRAC is not "
                    "touched. The out-of-service clock starts here."
                ),
                technical=(
                    "Reboot requested with AC present, main rails up and iDRAC "
                    "running. Out-of-service clock at zero."
                ),
                expert="Warm reboot requested; rails and iDRAC stay up. t = 0.",
            ),
        ),
        _step(
            1, "shutdown", "Operating system shuts down", 40,
            ["idrac", "boss", "perc"] + _CPUS, 230, 25,
            L(
                novice=(
                    "The operating system closes its programs, saves anything still "
                    "held in memory to the drives and lets go of the hardware. How "
                    "long this takes depends on what was running, so the 40 seconds "
                    "here is only a guess. A busy database or a host full of virtual "
                    "machines can take far longer."
                ),
                plain=(
                    "The operating system stops its services, flushes unwritten data "
                    "to the drives and releases the devices. The 40 seconds is an "
                    "estimate that depends entirely on the workload: a host draining "
                    "virtual machines can take many minutes."
                ),
                standard=(
                    "The OS stops services, flushes caches to the drives and "
                    "releases devices. The 40 s is an estimate and the most "
                    "workload-dependent number on this path; draining VMs off a "
                    "hypervisor can take far longer."
                ),
                technical=(
                    "Service stop, cache flush, driver unbind. 40 s estimated; "
                    "workload-dominated, and VM evacuation is not included."
                ),
                expert="OS teardown, 40 s (estimate, workload-bound, no evacuation).",
            ),
        ),
        _step(
            2, "poweron", "Processors reset · power stays on", 42,
            ["idrac", "board"] + _CPUS, 200, 30,
            L(
                novice=(
                    "The processors are told to start over from the beginning. The "
                    "power stays on the whole time, so there is no standby stage, no "
                    "waiting for the management computer and no second round of "
                    "switching the main power on."
                ),
                plain=(
                    "The processors are reset while the main power rails stay up. "
                    "That skips the whole front of a cold start: standby power, "
                    "iDRAC booting, the inventory walk and power sequencing."
                ),
                standard=(
                    "The processors reset with the main rails still on. Standby "
                    "bring-up, iDRAC boot, the pre-power inventory and rail "
                    "sequencing are all skipped. This twin assumes the fans stay "
                    "under iDRAC's control rather than jumping to full speed; that "
                    "is not confirmed by a source."
                ),
                technical=(
                    "Host reset with main rails up: no standby, BMC boot, inventory "
                    "or VR bring-up. Fans assumed to stay under iDRAC control "
                    "(unconfirmed)."
                ),
                expert="Host reset, rails up. Fan behaviour assumed, unconfirmed.",
            ),
        ),
        _step(
            3, "post", "UEFI starts again", 46,
            ["idrac", "board"] + _CPUS, 220, 35,
            L(
                novice=(
                    "The processors run the start-up software, called UEFI, again. "
                    "It begins the self-test, known as POST (power-on self-test), "
                    "exactly as it would after a cold start."
                ),
                plain=(
                    "The processors fetch the UEFI firmware from the board's flash "
                    "chip and POST, the power-on self-test, starts again."
                ),
                standard=(
                    "CPU 1 fetches UEFI from SPI flash and POST starts again, with "
                    "no usable memory until the memory controllers are set up."
                ),
                technical="Reset vector, UEFI from SPI flash, POST in cache-as-RAM.",
                expert="UEFI from SPI; POST restarts.",
            ),
        ),
        _step(
            4, "post", "Saved memory settings reused", 51,
            _CPUS + _DIMMS + ["idrac"], 250, 35,
            L(
                novice=(
                    "This is where the time is saved. The first time a set of memory "
                    "modules is used, the server spends a long while finding the "
                    "right timing for each one. It wrote those results down, and "
                    "because no module has changed it simply reads them back. This "
                    "only happens while the BIOS memory training setting is on Fast."
                ),
                plain=(
                    "With the Memory Training setting on Fast and the memory "
                    "unchanged, the firmware applies the training results it saved "
                    "last time instead of measuring every DIMM again. This is the "
                    "stage that makes a warm reboot short."
                ),
                standard=(
                    "Memory Training is on Fast and the memory configuration is "
                    "unchanged, so the BIOS uses the previously saved training "
                    "parameters, as Dell's R760 manual describes. The 5 s is an "
                    "estimate, against 110 s for full training."
                ),
                technical=(
                    "Fast mode, configuration unchanged: saved training parameters "
                    "applied (Dell R760 manual). 5 s estimated against 110 s for a "
                    "full sweep."
                ),
                expert="Fast: saved MRC parameters, ~5 s (est.) vs 110 s.",
            ),
        ),
        _step(
            5, "post", "PCIe enumeration", 66,
            ["riser1", "riser2", "ocp", "perc", "boss", "idrac"], 280, 35,
            L(
                novice=(
                    "The start-up software lists everything plugged into the "
                    "server's expansion connectors again. A restart does not let it "
                    "skip this: the list is rebuilt each time."
                ),
                plain=(
                    "The firmware walks the PCIe fabric again and assigns every "
                    "device its addresses. A warm reboot rebuilds this list too."
                ),
                standard=(
                    "PCIe is walked again (risers, OCP NIC, PERC, BOSS-N1) and "
                    "addresses are reassigned. The twin gives it the same estimate "
                    "as on a cold start."
                ),
                technical="Full PCIe re-enumeration; same estimate as the cold path.",
                expert="PCIe re-enumerated, same 15 s estimate.",
            ),
        ),
        _step(
            6, "post", "Storage controller restarts", 81,
            ["perc", "backplane", "idrac"], 320, 35,
            L(
                novice=(
                    "The storage controller restarts its own software and checks its "
                    "sets of drives. The drives never lost power, so there is no "
                    "need to start the spinning ones a few at a time."
                ),
                plain=(
                    "The PERC storage controller restarts its firmware and checks "
                    "its RAID volumes. The drives kept their power, so no staggered "
                    "spin-up is needed."
                ),
                standard=(
                    "PERC reinitialises and verifies its volumes. The drives stayed "
                    "powered, so this twin assumes no staggered spin-up and takes "
                    "5 s off the cold-start estimate."
                ),
                technical=(
                    "PERC reinit and volume check; spindles assumed still spinning, "
                    "so no staggered spin-up."
                ),
                expert="PERC reinit; no spin-up (assumed).",
            ),
        ),
        _step(
            7, "post", "POST complete", 91,
            ["board", "idrac"], 250, 30,
            L(
                novice=(
                    "The self-test passes and the server is ready to start its "
                    "operating system."
                ),
                plain=(
                    "The self-test passes, the setup prompt appears on the console "
                    "and iDRAC logs the milestone."
                ),
                standard=(
                    "POST completes and iDRAC logs it. Its log runs unbroken across "
                    "the reboot, because iDRAC never restarted."
                ),
                technical="POST complete; iDRAC log continuous across the reset.",
                expert="POST complete; iDRAC continuous.",
            ),
        ),
        _step(
            8, "boot", "UEFI boot manager", 96,
            ["boss", "idrac"], 245, 28,
            L(
                novice=(
                    "The start-up software picks the boot module, the pair of small "
                    "drives that holds the operating system, and hands over to it."
                ),
                plain=(
                    "The boot order is read and control passes to the mirrored "
                    "BOSS-N1 boot module."
                ),
                standard="The boot manager hands off to the BOSS-N1 mirror.",
                technical="Boot order resolves to BOSS-N1 (hardware RAID-1).",
                expert="Hand-off to BOSS-N1.",
            ),
        ),
        _step(
            9, "boot", "Operating system loads", 126,
            ["boss", "idrac"] + _CPUS + _DIMMS, 310, 32,
            L(
                novice=(
                    "The operating system is read from the boot module into memory "
                    "and starts, including whatever the patch changed."
                ),
                plain=(
                    "The patched operating system or hypervisor loads from the boot "
                    "module and attaches its drivers."
                ),
                standard=(
                    "The kernel loads from BOSS-N1 and binds its drivers, the same "
                    "30 s estimate as a cold start."
                ),
                technical="Kernel load and driver bind; 30 s estimate.",
                expert="Kernel and drivers, 30 s (est.).",
            ),
        ),
        _step(
            10, "os", "Back in service", 156,
            _CPUS + ["idrac"] + _FANS, 250, 25,
            L(
                novice=(
                    "The server is working again. The total on the clock is how long "
                    "it was unavailable, and every second in it is an estimate. Time "
                    "a real restart on your own machine before planning around it."
                ),
                plain=(
                    "Services are up and the server is back. The clock shows the "
                    "time out of service; all of it is estimated, so measure your "
                    "own host before sizing a maintenance window."
                ),
                standard=(
                    "Services are up. The stamp is the time out of service, built "
                    "entirely from estimates: compare it with the cold start as a "
                    "ratio and measure your own host."
                ),
                technical=(
                    "Back in service. All durations estimated; use the ratio to the "
                    "cold path, then measure."
                ),
                expert="In service. Estimates throughout; measure.",
            ),
        ),
    ]


#: How long after the restart is requested the AC cords are back in, on the
#: DIMM-swap path: the shift applied to every step of the cold trace.
_SWAP_OFFSET = 45


def _dimm_swap_states() -> list[PowerOnState]:
    """Shut down, pull AC, change a DIMM, then the whole cold path."""
    opening = [
        _step(
            0, "shutdown", "Shutdown requested", 0,
            ["idrac"] + _CPUS + _DIMMS, 250, 25,
            L(
                novice=(
                    "A memory module has to be changed, so the server must be "
                    "switched off completely. The clock of time out of service "
                    "starts now."
                ),
                plain=(
                    "A DIMM is to be changed, so the operating system is asked to "
                    "shut down rather than restart. The out-of-service clock starts."
                ),
                standard=(
                    "A DIMM change needs the host off and the cords out, so this is "
                    "a shutdown rather than a reboot. The out-of-service clock "
                    "starts here."
                ),
                technical="Shutdown ahead of DIMM service. Clock at zero.",
                expert="Shutdown for DIMM service. t = 0.",
            ),
        ),
        _step(
            1, "shutdown", "Operating system shuts down", 40,
            ["idrac", "boss", "perc"] + _CPUS, 230, 25,
            L(
                novice=(
                    "The operating system saves its work and switches the main "
                    "server off. The 40 seconds is a guess; a busy server can take "
                    "much longer."
                ),
                plain=(
                    "Services stop, data is flushed to the drives and the host "
                    "powers off. The 40 seconds is an estimate that depends on the "
                    "workload."
                ),
                standard=(
                    "The OS stops services, flushes caches and powers the host off. "
                    "The 40 s is a workload-dependent estimate."
                ),
                technical="OS teardown to host power-off; 40 s estimated.",
                expert="Host off, 40 s (est.).",
            ),
        ),
        _step(
            2, "off", "AC pulled · DIMM swapped", _SWAP_OFFSET,
            _DIMMS, 0, 0,
            L(
                novice=(
                    "Both power cords come out, so everything stops, including the "
                    "small management computer. The technician opens the case and "
                    "changes the memory module. The clock here counts only a few "
                    "seconds for the cords: the time the technician spends working "
                    "is not included, so add your own."
                ),
                plain=(
                    "Both cords are pulled, which stops iDRAC too, and the DIMM is "
                    "changed. The clock counts only the machine's time: add however "
                    "long the hands-on work takes where you are."
                ),
                standard=(
                    "AC is removed, iDRAC goes down with it, and the DIMM is "
                    "swapped. The hands-on minutes are not on the clock; add your "
                    "own. Everything from here is the cold path."
                ),
                technical=(
                    "AC removed (BMC down), DIMM serviced. Hands-on time excluded "
                    "from the clock."
                ),
                expert="AC out, DIMM swapped; hands-on time excluded.",
            ),
        ),
    ]
    cold = _states()[1:]  # step 0 is "AC connected"; the step above ends there
    training = L(
        novice=(
            "The memory has changed, so the saved settings no longer fit. The "
            "server notices this by itself and tunes every module again from "
            "scratch, once. It is the longest part of the wait, about 110 seconds "
            "on the counter, and much longer with every memory slot filled. A "
            "restart after this one is quick again."
        ),
        plain=(
            "Because the memory configuration changed, the BIOS turns on Retrain "
            "at Next boot by itself and runs one full training pass, then goes "
            "back to Fast. The ~110 s is an estimate for a mid-range fill."
        ),
        standard=(
            "The memory configuration changed, so the BIOS automatically enables "
            "Retrain at Next boot, forces one full training pass and then returns "
            "to Fast, as Dell's R760 manual describes. The ~110 s is an estimate; "
            "a fully loaded machine can take minutes."
        ),
        technical=(
            "Configuration change auto-arms Retrain at Next boot: one full "
            "training pass, then Fast again (Dell R760 manual). ~110 s estimated."
        ),
        expert="Config change forces one full train, then Fast. ~110 s (est.).",
    )
    tail = []
    for index, state in enumerate(cold):
        update = {
            "step": len(opening) + index,
            "elapsed_seconds": state.elapsed_seconds + _SWAP_OFFSET,
        }
        if state.label == TRAINING_LABEL:
            update["description"] = training
        tail.append(state.model_copy(update=update))
    return opening + tail


TRAINING_LABEL = "DDR5 memory training"

#: Stage ids in the order a path goes through them.
STAGES = ("shutdown", "off", "management", "power", "training", "post", "boot", "os")


def _stage_of(state: PowerOnState) -> str:
    if state.label == TRAINING_LABEL:
        return "training"
    if state.phase in ("standby", "bmc"):
        return "management"
    if state.phase == "poweron":
        return "power"
    return state.phase


def stage_totals(trace: list[PowerOnState]) -> list[tuple[str, int]]:
    """Seconds spent in each stage, from the stamps (a stamp ends its step).

    Stages that take no time are left out, so the totals add to the last
    stamp exactly."""
    totals = dict.fromkeys(STAGES, 0)
    previous = 0
    for state in trace:
        totals[_stage_of(state)] += state.elapsed_seconds - previous
        previous = state.elapsed_seconds
    return [(stage, seconds) for stage, seconds in totals.items() if seconds]
