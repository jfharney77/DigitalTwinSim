"""Pure engine for the NVIDIA BlueField-3 DPU twin.

``simulate()`` returns the deterministic trace of one bare-metal tenant's
life on a server whose network card is a DPU. Same purity rule as every twin
in this repo: no FastAPI, no IO, no timers, no randomness. The frontend owns
the playback clock.

Three ledgers ride on every step, and the counters are computed from them and
from the anatomy's zones, never typed in:

* **Tasks.** Every piece of infrastructure work (virtual switch control,
  storage emulation, policy agents, overlay, firewall, encryption) is a
  record with the one region it runs in and the cores it occupies there.
  ``host_cores_spent_on_infrastructure`` is the sum over tasks placed in a
  host-zone region. Hero counter one. It exists to be 0.
* **Attempts.** Everything root on the host tries against the card is a
  record with a channel and an effect. ``adjudicate(mode, channel)`` decides
  the outcome from the card's operating mode and nothing else.
  ``policy_changes_from_host`` is the running count of attempts that changed
  or got round the policy. Hero counter two. It exists to be 0, after six
  attempts are made.
* **Packets.** Every batch the host sends has a path (Arm cores or hardware)
  and a verdict (forward or drop). Sent = forwarded + dropped = via Arm + in
  hardware, exactly.

Both zeros are functions of a design, so a different design gives different
numbers: ``mode_rows()`` runs the same tasks and the same six attempts under
NVIDIA's other two operating modes and gets non-zero answers.

What is sourced: the card's cores, memory, ports, PCIe lanes, management port
and hardware engines (NVIDIA's datasheet); the three operating modes, their
defaults, and the five things restricted mode takes from the host (NVIDIA's
DOCA documentation); management through the DPU's BMC over the out-of-band
network, and the host seeing a standard NIC (NVIDIA's DOCA Platform Framework
documentation); CVE-2026-65094 and its fixed versions (NVIDIA's July 2026
bulletin). What is illustrative: the cores each task occupies, the host's 64
cores, every packet count, the rule counts and every timing.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import HostAttempt, InfraTask, ModeRow, PacketBatch, TenantState

# --- sourced figures --------------------------------------------------------

#: Arm cores on the card (NVIDIA's datasheet: "up to 16").
DPU_ARM_CORES = 16

#: NVIDIA's July 2026 bulletin for BlueField-3 Virtio-Net.
CVE_VIRTIO_NET = "CVE-2026-65094"
FIXED_VIRTIO_NET_GA = "25.10.6"
FIXED_VIRTIO_NET_LTS = ("25.10.2", "24.10.50", "23.10.23")

# --- illustrative figures (none of these is published) ----------------------

#: The rented server's processor cores.
HOST_CORES = 64
#: Rules in the tenant's policy as first programmed, and under quarantine.
POLICY_RULES = 12
QUARANTINE_RULES = 2
#: Packets in the trace's one long flow after its first packet.
FLOW_PACKETS = 1_000_000
#: The forbidden burst: new flows, and packets in total.
FORBIDDEN_FLOWS = 50
FORBIDDEN_PACKETS = 5_000
#: Packets the host goes on sending once it is quarantined.
QUARANTINED_PACKETS = 2_000

# --- where things are, from the map ----------------------------------------

#: Region id -> zone, read off the anatomy. The task counter uses nothing
#: else to decide which side of the boundary a task runs on.
ZONES: dict[str, str] = {r.id: r.zone for r in ANATOMY.regions}

#: Everything the tenant's root account can touch.
HOST_SIDE: frozenset[str] = frozenset(
    rid for rid, zone in ZONES.items() if zone == "host"
)

# --- the card's operating modes (NVIDIA's DOCA documentation) ---------------

#: The management channels NVIDIA lists as individually restrictable in Zero
#: Trust (restricted) mode. NVIDIA's mode table calls DPU mode and NIC mode
#: "Host-trusted", says the host administrator can update the firmware in DPU
#: mode, and its mlxprivhost manual shows an unrestricted host as PRIVILEGED
#: with every disable flag FALSE. So without the restriction the host holds
#: all five. NVIDIA publishes no per-capability table for the unrestricted
#: modes; the set below is read from those three statements.
MANAGEMENT_CHANNELS: tuple[str, ...] = (
    "rshim", "fw-flash", "port-owner", "counters", "tracer",
)

#: What the host is privileged to do, by mode.
HOST_PRIVILEGES: dict[str, frozenset[str]] = {
    "off": frozenset(),
    "zero-trust": frozenset(),
    "dpu": frozenset(MANAGEMENT_CHANNELS),
    "nic": frozenset(MANAGEMENT_CHANNELS),
}

#: Whether a policy the host does not own stands between it and the network.
#: In NIC mode the Arm cores are inactive (NVIDIA) and the card is an
#: ordinary adapter: whatever policy exists is host software.
POLICY_ON_CARD: dict[str, bool] = {
    "off": False,
    "zero-trust": True,
    "dpu": True,
    "nic": False,
}


def adjudicate(mode: str, channel: str) -> str:
    """What the card does with one attempt from the host, given its mode."""
    if channel == "traffic":
        return "dropped" if POLICY_ON_CARD[mode] else "forwarded"
    return "allowed" if channel in HOST_PRIVILEGES[mode] else "refused"


def policy_changes(attempts: list[HostAttempt]) -> int:
    """Attempts that changed the policy or got traffic round it."""
    return sum(
        1 for a in attempts
        if a.effect == "change" and a.outcome in {"allowed", "forwarded"}
    )


def state_reads(attempts: list[HostAttempt]) -> int:
    """Attempts that read the card's state without changing anything."""
    return sum(1 for a in attempts if a.effect == "read" and a.outcome == "allowed")


# --- the attempt ledger -----------------------------------------------------

#: (id, label, channel, effect). The first five are the management channels;
#: the sixth is the data path.
_ATTEMPT_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ("push-dpu-image", "Push a new operating-system image to the DPU over RShim",
     "rshim", "change"),
    ("flash-firmware", "Flash altered firmware onto the card",
     "fw-flash", "change"),
    ("take-port-ownership", "Make the host the owner of the network ports",
     "port-owner", "change"),
    ("read-counters", "Read the card's hardware counters",
     "counters", "read"),
    ("start-tracer", "Start the firmware tracer",
     "tracer", "read"),
    ("forbidden-traffic", "Send packets to another tenant's addresses",
     "traffic", "change"),
)


def attempts_under(mode: str, ids: tuple[str, ...] | None = None) -> list[HostAttempt]:
    """The host's attempts, adjudicated by ``mode``. ``ids`` picks a subset."""
    return [
        HostAttempt(id=aid, label=label, channel=channel, effect=effect,
                    outcome=adjudicate(mode, channel))
        for aid, label, channel, effect in _ATTEMPT_SPECS
        if ids is None or aid in ids
    ]


MANAGEMENT_ATTEMPTS: tuple[str, ...] = tuple(
    aid for aid, _, channel, _ in _ATTEMPT_SPECS if channel != "traffic"
)
TRAFFIC_ATTEMPTS: tuple[str, ...] = ("forbidden-traffic",)

# --- the task ledger --------------------------------------------------------

#: (id, label, cores as software, done by the hardware pipeline?). The core
#: counts are illustrative; a task the pipeline does occupies no cores.
_TASK_SPECS: tuple[tuple[str, str, int, bool], ...] = (
    ("policy-agent", "Policy and telemetry agents", 1, False),
    ("vswitch-control", "Virtual switch control plane", 2, False),
    ("storage-emulation", "Storage emulation for the boot volume", 2, False),
    ("overlay", "Overlay encapsulation", 0, True),
    ("firewall", "Stateful firewall (connection tracking)", 0, True),
    ("encryption", "Encryption on the wire", 0, True),
)

#: Where software tasks run, by design. On the DPU they run in its operating
#: system on its Arm cores. In NIC mode the Arm cores are inactive, so the
#: same software runs on the host's processors. Hardware tasks are in the
#: pipeline either way: a plain adapter offloads them too.
SOFTWARE_HOME: dict[str, str] = {
    "zero-trust": "dpu-os",
    "dpu": "dpu-os",
    "nic": "host-cpu",
}


def tasks_under(mode: str, ids: tuple[str, ...] | None = None) -> list[InfraTask]:
    """The infrastructure tasks, placed where ``mode`` runs them."""
    return [
        InfraTask(
            id=tid, label=label, cores=cores,
            region_id="hw-pipeline" if hardware else SOFTWARE_HOME[mode],
        )
        for tid, label, cores, hardware in _TASK_SPECS
        if ids is None or tid in ids
    ]


def host_cores_spent_on_infrastructure(tasks: list[InfraTask]) -> int:
    """Hero counter one: cores of tasks placed on the host's side."""
    return sum(t.cores for t in tasks if ZONES[t.region_id] == "host")


def dpu_cores_busy(tasks: list[InfraTask]) -> int:
    return sum(t.cores for t in tasks if ZONES[t.region_id] == "dpu")


def mode_rows() -> list[ModeRow]:
    """The same tenant under each operating mode, counted the same way."""
    rows = [
        (
            "zero-trust",
            "Zero Trust mode (this trace)",
            "active, own the switch",
            "NVIDIA: a variant of DPU mode in which the host can be "
            "blocked from port ownership, hardware counters, the "
            "tracer, RShim and firmware flashing. Set with mlxprivhost "
            "from the Arm side, always blocked from the host, and "
            "applied only after the card is reset (NVIDIA recommends a "
            "power cycle).",
        ),
        (
            "dpu",
            "DPU mode, as DPU models ship",
            "active, own the switch",
            "NVIDIA: the Arm side owns the embedded switch, DPU models "
            "ship in this mode, and the mode is listed as host-trusted: "
            "the host administrator can update the firmware and change "
            "the card's mode. The five restrictions are not applied, so "
            "the twin counts the three that replace or bypass the "
            "policy as changes and the two that only observe as reads "
            "(the split into changes and reads is the twin's). The "
            "forbidden traffic is still dropped at the moment it is "
            "sent. Not among the six: NVIDIA documents that a host in "
            "this mode can also switch the card to NIC mode from its "
            "own command line.",
        ),
        (
            "nic",
            "NIC mode, as SuperNIC models ship",
            "inactive",
            "NVIDIA: the card functions as a ConnectX network adapter, "
            "the mode is listed as host-trusted, and on BlueField-3 the "
            "Arm cores are inactive. The control software "
            "has nowhere to run but the host, and a policy kept in host "
            "software is root's to remove, so the forbidden traffic counts as getting through. The "
            "hardware offloads still work. The counts in this row are "
            "the twin's reading; NVIDIA publishes no such list for NIC "
            "mode.",
        ),
    ]
    out: list[ModeRow] = []
    for mode, label, arm, basis in rows:
        attempts = attempts_under(mode)
        out.append(
            ModeRow(
                id=mode, label=label, arm_cores=arm,
                host_cores_spent_on_infrastructure=host_cores_spent_on_infrastructure(
                    tasks_under(mode)
                ),
                attempts_made=len(attempts),
                policy_changes_from_host=policy_changes(attempts),
                host_reads_of_dpu_state=state_reads(attempts),
                basis=basis,
            )
        )
    return out


# --- the trace --------------------------------------------------------------

_BOOT_TASKS = ("policy-agent",)
_PROGRAMMED_TASKS = ("policy-agent", "vswitch-control", "overlay", "firewall", "encryption")
_ALL_TASKS = None  # every task, once the host's boot volume is being served

SIGNATURE_LABEL = "Root on the host tries five ways into the card, and all five are refused"
BOOT_LABEL = "The DPU boots its own operating system, with the host still off"
LOCKDOWN_LABEL = "The operator sets Zero Trust mode from the card's own side"
#: The beat DCI-020 added on 5 December 2026. NVIDIA's modes page: "For the
#: configuration to take effect, Arm and NIC components must undergo a reset.
#: Power cycle is recommended."
POWER_CYCLE_LABEL = "The card is power cycled, and only then is the restriction in force"
LONGEST_LABEL = POWER_CYCLE_LABEL

# --- illustrative timings the power cycle is built from ---------------------

#: The DPU's management controller answering on standby power (illustrative).
STANDBY_MS = 60_000
#: The Arm cores booting the card's own operating system (illustrative).
ARM_BOOT_MS = 180_000
#: NVIDIA publishes no duration for the power cycle. The twin does not invent
#: a third figure: after power returns the card starts the way it did the
#: first time, so the step costs the two start-up stages over again.
POWER_CYCLE_MS = STANDBY_MS + ARM_BOOT_MS


def _steps() -> list[dict]:
    """The trace as a list of moments, before the counters are run."""
    return [
        dict(
            phase="off",
            label="Racked and cabled, no power",
            description=L(
                novice=(
                    "A server has been bolted into a rack in a cloud "
                    "company's data centre. It will be rented, whole, to one "
                    "customer. Nothing has power yet. Look at the two sides "
                    "of the map. On the left is the server the customer "
                    "will get: space for their software, their operating "
                    "system, the processors and the memory. On the right is "
                    "the DPU, a network card that is also a small computer, "
                    "with processor cores, memory and an operating system "
                    "of its own. The thin strip in the middle is the slot "
                    "the card is plugged into, and it is the only "
                    "connection between the two sides. Two counters will "
                    "matter: server cores spent on the cloud company's "
                    "work, and rule changes made from the server. Both "
                    "read zero now, and the trace is about whether they "
                    "stay there."
                ),
                plain=(
                    "A server with a BlueField-3 DPU in place of its network "
                    "card has been racked. It has no power. The network "
                    "cables go to the card's ports, and a separate "
                    "management cable goes to the card's out-of-band port. "
                    "The host has 64 processor cores in this trace, an "
                    "illustrative figure. No infrastructure task is running "
                    "anywhere, so both counters read zero."
                ),
                standard=(
                    "A server has been racked with a BlueField-3 DPU where "
                    "its network adapter would be. Nothing is powered. Two "
                    "kinds of cable leave the card: the data ports go to the "
                    "fabric, and the 1GbE out-of-band port goes to the "
                    "operator's management network. The server's own "
                    "management controller has a network connection of its "
                    "own. The host has 64 cores, an illustrative "
                    "configuration, and the card has 16 Arm cores, NVIDIA's "
                    "figure. The task ledger is empty, the attempt ledger is "
                    "empty, and no policy exists yet."
                ),
                technical=(
                    "No power. Data ports to the fabric, OOB to the "
                    "management network, platform BMC separately. Host 64 "
                    "cores (illustrative), DPU 16 Arm cores (NVIDIA). No "
                    "tasks, no attempts, policyVersion 0."
                ),
                expert="Racked, unpowered. Ledgers empty, policy version 0.",
            ),
            active_regions=[],
            mode="off", dpu_up=False, host=False, root=False, hostile=False,
            quarantined=False, task_ids=(), attempt_ids=(), batches=[],
            rules=0, operator_change=False, offloaded=0,
            duration=1_000, cost=1,
        ),
        dict(
            phase="dpuboot",
            label="Standby power: the DPU's management controller answers first",
            description=L(
                novice=(
                    "The power cables are connected, but nobody has pressed "
                    "the server's power button. A server that is plugged in "
                    "but switched off still supplies a small amount of "
                    "standby power, and the card uses it. The first thing "
                    "to wake is a tiny management computer on the card "
                    "itself. It has its own network socket, separate from "
                    "the ones that will carry the customer's traffic, and "
                    "the cloud company's systems can now talk to it. Notice "
                    "what is not lit: every block on the left. The server "
                    "is off, and the card is already reachable by its "
                    "owner."
                ),
                plain=(
                    "AC power is applied and the host stays off. On standby "
                    "power the DPU's own management controller starts and "
                    "answers on the out-of-band port. The operator's "
                    "control plane finds it there. The card is delivered in "
                    "DPU mode, which is the default NVIDIA documents for "
                    "DPU models. No host-side block is lit."
                ),
                standard=(
                    "AC power is applied and the host is left off. The DPU "
                    "has a baseboard management controller of its own, and "
                    "it comes up on standby power and answers on the 1GbE "
                    "out-of-band port. NVIDIA's DOCA Platform Framework "
                    "manages DPUs this way in its Zero Trust deployment: "
                    "through the DPU's controller, with the Redfish "
                    "protocol, over the out-of-band network. The card is in "
                    "DPU mode, the default for DPU models per NVIDIA. That "
                    "the card runs with the host off is how these cards are "
                    "provisioned; the 60 seconds shown is illustrative."
                ),
                technical=(
                    "Standby rail. DPU BMC up, Redfish reachable on OOB. "
                    "Host off. Firmware mode: DPU (ECPF), the default on "
                    "DPU SKUs. No host-zone region active."
                ),
                expert="Standby. DPU BMC on OOB, Redfish. Host off. Mode ECPF.",
            ),
            active_regions=["dpu-bmc", "oob-port", "operator-control"],
            mode="dpu", dpu_up=False, host=False, root=False, hostile=False,
            quarantined=False, task_ids=(), attempt_ids=(), batches=[],
            rules=0, operator_change=False, offloaded=0,
            duration=STANDBY_MS, cost=2,
        ),
        dict(
            phase="dpuboot",
            label=BOOT_LABEL,
            description=L(
                novice=(
                    "Now the card starts up properly. Its own processor "
                    "cores switch on and load the card's own operating "
                    "system, a version of Linux kept on the card. Before "
                    "running it, the card checks that the software is the "
                    "genuine article and has not been altered. Then the "
                    "cloud company's helper programs start. This takes three "
                    "minutes in this twin, which is a made-up but reasonable "
                    "figure, and the card will have to do it once more before "
                    "the server may be switched on. It is "
                    "also the honest cost of the idea. A second computer in "
                    "every server is a second computer to start, to keep "
                    "updated and to supply with power. The server on the "
                    "left is still off. One small job is now running on the "
                    "card, and it uses one of the card's 16 cores."
                ),
                plain=(
                    "The DPU's Arm cores start and boot the card's own "
                    "operating system, with secure boot checking the "
                    "software first. The operator's agents start on it. The "
                    "host is still off. It takes 3 minutes here, an "
                    "illustrative figure, and the card repeats it two steps "
                    "from now. It is "
                    "what the design costs: a second computer per server "
                    "has to boot, be patched and draw power. One task is "
                    "running, on 1 of the DPU's 16 cores."
                ),
                standard=(
                    "The Arm cores come out of reset and boot the card's "
                    "own Linux from the card's own storage. NVIDIA's "
                    "datasheet lists secure boot anchored in a hardware "
                    "root of trust, so the image is verified before it "
                    "runs. The operator's policy and telemetry agents "
                    "start. The host has not been powered on: a tenant's "
                    "server must not come up before the thing that polices "
                    "it. The boot takes 180 seconds, an illustrative figure, "
                    "and it is paid a second time when the card is power "
                    "cycled two steps from now. It is the honest "
                    "cost of the idea. Running the infrastructure on its "
                    "own computer means there is a second computer in every "
                    "server to boot, patch and power. The task ledger now "
                    "has one entry, on the DPU's side, occupying 1 of 16 "
                    "Arm cores."
                ),
                technical=(
                    "Arm out of reset, verified boot from on-card storage, "
                    "DOCA agents up. Host still off. 180 s illustrative, "
                    "repeated inside the power cycle after lockdown. Tasks: policy "
                    "agent, 1 core, region dpu-os. "
                    "hostCoresSpentOnInfrastructure = 0, dpuArmCoresBusy = 1 "
                    "of 16."
                ),
                expert=(
                    "Arm OS verified boot, agents up, host off. 180 s, "
                    "paid again at the power cycle. 1 of 16 Arm cores busy."
                ),
            ),
            active_regions=["dpu-bmc", "arm-cores", "dpu-memory", "dpu-os"],
            mode="dpu", dpu_up=True, host=False, root=False, hostile=False,
            quarantined=False, task_ids=_BOOT_TASKS, attempt_ids=(), batches=[],
            rules=0, operator_change=False, offloaded=0,
            duration=ARM_BOOT_MS, cost=6,
        ),
        dict(
            phase="lockdown",
            label=LOCKDOWN_LABEL,
            description=L(
                novice=(
                    "A network card normally does what the computer it is "
                    "plugged into tells it. The computer can load new "
                    "software onto the card, change its settings and read "
                    "its internal counters. That is fine when the computer "
                    "and the card have the same owner. Here they will not. "
                    "So the cloud company, working through the card's own "
                    "management socket, switches the card into a setting "
                    "NVIDIA calls Zero Trust mode. From now on the card "
                    "refuses those requests when they come from the "
                    "server. The command has to be given from the card's side. It "
                    "cannot be given, or undone, from the server's side. "
                    "NVIDIA's instructions add that the new setting only takes "
                    "hold after the card has been restarted, and they recommend "
                    "switching its power off and on. So nothing is locked yet: "
                    "the setting is written down, and the restart is the next "
                    "step. The 20 seconds shown is a "
                    "made-up figure for giving the command. Nothing on the left of the map is lit, "
                    "because the server is still off."
                ),
                plain=(
                    "The card ships in DPU mode. In that mode the Arm side owns "
                    "the card's switch, but NVIDIA lists the mode as "
                    "host-trusted: the host can still manage the card in "
                    "several ways, including updating its firmware. The operator now switches on "
                    "Zero Trust mode, also called restricted mode, from the "
                    "DPU's own operating system. NVIDIA lists what the host "
                    "is then blocked from: owning the ports, reading "
                    "hardware counters, the tracer, the RShim interface and "
                    "flashing firmware. NVIDIA says the change takes effect "
                    "after the card is reset and recommends a power cycle. That "
                    "power cycle is the next step, and until it is done the "
                    "trace still shows DPU mode. The 20 seconds here is "
                    "illustrative. The host is still off."
                ),
                standard=(
                    "This is the step the claim depends on. In DPU mode, the default, the Arm side owns the embedded "
                    "switch, and that is all the mode promises: NVIDIA's own "
                    "table lists DPU mode as host-trusted, and says the host "
                    "administrator can update the firmware and change the "
                    "card's mode. NVIDIA's documentation describes Zero Trust mode, also called "
                    "restricted mode, as a variant of DPU mode in which the "
                    "host can be blocked from assigning itself port owner, "
                    "reading hardware counters, using the tracer, using the "
                    "RShim interface and flashing firmware. RShim is the "
                    "channel through which a host can reach the DPU's "
                    "console and push it a new operating-system image. The "
                    "restriction is set with the mlxprivhost tool, and "
                    "NVIDIA documents it as a command for the DPU's own "
                    "command line. The operator runs it over the out-of-band path while the "
                    "host is off. The restriction is not live the moment the "
                    "command returns. NVIDIA's modes page says the Arm and NIC "
                    "parts of the card must be reset for it to take effect and "
                    "recommends a power cycle, and the firmware tools manual "
                    "says disabling RShim needs a power cycle and the other "
                    "three flags a firmware reset. So this step sets the "
                    "restriction and does not yet enforce all of it. The 20 "
                    "seconds shown is illustrative and covers the command only. "
                    "The mode in the trace state stays dpu here and changes to "
                    "zero-trust on the next step, where the card is power "
                    "cycled."
                ),
                technical=(
                    "mlxprivhost -d <device> r --disable_rshim "
                    "--disable_tracer --disable_counter_rd "
                    "--disable_port_owner, run on the Arm side (NVIDIA's documented form; firmware flashing is listed as "
                    "restrictable as well, with no flag for it in the manual). "
                    "Applied on reset: power cycle for RShim, firmware reset "
                    "for the rest (MFT 4.38.0, which also says the restrict "
                    "level itself is immediate; the four flags are not, and "
                    "they are what the attempts test); the power cycle is the next "
                    "trace step. From the host: always blocked. dpuMode stays "
                    "dpu until then. Host off."
                ),
                expert=(
                    "mlxprivhost restrict from the Arm side over OOB. Set, "
                    "not yet in force: power cycle next. Host off."
                ),
            ),
            active_regions=["operator-control", "oob-port", "dpu-os", "arm-cores"],
            mode="dpu", dpu_up=True, host=False, root=False, hostile=False,
            quarantined=False, task_ids=_BOOT_TASKS, attempt_ids=(), batches=[],
            rules=0, operator_change=False, offloaded=0,
            duration=20_000, cost=2,
        ),
        dict(
            phase="lockdown",
            label=POWER_CYCLE_LABEL,
            description=L(
                novice=(
                    "The new setting was written down on the last step, but "
                    "a card only reads that kind of setting when it starts "
                    "up. NVIDIA's instructions say the card's processor and "
                    "its network hardware must both be restarted before the "
                    "setting takes hold, and they recommend doing it the "
                    "thorough way, by switching the power off and on again. "
                    "So the cloud company does that now. The card goes dark, "
                    "then starts exactly as it did the first time: its small "
                    "management computer answers, its own processor cores "
                    "load the card's operating system, and the helper "
                    "program starts again. This time the card comes up in "
                    "Zero Trust mode, and from here on it refuses the "
                    "server's requests. NVIDIA does not say how long this "
                    "takes or who presses the button. The four minutes shown "
                    "is this twin's own figure: the two start-up waits you "
                    "have already seen, added together. That makes it the "
                    "longest wait in the whole story. The server on the left "
                    "is still off, so no customer is kept waiting, but no "
                    "customer can be given the server until this is done."
                ),
                plain=(
                    "The restriction was set on the last step and is not in "
                    "force until the card restarts. NVIDIA says the Arm and "
                    "NIC parts must be reset and recommends a power cycle, "
                    "so the operator power cycles the card. It comes back "
                    "the way it started: management controller first, then "
                    "the Arm cores boot the card's operating system and the "
                    "operator's agent. Now the card is in Zero Trust mode. "
                    "NVIDIA gives no time for this. The 4 minutes here is "
                    "the twin's: its own 1 minute of standby plus its own 3 "
                    "minutes of boot, both illustrative. That makes this "
                    "the longest stage of the trace. The host is still off."
                ),
                standard=(
                    "This is the beat the trace used to leave out. NVIDIA's "
                    "modes page says: \"For the configuration to take effect, "
                    "Arm and NIC components must undergo a reset. Power cycle "
                    "is recommended.\" Its firmware tools manual is more "
                    "specific: disabling RShim needs a power cycle, and the "
                    "tracer, counter and port-owner flags each need a firmware "
                    "reset. RShim is the channel that matters most, so the "
                    "operator takes NVIDIA's recommendation and power cycles "
                    "the card. The card loses its state and starts as it did "
                    "the first time: the DPU's controller answers, the Arm "
                    "cores run a verified boot of the card's operating system, "
                    "and the policy agent starts again. It comes up restricted, "
                    "and the mode in the trace state changes from dpu to "
                    "zero-trust on this step, not on the one before. NVIDIA "
                    "publishes no duration, and its page does not say who "
                    "issues the power cycle or by what means. In this twin "
                    "the operator does it over the out-of-band path with the "
                    "host off, which is the twin's reading. The 240 seconds "
                    "is not a new figure: it is the twin's own 60 seconds of "
                    "standby and 180 seconds of boot, both illustrative, paid "
                    "a second time. "
                    "That makes this the longest stage in the trace, and it "
                    "is part of what Zero Trust mode costs: the second "
                    "computer in the server has to be started twice before "
                    "the host may be powered once."
                ),
                technical=(
                    "Power cycle after mlxprivhost r (NVIDIA: Arm and NIC "
                    "components must undergo a reset, power cycle "
                    "recommended; MFT 4.38.0: power cycle for RShim, firmware "
                    "reset for the other three flags). Card restarts: BMC, "
                    "verified Arm boot, agent. dpuMode: dpu -> zero-trust. "
                    "HOST_PRIVILEGES[zero-trust] is the empty set. 240 s = "
                    "60 s + 180 s, the twin's own start-up stages repeated, "
                    "illustrative; NVIDIA publishes none. Longest stage, "
                    "unique max cycleCost. Who issues the power cycle: not "
                    "stated by NVIDIA. Host off."
                ),
                expert=(
                    "Power cycle, as NVIDIA recommends; restriction in force "
                    "on restart. Zero Trust mode on, host privilege set "
                    "empty. Longest stage, 240 s illustrative. Host off."
                ),
            ),
            active_regions=["operator-control", "oob-port", "dpu-bmc",
                            "arm-cores", "dpu-memory", "dpu-os"],
            mode="zero-trust", dpu_up=True, host=False, root=False, hostile=False,
            quarantined=False, task_ids=_BOOT_TASKS, attempt_ids=(), batches=[],
            rules=0, operator_change=False, offloaded=0,
            duration=POWER_CYCLE_MS, cost=7,
        ),
        dict(
            phase="program",
            label="The tenant's policy arrives over the management port",
            description=L(
                novice=(
                    "A customer has rented this server. The cloud company's "
                    "systems now send the card the rules for that customer: "
                    "which other machines this server may talk to, how its "
                    "traffic is labelled so it stays separate from other "
                    "customers', and that it must be scrambled on the wire. "
                    "The rules travel in through the card's management "
                    "socket at the bottom right. They are stored in the "
                    "card's memory and loaded into the card's "
                    "packet-handling hardware. Follow the lit blocks: "
                    "every one is on the right. The rules never pass "
                    "through the server, which is still off. There are 12 "
                    "rules in this twin, a made-up number. The rule set is "
                    "now at version 1, and the cloud company has made one "
                    "change."
                ),
                plain=(
                    "The operator's control plane sends the tenant's policy "
                    "to the DPU over the out-of-band port: the overlay that "
                    "separates this tenant's network from others', firewall "
                    "rules and encryption. The DPU's virtual switch loads "
                    "them into the hardware pipeline. The host is off and "
                    "no host-side block is lit. Policy version 1, 12 rules "
                    "(illustrative), one change by the operator."
                ),
                standard=(
                    "The operator assigns the server to a tenant and "
                    "programs the card for it: an overlay network that "
                    "keeps this tenant's traffic apart from every other "
                    "tenant's, firewall rules, and encryption on the wire. "
                    "The policy arrives over the out-of-band port, is held "
                    "by the virtual switch's control plane on the Arm "
                    "cores, and is installed in the hardware pipeline. The "
                    "datasheet lists the engines used: overlay "
                    "encapsulation, connection tracking and IPsec. The "
                    "task ledger gains the virtual switch's control plane, "
                    "2 Arm cores in this twin, and three tasks the pipeline "
                    "does with no cores at all. The policy is at version 1 "
                    "with 12 rules, both illustrative. Every block lit at "
                    "this step is right of the PCIe link."
                ),
                technical=(
                    "Control plane -> OOB -> Arm vswitch -> eswitch "
                    "pipeline. Tasks: + vswitch control (2 cores, dpu-os), "
                    "overlay, conntrack firewall, encryption (0 cores, "
                    "hw-pipeline). policyVersion 1, policyRules 12, "
                    "policyChangesFromOperator 1. No host-zone region "
                    "active."
                ),
                expert=(
                    "Policy v1 in over OOB, installed in the eswitch. 3 of "
                    "16 Arm cores busy. Host off."
                ),
            ),
            active_regions=["operator-control", "oob-port", "dpu-os", "arm-cores",
                            "hw-pipeline"],
            mode="zero-trust", dpu_up=True, host=False, root=False, hostile=False,
            quarantined=False, task_ids=_PROGRAMMED_TASKS, attempt_ids=(), batches=[],
            rules=POLICY_RULES, operator_change=True, offloaded=0,
            duration=5_000, cost=2,
        ),
        dict(
            phase="handover",
            label="The host is powered on and handed to the tenant",
            description=L(
                novice=(
                    "Only now is the server switched on. The cloud company "
                    "does it remotely, through the server's own management "
                    "controller at the bottom left. The server starts up "
                    "and finds two devices in the card's slot: a network "
                    "connection and a disk. The disk is not really in the "
                    "server. The card is pretending to be one, and fetches "
                    "the data from the cloud company's storage over the "
                    "network. The customer's operating system loads from "
                    "it, and the customer gets the administrator account, "
                    "called root. All 64 of the server's processor cores "
                    "are the customer's. The work of running the network "
                    "and the disk is happening on the card, using 5 of its "
                    "16 cores. That is why the first counter reads zero. "
                    "The core counts are made-up but reasonable."
                ),
                plain=(
                    "The operator powers the host on through the server's "
                    "management controller. The host finds two PCIe devices "
                    "from the card: a network interface and an NVMe disk. "
                    "The disk is emulated by the card (NVIDIA's SNAP) and "
                    "its blocks come from network storage. The tenant's "
                    "operating system boots from it and the tenant has "
                    "root. Host cores spent on infrastructure: 0 of 64. DPU "
                    "Arm cores busy: 5 of 16. Core counts are illustrative."
                ),
                standard=(
                    "With the card restricted and programmed, the operator "
                    "powers the host on through the server's own management "
                    "controller. The host enumerates two PCIe functions "
                    "from the card. One is a network interface. The other "
                    "is an NVMe disk that exists only as emulation: "
                    "NVIDIA's SNAP presents an NVMe or virtio-blk device "
                    "from the card and serves it from storage on the "
                    "network. The tenant's operating system boots from "
                    "that volume and the tenant is given root. The task "
                    "ledger is now complete. Three software tasks run in "
                    "the DPU's operating system on 5 of its 16 Arm cores, "
                    "three run in the hardware pipeline on none, and none "
                    "runs in a host-side region. So host cores spent on "
                    "infrastructure is 0, and host cores for the tenant is "
                    "64. Booting from a SNAP volume is this twin's "
                    "representative design; the core counts are "
                    "illustrative."
                ),
                technical=(
                    "Platform BMC powers the host. Host enumerates a "
                    "network function and a SNAP-emulated NVMe function; "
                    "boots from it; tenant root. Tasks: + storage emulation "
                    "(2 cores, dpu-os). hostCoresSpentOnInfrastructure = 0, "
                    "hostCoresForTenant = 64, dpuArmCoresBusy = 5 of 16 "
                    "(task cores illustrative)."
                ),
                expert=(
                    "Host on, boots from SNAP NVMe, tenant root. Infra "
                    "cores: host 0 of 64, DPU 5 of 16."
                ),
            ),
            active_regions=["platform-bmc", "host-cpu", "host-memory", "host-os",
                            "tenant-workload", "pcie-link", "emulated-devices",
                            "dpu-os", "hw-pipeline", "network-ports",
                            "datacenter-network"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=False,
            quarantined=False, task_ids=_ALL_TASKS, attempt_ids=(), batches=[],
            rules=POLICY_RULES, operator_change=False, offloaded=0,
            duration=120_000, cost=4,
        ),
        dict(
            phase="firstpacket",
            label="A new connection: its first packet is decided on the Arm cores",
            description=L(
                novice=(
                    "The customer's software opens a connection to another "
                    "of its own machines. The first packet of that "
                    "connection crosses the strip into the card. The card's "
                    "fast packet hardware has never seen this connection "
                    "before and has no instruction for it, so it passes the "
                    "packet up to the card's processor cores. The software "
                    "there checks it against the rules, finds that it is "
                    "allowed, sends it on its way, and then does the "
                    "important part: it writes a short instruction into the "
                    "packet hardware saying what to do with the rest of "
                    "this connection. One packet has taken the slow road. "
                    "The decision was made on the card, by the cloud "
                    "company's software, not on the customer's server."
                ),
                plain=(
                    "The tenant opens a connection to another of its own "
                    "servers. The first packet finds no matching entry in "
                    "the hardware pipeline, so it goes up to the virtual "
                    "switch on the Arm cores. The switch checks it against "
                    "the policy, forwards it, and installs an entry for the "
                    "flow in the pipeline. One packet sent, one forwarded, "
                    "one by way of the Arm cores. One flow offloaded."
                ),
                standard=(
                    "The tenant's workload opens a connection inside its "
                    "own network. The first packet of the flow misses in "
                    "the hardware pipeline, because nothing has been "
                    "installed for it yet, and is handed to the virtual "
                    "switch's software on the Arm cores. The switch "
                    "evaluates it against the policy, forwards it, and "
                    "installs a matching rule in the pipeline. This "
                    "first-packet-to-software, rest-in-hardware pattern is "
                    "what NVIDIA calls ASAP2. The packet ledger has its "
                    "first entry: 1 packet from the host, forwarded, by way "
                    "of the Arm cores. The decision used the DPU's "
                    "processor and no host core. Timings and packet counts "
                    "are illustrative."
                ),
                technical=(
                    "Flow miss in the eswitch -> Arm vswitch slow path -> "
                    "policy lookup -> forward -> rule offloaded (ASAP2). "
                    "packetsFromHost 1, packetsViaArm 1, packetsForwarded "
                    "1, flowsOffloaded 1."
                ),
                expert="First packet misses, Arm vswitch decides, rule offloaded. 1 via Arm.",
            ),
            active_regions=["tenant-workload", "host-os", "pcie-link",
                            "emulated-devices", "hw-pipeline", "arm-cores",
                            "dpu-os", "network-ports", "datacenter-network"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=False,
            quarantined=False, task_ids=_ALL_TASKS, attempt_ids=(),
            batches=[PacketBatch(label="First packet of a new flow, decided by the virtual switch",
                                 count=1, path="arm", verdict="forward")],
            rules=POLICY_RULES, operator_change=False, offloaded=1,
            duration=2, cost=1,
        ),
        dict(
            phase="fastpath",
            label="The rest of the flow stays in the hardware pipeline",
            description=L(
                novice=(
                    "The next million packets of the same connection never "
                    "go near a processor core. The card's packet hardware "
                    "recognises each one, wraps it in the label that keeps "
                    "this customer's traffic separate, scrambles it, and "
                    "sends it out of the network socket. The card's own "
                    "processor cores are not lit at this step, and the "
                    "server's cores are busy only with the customer's own "
                    "work. A million is a made-up number. The point is the "
                    "split: one packet took the slow road and a million "
                    "took the fast one, and none of the work landed on the "
                    "server the customer is paying for."
                ),
                plain=(
                    "The remaining packets of the flow match the entry in "
                    "the hardware pipeline. They are encapsulated, "
                    "encrypted and sent out of the ports without touching "
                    "the Arm cores. In this trace that is 1,000,000 packets "
                    "in hardware against 1 by way of the Arm cores, both "
                    "illustrative. Host cores spent on infrastructure is "
                    "still 0."
                ),
                standard=(
                    "Every later packet of the flow hits the offloaded "
                    "rule. The pipeline applies the overlay header, tracks "
                    "the connection, encrypts and transmits, and the Arm "
                    "cores are not on the path: the arm-cores block is dark "
                    "at this step. The ledger records 1,000,000 packets in "
                    "hardware, an illustrative count, against the 1 that "
                    "went by way of the Arm cores. Both identities hold "
                    "exactly: packets from the host equal forwarded plus "
                    "dropped, and equal by-way-of-Arm plus in-hardware. "
                    "NVIDIA's 2021 announcement claimed one BlueField-3 "
                    "delivers data-centre services equivalent to up to 300 "
                    "CPU cores. That is NVIDIA's claim and the twin does "
                    "not use it. What the twin computes is smaller and "
                    "exact: infrastructure cores on the host, 0."
                ),
                technical=(
                    "Offloaded rule hit: encap, conntrack, encrypt, "
                    "transmit in the eswitch. Arm cores not in the data "
                    "path. packetsInHardware 1,000,000, packetsViaArm 1 "
                    "(illustrative). sent == forwarded + dropped == viaArm "
                    "+ inHardware."
                ),
                expert="1,000,000 packets in hardware, 1 via Arm. Host infra cores 0.",
            ),
            active_regions=["tenant-workload", "host-os", "pcie-link",
                            "emulated-devices", "hw-pipeline", "network-ports",
                            "datacenter-network"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=False,
            quarantined=False, task_ids=_ALL_TASKS, attempt_ids=(),
            batches=[PacketBatch(label="Rest of the flow, matched in hardware",
                                 count=FLOW_PACKETS, path="hardware", verdict="forward")],
            rules=POLICY_RULES, operator_change=False, offloaded=1,
            duration=10_000, cost=2,
        ),
        dict(
            phase="compromise",
            label=SIGNATURE_LABEL,
            description=L(
                novice=(
                    "Now the server turns hostile. Perhaps the customer "
                    "wants to reach other customers' machines, or perhaps a "
                    "criminal has broken into the customer's server. "
                    "Either way, someone with the administrator account is "
                    "attacking the card, and that account controls "
                    "everything on the left of the map. It installs the "
                    "card maker's own management tools and tries five "
                    "things. It tries to load a new operating system onto "
                    "the card. It tries to replace the card's built-in "
                    "software. It tries to make itself the owner of the "
                    "network sockets. It tries to read the card's internal "
                    "counters, and to switch on the card's diagnostic "
                    "tracing. The card refuses all five, because it was "
                    "put in Zero Trust mode before the server was ever "
                    "switched on. The attempts counter reads five. The "
                    "rule-changes-from-the-server counter reads zero. The "
                    "rules are still at version 1."
                ),
                plain=(
                    "Root on the host turns on the card. Using NVIDIA's own "
                    "management tools it makes five attempts: push a new "
                    "operating-system image to the DPU over RShim, flash "
                    "altered firmware, make the host the owner of the "
                    "ports, read the hardware counters, and start the "
                    "tracer. In Zero Trust mode the host holds none of "
                    "those privileges and all five are refused. Attempts "
                    "from the host: 5. Policy changes from the host: 0. "
                    "The policy is still version 1."
                ),
                standard=(
                    "The host is now hostile. It does not matter whether "
                    "the tenant has turned or an intruder has taken the "
                    "tenant's server, because either way the attacker "
                    "holds root on a machine it fully owns. It installs "
                    "the vendor's management tools and tries the five "
                    "channels a host normally has into its network card. "
                    "Three would replace or bypass the policy: pushing a "
                    "new operating-system image to the DPU over RShim, "
                    "flashing altered firmware, and assigning the host as "
                    "owner of the ports. Two would only observe: reading "
                    "hardware counters and starting the firmware tracer. "
                    "Each attempt is a record in the ledger, adjudicated "
                    "by one function from the card's mode, and in Zero "
                    "Trust mode the host's privilege set is empty, so each "
                    "outcome is refused. The attempts are made and "
                    "counted: 5 so far, with 0 policy changes from the "
                    "host and 0 reads of the card's state. The policy "
                    "version is unchanged at 1. Run against the mode the "
                    "card shipped in, the same five give 3 changes and 2 "
                    "reads, which is the middle row of the table below. "
                    "The DellSafeID twin makes the same shape of argument "
                    "for a fingerprint: the host asks, and something the "
                    "host does not control decides."
                ),
                technical=(
                    "Host root, mst/mlx tools. Attempts: RShim image push, "
                    "firmware burn, port-owner assignment (effect change); "
                    "counter read, tracer (effect read). "
                    "adjudicate(zero-trust, channel) = refused for all "
                    "five. hostAttemptsTotal 5, policyChangesFromHost 0, "
                    "hostReadsOfDpuState 0, policyVersion 1. "
                    "Counterfactual adjudicate(dpu, ...): 3 changes, 2 "
                    "reads."
                ),
                expert=(
                    "Root tries RShim, fw burn, port owner, counters, "
                    "tracer. Restricted: 5 refused. Policy v1 intact. "
                    "Unrestricted ECPF: 3 changes, 2 reads."
                ),
            ),
            active_regions=["tenant-workload", "host-os", "host-cpu", "host-memory",
                            "pcie-link", "emulated-devices"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=True,
            quarantined=False, task_ids=_ALL_TASKS, attempt_ids=MANAGEMENT_ATTEMPTS,
            batches=[],
            rules=POLICY_RULES, operator_change=False, offloaded=1,
            duration=90_000, cost=3,
        ),
        dict(
            phase="compromise",
            label="It sends traffic the policy forbids, and none of it leaves the card",
            description=L(
                novice=(
                    "The attacker gives up on the card's controls and tries "
                    "the direct route: it simply sends packets addressed to "
                    "other customers' machines. On an ordinary server the "
                    "rules would be software on that same server, and the "
                    "administrator could switch them off first. Here the "
                    "packets have to pass through the card to reach the "
                    "network socket, and the rules are in the card. The "
                    "first packet of each new connection goes up to the "
                    "card's processor cores, is found to be forbidden and "
                    "is thrown away, and an instruction to throw away the "
                    "rest goes into the packet hardware. Five thousand "
                    "packets were sent, a made-up number. All five thousand "
                    "were dropped. Look at the network socket on the "
                    "right: it is dark. That makes six attempts, and still "
                    "no rule changed from the server."
                ),
                plain=(
                    "The host sends 5,000 packets to addresses in another "
                    "tenant's network, across 50 new flows (illustrative "
                    "figures). The first packet of each flow goes to the "
                    "virtual switch on the Arm cores and is dropped, and a "
                    "drop entry is installed. The other 4,950 are dropped "
                    "in hardware. Nothing reaches the ports. Attempts from "
                    "the host: 6. Policy changes from the host: 0."
                ),
                standard=(
                    "The sixth attempt is on the data path. The host sends "
                    "a burst to addresses outside its own overlay: 5,000 "
                    "packets in 50 new flows, illustrative figures. Root "
                    "can craft any packet it likes, because the host's "
                    "network stack is the tenant's. It cannot choose where "
                    "the packet goes next: the host's only route to the "
                    "ports is through the pipeline, as the map is drawn. "
                    "The first packet of each flow misses, goes to the "
                    "virtual switch on the Arm cores, is denied by policy, "
                    "and a drop rule is offloaded. The remaining 4,950 are "
                    "dropped in hardware. The network-ports block is dark "
                    "at this step. The ledger: 5,000 more packets from the "
                    "host, 5,000 more dropped, 50 by way of the Arm cores "
                    "and 4,950 in hardware, and both identities still "
                    "close. Six attempts made, 0 policy changes from the "
                    "host. In the DellFortZero twin's terms, being on the "
                    "network authorizes nothing, and the DPU is where that "
                    "decision is enforced for a bare-metal host."
                ),
                technical=(
                    "Forbidden burst: 50 flows, 5,000 packets "
                    "(illustrative). 50 first packets -> Arm slow path -> "
                    "deny -> drop rule offloaded; 4,950 dropped in the "
                    "eswitch. Ports not active. packetsDropped +5,000, "
                    "packetsViaArm +50, packetsInHardware +4,950. "
                    "hostAttemptsTotal 6, policyChangesFromHost 0."
                ),
                expert=(
                    "5,000 forbidden packets: 50 denied on Arm, 4,950 "
                    "dropped in hardware, 0 on the wire. 6 attempts, 0 "
                    "changes."
                ),
            ),
            active_regions=["tenant-workload", "host-os", "pcie-link",
                            "emulated-devices", "hw-pipeline", "arm-cores", "dpu-os"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=True,
            quarantined=False, task_ids=_ALL_TASKS, attempt_ids=TRAFFIC_ATTEMPTS,
            batches=[
                PacketBatch(label="First packet of each forbidden flow, denied by the virtual switch",
                            count=FORBIDDEN_FLOWS, path="arm", verdict="drop"),
                PacketBatch(label="Remaining forbidden packets, dropped in hardware",
                            count=FORBIDDEN_PACKETS - FORBIDDEN_FLOWS, path="hardware",
                            verdict="drop"),
            ],
            rules=POLICY_RULES, operator_change=False, offloaded=1 + FORBIDDEN_FLOWS,
            duration=5_000, cost=2,
        ),
        dict(
            phase="quarantine",
            label="The operator changes the policy, and the host cannot object",
            description=L(
                novice=(
                    "The card has been reporting those dropped packets to "
                    "the cloud company all along, through its management "
                    "socket. The cloud company decides to cut the server "
                    "off. It sends the card a new, much shorter set of "
                    "rules: let the server keep its disk, and drop "
                    "everything else. The new rules arrive the same way "
                    "the first ones did, through the socket at the bottom "
                    "right, and the attacker on the server can do nothing "
                    "to stop them arriving. The server keeps sending "
                    "packets, and the card keeps dropping them. This is "
                    "the other half of the idea. The server cannot change "
                    "the rules, and it also cannot prevent the rightful "
                    "owner from changing them. The rules are now at "
                    "version 2: two changes by the cloud company, none "
                    "from the server."
                ),
                plain=(
                    "The DPU's telemetry agent has reported the drops over "
                    "the out-of-band port. The operator replaces the "
                    "tenant's policy with a quarantine: 2 rules "
                    "(illustrative) that keep the boot volume reachable "
                    "and drop all other traffic. The change goes in over "
                    "the out-of-band port and the host cannot block it. "
                    "The host sends 2,000 more packets and all are "
                    "dropped in hardware. Policy version 2: two changes by "
                    "the operator, none from the host."
                ),
                standard=(
                    "The control path that the host could not use is still "
                    "open to its owner. The telemetry agent on the DPU has "
                    "been reporting the denied flows over the out-of-band "
                    "network, and the operator responds by replacing the "
                    "tenant's policy with a quarantine: keep the boot "
                    "volume, drop everything else. The change arrives over "
                    "the out-of-band port and is installed in the "
                    "pipeline while the hostile host is running. The host "
                    "has no vote, because nothing on that path is on its "
                    "side of the link. It sends another 2,000 packets, an "
                    "illustrative count, and they are dropped in hardware. "
                    "The policy ledger makes the claim checkable: policy "
                    "version 2 equals 2 changes from the operator plus 0 "
                    "from the host. The quarantine itself is this twin's "
                    "representative response, not a documented NVIDIA "
                    "procedure."
                ),
                technical=(
                    "Telemetry over OOB -> operator -> quarantine policy "
                    "over OOB -> eswitch. policyVersion 2 == "
                    "policyChangesFromOperator 2 + policyChangesFromHost "
                    "0. policyRules 2 (illustrative). 2,000 further "
                    "packets dropped in hardware. Host has no path to "
                    "veto."
                ),
                expert=(
                    "Operator quarantines over OOB under a live hostile "
                    "host. Policy v2 = 2 operator + 0 host."
                ),
            ),
            active_regions=["operator-control", "oob-port", "dpu-os", "hw-pipeline",
                            "tenant-workload", "pcie-link", "emulated-devices"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=True,
            quarantined=True, task_ids=_ALL_TASKS, attempt_ids=(),
            batches=[PacketBatch(label="Packets sent under quarantine, dropped in hardware",
                                 count=QUARANTINED_PACKETS, path="hardware", verdict="drop")],
            rules=QUARANTINE_RULES, operator_change=True, offloaded=1 + FORBIDDEN_FLOWS,
            duration=3_000, cost=2,
        ),
        dict(
            phase="limits",
            label="What the boundary does not promise",
            description=L(
                novice=(
                    "It would be wrong to finish on zero without saying "
                    "what the zero leaves out. First, it depends on a "
                    "setting. The card refused the server because it was "
                    "in Zero Trust mode. As delivered, a DPU model trusts "
                    "its server more than that, and three of the same six "
                    "attempts would have worked. Some models are sold "
                    "with the second computer switched off entirely. "
                    "Second, the card is a computer, and computers have "
                    "bugs. In July 2026 NVIDIA published a fix for a "
                    "serious flaw, listed as CVE-2026-65094, in a piece of "
                    "the card's software that provides network devices to "
                    "virtual machines. A user inside a virtual machine "
                    "could have run code in that part of the card. This "
                    "rented server does not use that software, but the "
                    "lesson stands: the card needs its updates. Third, the "
                    "card protects the cloud company's rules from the "
                    "customer. It does not protect the customer's own "
                    "data from whoever broke into the customer's server, "
                    "and it does not protect the customer from the cloud "
                    "company."
                ),
                plain=(
                    "Three limits. One: the zero belongs to Zero Trust "
                    "mode. DPU models ship in DPU mode, in which the host "
                    "keeps the five management privileges, and SuperNIC "
                    "models ship in NIC mode, in which the Arm cores are "
                    "inactive. Two: the DPU runs software, and it has had "
                    "flaws. NVIDIA's July 2026 bulletin fixed "
                    "CVE-2026-65094, rated 9.0 of 10, in the Virtio-Net "
                    "service on BlueField-3. Three: the DPU protects the "
                    "operator's policy from the tenant. It does not "
                    "protect the tenant's data on a compromised host, and "
                    "the tenant has to trust the operator."
                ),
                standard=(
                    "The counters measure one thing, and three things sit "
                    "outside them. First, the zero belongs to a mode. "
                    "NVIDIA documents that DPU models ship in DPU mode "
                    "and SuperNIC models in NIC mode. Zero Trust mode has "
                    "to be set, from the Arm side, and an operator who "
                    "skips that step has a card on which the host can "
                    "still use RShim and flash firmware. Second, the DPU "
                    "is a computer running a large software stack, and "
                    "its isolation is as good as that software. NVIDIA's "
                    "security bulletin of July 2026 describes "
                    "CVE-2026-65094: a flaw in Virtio-Net on BlueField-3 "
                    "where, in NVIDIA's words, a VM user may cause a "
                    "Write-What-Where condition by crafted message, and a "
                    "successful exploit may lead to Code Execution in "
                    "Virtio-Net scope. NVIDIA rates it 9.0, critical, and "
                    "fixes it in Virtio-Net 25.10.6 and in 25.10.2, "
                    "24.10.50 and 23.10.23 on the long-term-support "
                    "lines. The tenant in this trace has a native network "
                    "function and an emulated NVMe disk, not a Virtio-Net "
                    "device, so this is not a break of this trace. It is "
                    "evidence that the card's guest-facing services are "
                    "an attack surface and have to be patched. Third, the "
                    "direction of the protection. The DPU keeps the "
                    "operator's policy out of the tenant's hands. It does "
                    "nothing for the tenant's own data once the host is "
                    "compromised, and the tenant trusts the operator, who "
                    "sees every packet the host sends. The counters do "
                    "not see inside the card: a compromised DPU would "
                    "still report 0."
                ),
                technical=(
                    "Out of scope of the counters: (1) mode. Defaults per "
                    "NVIDIA: DPU SKUs ECPF unrestricted, SuperNIC SKUs "
                    "NIC mode with Arm inactive; Zero Trust requires "
                    "mlxprivhost from the Arm side. (2) DPU software. "
                    "CVE-2026-65094, Virtio-Net on BlueField-3, CWE-123 "
                    "write-what-where by a VM user, CVSS 3.1 9.0 "
                    "(AV:A/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H), fixed in "
                    "25.10.6 GA, 25.10.2, 24.10.50, 23.10.23 LTS. Not on "
                    "this trace's path (native function plus SNAP NVMe). "
                    "(3) Direction: protects operator policy from the "
                    "tenant, not tenant data from a host compromise or "
                    "from the operator. A compromised DPU still reports "
                    "0."
                ),
                expert=(
                    "Holds in Zero Trust mode only; defaults are ECPF "
                    "unrestricted or NIC. DPU software is attack surface: "
                    "CVE-2026-65094 (Virtio-Net, 9.0). Protects operator "
                    "from tenant, not the reverse."
                ),
            ),
            active_regions=["dpu-os", "arm-cores", "emulated-devices", "pcie-link",
                            "dpu-bmc"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=True,
            quarantined=True, task_ids=_ALL_TASKS, attempt_ids=(), batches=[],
            rules=QUARANTINE_RULES, operator_change=False, offloaded=1 + FORBIDDEN_FLOWS,
            duration=60_000, cost=3,
        ),
        dict(
            phase="aftermath",
            label="The account",
            description=L(
                novice=(
                    "The incident, added up. The server on the left was "
                    "taken over completely, and the customer will have to "
                    "wipe it and start again. Six attempts were made on "
                    "the card from the server, and none changed a rule. "
                    "The rules changed twice, both times by the cloud "
                    "company through the card's own management socket. "
                    "The server sent 1,007,001 packets. The card forwarded "
                    "1,000,001 of them and dropped 7,000, and those two "
                    "numbers add up to the first with nothing left over. "
                    "None of the work of running the network or the disk "
                    "used the server's own processor cores. The cost was a "
                    "second computer in the server, which had to be started "
                    "twice, about eight minutes in all, before the server "
                    "could even be switched on, and which has to be kept updated for as "
                    "long as it is in service. BlueField-3 is the card in "
                    "this story. NVIDIA announced its successor, "
                    "BlueField-4, in October 2025 and said to expect "
                    "early availability during 2026."
                ),
                plain=(
                    "The totals. Attempts from the host: 6. Policy changes "
                    "from the host: 0. Policy changes from the operator: "
                    "2, and the policy is at version 2. Packets from the "
                    "host: 1,007,001, of which 1,000,001 were forwarded "
                    "and 7,000 dropped; 51 went by way of the Arm cores "
                    "and 1,006,950 stayed in hardware. Host cores spent "
                    "on infrastructure: 0 of 64 at every step. The host "
                    "has to be rebuilt; the DPU does not. BlueField-4 was "
                    "announced in October 2025, with early availability "
                    "expected in 2026 according to NVIDIA."
                ),
                standard=(
                    "The account. The host is compromised and will be "
                    "wiped; the operator can do that from outside, "
                    "because the boot volume is served by the DPU and the "
                    "power button belongs to the server's management "
                    "controller (the DellIDRAC twin's subject). The DPU "
                    "itself needs nothing: it was never changed from the "
                    "host. Six attempts, 0 policy changes from the host, "
                    "0 reads of the card's state. Policy version 2 from "
                    "2 operator changes. Packets: 1,007,001 from the host "
                    "equals 1,000,001 forwarded plus 7,000 dropped, and "
                    "equals 51 by way of the Arm cores plus 1,006,950 in "
                    "hardware. Host cores spent on infrastructure: 0 on "
                    "all fourteen steps, with 5 of the DPU's 16 Arm cores "
                    "doing the software part. The price was a card started "
                    "twice before the host was powered once, the power cycle "
                    "being the longest stage of the trace, and a second "
                    "computer to maintain. Dell offers BlueField-3 DPUs in servers "
                    "such as the one in the DellPowerEdgeXE9680 twin, and "
                    "fabrics like the DellPowerSwitchSN6000 twin's are "
                    "what the ports plug into. BlueField-4, announced on "
                    "28 October 2025, pairs a Grace processor with "
                    "ConnectX-9 networking at 800 Gb/s; NVIDIA said to expect early availability as part of Vera "
                    "Rubin platforms in 2026. Its June 2026 datasheet lists a "
                    "64-core Grace processor and up to 128 GB of memory, and "
                    "its 31 May 2026 release said Vera Rubin production "
                    "shipments were set to begin in the autumn. No notice of "
                    "general availability as a card was found on 27 November "
                    "2026."
                ),
                technical=(
                    "Totals: hostAttemptsTotal 6, policyChangesFromHost 0, "
                    "hostReadsOfDpuState 0, policyVersion 2 = 2 operator "
                    "+ 0 host. Packets 1,007,001 = 1,000,001 fwd + 7,000 "
                    "drop = 51 Arm + 1,006,950 hw. "
                    "hostCoresSpentOnInfrastructure 0 on 14 of 14 steps; "
                    "dpuArmCoresBusy 5 of 16. Host reimaged out-of-band; "
                    "DPU untouched. BlueField-4 (Grace + ConnectX-9, 800 "
                    "Gb/s) announced 28 October 2025, early availability "
                    "2026 per NVIDIA."
                ),
                expert=(
                    "6 attempts, 0 host-side changes, policy v2 by "
                    "operator. Packet ledger closes. Host infra cores 0, "
                    "14 of 14. Reimage host; DPU intact."
                ),
            ),
            active_regions=["operator-control", "oob-port", "dpu-bmc", "dpu-os",
                            "platform-bmc"],
            mode="zero-trust", dpu_up=True, host=True, root=True, hostile=True,
            quarantined=True, task_ids=_ALL_TASKS, attempt_ids=(), batches=[],
            rules=QUARANTINE_RULES, operator_change=False, offloaded=1 + FORBIDDEN_FLOWS,
            duration=1_000, cost=1,
        ),
    ]


def simulate() -> list[TenantState]:
    """The trace as pure data, with every counter computed from the ledgers."""
    return run_steps(_steps())


def run_steps(steps: list[dict]) -> list[TenantState]:
    """Fold a list of step records into states. Every counter is accumulated
    here from the ledgers, so a failure scenario (``app/scenarios.py``) that
    changes only the card's mode gets its numbers from the same arithmetic."""
    states: list[TenantState] = []
    elapsed = 0
    attempts_total = 0
    changes_from_host = 0
    reads = 0
    changes_from_operator = 0
    sent = forwarded = dropped = via_arm = in_hardware = 0
    for i, s in enumerate(steps):
        elapsed += s["duration"]
        mode: str = s["mode"]
        tasks = (
            tasks_under(mode, s["task_ids"])
            if mode in SOFTWARE_HOME and s["task_ids"] != () else []
        )
        attempts = attempts_under(mode, s["attempt_ids"]) if s["attempt_ids"] else []
        batches: list[PacketBatch] = s["batches"]

        attempts_total += len(attempts)
        changes_from_host += policy_changes(attempts)
        reads += state_reads(attempts)
        changes_from_operator += 1 if s["operator_change"] else 0

        for b in batches:
            sent += b.count
            if b.verdict == "forward":
                forwarded += b.count
            else:
                dropped += b.count
            if b.path == "arm":
                via_arm += b.count
            else:
                in_hardware += b.count

        on_host = host_cores_spent_on_infrastructure(tasks)
        states.append(
            TenantState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                dpu_mode=mode,
                dpu_up=s["dpu_up"],
                host_powered=s["host"],
                tenant_has_root=s["root"],
                host_hostile=s["hostile"],
                quarantined=s["quarantined"],
                tasks=tasks,
                attempts=attempts,
                batches=batches,
                host_cores_spent_on_infrastructure=on_host,
                host_cores=HOST_CORES,
                host_cores_for_tenant=(HOST_CORES - on_host) if s["host"] else 0,
                dpu_arm_cores_busy=dpu_cores_busy(tasks),
                host_attempts_total=attempts_total,
                policy_changes_from_host=changes_from_host,
                host_reads_of_dpu_state=reads,
                policy_rules=s["rules"],
                # The version is a ledger, not a label: every change from
                # either side moves it by one.
                policy_version=changes_from_operator + changes_from_host,
                policy_changes_from_operator=changes_from_operator,
                packets_from_host=sent,
                packets_forwarded=forwarded,
                packets_dropped=dropped,
                packets_via_arm=via_arm,
                packets_in_hardware=in_hardware,
                flows_offloaded=s["offloaded"],
                packets_forwarded_at_step=sum(
                    b.count for b in batches if b.verdict == "forward"
                ),
                packets_dropped_at_step=sum(
                    b.count for b in batches if b.verdict == "drop"
                ),
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
