"""Failure scenario: encrypted source data keeps arriving at the appliance.

``simulate_encrypted()`` is a third pure trace beside ``engine.simulate()``:
no FastAPI, no IO, no timers, no randomness. It starts from the engine's own
attack step and keeps the backup schedule running. Served by
``GET /api/lifecycle?scenario=encrypted-nightly`` (the default parameters) and
``POST /api/lifecycle/encrypted`` (any others).

What Dell documents, and what this module assumes:

- Encrypted data deduplicates poorly: "the encryption algorithm causes the
  entire contents of the file to change" (Dell KB 000064270, which lists low
  global 1x-4x and local 1x-1.5x compression for precompressed or encrypted
  data). Assumption: newly encrypted data is stored 1:1, the worst end.
- A full active tier takes no new data, backups may fail, and the file system
  can go read-only (Dell KB 000054303).
- PowerProtect Data Manager: a later backup of a virtual machine with Changed
  Block Tracking reads only the changes since the last backup. So the night
  after the attack is as large as what the ransomware rewrote, not the whole
  estate. A client that sends whole files would send more over the network;
  the segments that did not change would still deduplicate. Assumption:
  ``share`` is the part of the estate rewritten as ciphertext.
- ``re_encrypt`` (ransomware rewrites the same data every night) is a what-if.

The ledger closes on every step:

    stored = locked + ciphertext + normal new data

All sizes, shares, capacities and hours are illustrative.
"""

from __future__ import annotations

from .engine import simulate
from .leveling import L
from .models import EncryptedState, ScenarioInfo, SourceLink

SCENARIO_ID = "encrypted-nightly"

PRIMARY_TB = 100        # the estate: the engine's first full backup
NIGHT_LOGICAL_TB = 20   # an ordinary night, as in the engine's last step
NIGHT_UNIQUE_TB = 1     # of which genuinely new
ALERT_PERCENT = 90      # Dell's documented example space-alert threshold

DEFAULT_SHARE = 0.25
DEFAULT_USABLE_TB = 100  # one encrypted night fits, nightly re-encryption does not
DEFAULT_NIGHTS = 3
MIN_SHARE, MAX_SHARE = 0.05, 1.0
MIN_USABLE_TB, MAX_USABLE_TB = 30, 200
MIN_NIGHTS, MAX_NIGHTS = 1, 14

SPACE_ALERT = "Space usage in Data Collection has exceeded 90% threshold"

SOURCES = [
    SourceLink(
        label="Dell KB 000064270: poor deduplication and compression ratios, including encrypted data",
        url="https://www.dell.com/support/kbdoc/en-us/000064270/",
    ),
    SourceLink(
        label="Dell KB 000054303: how to solve high space consumption on Data Domain",
        url="https://www.dell.com/support/kbdoc/en-us/000054303/data-domain-how-to-resolve-issues-with-high-space-utilisation-or-a-lack-of-available-capacity-on-data-domain-restorers-ddrs",
    ),
    SourceLink(
        label="Dell white paper: PowerProtect Data Manager virtual machine backup and recovery (Changed Block Tracking)",
        url="https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1",
    ),
]

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    title="Encrypted backups fill the appliance",
    summary=L(
        novice=(
            "Ransomware scrambles part of the company's data and nobody stops "
            "the nightly backups. Scrambled data looks brand new to the backup "
            "appliance, so it cannot store it once and point at it again. Every "
            "scrambled terabyte takes a whole terabyte of space, and the locked "
            "backups cannot be deleted to make room."
        ),
        standard=(
            "Ransomware encrypts part of the estate and the backup schedule keeps "
            "running. Ciphertext does not deduplicate, so it lands on the Data "
            "Domain at full size, the ratio collapses, and the locked restore "
            "points cannot be deleted to make room."
        ),
        expert=(
            "Schedule runs on after detonation: ciphertext lands about 1:1, "
            "ratio collapses, locked points cannot be expired."
        ),
    ),
    hero="Dedupe ratio, and free space on the appliance",
    is_failure=True,
    intro=L(
        novice=(
            "This page picks up at the ransomware attack and asks what happens if "
            "the backups simply carry on. The appliance keeps repeated data only "
            "once (deduplication). Scrambled data never repeats, so it takes its "
            "full size. Change how much was scrambled, how big the appliance is, "
            "and whether the scrambling happens again each night."
        ),
        standard=(
            "The attack has happened and the backup policy is still on. Set how "
            "much of the 100 TB estate was encrypted, the appliance's usable "
            "capacity, how many nights run, and whether the data is encrypted "
            "again each night. The signal to act on is the dedupe ratio falling."
        ),
        expert=(
            "Post-detonation schedule, 100 TB primary. Vary encrypted share, "
            "usable capacity, nights and nightly re-encryption."
        ),
    ),
    counters_note=L(
        novice=(
            "Protected (logical) is what the backups say they hold. Stored is the "
            "space really used. Their ratio is deduplication, and it falls when "
            "scrambled data arrives. All sizes are illustrative, and the appliance "
            "size is made up for this story. No particular ratio is a proven "
            "alarm level."
        ),
        standard=(
            "Logical over stored is the dedupe ratio. The capacity, the sizes, the "
            "25 TB held under Retention Lock and the 1:1 storage of ciphertext are "
            "illustrative assumptions. A falling ratio is a reason to look; no "
            "detection threshold is claimed."
        ),
        expert=(
            "Sizes, capacity, 25 TB locked and 1:1 ciphertext are illustrative. "
            "No detection threshold claimed."
        ),
    ),
    sources=SOURCES,
)


def _night_need(night: int, cipher_tb: int, re_encrypt: bool) -> tuple[int, int]:
    """(ciphertext, total new physical data) one night asks the appliance for."""
    cipher = cipher_tb if night == 1 or re_encrypt else 0
    return cipher, cipher + NIGHT_UNIQUE_TB


def _fill_night(start_tb: int, usable_tb: int, cipher_tb: int, re_encrypt: bool) -> int:
    """The first night whose data does not fit, if the schedule never stops."""
    stored, night = start_tb, 0
    while stored <= usable_tb:
        night += 1
        stored += _night_need(night, cipher_tb, re_encrypt)[1]
    return night


def _ratio(logical: int, stored: int) -> float:
    return round(logical / stored, 1)


def simulate_encrypted(
    share: float = DEFAULT_SHARE,
    usable_tb: int = DEFAULT_USABLE_TB,
    nights: int = DEFAULT_NIGHTS,
    re_encrypt: bool = False,
) -> list[EncryptedState]:
    """The attack, then each night's backup, ending full or held by a pause."""
    attack = next(s for s in simulate() if s.phase == "attack")
    e = round(share * PRIMARY_TB)
    cap = usable_tb
    locked = attack.stored_tb  # assumption: every pre-attack point is locked
    fills = _fill_night(attack.stored_tb, cap, e, re_encrypt)

    logical, stored = attack.logical_tb, attack.stored_tb
    cipher = new = 0
    trace: list[EncryptedState] = []

    def add(phase: str, night: int, label: str, description: str, regions: list[str], **rest) -> None:
        over = stored * 100 >= ALERT_PERCENT * cap
        trace.append(
            EncryptedState(
                step=len(trace),
                phase=phase,
                label=label,
                description=description,
                active_regions=regions,
                logical_tb=logical,
                stored_tb=stored,
                elapsed_hours=attack.elapsed_hours + 24 * night + (1 if phase == "held" else 0),
                capacity_tb=cap,
                free_tb=cap - stored,
                night=night,
                locked_tb=locked,
                encrypted_tb=cipher,
                new_tb=new,
                ratio=_ratio(logical, stored),
                fills_on_night=fills,
                failed_regions=["dd-prod"] if over else [],
                alerts=[SPACE_ALERT] if over else [],
                **rest,
            )
        )

    start_ratio = _ratio(logical, stored)
    again = "the ransomware encrypts it again every night" if re_encrypt else "it is encrypted once"
    add(
        "attack", 0,
        f"Ransomware encrypts {e} TB of the estate, and the schedule keeps running",
        L(
            novice=(
                f"Ransomware has scrambled {e} of the estate's 100 terabytes, and "
                "nobody has switched off the backup schedule yet. In this run "
                f"{again}. The appliance holds {stored} terabytes of a {cap} "
                "terabyte usable size. The older backups are locked: nobody can "
                "delete them before their date, which is good for recovery and "
                "also means they cannot make room. The vault on the right is not "
                "touched by any of this while its gap stays closed."
            ),
            standard=(
                f"{e} TB of the 100 TB estate is now ciphertext and the backup "
                f"policy is still running; in this run {again}. The appliance "
                f"holds {stored} TB of {cap} TB usable at {start_ratio}:1. Those "
                f"{stored} TB of restore points are under Retention Lock (an "
                "assumption of this scenario), so they cannot be deleted to make "
                "room. The vault is unaffected until the next time it opens the gap."
            ),
            expert=(
                f"{e} TB of 100 TB encrypted, policy still active; {again}. "
                f"{stored}/{cap} TB at {start_ratio}:1, all pre-attack points "
                "locked. Vault unaffected until the next gap opening."
            ),
        ),
        ["workload-vm", "workload-db"],
        cycle_cost=2,
    )

    for night in range(1, nights + 1):
        wanted_cipher, need = _night_need(night, e, re_encrypt)
        before, free = stored, cap - stored
        if need > free:
            written_cipher = min(wanted_cipher, free)
            cipher += written_cipher
            new += free - written_cipher
            stored = cap
            add(
                "full", night,
                f"Night {night}: the appliance is full, and the operator pauses the affected policy",
                L(
                    novice=(
                        f"Night {night} brings {need} terabytes of new data and only "
                        f"{free} terabytes are free. The appliance fills to "
                        f"{cap} terabytes and the backups that did not fit fail, "
                        "including backups of healthy computers. A full appliance "
                        "can also turn read-only, which blocks deleting. The "
                        "operator pauses the backup policy for the scrambled "
                        "computers. That stops more scrambled data arriving but "
                        f"frees nothing. The {locked} terabytes of locked older "
                        "backups are still there. The vault keeps the copy it "
                        "sealed before the attack; the next time it opens the gap, "
                        "the scrambled data would be copied over as new data."
                    ),
                    standard=(
                        f"Night {night} asks for {need} TB and {free} TB is free. The "
                        f"active tier reaches {cap} TB: no new data can be written, "
                        "backups may fail and the file system can go read-only. The "
                        "operator pauses the policy for the affected clients, which "
                        f"stops the ciphertext and frees nothing. The {locked} TB of "
                        "locked restore points remain, and the twin counts none of "
                        "the failed night as protected data. The vault is unaffected "
                        "until the next gap opening; that sync would carry the "
                        "ciphertext across as new data."
                    ),
                    expert=(
                        f"Night {night}: {need} TB wanted, {free} TB free. {cap} TB "
                        "used, writes fail, possible read-only. Affected policy "
                        f"paused; {locked} TB locked stays. Vault clean until the "
                        "next sync."
                    ),
                ),
                ["backup-server", "dd-prod", "mgmt"],
                cycle_cost=3,
                policy_paused=True,
            )
            return trace

        stored += need
        cipher += wanted_cipher
        new += NIGHT_UNIQUE_TB
        logical += NIGHT_LOGICAL_TB + wanted_cipher
        ratio = _ratio(logical, stored)
        if wanted_cipher:
            label = f"Night {night}: {wanted_cipher} TB of ciphertext lands, {before} to {stored} TB stored"
            text = L(
                novice=(
                    f"Night {night}'s backup runs. It carries {wanted_cipher} "
                    "terabytes of scrambled data. The appliance has never seen any "
                    "of it, and scrambled data has no repeats to squeeze out, so it "
                    f"all takes space, plus the usual {NIGHT_UNIQUE_TB} terabyte of "
                    f"new data. Used space goes from {before} to {stored} terabytes "
                    f"and the ratio drops to {ratio}:1."
                ),
                standard=(
                    f"Night {night} sends {wanted_cipher} TB of ciphertext, which "
                    "matches no stored segment and does not compress (stored 1:1 "
                    f"here), plus the usual {NIGHT_UNIQUE_TB} TB of new data. "
                    f"Stored goes from {before} to {stored} TB of {cap} TB and the "
                    f"ratio falls to {ratio}:1. That fall is the signal to stop or "
                    "divert the backups."
                ),
                expert=(
                    f"Night {night}: {wanted_cipher} TB ciphertext at 1:1 plus "
                    f"{NIGHT_UNIQUE_TB} TB; {before} to {stored} TB of {cap}, "
                    f"{ratio}:1."
                ),
            )
        else:
            label = f"Night {night}: an ordinary night on top of the ciphertext, {stored} TB stored"
            text = L(
                novice=(
                    f"Night {night}'s backup finds nothing newly scrambled, so only "
                    f"the usual {NIGHT_UNIQUE_TB} terabyte is new: {stored} "
                    "terabytes used. The ratio creeps back up to "
                    f"{ratio}:1, but the scrambled data stays on the appliance."
                ),
                standard=(
                    f"Night {night} finds no newly encrypted blocks, so it adds the "
                    f"usual {NIGHT_UNIQUE_TB} TB: {stored} TB of {cap} TB stored. "
                    f"The ratio recovers only to {ratio}:1, against {start_ratio}:1 "
                    "before the attack, because the ciphertext is still held."
                ),
                expert=(
                    f"Night {night}: {NIGHT_UNIQUE_TB} TB new; {stored} of {cap} "
                    f"TB, {ratio}:1."
                ),
            )
        add(
            "night", night, label, text,
            ["workload-vm", "workload-db", "backup-server", "dd-prod"],
            cycle_cost=2,
        )

    add(
        "held", nights,
        f"The operator pauses the affected policy at {stored} of {cap} TB",
        L(
            novice=(
                f"After {nights} night(s) the operator pauses the backup policy for "
                "the scrambled computers. The appliance still has room: "
                f"{cap - stored} terabytes free. Healthy computers keep backing "
                "up. Had the schedule kept running, the appliance would have "
                f"filled on night {fills}. The vault keeps the copy it sealed "
                "before the attack; the next time it opens the gap, the scrambled "
                "data would be copied over as new data."
            ),
            standard=(
                f"After {nights} night(s) the operator pauses the policy for the "
                f"affected clients with {stored} of {cap} TB stored and "
                f"{cap - stored} TB free. Left running, this schedule would fill "
                f"the appliance on night {fills}. The vault is unaffected until "
                "the next gap opening; that sync would carry the ciphertext "
                "across as new data beside the clean copy."
            ),
            expert=(
                f"Affected policy paused after {nights} night(s): {stored}/{cap} "
                f"TB; unpaused, full on night {fills}. Vault clean until the next "
                "sync."
            ),
        ),
        ["backup-server", "dd-prod", "mgmt"],
        policy_paused=True,
    )
    return trace
