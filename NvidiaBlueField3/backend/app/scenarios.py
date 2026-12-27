"""Failure scenarios for the BlueField-3 twin: pure traces beside the happy path.

``engine.simulate()`` is the tenancy with the card restricted before the host
is powered. This module holds what happens when that one step is skipped,
under the same rules as the engine: no FastAPI, no IO, no timers, no
randomness, the same ``TenantState`` model, and the same fold
(``engine.run_steps``) computing every counter from the ledgers.

The one scenario is **left in DPU mode**. The happy path's second zero
(policy changes from the host) belongs to Zero Trust mode, which an operator
has to set. Here the operator never runs the restriction, so the card stays
in the mode DPU models ship in, and the same six attempts are adjudicated by
the same function under that mode. Nothing else about the trace's inputs
changes: the same tasks, the same packets, the same attempts in the same
order.

What must still hold, and does:

* every attempt is counted (six made, as on the happy path);
* the policy ledger still closes on every step:
  ``policy_version == policy_changes_from_operator + policy_changes_from_host``,
  so each change is attributed to the side that made it;
* the totals equal the DPU-mode row of ``engine.mode_rows()``, which the
  happy path already prints beside its zero;
* the first hero counter is untouched: the infrastructure software still runs
  on the card, so host cores spent on infrastructure stays 0.

How the behaviour is grounded. NVIDIA's modes page lists DPU mode as
"Host-trusted", says the host administrator can update the firmware and
change the mode of operation there, and names the five operations Zero Trust
mode can take from the host. NVIDIA's mlxprivhost manual shows an
unrestricted host as PRIVILEGED with every disable flag FALSE. NVIDIA
publishes no per-capability table for the unrestricted modes, so "all five
channels work" is this twin's reading of those statements. Splitting the five
into three changes and two reads, the forbidden burst still being dropped
after the management attempts succeed, and the quarantine landing anyway are
all this twin's reading too, and the scenario's own copy says so.

The sources are the ones the anatomy already cites, looked up by address, so
this module cites no URL of its own.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import _steps, run_steps, simulate
from .leveling import L
from .models import ModeRow, Scenario, SourceLink, TenantState

HEALTHY = "healthy"
LEFT_IN_DPU_MODE = "left-in-dpu-mode"

#: The mode the card stays in, and the mode the happy path sets.
SHIPPING_MODE = "dpu"
RESTRICTED_MODE = "zero-trust"

#: The failure trace keeps the happy path's phases, in the same order.
PHASES = [
    "off", "dpuboot", "lockdown", "program", "handover", "firstpacket",
    "fastpath", "compromise", "quarantine", "limits", "aftermath",
]

SKIPPED_LABEL = "The lockdown is skipped, and the card stays in the mode it shipped in"
NO_RESTART_LABEL = "No power cycle follows, because nothing was set that needs one"
HANDOVER_LABEL = "The host is handed to the tenant with the card still host-trusted"
BREACH_LABEL = "Root on the host tries five ways into the card, and all five work"
TRAFFIC_LABEL = "It sends traffic the old rules forbid, and the pipeline still drops it"
QUARANTINE_LABEL = "The operator sends a quarantine to a card the host can also change"
LIMITS_LABEL = "What is documented here, and what is this twin's reading"
ACCOUNT_LABEL = "The account, with the host's changes on it"


def _source(fragment: str) -> SourceLink:
    """One of the anatomy's own citations, found by a piece of its address."""
    return next(s for s in ANATOMY.sources if fragment in s.url)


SOURCES: list[SourceLink] = [
    _source("bluefield+modes+of+operation"),
    _source("mlxprivhost"),
    _source("dpf-zero-trust"),
]


def _rewrites() -> dict[tuple[str, int], dict]:
    """The steps whose words or lit blocks differ from the happy path, keyed
    by (phase, occurrence within the phase). Every other step is the happy
    path's own record with the mode changed."""
    return {
        ("lockdown", 0): dict(
            label=SKIPPED_LABEL,
            description=L(
                novice=(
                    "On the healthy run, this is the moment the cloud company "
                    "(the operator) sends one command to the card, called a "
                    "DPU, that takes away the powers a server normally has "
                    "over its own network card. In this run nobody sends it. "
                    "Perhaps a setup script stopped early, or the card was "
                    "swapped and set up by hand. Nothing looks wrong. The "
                    "card has started, its own small computer is running, "
                    "and every light is green. But the card is still in the "
                    "setting it left the factory in, which NVIDIA calls DPU "
                    "mode and labels as trusting the host, the server it is "
                    "plugged into. The server is still switched off, so "
                    "nothing has been tried yet and both counters read 0. "
                    "The one second shown is made up for the example."
                ),
                standard=(
                    "On the happy path the operator runs the mlxprivhost "
                    "restriction here and power cycles the card on the next "
                    "step. In this scenario neither happens: a provisioning job that "
                    "stopped early or a card replaced by hand is enough. "
                    "Nothing reports an error, because nothing is broken. "
                    "The card stays in DPU mode, the default for DPU models. "
                    "NVIDIA's modes page lists that mode as host-trusted and "
                    "says the host administrator can update the firmware and "
                    "change the mode of operation, and its mlxprivhost "
                    "manual shows an unrestricted host as PRIVILEGED with "
                    "every disable flag FALSE. The Arm side still owns the "
                    "embedded switch, which is all DPU mode promises. The "
                    "host is still off, so the attempt ledger is empty and "
                    "both hero counters read 0. The mode in the trace state "
                    "stays dpu. The one second shown is illustrative."
                ),
                expert=(
                    "mlxprivhost never run. Mode stays ECPF, host-trusted "
                    "per NVIDIA. No error raised. Host off, ledgers empty."
                ),
            ),
            active_regions=["dpu-os", "arm-cores"],
            duration=1_000, cost=2,
        ),
        ("lockdown", 1): dict(
            label=NO_RESTART_LABEL,
            description=L(
                novice=(
                    "On the healthy run the card is now switched off and on "
                    "again, because NVIDIA says the locking command only "
                    "takes hold after a restart. That restart is the longest "
                    "wait of the healthy run, four minutes in this twin. "
                    "Here the command was never given, so there is nothing "
                    "for a restart to apply, and nobody does one. The card "
                    "simply stays up. Notice what that means: this run "
                    "reaches the customer four minutes sooner than the "
                    "healthy one. A setup that skips the lock is not slower "
                    "or noisier than one that does it properly. It is "
                    "quicker, and every light is still green. The server is "
                    "still switched off and both counters still read 0. The "
                    "one second shown is made up for the example."
                ),
                standard=(
                    "On the happy path the operator power cycles the card "
                    "here, because NVIDIA says the restriction takes effect "
                    "only after the Arm and NIC parts are reset. That power "
                    "cycle is the happy path's longest stage, 240 seconds in "
                    "this twin. With no restriction set there is nothing for "
                    "a restart to apply, so none happens and the card stays "
                    "up in DPU mode. The skipped lockdown therefore costs "
                    "nothing at the time and saves four minutes of "
                    "provisioning, which is the twin's reading of why the "
                    "omission is easy to miss. The host is still off, the "
                    "attempt ledger is empty and both hero counters read 0. "
                    "The one second shown is illustrative."
                ),
                expert=(
                    "No restrict set, so no power cycle. Card stays up, "
                    "ECPF, host-trusted. 240 s saved. Host off."
                ),
            ),
            active_regions=["dpu-os", "arm-cores"],
            duration=1_000, cost=1,
        ),
        ("handover", 0): dict(
            label=HANDOVER_LABEL,
            description=L(
                novice=(
                    "The operator now switches the server on and gives it to "
                    "a customer, the tenant, with full control of it (root). "
                    "Everything works exactly as it does on the healthy run. "
                    "The server sees a network connection and a disk that "
                    "the card pretends to be, and it starts from that disk. "
                    "The cloud company's own software, three programs, runs "
                    "on 5 of the card's 16 small processor cores and uses "
                    "none of the customer's 64. So the first counter, host "
                    "cores spent on infrastructure, is still 0. That is the "
                    "trap in this run: a card that was never locked behaves "
                    "the same as a locked one until somebody tests the lock. "
                    "The core counts are made up for the example."
                ),
                standard=(
                    "The card is programmed but not restricted, and the "
                    "operator powers the host on through the server's own "
                    "management controller. The host enumerates the same two "
                    "PCIe functions, a network interface and an emulated "
                    "NVMe disk served by SNAP, boots from that volume, and "
                    "the tenant is given root. The task ledger is the happy "
                    "path's: three software tasks in the DPU's operating "
                    "system on 5 of its 16 Arm cores, three in the hardware "
                    "pipeline on none, and none in a host-side region. Host "
                    "cores spent on infrastructure is 0 and host cores for "
                    "the tenant is 64. Nothing at this step distinguishes "
                    "this card from a restricted one. The difference is a "
                    "privilege level nobody has exercised yet. Booting from "
                    "a SNAP volume is this twin's representative design, "
                    "and the core counts are illustrative."
                ),
                expert=(
                    "Host on, tenant root, ECPF unrestricted. Tasks as "
                    "healthy: host infra cores 0 of 64, DPU 5 of 16."
                ),
            ),
        ),
        ("compromise", 0): dict(
            label=BREACH_LABEL,
            description=L(
                novice=(
                    "The server has turned hostile. Someone with full "
                    "control of it installs the card maker's own management "
                    "tools and tries the same five ways into the card as on "
                    "the healthy run. This time every one works, because "
                    "the card was left trusting the server. Three of them "
                    "change who is in charge: the server sends the card a "
                    "new operating system, writes new built-in software "
                    "(firmware) onto it, and makes itself the owner of the "
                    "network sockets. Two of them only look: reading the "
                    "card's counters and starting its tracing tool. The twin "
                    "counts all of it. Attempts from the host: 5. Policy "
                    "changes from the host: 3. Reads of the card's state: 2. "
                    "The rule set's version number moves from 1 to 4, one "
                    "step for each change, and all three are marked as "
                    "coming from the server and not from the cloud company. "
                    "NVIDIA documents that the server is trusted in this "
                    "setting. That each of the five works, one by one, is "
                    "this twin's reading of that."
                ),
                standard=(
                    "The host is hostile, with root, and tries the same five "
                    "management channels in the same order. The one function "
                    "that refused them all on the happy path adjudicates "
                    "them again from the card's mode, and in DPU mode the "
                    "host's privilege set holds all five, so each outcome is "
                    "allowed. Three replace or bypass the operator's policy: "
                    "a new operating-system image pushed to the DPU over "
                    "RShim, altered firmware flashed, and the host made "
                    "owner of the ports. Two observe: the hardware counters "
                    "and the firmware tracer. The ledger counts every one: "
                    "5 attempts, 3 policy changes from the host, 2 reads of "
                    "the card's state. The policy version is a ledger and "
                    "not a label, so it moves from 1 to 4, and the identity "
                    "still closes: 4 equals 1 change from the operator plus "
                    "3 from the host. These are the numbers the middle row "
                    "of the mode table has shown all along. NVIDIA documents "
                    "the host-trusted label, the firmware update and the "
                    "mode change from the host. It publishes no table of "
                    "what an unrestricted host can do channel by channel, so "
                    "that all five succeed is this twin's reading."
                ),
                expert=(
                    "ECPF unrestricted: 5 attempts, 5 allowed. 3 changes, "
                    "2 reads. Policy v4 = 1 operator + 3 host."
                ),
            ),
        ),
        ("compromise", 1): dict(
            label=TRAFFIC_LABEL,
            description=L(
                novice=(
                    "The sixth attempt is to send data where the rules say "
                    "it must not go: 5,000 pieces of data (packets) to "
                    "another customer's addresses, a made-up number. In this "
                    "twin they are still thrown away. The twin judges every "
                    "attempt separately, by which route it used and what "
                    "setting the card is in, and the rules that were loaded "
                    "into the card's packet hardware before the break-in are "
                    "still there at this moment. So 5,000 more packets are "
                    "counted as sent and 5,000 more as dropped, and the "
                    "packet sums still add up. Do not read this as safety. "
                    "A server that has just replaced the card's operating "
                    "system can go on to replace those rules, and this twin "
                    "does not play that next move. Six attempts are now "
                    "counted, with 3 changes from the host."
                ),
                standard=(
                    "The sixth attempt is on the data path: 5,000 packets in "
                    "50 new flows to addresses outside the tenant's overlay, "
                    "illustrative figures. The engine adjudicates each "
                    "attempt on its own channel from the mode alone, and in "
                    "DPU mode a policy the host did not write still sits in "
                    "the pipeline, so the burst is dropped: 50 first packets "
                    "denied on the Arm cores and 4,950 dropped in hardware. "
                    "Both packet identities still close. This is the twin's "
                    "reading and the weakest claim in the scenario. A host "
                    "that has pushed its own image to the card and owns the "
                    "ports can rewrite those rules, and the trace does not "
                    "model that follow-on step, so the drop here shows only "
                    "that the old rules had not yet been replaced. Six "
                    "attempts made, 3 policy changes from the host, 2 reads."
                ),
                expert=(
                    "Burst still dropped by the pre-breach rules: 50 Arm, "
                    "4,950 hardware. Twin's reading; follow-on rewrite not "
                    "modelled. 6 attempts, 3 host changes."
                ),
            ),
        ),
        ("quarantine", 0): dict(
            label=QUARANTINE_LABEL,
            description=L(
                novice=(
                    "The cloud company notices the blocked traffic and does "
                    "what it does on the healthy run. It sends new, strict "
                    "rules to the card through the card's private "
                    "management socket: keep the startup disk, drop "
                    "everything else. In this twin the new rules arrive and "
                    "another 2,000 packets are dropped. The version number "
                    "is now 5, and the twin can say exactly why: 2 changes "
                    "came from the cloud company and 3 from the server. On "
                    "the healthy run the server had no say in this. Here it "
                    "does. It holds the same powers over the card that it "
                    "used a moment ago, so it could undo the quarantine. "
                    "The twin does not act out that fight. The quarantine "
                    "itself is this twin's example, not a procedure NVIDIA "
                    "describes."
                ),
                standard=(
                    "The operator responds as on the happy path and replaces "
                    "the tenant's policy with a quarantine over the "
                    "out-of-band port. In this trace the change lands and "
                    "the next 2,000 packets are dropped in hardware. The "
                    "ledger attributes every change to its side: policy "
                    "version 5 equals 2 changes from the operator plus 3 "
                    "from the host. What the happy path could say at this "
                    "step, that the host cannot object, is no longer true. "
                    "The host holds every privilege it used two steps ago "
                    "and can undo the quarantine, or switch the card to NIC "
                    "mode from its own command line, which NVIDIA documents "
                    "as available by default in DPU mode. The trace does not "
                    "model that contest: it stops at the operator's change "
                    "and says who else could have made one. The quarantine "
                    "is this twin's representative response, not a "
                    "documented NVIDIA procedure."
                ),
                expert=(
                    "Quarantine lands over OOB. Policy v5 = 2 operator + 3 "
                    "host. Host retains the privileges to revert it; not "
                    "modelled."
                ),
            ),
        ),
        ("limits", 0): dict(
            label=LIMITS_LABEL,
            description=L(
                novice=(
                    "It is worth being exact about what is known here. "
                    "NVIDIA's documents say three things this run rests on. "
                    "Cards of this kind leave the factory in DPU mode. In "
                    "that mode the server is trusted, and its administrator "
                    "can update the card's built-in software and change the "
                    "card's mode. And the locked setting, Zero Trust mode, "
                    "is the one that can block five named things. The rest "
                    "is this twin's own reading: that all five work one by "
                    "one in the factory setting, that three of them count as "
                    "changes and two as looks, that the forbidden data was "
                    "still dropped, and that the quarantine arrived. The "
                    "twin also cannot see inside the card. After the server "
                    "has replaced the card's operating system, nothing the "
                    "card reports can be trusted, and that includes the "
                    "counters on this page."
                ),
                standard=(
                    "What is documented: DPU models ship in DPU mode; "
                    "NVIDIA's mode table calls that mode host-trusted; the "
                    "host administrator can update the firmware and change "
                    "the mode of operation there; Zero Trust mode is what "
                    "restricts port ownership, hardware counters, the "
                    "tracer, RShim and firmware flashing; and an "
                    "unrestricted host reads PRIVILEGED in mlxprivhost. "
                    "What is this twin's reading: that each of the five "
                    "channels succeeds individually in DPU mode, the split "
                    "into three changes and two reads, the forbidden burst "
                    "still being dropped by the old rules, and the "
                    "quarantine landing. The scenario also inherits the "
                    "happy path's blind spot and makes it worse. The "
                    "counters do not see inside the card, and here the host "
                    "has pushed the card a new operating-system image, so "
                    "from the breach on every figure the card reports comes "
                    "from software the host may have chosen. The zero for "
                    "host cores spent on infrastructure still holds, and it "
                    "is no comfort: where the software runs was never what "
                    "failed."
                ),
                expert=(
                    "Documented: ECPF default, host-trusted, host firmware "
                    "update and mode change. Twin's reading: per-channel "
                    "outcomes, 3/2 split, drop, quarantine. Card state "
                    "untrusted after the RShim push."
                ),
            ),
        ),
        ("aftermath", 0): dict(
            label=ACCOUNT_LABEL,
            description=L(
                novice=(
                    "The account. Six attempts were made from the server and "
                    "all six were counted. Three changed the card, two read "
                    "from it, and one, the forbidden data, was dropped. The "
                    "rule set is at version 5: 2 changes from the cloud "
                    "company and 3 from the server, and the twin never mixed "
                    "the two up. The cloud company's software used 0 of the "
                    "customer's processor cores on all fourteen steps. On "
                    "the healthy run the server is wiped and the card needs "
                    "nothing. Here the card cannot be trusted either. It has "
                    "to be rebuilt from the cloud company's side, through "
                    "the card's own management socket, and then locked, "
                    "which NVIDIA says needs a restart of the card. One "
                    "skipped command made the difference between 0 and 3."
                ),
                standard=(
                    "The account. Six attempts, all counted: 3 policy "
                    "changes from the host, 2 reads of the card's state, and "
                    "one burst dropped. Policy version 5 equals 2 operator "
                    "changes plus 3 host changes on the last step, and the "
                    "same identity held on every step before it. Packets: "
                    "1,007,001 from the host equals 1,000,001 forwarded plus "
                    "7,000 dropped, and equals 51 by way of the Arm cores "
                    "plus 1,006,950 in hardware, the happy path's figures. "
                    "Host cores spent on infrastructure: 0 on all fourteen "
                    "steps. On the happy path the host is wiped and the DPU "
                    "needs nothing. Here the DPU has taken an image and "
                    "firmware from a hostile host, so it is reprovisioned "
                    "through its own management controller over the "
                    "out-of-band network and then restricted, which NVIDIA "
                    "says takes effect after a reset, with a power cycle "
                    "recommended. The only input that differs from the "
                    "happy path is the mode, and the mode is one command "
                    "that was not run."
                ),
                expert=(
                    "6 attempts: 3 changes, 2 reads, 1 drop. Policy v5 = 2 "
                    "operator + 3 host. Host infra cores 0 of 14 steps. "
                    "Reprovision the DPU out of band, then restrict."
                ),
            ),
        ),
    }


def left_in_dpu_mode_steps() -> list[dict]:
    """The happy path's step records with the restriction never applied.

    Every step that ran in Zero Trust mode runs in DPU mode instead. Tasks,
    attempts, packet batches, rule counts and operator changes are the happy
    path's own, untouched: the outcomes change because ``adjudicate`` is
    given a different mode, and for no other reason.
    """
    rewrites = _rewrites()
    seen: dict[str, int] = {}
    out: list[dict] = []
    for record in _steps():
        phase = record["phase"]
        occurrence = seen.get(phase, 0)
        seen[phase] = occurrence + 1
        step = dict(record)
        if step["mode"] == RESTRICTED_MODE:
            step["mode"] = SHIPPING_MODE
        step.update(rewrites.get((phase, occurrence), {}))
        out.append(step)
    return out


def simulate_left_in_dpu_mode() -> list[TenantState]:
    """The tenancy on a card nobody restricted."""
    return run_steps(left_in_dpu_mode_steps())


def mode_rows_for(scenario: str, rows: list[ModeRow]) -> list[ModeRow]:
    """The mode table with "(this trace)" on the row the scenario plays.

    The engine labels the Zero Trust row as this trace, which is true of the
    happy path only. The numbers are never touched."""
    if scenario != LEFT_IN_DPU_MODE:
        return rows
    marker = " (this trace)"
    out: list[ModeRow] = []
    for row in rows:
        label = row.label.replace(marker, "")
        if row.id == SHIPPING_MODE:
            label += marker
        out.append(row.model_copy(update={"label": label}))
    return out


SCENARIOS: list[Scenario] = [
    Scenario(
        id=HEALTHY,
        name="Restricted before handover",
        summary=L(
            novice=(
                "The cloud company locks the card before the customer's "
                "server is switched on, and six attempts from the server "
                "change nothing."
            ),
            standard=(
                "The operator sets Zero Trust mode before the host is "
                "powered. Six attempts from the host, 0 policy changes."
            ),
            expert="Zero Trust set before handover. 6 attempts, 0 changes.",
        ),
        phases=PHASES,
    ),
    Scenario(
        id=LEFT_IN_DPU_MODE,
        name="Left in DPU mode",
        summary=L(
            novice=(
                "Nobody locks the card, so it stays in the setting it left "
                "the factory in, and three of the same six attempts change "
                "it."
            ),
            standard=(
                "The restriction is never run and the card stays in its "
                "shipping mode. The same six attempts give 3 policy changes "
                "from the host and 2 reads."
            ),
            expert="mlxprivhost skipped. Same 6 attempts: 3 changes, 2 reads.",
        ),
        intro=L(
            novice=(
                "This is the same server, the same customer and the same "
                "six attempts as the healthy run, with one command left "
                "out. The cloud company never locks the card, so it stays "
                "in the setting it left the factory in, where it trusts the "
                "server it is plugged into. Play the trace and watch the "
                "second counter, policy changes from the host. It stays at "
                "0 until the server turns hostile, and then it does not. "
                "Every attempt is still counted, and every change is marked "
                "with who made it. Packet counts, core counts and times are "
                "made up for the example."
            ),
            standard=(
                "The same tenancy with one step missing: the operator never "
                "runs the restriction, so the card stays in DPU mode, the "
                "default for DPU models. The tasks, the packets and the six "
                "attempts are the happy path's, adjudicated by the same "
                "function under the other mode. Watch policy changes from "
                "the host: 0 until the compromise, then 3, with the policy "
                "version moving by exactly the changes each side made. Host "
                "cores spent on infrastructure stays 0 throughout, which is "
                "why nothing looks wrong before the breach. Packet counts, "
                "core counts and timings are illustrative."
            ),
            expert=(
                "Same tenancy, restriction never applied. Same ledgers "
                "under ECPF: 6 attempts, 3 host changes, 2 reads, policy "
                "v5 = 2 + 3. Host infra cores still 0. Illustrative counts."
            ),
        ),
        reading=L(
            novice=(
                "What NVIDIA's documents say: these cards leave the factory "
                "in DPU mode, that mode trusts the server, and the server's "
                "administrator can update the card's built-in software and "
                "change its mode. What is this twin's own reading: that "
                "each of the five ways in works one by one, that three "
                "count as changes and two as looks, that the forbidden data "
                "is still dropped, and that the quarantine still arrives."
            ),
            standard=(
                "Documented by NVIDIA: DPU models default to DPU mode; the "
                "mode table lists it as host-trusted; the host administrator "
                "can update the firmware and change the mode of operation; "
                "an unrestricted host reads PRIVILEGED in mlxprivhost. This "
                "twin's reading: each of the five channels succeeding "
                "individually, the three-change and two-read split, the "
                "forbidden burst still being dropped, and the quarantine "
                "landing."
            ),
            expert=(
                "Documented: ECPF default, host-trusted, host firmware "
                "update and mode change. Twin's reading: per-channel "
                "outcomes, 3/2 split, drop, quarantine."
            ),
        ),
        phases=PHASES,
        sources=SOURCES,
    ),
]

#: Scenario id -> the pure function that produces its trace.
TRACES = {
    HEALTHY: simulate,
    LEFT_IN_DPU_MODE: simulate_left_in_dpu_mode,
}
