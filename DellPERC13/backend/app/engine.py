"""Pure write-path engine for the Dell PERC H975i (PERC 13) twin.

``simulate()`` returns the deterministic trace of one burst of writes carried
through a power cut: the energy pack charging while the controller runs in
write-through, write-back being allowed, the burst landing in cache and being
acknowledged, parity and the start of the flush, the server's power failing,
the cache being copied to flash on stored energy, days in the dark, power
returning, the preserved writes being flushed, and a consistent array. Same
purity rule as every twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock.

The trace is not authored numbers. ``_run`` is a small state machine: each
step lists operations (writes arrive, the controller services them, some are
flushed, power is cut, a share of the save is attempted, the controller goes
dark) and the machine applies them under two rules it enforces itself:

* a write is acknowledged from cache only if the energy pack holds at least
  the energy a worst-case save needs, with margin; otherwise the write goes
  to the drives first (write-through);
* cache memory is volatile: when the controller loses all power, whatever is
  still in it is gone, and if any of it had been acknowledged it is counted
  as lost.

So ``acknowledged_writes_lost`` is computed, and the same script run with no
stored energy and the first rule switched off (``policy_outcomes()``) loses
writes. The ledger, in whole writes, closes on every step:

    acknowledged == on_drives + in_cache + in_flash + lost

What is sourced and what is not. Dell's guide states the policies and the
conditions (write-back when the energy pack is present and in good
condition, write-through below the charge threshold, forced write-back as an
option), that the pack is a supercapacitor that recharges within a few
minutes, and that cached data is moved to flash on power loss and stays
there indefinitely. Dell publishes no cache size for the H975i ("Integrated
RAID cache"), no pack capacity and no save time, so every number below
(cache size, flash rate, watts, joules, latencies, counts, timings) is
illustrative, and the order of the restore is the twin's reading.
"""

from __future__ import annotations

from .leveling import L
from .models import EnergyBudget, PolicyOutcome, WriteState

#: Size of one write in the trace: one strip. Dell lists 64 KB as the H975i's
#: only strip size.
WRITE_KIB = 64

#: Cache the save has to cover, GB. Illustrative: Dell publishes no figure for
#: the H975i's integrated cache. 8 GB is the PERC 12 H965i's published cache,
#: borrowed here as a generous worst case.
CACHE_GB = 8.0

#: On-board flash that receives the save, GB. Illustrative; it must hold the
#: whole cache.
FLASH_GB = 16.0

#: How fast the cache can be written to flash, MB/s. Illustrative.
FLASH_WRITE_MB_S = 400.0

#: What the controller draws while saving (chip, cache and flash, nothing
#: else), W. Illustrative.
SAVE_WATTS = 15.0

#: Usable energy in a new, fully charged energy pack, J. Illustrative: Dell
#: publishes no capacity for the supercapacitor.
PACK_NEW_J = 800.0

#: Share of that energy an aged pack still holds. Illustrative.
PACK_AGED_FRACTION = 0.7

#: Write-back is allowed only when the pack holds this many times the energy
#: of a full save. Illustrative; Dell says only that there is a threshold.
ARM_MARGIN = 1.25

#: Charging power into the pack, W. Illustrative, chosen so a full charge
#: takes about two minutes (Dell: "within a few minutes").
CHARGE_WATTS = 6.0

#: Time from a write's arrival to its acknowledgement, microseconds.
#: Illustrative. Write-through on RAID 5 waits for two reads and two writes
#: on the drives; write-back waits for a copy into cache.
ACK_US_WRITE_BACK = 30.0
ACK_US_WRITE_THROUGH = 240.0

#: The trace's counts, in writes.
WARMUP_WRITES = 2_048
BURST_WRITES = 32_768
FLUSHED_BEFORE_CUT = 12_288
IN_FLIGHT_AT_CUT = 384

#: How long the server stays dark, ms (three days).
DARK_MS = 3 * 24 * 3600 * 1000


def save_seconds(cache_gb: float = CACHE_GB) -> float:
    """Time to copy the whole cache to flash."""
    return cache_gb * 1024.0 / FLASH_WRITE_MB_S


def save_joules(cache_gb: float = CACHE_GB) -> float:
    """Energy a full save needs: the controller's draw for as long as the
    copy takes."""
    return SAVE_WATTS * save_seconds(cache_gb)


def arm_threshold_joules() -> float:
    """The charge below which the controller will not acknowledge from cache."""
    return ARM_MARGIN * save_joules()


def energy_budget() -> EnergyBudget:
    """The arithmetic behind "the pack holds enough", for the UI and tests."""
    need = save_joules()
    aged = PACK_NEW_J * PACK_AGED_FRACTION
    return EnergyBudget(
        cache_gb=CACHE_GB,
        flash_write_mb_per_s=FLASH_WRITE_MB_S,
        save_seconds=round(save_seconds(), 3),
        save_watts=SAVE_WATTS,
        save_joules=round(need, 3),
        pack_new_joules=PACK_NEW_J,
        pack_aged_joules=round(aged, 3),
        arm_threshold_joules=round(arm_threshold_joules(), 3),
        margin_new=round(PACK_NEW_J / need, 3),
        margin_aged=round(aged / need, 3),
        basis=(
            "Energy needed = watts drawn while saving x (cache size / flash "
            "write rate). Every input is illustrative: Dell publishes no "
            "cache size for the H975i, no capacity for its supercapacitor "
            "and no save time. The 8 GB cache is the PERC 12 H965i's "
            "figure, borrowed as a worst case. What the sum shows is the "
            "shape of the design: the pack has to cover seconds, not hours."
        ),
    )


_FULL = "full"


def _steps() -> list[dict]:
    """The trace as prose plus operations; ``_run`` works out the numbers."""
    threshold = arm_threshold_joules()
    return [
        dict(
            phase="charge",
            label="Power on — the energy pack is empty, so the controller will not promise early",
            description=L(
                novice=(
                    "A server is switched on. Inside it is a RAID controller, "
                    "a card whose job is to make a group of drives behave "
                    "like one safe, fast drive. This card has a small store "
                    "of electrical energy attached, called an energy pack. "
                    "On this controller it is a supercapacitor, which holds "
                    "charge a little like a battery but fills in minutes. "
                    "Right now it is empty, because the server has been "
                    "switched off for a while and a supercapacitor leaks its "
                    "charge within hours or days. That matters for one "
                    "reason. The controller has a fast way of working in "
                    "which it tells the computer a piece of data is saved "
                    "while it is still only in the controller's own memory. "
                    "It will not work that way until the pack holds enough "
                    "energy to rescue that memory in a power cut. So it "
                    "starts in the slow, careful way. The counter to watch, "
                    "acknowledged writes lost, reads zero."
                ),
                plain=(
                    "The server powers on. Its RAID controller, a PERC "
                    "H975i, has an energy pack: a supercapacitor that can "
                    "run the controller for a few seconds with no outside "
                    "power. After a long time switched off the pack is "
                    "empty. Dell's guide says the controller uses its fast "
                    "mode, write-back, only when the pack is present and in "
                    "good condition, and falls back to write-through while "
                    "the pack is below its charge threshold. So the "
                    "controller starts in write-through and begins charging "
                    "the pack. iDRAC, the server's management controller, "
                    "shows the pack as charging. Acknowledged writes lost: "
                    "zero."
                ),
                standard=(
                    "The server powers on after a long time off. The "
                    "controller is a PERC H975i, and beside it sits its "
                    "energy pack, which on this generation is a "
                    "supercapacitor (the PERC 12 H965i used a battery). "
                    "Dell's guide says a supercapacitor discharges within "
                    "hours to days when the system is off, so the pack "
                    "starts empty. That decides how the controller treats "
                    "writes. In write-back mode it tells the host a write "
                    "is complete as soon as the data is in its cache; in "
                    "write-through it waits until the drives have it. "
                    "Dell's guide is plain about the condition: write-back "
                    "is used when the energy pack is present and in good "
                    "condition, and virtual disks move to write-through "
                    "while the pack is below its charge threshold. The "
                    "controller therefore comes up in write-through and "
                    "starts charging. iDRAC, the server's management "
                    "controller, reports the pack as charging. The pack's "
                    "capacity in joules is not published; the twin's "
                    "figures are illustrative."
                ),
                technical=(
                    "Cold boot, supercapacitor at 0 J (Dell: discharges in "
                    "hours to days when off). Dell's rule: write-back only "
                    "with the energy pack present and in good condition; "
                    "below the charge threshold, virtual disks run "
                    "write-through. Policy is write-through; charging "
                    "starts; iDRAC reports the pack charging. Capacity "
                    "unpublished, joules illustrative. "
                    "acknowledgedWritesLost = 0."
                ),
                expert=(
                    "Cold boot, pack 0 J, below threshold: write-through. "
                    "Charging. Lost = 0."
                ),
            ),
            active_regions=["server-power", "host", "idrac", "roc", "energy-pack"],
            ops=dict(power=True),
            duration=30_000, cost=1,
        ),
        dict(
            phase="charge",
            label="A write in write-through — to the drives first, then “done”",
            description=L(
                novice=(
                    "The computer saves some data while the pack is still "
                    "filling. Watch the order. The data crosses from the "
                    "server to the controller, the controller works out "
                    "where each piece goes and writes it to the drives, and "
                    "only when the drives have it does the controller "
                    "answer 'done'. This is called write-through. Nothing "
                    "is ever in doubt: if the power failed at any moment, "
                    "every piece of data the computer had been told was "
                    "saved really would be on the drives. The price is "
                    "time. With the kind of protection used here, called "
                    "RAID 5, changing one small piece of data means "
                    "reading two things from the drives and writing two "
                    "things back, and the computer waits for all four. In "
                    "this twin that takes 240 millionths of a second for "
                    "each write, a figure chosen for illustration. It is "
                    "the honest cost of having no energy in reserve."
                ),
                plain=(
                    "A first batch of writes arrives while the pack "
                    "charges. In write-through the controller sends each "
                    "one to the drives and acknowledges it only when the "
                    "drives have it. On RAID 5, a small write means reading "
                    "the old data and the old parity, then writing the new "
                    "data and the new parity: four drive operations before "
                    "the host hears 'done'. The twin puts that at 240 "
                    "microseconds a write (illustrative). All 2,048 writes "
                    "are acknowledged and all 2,048 are on the drives, so "
                    "nothing is exposed. This is the slow, safe path the "
                    "controller takes whenever the pack cannot back it."
                ),
                standard=(
                    "A batch of 2,048 writes arrives while the pack is "
                    "still charging, and shows what the fallback costs. In "
                    "write-through the controller acknowledges a write only "
                    "when, in Dell's words, the disk subsystem has received "
                    "all the data. On RAID 5 a small write is a "
                    "read-modify-write: read the old data and the old "
                    "parity, compute the new parity, write both. Four drive "
                    "operations stand between the host and its "
                    "acknowledgement, where write-back would need one copy "
                    "into cache. The twin sets that at 240 microseconds "
                    "against 30 (both illustrative; on NVMe drives the gap "
                    "is far smaller than it was on spinning disks, and it "
                    "is still a multiple). The ledger is trivial here and "
                    "that is the point: 2,048 acknowledged, 2,048 on the "
                    "drives, nothing held only by the controller. "
                    "Write-through never needs rescuing. It pays on every "
                    "write."
                ),
                technical=(
                    "2,048 x 64 KiB writes in write-through: acknowledged "
                    "after the drives have them. RAID 5 small write = 2 "
                    "reads + 2 writes before the ack; 240 us vs 30 us for "
                    "write-back (illustrative). Ledger: 2,048 acked = 2,048 "
                    "on drives; exposed 0."
                ),
                expert=(
                    "Write-through: 2,048 acked, 2,048 on drives, 240 us "
                    "(illustr.). Exposed 0."
                ),
            ),
            active_regions=[
                "server-power", "host", "host-link", "roc", "backplane",
                "drive-1", "drive-2", "drive-3", "drive-4", "energy-pack",
            ],
            ops=dict(arrive=WARMUP_WRITES, service=True, charge_to=0.3 * threshold),
            duration=1_000, cost=2,
        ),
        dict(
            phase="charge",
            label="The pack charges — write-back stays off until it can be backed",
            description=L(
                novice=(
                    "This is the wait, and it is the part of the story this "
                    "twin lingers on. The pack is filling. The controller "
                    "keeps asking one question: if the power went out this "
                    "instant, would there be enough stored energy to copy "
                    "all of my memory into a chip that keeps data without "
                    "power? Until the answer is yes, with some to spare, it "
                    "stays in the slow way of working. Nobody chose that "
                    "setting; the controller chooses it for itself. A "
                    "supercapacitor fills quickly. Dell says it typically "
                    "recharges within a few minutes, where the battery on "
                    "the previous controller could take two to four hours. "
                    "In this twin the pack has reached 365 joules and needs "
                    "384 before the fast way is allowed. Those numbers are "
                    "made up to be plausible, because Dell does not publish "
                    "them. The wait is real."
                ),
                plain=(
                    "The pack keeps charging and the controller stays in "
                    "write-through. The test it applies is simple: does the "
                    "pack hold enough energy to copy the whole cache to "
                    "flash if power fails now? In the twin a full save "
                    "needs 307 J, and write-back is allowed above 384 J, a "
                    "25% margin; the pack is at 365 J. Dell says a "
                    "supercapacitor typically recharges within a few "
                    "minutes (a battery pack took 2 to 4 hours). The "
                    "joules are illustrative. This step has the trace's "
                    "longest dwell because the wait is the price of the "
                    "promise."
                ),
                standard=(
                    "The trace's longest dwell, on purpose. The pack is "
                    "charging and the controller is still in write-through, "
                    "because the promise it is about to make has a "
                    "precondition. A full save copies the cache to flash: "
                    "in the twin, 8 GB at 400 MB/s is 20.5 seconds, and at "
                    "15 W that is 307 joules. The controller arms "
                    "write-back only above 384 J, a 25% margin, and the "
                    "pack stands at 365 J. Every one of those figures is "
                    "illustrative; Dell publishes neither the cache size "
                    "nor the pack's capacity. What Dell does state is the "
                    "behaviour: virtual disks run write-through while the "
                    "pack is below its threshold, a supercapacitor "
                    "typically recharges within a few minutes, and the "
                    "learn cycle that measures the pack runs after every "
                    "cold boot and every 24 hours, taking 5 to 10 minutes, "
                    "with virtual disks staying in write-back during it. "
                    "So it is the charge, not the learn cycle, that the "
                    "host waits for. iDRAC shows the pack as charging."
                ),
                technical=(
                    "Max dwell. Save budget (illustrative): 8 GB / 400 MB/s "
                    "= 20.5 s x 15 W = 307 J; arm threshold 1.25x = 384 J; "
                    "pack at 365 J, so still write-through. Dell: "
                    "supercapacitor recharges within a few minutes; learn "
                    "cycle after each cold boot and every 24 h, 5 to 10 "
                    "min, virtual disks stay write-back during it."
                ),
                expert=(
                    "Pack 365 J < 384 J threshold: still write-through. Max "
                    "dwell (illustr. joules)."
                ),
            ),
            active_regions=["server-power", "idrac", "roc", "energy-pack"],
            ops=dict(charge_to=0.95 * threshold),
            duration=1_000, cost=6,
        ),
        dict(
            phase="armed",
            label="Pack charged and healthy — write-back is allowed",
            description=L(
                novice=(
                    "The pack is full: 800 joules in this twin, more than "
                    "twice what a rescue needs. The controller now switches "
                    "to its fast way of working, called write-back. From "
                    "here on it will tell the computer 'done' as soon as "
                    "data is in the controller's own memory, and send it on "
                    "to the drives a moment later. That is only honest "
                    "because of the pack. Memory forgets everything the "
                    "instant it loses power, so data that is only in memory "
                    "is at risk; the stored energy is what turns that risk "
                    "into a promise the controller can keep. The server's "
                    "management controller, iDRAC, now shows the pack as "
                    "ready. Nothing else has changed, and the counter still "
                    "reads zero."
                ),
                plain=(
                    "The pack reaches full charge, 800 J in the twin, which "
                    "is 2.6 times what a full save needs. It is above the "
                    "threshold, so the controller moves its virtual disks "
                    "to write-back, the default policy in Dell's guide. "
                    "From now on a write is acknowledged when it is in "
                    "cache. The cache is ordinary volatile memory, so the "
                    "pack is what makes that acknowledgement safe to give. "
                    "iDRAC reports the pack as ready. Joules are "
                    "illustrative."
                ),
                standard=(
                    "The pack reaches full charge: 800 J in the twin, 2.6 "
                    "times the 307 J a full save needs, and still 1.8 "
                    "times after the twin's assumed ageing to 70%. It is "
                    "over the threshold, so the controller moves to "
                    "write-back, which Dell's guide gives as the default "
                    "policy and defines exactly: the controller signals "
                    "completion to the host when the controller cache has "
                    "received all the data in a transaction. Read that "
                    "definition with the hardware in mind. The cache is "
                    "volatile memory, and a write acknowledged from it "
                    "exists nowhere else for a moment. The controller is "
                    "willing to say 'done' only because the energy to move "
                    "that memory into flash is already banked. iDRAC "
                    "reports the pack as ready, which is the state Dell's "
                    "guide advises waiting for before production load. "
                    "Joules and the ageing figure are illustrative."
                ),
                technical=(
                    "Pack full at 800 J = 2.6x the 307 J save (1.8x at an "
                    "assumed 70% aged capacity), above the 384 J threshold: "
                    "policy goes to write-back, Dell's default. Ack now "
                    "means 'in controller cache'. iDRAC: pack ready. "
                    "Figures illustrative."
                ),
                expert=(
                    "Pack 800 J, 2.6x save energy: armed, write-back on."
                ),
            ),
            active_regions=["server-power", "idrac", "roc", "cache", "energy-pack"],
            ops=dict(flush_all=True, charge_to=_FULL),
            duration=1_000, cost=2,
        ),
        dict(
            phase="write",
            label="A burst of writes arrives and lands in cache memory",
            description=L(
                novice=(
                    "Now the computer saves a large amount of data at once: "
                    "32,768 pieces, about two gigabytes. They travel from "
                    "the server across a very fast connection, called PCIe, "
                    "into the controller. The controller's processor, a "
                    "single chip that does all the RAID work, copies each "
                    "piece into the controller's cache memory. At this "
                    "exact moment the data has arrived but the controller "
                    "has not yet answered. That gap matters more than it "
                    "looks. Until the controller says 'done', the computer "
                    "has been promised nothing, and it knows that. If "
                    "something went wrong right now, the computer would "
                    "simply know those saves had not finished and could "
                    "try again. The promise starts at the answer, not at "
                    "the arrival."
                ),
                plain=(
                    "The host sends a burst: 32,768 writes of 64 KiB, 2 GiB "
                    "in all. They cross the PCIe link (16 lanes of PCIe "
                    "Gen 5 on this controller, per Dell) and the "
                    "RAID-on-chip copies them into cache memory. They are "
                    "pending: received, not yet acknowledged. A pending "
                    "write is the host's problem if it is lost, because "
                    "the host has not been told it is done and will retry "
                    "or report an error. The drives have seen none of it "
                    "yet."
                ),
                standard=(
                    "The host issues a burst of 32,768 writes, 64 KiB "
                    "each, 2 GiB in all (64 KB is the only strip size Dell "
                    "lists for this controller). They cross the link, "
                    "which Dell specifies as 16 lanes of PCIe Gen 5, and "
                    "the RAID-on-chip, a Broadcom SAS5132W, copies them "
                    "into its cache. For this one step they are pending: "
                    "the controller holds them and has not yet completed "
                    "them to the host. The twin separates this moment "
                    "because the idea turns on it. An unacknowledged write "
                    "is no promise. If it vanishes, the host's own "
                    "machinery (a database log, a file system journal, a "
                    "timeout) knows the write did not complete. The ledger "
                    "that must never leak counts acknowledged writes only, "
                    "and at this step it has not moved."
                ),
                technical=(
                    "32,768 x 64 KiB (2 GiB) arrive over the x16 PCIe "
                    "Gen 5 link; the SAS5132W RAID-on-chip copies them into "
                    "cache. Pending, not yet completed to the host: no "
                    "promise yet. Acknowledged ledger unchanged at 2,048, "
                    "all on drives."
                ),
                expert=(
                    "32,768 writes pending in cache; none acked yet."
                ),
            ),
            active_regions=["server-power", "host", "host-link", "roc", "cache"],
            ops=dict(arrive=BURST_WRITES),
            duration=50, cost=2,
        ),
        dict(
            phase="ack",
            label="Acknowledged from cache — the drives have seen none of it",
            description=L(
                novice=(
                    "The controller answers 'done' for all 32,768 pieces. "
                    "It took 30 millionths of a second each in this twin, "
                    "eight times quicker than the slow way. Look at where "
                    "the data is. The counters show 32,768 pieces in cache "
                    "memory and none of them on the drives. The computer "
                    "now believes that data is safely saved. A database "
                    "may already have told a customer that a payment went "
                    "through. And yet the only copy is in memory that "
                    "forgets everything when the power goes. This is the "
                    "moment the whole twin is about. The controller has "
                    "made a promise it has not yet finished keeping, and "
                    "everything that follows is about whether it is "
                    "allowed to. About two gigabytes are now held by the "
                    "controller alone."
                ),
                plain=(
                    "The controller completes all 32,768 writes to the "
                    "host, in 30 microseconds each against 240 for "
                    "write-through (illustrative). The ledger now reads: "
                    "34,816 acknowledged, 2,048 on the drives, 32,768 in "
                    "cache only. That is 2 GiB of data the host believes "
                    "is durable and that exists only in volatile memory. "
                    "This is what write-back means, and it is honest only "
                    "because the pack is charged. The engine enforces the "
                    "rule: it will not acknowledge from cache below the "
                    "threshold."
                ),
                standard=(
                    "The controller completes all 32,768 writes to the "
                    "host: 30 microseconds each in the twin, against 240 "
                    "in write-through (illustrative). Now read the ledger. "
                    "Acknowledged: 34,816. On the drives: 2,048, the "
                    "earlier batch. In cache only: 32,768. The host has "
                    "been told that 2 GiB of data is written, an "
                    "application above it may already have confirmed a "
                    "transaction to someone, and the only copy is in "
                    "memory that loses its contents with its power. That "
                    "is the definition of write-back, and stated baldly it "
                    "sounds reckless. It is sound because of the "
                    "precondition two steps back: the acknowledgement is "
                    "given against 800 J already in the pack, enough to "
                    "move this memory to flash more than twice over. In "
                    "the engine this is a rule, not a caption. A write is "
                    "acknowledged from cache only while the pack is above "
                    "its threshold, and the same burst run with no stored "
                    "energy goes to the drives first."
                ),
                technical=(
                    "Write-back completion: 32,768 acked at 30 us each "
                    "(240 us write-through; illustrative). Ledger: 34,816 "
                    "acked = 2,048 on drives + 32,768 in cache. 2 GiB "
                    "exposed in volatile cache, covered by 800 J against a "
                    "307 J save. Engine rule: no ack from cache below the "
                    "threshold."
                ),
                expert=(
                    "Acked 34,816 = 2,048 drives + 32,768 cache. 2 GiB "
                    "exposed, pack 800 J."
                ),
            ),
            active_regions=["server-power", "host", "host-link", "roc", "cache"],
            ops=dict(service=True),
            duration=1, cost=3,
        ),
        dict(
            phase="parity",
            label="Parity computed, the flush begins — stripes go to the drives",
            description=L(
                novice=(
                    "With the computer already satisfied, the controller "
                    "gets on with the slower job behind the scenes. For "
                    "each group of pieces it works out an extra piece "
                    "called parity, a kind of checksum that lets the "
                    "controller rebuild any one drive's data if that drive "
                    "dies. Then it writes the data and the parity out to "
                    "the drives. This is called flushing the cache. Each "
                    "piece counts as safely on the drives only when both "
                    "it and its parity are written, because data whose "
                    "parity does not match is a trap waiting for the day a "
                    "drive fails. So far 12,288 pieces have been flushed. "
                    "The other 20,480 are still only in memory, and the "
                    "work is in full flow."
                ),
                plain=(
                    "Behind the acknowledgement, the controller does the "
                    "real work. It computes parity for each stripe and "
                    "writes data and parity to the NVMe drives through the "
                    "backplane. A write is counted as on the drives only "
                    "when its whole stripe, parity included, is written. "
                    "So far 12,288 writes have been flushed, making 14,336 "
                    "on the drives; 20,480 are still in cache only, 1.25 "
                    "GiB. The flush is in progress when the next step "
                    "happens."
                ),
                standard=(
                    "With the host already answered, the controller does "
                    "the work the answer deferred. For each stripe it "
                    "computes parity and writes data and parity to the "
                    "NVMe drives through the backplane; the map draws four "
                    "of the sixteen drives one controller supports. The "
                    "ledger moves a write from cache to drives only when "
                    "its stripe is complete, parity included, because a "
                    "stripe whose data and parity disagree is worse than "
                    "an old stripe: it rebuilds garbage the day a drive "
                    "fails. That hazard is the write hole, and the cache "
                    "is also what closes it, since the controller still "
                    "holds the new data for any stripe it has not "
                    "finished. 12,288 writes have been flushed. The ledger "
                    "reads 34,816 acknowledged = 14,336 on drives + 20,480 "
                    "in cache, and the flush is mid-flow."
                ),
                technical=(
                    "Background flush: parity per stripe, data + parity to "
                    "NVMe via the backplane (4 of 16 drives drawn). A "
                    "write moves cache to drives only when its stripe is "
                    "complete. 12,288 flushed: 34,816 acked = 14,336 "
                    "drives + 20,480 cache (1.25 GiB exposed). Cache also "
                    "covers the RAID 5 write hole."
                ),
                expert=(
                    "Flush under way: 14,336 on drives, 20,480 still in "
                    "cache."
                ),
            ),
            active_regions=[
                "server-power", "roc", "cache", "backplane",
                "drive-1", "drive-2", "drive-3", "drive-4",
            ],
            ops=dict(flush=FLUSHED_BEFORE_CUT),
            duration=400, cost=2,
        ),
        dict(
            phase="cut",
            label="Power fails mid-flush — the host goes dark, the pack takes over",
            description=L(
                novice=(
                    "The power to the server fails. The processor stops, "
                    "the drives stop, and the management controller stops. "
                    "On the map, everything outside the controller's "
                    "outline goes dark. The controller itself stays alive, "
                    "because its energy pack is now its only source of "
                    "power. Two different things happen to data at this "
                    "instant, and the difference is the lesson. A further "
                    "384 pieces were on their way from the computer and "
                    "had not been answered. They are dropped, and that "
                    "breaks no promise: the computer was never told they "
                    "were done. But 20,480 pieces had been answered 'done' "
                    "and are still only in the controller's memory. Those "
                    "are the ones that must not be lost. The pack has "
                    "about twenty seconds of work to pay for."
                ),
                plain=(
                    "Server power fails with the flush half done. The "
                    "host, the drives and iDRAC are dark; the controller "
                    "runs on its energy pack alone. Two kinds of write are "
                    "caught. 384 were in flight and unacknowledged: they "
                    "are dropped, which is allowed, because the host was "
                    "never told they completed. 20,480 were acknowledged "
                    "and are still only in cache: 1.25 GiB that the "
                    "controller has promised. Stripes that were mid-write "
                    "on the drives are not counted as written; their data "
                    "is still in cache. The pack holds 800 J."
                ),
                standard=(
                    "The server's power fails with the flush half done. "
                    "Everything outside the controller's outline is dark: "
                    "the host, the link, the backplane, the drives, iDRAC. "
                    "The controller's chip, cache and flash now run from "
                    "the energy pack and nothing else. Two classes of "
                    "write are caught, and the twin counts them "
                    "separately. 384 writes were in flight, received or "
                    "half received and not yet completed to the host. They "
                    "are dropped, and no promise is broken: the host never "
                    "got an acknowledgement and will treat them as failed. "
                    "20,480 writes had been acknowledged and exist only in "
                    "cache. Those are the controller's debt. Stripes that "
                    "were being written at the instant of the cut may be "
                    "torn on the drives; the ledger never counted them as "
                    "written, and their data is still in cache. Writes "
                    "acknowledged: 34,816, unchanged, and it will not go "
                    "down."
                ),
                technical=(
                    "Server power lost mid-flush. Host, link, backplane, "
                    "drives and iDRAC dark; chip, cache and flash on the "
                    "pack (800 J). 384 in-flight unacked writes dropped: "
                    "no promise broken. 20,480 acked writes (1.25 GiB) in "
                    "volatile cache. Torn stripes were never counted as on "
                    "drives. Acked stays 34,816."
                ),
                expert=(
                    "Cut. 384 unacked dropped; 20,480 acked in cache on "
                    "pack power."
                ),
            ),
            active_regions=["roc", "cache", "energy-pack"],
            ops=dict(arrive=IN_FLIGHT_AT_CUT, power=False),
            duration=5, cost=2,
        ),
        dict(
            phase="save",
            label="On stored energy alone, the cache is copied to flash",
            description=L(
                novice=(
                    "Now the rescue. The controller has a second kind of "
                    "memory on board, called flash, the same kind of chip "
                    "found in a memory stick. Flash is much slower to "
                    "write than the cache, but it has one property the "
                    "cache lacks: it keeps what is written to it with no "
                    "power at all. Running only on the energy pack, the "
                    "controller's processor copies the contents of the "
                    "cache into the flash. Only three blocks are working, "
                    "plus the pack that feeds them, and all of them are "
                    "inside the controller. The drives are not involved; "
                    "they have no power. This step shows the copy half "
                    "done. The pack has spent 154 of its 800 joules. The "
                    "data still counts as in memory, because a half "
                    "finished copy is not yet a copy anyone could rely on."
                ),
                plain=(
                    "The save. Powered only by the pack, the RAID-on-chip "
                    "copies the cache into on-board NAND flash, which "
                    "keeps data without power. Dell's guide describes "
                    "this as cache preservation: energy from the pack is "
                    "used to transfer the cache data to non-volatile flash "
                    "storage. The host and the drives take no part. In the "
                    "twin the whole 8 GB image is written at 400 MB/s, "
                    "which takes 20.5 s at 15 W; this step is the halfway "
                    "point, with 154 J spent and 646 J left "
                    "(illustrative). The 20,480 writes stay counted in "
                    "cache until the image is complete."
                ),
                standard=(
                    "The save, which Dell's guide calls cache "
                    "preservation: if the controller has data in cache "
                    "during a power outage, energy from the pack is used "
                    "to transfer it to non-volatile flash storage. Look at "
                    "what is lit. The RAID-on-chip, the cache, the flash "
                    "and the pack, all inside the controller's outline, "
                    "and nothing else on the map. The save does not need "
                    "the drives, which is as well, since they have no "
                    "power; it needs a few centimetres of board and about "
                    "twenty seconds. The twin copies the whole 8 GB image, "
                    "the worst case, at 400 MB/s: 20.5 s at 15 W, 307 J. "
                    "This step is the halfway mark, with 154 J spent and "
                    "646 J left. The ledger has not moved, deliberately. A "
                    "half-written image restores nothing, so the 20,480 "
                    "writes are still counted in cache, and they are safe "
                    "only as long as the pack lasts. Rates, watts and "
                    "joules are illustrative; Dell publishes no save time."
                ),
                technical=(
                    "Cache preservation on pack power: chip copies cache "
                    "to on-board NAND (Broadcom: ONFI flash backup). Whole "
                    "8 GB image at 400 MB/s = 20.5 s x 15 W = 307 J "
                    "(illustrative). Halfway: 154 J spent, 646 J left. "
                    "Ledger unchanged; a partial image is worth nothing, "
                    "so 20,480 stay counted in cache."
                ),
                expert=(
                    "Save 50%: 154 J spent, 646 J left. 20,480 still "
                    "counted in cache."
                ),
            ),
            active_regions=["roc", "cache", "flash", "energy-pack"],
            ops=dict(save=0.5),
            duration=1, cost=3,
        ),
        dict(
            phase="save",
            label="The save completes — every acknowledged write is in flash",
            description=L(
                novice=(
                    "The copy finishes. All 20,480 pieces that the "
                    "computer had been told were saved, and that had not "
                    "reached the drives, are now in the flash chip. The "
                    "rescue took about twenty seconds and used 307 of the "
                    "pack's 800 joules, so there was energy to spare. That "
                    "is the sum that makes the promise honest, and this "
                    "twin works it out instead of taking it on trust: the "
                    "energy the rescue needs is less than the energy the "
                    "pack holds, even for a pack that has aged. The "
                    "figures themselves are invented for illustration, "
                    "because Dell does not publish them. The controller "
                    "has nothing left to do. Count it up: 14,336 pieces on "
                    "the drives and 20,480 in flash make 34,816, exactly "
                    "the number the computer was told were saved. Lost: "
                    "zero."
                ),
                plain=(
                    "The image is complete. The 20,480 acknowledged writes "
                    "move in the ledger from cache to flash: 34,816 "
                    "acknowledged = 14,336 on drives + 20,480 in flash. "
                    "The save used 307 J of the pack's 800 J, leaving 493 "
                    "J; an aged pack at 70% would have held 560 J, still "
                    "enough. That inequality, energy needed less than "
                    "energy held, is the whole basis of write-back, and "
                    "the tests compute it. All figures are illustrative. "
                    "The controller can now switch itself off."
                ),
                standard=(
                    "The image is complete and verified, and the ledger "
                    "moves: 34,816 acknowledged = 14,336 on the drives + "
                    "20,480 in flash, nothing in cache, nothing lost. The "
                    "save cost 307 J and the pack held 800 J, so 493 J "
                    "remain. This inequality is the idea reduced to "
                    "arithmetic. The acknowledgement back at the cache was "
                    "honest if and only if the energy a worst-case save "
                    "needs is less than the energy the pack holds when the "
                    "power goes, and the engine checks exactly that before "
                    "it allows write-back, with a margin, and for an aged "
                    "pack (560 J at the twin's assumed 70%, still 1.8 "
                    "times the need). The numbers are illustrative "
                    "throughout. The design they describe is not: a "
                    "supercapacitor is a poor way to store much energy and "
                    "a good way to deliver a little, quickly and for many "
                    "years, and seconds of work is all the save requires."
                ),
                technical=(
                    "Save complete: 20,480 move cache to flash. Ledger "
                    "34,816 = 14,336 drives + 20,480 flash, lost 0. Cost "
                    "307 J of 800 J, 493 J left; aged pack 560 J = 1.8x "
                    "the need (illustrative). The asserted inequality: "
                    "save energy < pack energy at the cut."
                ),
                expert=(
                    "Save 100%: 20,480 in flash, 307 J spent of 800. "
                    "Lost 0."
                ),
            ),
            active_regions=["roc", "cache", "flash", "energy-pack"],
            ops=dict(save=0.5),
            duration=1, cost=3,
        ),
        dict(
            phase="dark",
            label="Dark for three days — nothing is powered, and nothing is needed",
            description=L(
                novice=(
                    "The power stays off for three days. Nothing on the "
                    "map is lit, and the controller is switched off like "
                    "everything else. This is the step where an older "
                    "design would be in trouble. Controllers once kept "
                    "their memory alive through a power cut with a "
                    "battery, which meant the data survived only as long "
                    "as the battery did: a day or three, and then it was "
                    "gone. Here the energy pack's job finished two steps "
                    "ago. The data sits in flash, which needs no power to "
                    "remember, and Dell says it stays there indefinitely. "
                    "The pack itself slowly leaks away to nothing over "
                    "these days, and it makes no difference at all. The "
                    "pack was never there to keep data alive. It was there "
                    "to pay for one copy."
                ),
                plain=(
                    "Three days pass with no power. The controller is off "
                    "and the map is dark. The 20,480 writes are in NAND "
                    "flash, which needs no power to hold them; Dell's "
                    "guide says data written to the flash remains stored "
                    "indefinitely. The supercapacitor leaks to zero in "
                    "this time (Dell: it typically discharges within "
                    "hours to days), and that is harmless, because the "
                    "pack's only job was the transfer. Older designs that "
                    "kept cache memory alive on a battery could hold data "
                    "only as long as the battery lasted. The ledger is "
                    "unchanged."
                ),
                standard=(
                    "Three days with no power, and the ledger does not "
                    "change: 14,336 on the drives, 20,480 in flash. The "
                    "controller is off; nothing on the map is lit. The "
                    "supercapacitor drains to zero over this time, which "
                    "Dell's guide treats as normal (it typically "
                    "discharges within hours to days) and as harmless, "
                    "because the pack's purpose is only to transfer cached "
                    "data to NAND flash during a sudden power loss. Data "
                    "already in flash, in Dell's words, remains stored "
                    "indefinitely. This separates the design from the "
                    "battery-backed cache that preceded it, where a "
                    "battery kept the memory itself alive and the data "
                    "lasted as long as the battery, typically a day or "
                    "three. Here retention costs no energy, so the length "
                    "of the outage is not a variable. Three days is "
                    "arbitrary; three months would read the same."
                ),
                technical=(
                    "72 h unpowered. Controller off, pack self-discharges "
                    "to 0 J (Dell: hours to days), no effect: retention is "
                    "the NAND's and needs no energy (Dell: stored "
                    "indefinitely). Ledger unchanged: 14,336 drives + "
                    "20,480 flash. Outage length is not a variable, unlike "
                    "battery-backed DRAM."
                ),
                expert=(
                    "72 h dark, pack 0 J. Flash holds 20,480. Ledger "
                    "unchanged."
                ),
            ),
            active_regions=[],
            ops=dict(off=True),
            duration=DARK_MS, cost=2,
        ),
        dict(
            phase="restore",
            label="Power returns — the controller finds the preserved cache",
            description=L(
                novice=(
                    "The power comes back and the server starts. The "
                    "controller wakes before the operating system does, "
                    "looks in its flash chip, and finds the data it put "
                    "there three days ago. It reads that data back into "
                    "its working memory, ready to finish the job that was "
                    "interrupted. Notice two careful details. The copy in "
                    "flash is kept until the drives really have the data, "
                    "so in the counters these pieces still count as in "
                    "flash. And the energy pack is empty again, so the "
                    "controller is back in its slow, careful way of "
                    "working for any new data. It will not make the fast "
                    "promise again until the pack has refilled. The order "
                    "of these steps is this twin's reading of how such a "
                    "controller must behave. Dell's guide says only that "
                    "the data waits in flash until power is restored and "
                    "the system is started."
                ),
                plain=(
                    "Power returns and the server boots. The controller "
                    "finds a valid preserved image in flash and reads it "
                    "back into cache. The twin keeps the 20,480 writes "
                    "counted in flash until the drives have them, since "
                    "the pack is empty and a copy in cache alone would be "
                    "unprotected. For the same reason the policy is "
                    "write-through: the pack is below threshold and "
                    "charging. Dell's guide says the data remains in "
                    "flash until power is restored and the system is "
                    "started; the detailed order shown here is the twin's "
                    "reading."
                ),
                standard=(
                    "Power returns. The controller initialises during the "
                    "server's boot, finds a valid preserved image in "
                    "flash, and reads it back into cache so that the "
                    "interrupted flush can resume. Two things are worth "
                    "noticing. The pack is at zero, so by the same rule as "
                    "at first power-on the controller is in write-through "
                    "for anything new, and iDRAC reports the pack as "
                    "charging. And the ledger still counts the 20,480 "
                    "writes in flash, not in cache: with no stored energy, "
                    "a copy in cache alone would be exactly the "
                    "unprotected state the controller refuses to create, "
                    "so the twin keeps the flash image as the copy of "
                    "record until the drives have the data. That ordering "
                    "is the twin's reading. Dell's guide says only that "
                    "the data remains in flash until power is restored and "
                    "the system is started, that the controller may ask "
                    "for an extra reset if preservation was interrupted, "
                    "and that write-back should wait for the pack to "
                    "charge."
                ),
                technical=(
                    "Boot: valid preserved image found in NAND, read back "
                    "to cache. Pack at 0 J, so policy is write-through and "
                    "the pack charges; iDRAC: charging. Ledger still "
                    "counts 20,480 in flash (image kept as copy of record "
                    "until flushed; twin's reading, Dell's guide gives "
                    "only the outline)."
                ),
                expert=(
                    "Boot: preserved image read back. Pack low, "
                    "write-through. 20,480 still in flash."
                ),
            ),
            active_regions=["server-power", "idrac", "roc", "cache", "flash", "energy-pack"],
            ops=dict(power=True, restore=True, charge_to=0.4 * threshold),
            duration=20_000, cost=2,
        ),
        dict(
            phase="flush",
            label="The preserved writes are flushed — the interrupted stripes are finished",
            description=L(
                novice=(
                    "The controller now finishes what the power cut "
                    "interrupted. It works out the parity again for each "
                    "group of pieces and writes the data and the parity to "
                    "the drives, including any group that was only half "
                    "written when the lights went out. One by one the "
                    "20,480 pieces move from the flash column of the "
                    "counters to the drives column. When the last one is "
                    "written, every piece of data the computer was ever "
                    "told was saved is on the drives: 34,816 of them. "
                    "Only then is the copy in flash thrown away. The "
                    "computer's operating system has not started using "
                    "the drives yet, so from its point of view the data "
                    "was simply there all along. The pack is still "
                    "refilling in the background."
                ),
                plain=(
                    "The controller replays the preserved writes: parity "
                    "is recomputed and each stripe, including those torn "
                    "by the cut, is written in full. The 20,480 writes "
                    "move from flash to drives, and the ledger reads "
                    "34,816 acknowledged = 34,816 on drives. The flash "
                    "image is discarded only after that. The pack is "
                    "still charging, at 365 J of the 384 J it needs, so "
                    "the policy is still write-through. This order is the "
                    "twin's reading of the mechanism."
                ),
                standard=(
                    "The replay. The controller recomputes parity and "
                    "writes every preserved stripe in full, which also "
                    "repairs any stripe the cut left torn on the drives, "
                    "since the complete new data for it was in the "
                    "preserved cache all along. The 20,480 writes move "
                    "from flash to drives, and for the first time since "
                    "the acknowledgement the ledger is one term long: "
                    "34,816 acknowledged, 34,816 on the drives. Only now "
                    "is the flash image discarded. From the host's side "
                    "none of this is visible. The operating system comes "
                    "up afterwards to a volume that contains every write "
                    "it was told had completed. Dell's guide lists what "
                    "the alternative looks like, as a boot message for "
                    "the case where the offload did not hold: the data "
                    "cache is lost, and write journals may have been lost "
                    "on parity arrays. The pack is at 365 J and still "
                    "below threshold, so the policy remains write-through."
                ),
                technical=(
                    "Replay: parity recomputed, preserved stripes written "
                    "in full (repairs torn stripes), then the NAND image "
                    "is discarded. Ledger: 34,816 acked = 34,816 on "
                    "drives; cache 0, flash 0, lost 0. Pack 365 J < 384 "
                    "J, still write-through. Sequence is the twin's "
                    "reading."
                ),
                expert=(
                    "Replay done: 34,816 acked = 34,816 on drives. Pack "
                    "still charging."
                ),
            ),
            active_regions=[
                "server-power", "roc", "cache", "flash", "backplane",
                "drive-1", "drive-2", "drive-3", "drive-4", "energy-pack",
            ],
            ops=dict(replay=True, charge_to=0.95 * threshold),
            duration=3_000, cost=3,
        ),
        dict(
            phase="consistent",
            label="Consistent — every acknowledged write is on the drives",
            description=L(
                novice=(
                    "The server is running again. The energy pack is full, "
                    "the controller is back in its fast way of working, "
                    "and the management controller has recorded what "
                    "happened. Look at the counters one last time. The "
                    "computer was told 34,816 pieces of data were saved. "
                    "All 34,816 are on the drives. The 384 that were "
                    "dropped were never promised, and the computer knew "
                    "it. The counter this twin exists for, acknowledged "
                    "writes lost, has read zero at every single step, "
                    "through the cut, through three days of darkness and "
                    "through the restart. That is what the small energy "
                    "pack buys. The controller may say 'done' early, "
                    "because it has already set aside what it needs to "
                    "make that true. The amounts and timings here are "
                    "illustrative; the rule is how the controller works."
                ),
                plain=(
                    "The host is back in service. The pack is at 800 J, "
                    "above threshold, and the controller has returned to "
                    "write-back; iDRAC shows the pack ready and logs the "
                    "events. Final ledger: 34,816 acknowledged, 34,816 on "
                    "the drives, nothing in cache or flash, nothing lost. "
                    "The 384 dropped writes were never acknowledged. "
                    "Acknowledged writes lost was zero on every step. "
                    "Counts, joules and timings are illustrative; the "
                    "policy rule and the flash-backed save are Dell's "
                    "documented behaviour."
                ),
                standard=(
                    "The host is back in service, the pack is recharged to "
                    "800 J, and the controller has returned to write-back "
                    "on its own, as Dell's guide says it does once the "
                    "condition clears. iDRAC shows the pack ready and "
                    "holds the record of the policy changes. The final "
                    "ledger: 34,816 writes acknowledged, 34,816 on the "
                    "drives, parity consistent, nothing in cache, nothing "
                    "in flash, nothing lost. The acknowledged count never "
                    "went down, so the host never saw a write it had been "
                    "told was complete turn out not to be. The 384 "
                    "dropped writes were never acknowledged, and the host "
                    "treated them as failed. The table beside the map "
                    "runs the same writes and the same cut through the "
                    "same engine under three policies. Write-through "
                    "loses nothing and pays on every write. Write-back "
                    "with a charged pack loses nothing and is fast. "
                    "Write-back forced on with no stored energy, an "
                    "option Dell's guide offers with a caution, is fast "
                    "and loses 20,480 acknowledged writes. Figures are "
                    "illustrative; the rule is the product's."
                ),
                technical=(
                    "Service resumed. Pack 800 J, above threshold: "
                    "write-back restored automatically (Dell). Final "
                    "ledger 34,816 acked = 34,816 on drives; cache, flash "
                    "and lost all 0; acked count monotonic throughout. 384 "
                    "unacked writes dropped. Contrast table: forced "
                    "write-back with 0 J loses 20,480. Figures "
                    "illustrative."
                ),
                expert=(
                    "34,816 acked, 34,816 on drives. Lost 0 on every "
                    "step. Write-back re-armed."
                ),
            ),
            active_regions=[
                "server-power", "host", "host-link", "idrac", "roc", "cache",
                "backplane", "drive-1", "drive-2", "drive-3", "drive-4",
                "energy-pack",
            ],
            ops=dict(charge_to=_FULL),
            duration=1_000, cost=1,
        ),
    ]


def _run(
    pack_capacity_j: float, honour_pack: bool, steps: list[dict] | None = None
) -> list[WriteState]:
    """Apply the script's operations under the two rules.

    ``pack_capacity_j`` is the usable energy of the pack fitted (0 for a
    missing or failed pack). ``honour_pack`` is the controller's own rule,
    that write-back needs a charged pack; switching it off models write-back
    forced on regardless. ``steps`` is the script to run; the default is the
    trace's own (``_steps()``), and ``scenarios.py`` passes its own.
    """
    threshold = arm_threshold_joules()
    need = save_joules()

    power = False
    source = "none"
    pack = 0.0
    pending = acked = drives = cache = flash = dropped = lost = 0
    save_done = 0.0
    elapsed = 0
    states: list[WriteState] = []

    def policy() -> str:
        if source != "server":
            return "off"
        if not honour_pack or pack >= threshold:
            return "write-back"
        return "write-through"

    for i, s in enumerate(_steps() if steps is None else steps):
        ops = s["ops"]
        duration = s["duration"]
        latency = None

        if "arrive" in ops:
            pending += ops["arrive"]

        if ops.get("power") is True:
            power, source = True, "server"
            save_done = 0.0
        elif ops.get("power") is False:
            # In-flight writes die with the host. They were never
            # acknowledged, so they are dropped, not lost.
            dropped += pending
            pending = 0
            power = False
            source = "pack" if pack > 0 else "none"

        if ops.get("dead_card"):
            # The server has power and the controller does not start. What
            # its flash holds stays on that card.
            power, source = True, "none"

        if ops.get("replace_card"):
            # A different card is fitted and its flash is empty. Whatever
            # only the old card's flash held is out of the array's reach.
            power, source = True, "server"
            save_done = 0.0
            lost += flash
            flash = 0

        if "charge_to" in ops and source == "server":
            want = ops["charge_to"]
            target = pack_capacity_j if want == _FULL else min(want, pack_capacity_j)
            if target > pack:
                duration = max(duration, round((target - pack) / CHARGE_WATTS * 1000))
                pack = target

        if ops.get("service") and source == "server" and pending:
            if policy() == "write-back":
                cache += pending
                latency = ACK_US_WRITE_BACK
            else:
                drives += pending
                latency = ACK_US_WRITE_THROUGH
            acked += pending
            pending = 0

        if source == "server" and ("flush" in ops or ops.get("flush_all")):
            moved = cache if ops.get("flush_all") else min(ops["flush"], cache)
            cache -= moved
            drives += moved

        if "save" in ops and source == "pack" and cache > 0:
            spend = min(pack, ops["save"] * need)
            pack -= spend
            save_done = min(1.0, save_done + spend / need)
            duration = max(duration, round(spend / SAVE_WATTS * 1000))
            if save_done >= 1.0 - 1e-9:
                # Only a complete image counts.
                flash += cache
                cache = 0
            if pack <= 0:
                source = "none"

        if ops.get("off") or source == "none":
            # Volatile memory: whatever is still in cache when the controller
            # loses all power is gone.
            source = "none"
            lost += cache
            cache = 0
            if ops.get("off"):
                pack = 0.0  # the supercapacitor self-discharges in the dark

        if ops.get("replay") and source == "server":
            drives += flash
            flash = 0

        elapsed += duration
        states.append(
            WriteState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                server_power=power,
                controller_source=source,
                cache_policy=policy(),
                pack_joules=round(pack, 3),
                pack_percent=round(100.0 * pack / pack_capacity_j, 3) if pack_capacity_j else 0.0,
                pack_armed=pack >= threshold,
                writes_pending=pending,
                writes_acknowledged=acked,
                writes_on_drives=drives,
                writes_in_cache=cache,
                writes_in_flash=flash,
                unacked_writes_dropped=dropped,
                acknowledged_writes_lost=lost,
                exposed_mb=(cache + flash) * WRITE_KIB / 1024.0,
                save_percent=round(100.0 * save_done, 3),
                ack_latency_us=latency,
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states


def simulate() -> list[WriteState]:
    """The trace: a new, healthy pack and the controller's own rule in force."""
    return _run(PACK_NEW_J, honour_pack=True)


_CASES = [
    (
        "write-back-protected",
        "Write-back, energy pack charged",
        PACK_NEW_J, True,
        "The trace. Dell: write-back is used when the energy pack is present "
        "and in good condition.",
    ),
    (
        "write-through",
        "Write-through, energy pack missing or failed",
        0.0, True,
        "Dell: with the pack failed, missing or below threshold, write-back "
        "virtual disks transition to write-through.",
    ),
    (
        "write-back-unprotected",
        "Write-back forced on, no stored energy",
        0.0, False,
        "Dell's guide offers force write-back and cautions that a power "
        "backup system is recommended to avoid data loss.",
    ),
]


def policy_outcomes() -> list[PolicyOutcome]:
    """The same script and the same cut under three policies. Nothing here is
    authored: each row is read off a run of ``_run``."""
    rows: list[PolicyOutcome] = []
    for case, label, capacity, honour, basis in _CASES:
        trace = _run(capacity, honour)
        cut = next(s for s in trace if not s.server_power)
        before = trace[cut.step - 1]
        ack = next(s for s in trace if s.phase == "ack")
        rows.append(
            PolicyOutcome(
                case=case,
                label=label,
                pack_joules_at_cut=before.pack_joules,
                ack_latency_us=ack.ack_latency_us,
                writes_acknowledged=trace[-1].writes_acknowledged,
                exposed_at_cut=before.writes_in_cache,
                acknowledged_writes_lost=trace[-1].acknowledged_writes_lost,
                basis=basis,
            )
        )
    return rows
