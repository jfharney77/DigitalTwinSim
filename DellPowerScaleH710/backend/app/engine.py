"""Pure engine for the PowerScale H710 and A310 twin.

``simulate()`` returns the deterministic trace of one file's life on a OneFS
cluster of three node pools: written to flash, moved to the H710 (hybrid)
pool by a SmartPools file pool policy, moved again to the A310 (archive)
pool, read where it lies, and moved back. Same purity rule as every other
twin in this repo: no FastAPI, no IO, no timers. The frontend owns the
playback clock.

The idea this twin exists to teach: **a tier is the computer in front of the
disks, not the disks.** Dell's pages give the H710 and the A310 the same
chassis (four nodes, sixty 3.5-inch hard drives). The H710 node has sixteen
cores and the A310 node eight. So the same file on the same disks reads at a
different rate, and the state names why.

The read-rate model (README.md, "The model"). A sequential read striped
across every node of a pool can go no faster than the least of three
ceilings, each linear in the node count ``n``:

    disk     n x drives_per_node x drive_seq_mbps
    cpu      n x cores_per_node  x mbps_per_core
    network  n x front_end_ports x front_end_gbps x 125

Hardware counts are from Dell's product pages. The two per-drive rates and
``mbps_per_core`` are illustrative constants (``CONSTANTS``, each flagged
``estimated``); ``mbps_per_core`` is deliberately the same for every node
kind, so sixteen cores against eight is the only difference between the two
hard-disk pools. Because all three ceilings scale with ``n``, which one
binds does not depend on the node count: it depends on the node.

The policy is a pure function too (``target_pool``): three rules tried in
order, first match wins, evaluated only on the steps where the SmartPools
job runs. A move changes ``file_pool`` and nothing else about the file.

``simulate(access_time_tracking=False)`` is the ``atime-off`` scenario: the
file is read every day and the cluster records none of it. OneFS ships with
access time tracking off (Dell KB 000021583). That the recorded access time
then stays at the day the file was created is this twin's assumption, not a
documented behaviour (README.md, "The atime-off scenario").
"""

from __future__ import annotations

from .leveling import L
from .models import (
    AccessTimeState,
    Constant,
    FileState,
    Limiter,
    NodeKind,
    PolicyRule,
    Pool,
    ScenarioInfo,
    SweepPool,
    SweepRow,
)

# --- constants ---------------------------------------------------------------

_DELL_H710 = "https://www.dell.com/en-us/shop/ipovw/powerscale-h710"
_DELL_A310 = "https://www.dell.com/en-us/shop/ipovw/powerscale-a310"
_DELL_F910 = "https://www.dell.com/en-us/shop/ipovw/powerscale-f910"

CONSTANTS: dict[str, Constant] = {
    c.id: c
    for c in [
        Constant(
            id="hdd_seq_mbps",
            value=200,
            unit="MB/s per drive",
            source=(
                "estimate. The order of magnitude drive makers publish for a "
                "3.5-inch hard drive streaming sequentially; PhysicsME5's "
                "hdd_rebuild_mbps blurb uses the same ~200 MB/s figure. "
                "Neither Dell page gives a throughput figure."
            ),
            estimated=True,
            blurb="Sequential read rate of one hard drive.",
        ),
        Constant(
            id="nvme_seq_mbps",
            value=3000,
            unit="MB/s per drive",
            source=(
                "estimate. A round figure for one enterprise NVMe SSD "
                "streaming sequentially. Dell's F910 page gives none."
            ),
            estimated=True,
            blurb="Sequential read rate of one NVMe drive in the flash pool.",
        ),
        Constant(
            id="mbps_per_core",
            value=250,
            unit="MB/s per core",
            source=(
                "estimate, with no published basis. How many megabytes a "
                "second one processor core can check, reassemble and hand to "
                "a client. One value for every node kind, so the core count "
                "is the only difference. The sweep moves it."
            ),
            estimated=True,
            blurb="Read work one processor core can carry.",
        ),
        Constant(
            id="mbps_per_gbps",
            value=125,
            unit="MB/s per Gb/s",
            source="arithmetic: 1 Gb/s = 1000 Mb/s = 125 MB/s",
            estimated=False,
            blurb="Unit conversion for the network ceiling.",
        ),
        Constant(
            id="hdd_drives_per_node",
            value=15,
            unit="drives",
            source=f"{_DELL_H710} and {_DELL_A310}: 'HDD drives per node: 15'",
            estimated=False,
            blurb="Hard drives in one H710 or A310 node.",
        ),
        Constant(
            id="nodes_per_chassis",
            value=4,
            unit="nodes",
            source=f"{_DELL_A310}: 'Nodes per chassis: 4'; 60 drives / 15 per node",
            estimated=False,
            blurb="Nodes in one H710 or A310 chassis.",
        ),
    ]
}

MBPS_PER_CORE_DEFAULT = int(CONSTANTS["mbps_per_core"].value)

#: Values of the per-core constant the sweep reports, low to high.
SWEEP_MBPS_PER_CORE = (100, 150, 200, 250, 300, 400, 500)

#: Hard-drive sizes Dell's pages offer for both products, in TB.
HDD_SIZES_TB = (2, 4, 8, 12, 16, 20, 24)
DRIVES_PER_CHASSIS = 60

# --- the cluster -------------------------------------------------------------

#: Hardware of each pool. Counts are Dell's; ``drive_tb`` is the size this
#: twin's cluster was built with (one of the offered sizes).
_POOL_SPECS: tuple[dict, ...] = (
    dict(
        id="flash", name="Flash pool", platform="PowerScale F910", nodes=3,
        drives_per_node=24, drive_kind="NVMe SSD", drive_tb=7.68,
        cores_per_node=48, memory_gb=512, front_end_ports=2, front_end_gbps=100,
        cpu_label="2 Intel Xeon CPUs, 2.6GHz/24C",
    ),
    dict(
        id="h710", name="H710 pool", platform="PowerScale H710", nodes=4,
        drives_per_node=15, drive_kind="3.5-inch HDD", drive_tb=16,
        cores_per_node=16, memory_gb=192, front_end_ports=2, front_end_gbps=100,
        cpu_label="Single socket Intel 5416S (2GHz / 16C)",
    ),
    dict(
        id="a310", name="A310 pool", platform="PowerScale A310", nodes=4,
        drives_per_node=15, drive_kind="3.5-inch HDD", drive_tb=16,
        cores_per_node=8, memory_gb=96, front_end_ports=2, front_end_gbps=100,
        cpu_label="Single socket Intel 3408U (1.8GHz, 8C)",
    ),
)

POOL_IDS: tuple[NodeKind, ...] = ("flash", "h710", "a310")


def pool_ceilings(
    *,
    nodes: int,
    drives_per_node: int,
    drive_seq_mbps: float,
    cores_per_node: int,
    mbps_per_core: float,
    front_end_ports: int,
    front_end_gbps: float,
) -> dict[Limiter, int]:
    """The three ceilings on a sequential read striped across ``nodes``."""
    return {
        "disk": round(nodes * drives_per_node * drive_seq_mbps),
        "cpu": round(nodes * cores_per_node * mbps_per_core),
        "network": round(
            nodes * front_end_ports * front_end_gbps * CONSTANTS["mbps_per_gbps"].value
        ),
    }


def binding(ceilings: dict[Limiter, int]) -> tuple[int, Limiter]:
    """The least ceiling and its name. A tie goes to the earlier of disk,
    cpu, network, so the answer is deterministic."""
    order: tuple[Limiter, ...] = ("disk", "cpu", "network")
    limiter = min(order, key=lambda k: (ceilings[k], order.index(k)))
    return ceilings[limiter], limiter


def _drive_rate(drive_kind: str) -> float:
    key = "nvme_seq_mbps" if drive_kind == "NVMe SSD" else "hdd_seq_mbps"
    return CONSTANTS[key].value


def build_pool(spec: dict, mbps_per_core: float = MBPS_PER_CORE_DEFAULT, nodes: int | None = None) -> Pool:
    n = spec["nodes"] if nodes is None else nodes
    ceilings = pool_ceilings(
        nodes=n,
        drives_per_node=spec["drives_per_node"],
        drive_seq_mbps=_drive_rate(spec["drive_kind"]),
        cores_per_node=spec["cores_per_node"],
        mbps_per_core=mbps_per_core,
        front_end_ports=spec["front_end_ports"],
        front_end_gbps=spec["front_end_gbps"],
    )
    rate, limiter = binding(ceilings)
    drives = n * spec["drives_per_node"]
    return Pool(
        **{**spec, "nodes": n},
        kind=spec["id"],
        drives=drives,
        raw_tb=round(drives * spec["drive_tb"], 2),
        disk_ceiling_mbps=ceilings["disk"],
        cpu_ceiling_mbps=ceilings["cpu"],
        network_ceiling_mbps=ceilings["network"],
        read_mbps=rate,
        read_limiter=limiter,
    )


def pools(mbps_per_core: float = MBPS_PER_CORE_DEFAULT) -> list[Pool]:
    """The cluster's three node pools, ceilings computed."""
    return [build_pool(spec, mbps_per_core) for spec in _POOL_SPECS]


def pool_spec(pool_id: str) -> dict:
    return next(s for s in _POOL_SPECS if s["id"] == pool_id)


def chassis_raw_tb(hdd_tb: float) -> float:
    """Raw capacity of one sixty-drive chassis at a given drive size."""
    return DRIVES_PER_CHASSIS * hdd_tb


def ceiling_sweep() -> list[SweepRow]:
    """Each pool's binding ceiling as the one illustrative constant moves."""
    return [
        SweepRow(
            mbps_per_core=c,
            is_default=(c == MBPS_PER_CORE_DEFAULT),
            pools=[
                SweepPool(pool_id=p.id, read_mbps=p.read_mbps, read_limiter=p.read_limiter)
                for p in pools(c)
            ],
        )
        for c in SWEEP_MBPS_PER_CORE
    ]


# --- the policy --------------------------------------------------------------

YOUNG_DAYS = 30          # rule 1: files newer than this stay on flash
COLD_DAYS = 180          # rule 2: not read for this long goes to archive

POLICY: list[PolicyRule] = [
    PolicyRule(
        order=1, name="new work",
        matches=f"created less than {YOUNG_DAYS} days ago", target="flash",
    ),
    PolicyRule(
        order=2, name="cold",
        matches=f"not accessed for {COLD_DAYS} days or more", target="a310",
    ),
    PolicyRule(
        order=3, name="everything else",
        matches="any other file", target="h710",
    ),
]


def target_pool(age_days: int, days_since_access: int) -> NodeKind:
    """Where the file pool policy puts a file. First matching rule wins."""
    if age_days < YOUNG_DAYS:
        return "flash"
    if days_since_access >= COLD_DAYS:
        return "a310"
    return "h710"


def restripe(path: str, pool: NodeKind) -> str:
    """Move a file's blocks to ``pool``. A node pool is a set of nodes, not
    a directory, so the path that comes back is the path that went in."""
    return path


def separate_system_path(pool: NodeKind) -> str:
    """The same file's address if each tier were its own system with its own
    namespace: the system is part of the address, so a move changes it."""
    return f"//{pool}-system{FILE_PATH.removeprefix('/ifs')}"


# --- the file ----------------------------------------------------------------

FILE_PATH = "/ifs/research/survey-2026/pass-0417.h5"
FILE_SIZE_GB = 2000

#: Other data already on each pool, in TB (illustrative).
_BASE_USED_TB = {"flash": 300.0, "h710": 500.0, "a310": 600.0}

#: Regions lit while the file sits on a pool, and while the job runs.
def _pool_regions(pool_id: str) -> list[str]:
    ids = [f"pool-{pool_id}", f"cpu-{pool_id}", f"media-{pool_id}"]
    if pool_id != "flash":
        ids.append(f"cache-{pool_id}")
    ids.append(f"ceil-{pool_id}")
    return ids


#: The file's history: (phase, day, days since last read, reads per day,
#: whether the SmartPools job runs on this step, dwell).
_TIMELINE: tuple[tuple[str, int, int, int, bool, int], ...] = (
    ("ingest", 0, 0, 400, False, 2),
    ("age-flash", 30, 0, 12, False, 3),
    ("policy-h", 31, 0, 12, True, 2),
    ("age-hybrid", 214, 180, 0, False, 6),
    ("policy-a", 215, 181, 0, True, 2),
    ("recall", 400, 0, 60, False, 3),
    ("steady", 401, 1, 4, True, 2),
)


SCENARIO_ATIME_OFF = "atime-off"

#: Reads of the file on every day of the ``atime-off`` scenario.
BUSY_READS_PER_DAY = 12

#: The same columns as ``_TIMELINE`` for the ``atime-off`` scenario: the file
#: is read every day, so the true idle time is 0 throughout. The job runs
#: nightly, so the access-time rule first matches on day ``COLD_DAYS``.
_TIMELINE_ATIME_OFF: tuple[tuple[str, int, int, int, bool, int], ...] = tuple(
    (phase, day, 0, BUSY_READS_PER_DAY, job_runs, dwell)
    for phase, day, job_runs, dwell in (
        ("ingest", 0, False, 2),
        ("age-flash", 30, False, 3),
        ("policy-h", 31, True, 2),
        ("age-hybrid", COLD_DAYS - 1, False, 6),
        ("policy-a", COLD_DAYS, True, 2),
        ("recall", 400, False, 3),
        ("steady", 401, True, 2),
    )
)


# Sources for this scenario, and how far each goes (sources.json):
#   tracking off by default, the settings:
#     https://www.dell.com/support/kbdoc/en-us/000021583/isilon-onefs-how-to-enable-access-time-tracking-atime
#   a third-party copy of Dell's 9.5 CLI guide, same default:
#     https://theblackperl.com/images/powerscale/pdfs/onefs9500cliadmin.pdf
#   one forum report of access time showing the modify time (not documentation):
#     https://www.dell.com/community/Isilon/emcopy-access-time-not-getting-copied/td-p/7014751
def recorded_days_since_access(age_days: int) -> int:
    """With tracking off, days since the access time the cluster holds. The
    ASSUMPTION of the ``atime-off`` scenario: the stamp stays at creation."""
    return age_days


def _n(value: float) -> str:
    return f"{value:,.0f}"


def _prose(phase: str, p: Pool, prev: Pool | None, secs: float) -> tuple[str, str]:
    """Label and leveled description for one step. ``p`` is the pool the file
    is on after the step; ``prev`` the pool it was on before a move."""
    rate, lim = _n(p.read_mbps), p.read_limiter
    size = f"{FILE_SIZE_GB / 1000:g} TB"
    by = {"disk": "the disks", "cpu": "the processors", "network": "the network ports"}[lim]
    if phase == "ingest":
        return "A file is written and lands in the flash pool", L(
            novice=(
                f"A research instrument writes one {size} file. Its address in the "
                f"shared file system, called its path, is {FILE_PATH}. This cluster "
                "is a group of storage computers, called nodes, running Dell's OneFS "
                "software as one file system. The nodes are sorted into three groups "
                "by hardware type, and each group is called a node pool. The rule "
                "for new files sends this one to the flash pool, three nodes filled "
                "with fast solid-state drives. Three things could limit how fast the "
                "file can be read back: the drives, the processors, and the network "
                f"ports. Here the lowest limit is {by}, at {rate} megabytes a second. "
                "That figure is illustrative, not a Dell number."
            ),
            standard=(
                f"An instrument writes a {size} file at {FILE_PATH}. The cluster is "
                "one OneFS file system over three node pools, and the file pool "
                f"policy's first rule (created less than {YOUNG_DAYS} days ago) "
                "places it on the flash pool: three F910 nodes. A sequential read "
                "striped across a pool is capped by the least of three ceilings: "
                f"disk, processor and network. On this pool {by} bind first, at "
                f"{rate} MB/s (illustrative), so the whole file reads in about "
                f"{secs:.0f} seconds."
            ),
            expert=(
                f"{size} file written to {FILE_PATH}; rule 1 (age < {YOUNG_DAYS} d) "
                f"places it on the flash pool. Read ceiling {rate} MB/s, bound by "
                f"{lim} (illustrative)."
            ),
        )
    if phase == "age-flash":
        return "Thirty days pass and the reads fall", L(
            novice=(
                "A month goes by. At first the file was read hundreds of times a "
                "day while people worked on it. Now it is read about a dozen times "
                "a day. Nothing has happened to the file itself: it is still on the "
                "flash pool, still at the same path, and it would still read at "
                f"{rate} megabytes a second. But it is now thirty days old, so the "
                "rule that kept it on flash no longer applies. Fast drives are the "
                "expensive kind, and this file has stopped needing them. Tonight's "
                "housekeeping job will notice."
            ),
            standard=(
                f"Thirty days on, reads have fallen from 400 a day to 12. The file "
                f"has not moved and its ceiling is unchanged at {rate} MB/s. What "
                f"has changed is its age: it no longer matches the {YOUNG_DAYS}-day "
                "rule, so the next run of the SmartPools job will find it matches "
                "a different rule. Dell's SmartPools paper gives the job's default "
                "schedule as daily at 10 p.m."
            ),
            expert=(
                f"Day 30: 12 reads a day, still on flash at {rate} MB/s. Rule 1 no "
                "longer matches; the nightly SmartPools job will re-place it."
            ),
        )
    if phase == "policy-h":
        assert prev is not None
        return "The SmartPools job moves the file to the H710 pool", L(
            novice=(
                "That night the housekeeping job, called the SmartPools job, checks "
                "every file against the rules. This file is older than thirty days "
                "and has been read recently, so the rules send it to the H710 pool: "
                "four nodes sharing one box of sixty spinning hard disks. The "
                "cluster copies the file's pieces over its private network and "
                "frees the space on flash. People can use the file the whole time. "
                f"Its path is still {FILE_PATH}. Nobody has to be told where it "
                f"went, because by name it went nowhere. It now reads at {rate} "
                f"megabytes a second, down from {_n(prev.read_mbps)}, and the "
                f"limit is {by}: sixty hard disks cannot stream any faster."
            ),
            standard=(
                "The SmartPools job runs. Rule 1 no longer matches, rule 2 does "
                "not (the file was read today), so rule 3 places it on the H710 "
                "pool: one chassis, four nodes, sixty hard drives. OneFS restripes "
                "the file's blocks onto those nodes over the back-end network while "
                "it stays available. There is no stub and no second copy, and the "
                f"path is still {FILE_PATH}. The read ceiling falls from "
                f"{_n(prev.read_mbps)} to {rate} MB/s, and it is {by} that bind: "
                f"sixteen cores per node could carry {_n(p.cpu_ceiling_mbps)} MB/s, "
                "more than sixty disks can deliver."
            ),
            expert=(
                f"Job run: rule 3 restripes the file to the H710 pool, online, no "
                f"stub, path unchanged. Ceiling {_n(prev.read_mbps)} to {rate} MB/s, "
                f"bound by {lim} (cpu ceiling {_n(p.cpu_ceiling_mbps)})."
            ),
        )
    if phase == "age-hybrid":
        return "Six months pass with no read", L(
            novice=(
                "The project ends and the file goes quiet. It was last opened a "
                f"few days after the move, and {COLD_DAYS} days have now passed "
                "without anyone reading it. It sits on the H710 pool, at the same "
                f"path, ready to read at {rate} megabytes a second if anyone asks. "
                "Nobody does. The H710's processors are more than this file needs "
                "now. This is the longest stretch in the file's story, and nothing "
                "happens in it except time passing. The six-month rule only works "
                "if the cluster writes down each time a file is read. That "
                "record is called access time tracking. OneFS leaves it off "
                "until an administrator turns it on, and this cluster has it "
                "turned on."
            ),
            standard=(
                f"The file was last read on day 34. By day 214 it has gone "
                f"{COLD_DAYS} days without an access, which is what rule 2 looks "
                "for. It is still on the H710 pool at the same path, with the same "
                f"{rate} MB/s ceiling. Access time is one of the file attributes "
                "Dell's SmartPools paper lists as a policy criterion; the "
                f"{COLD_DAYS}-day threshold is this twin's own choice. The rule "
                "depends on access time tracking being on: OneFS has it off by "
                "default, and this cluster has turned it on."
            ),
            expert=(
                f"Day 214: {COLD_DAYS} days since last access, still on H710 at "
                f"{rate} MB/s. Rule 2 (access time) now matches. Requires access "
                "time tracking, off by default in OneFS and on here."
            ),
        )
    if phase == "policy-a":
        assert prev is not None
        return "The job moves the file to the A310 pool", L(
            novice=(
                "The nightly job runs again and finds the file has not been read "
                "for six months. The rules send it to the A310 pool. Look at what "
                "that pool is: the same kind of box, with the same sixty hard "
                "disks, fifteen for each of four nodes. The difference is the "
                "computer in each node. An H710 node has a sixteen-core processor. "
                "An A310 node has an eight-core one, half as much. The path is "
                f"still {FILE_PATH}. The file now reads at {rate} megabytes a "
                f"second, down from {_n(prev.read_mbps)}. The disks did not get "
                "slower. The limit has moved from the disks to the processors, "
                "which cannot keep up with what sixty disks can deliver."
            ),
            standard=(
                "The job runs and rule 2 matches: the file moves to the A310 pool. "
                "By Dell's own pages the chassis is the same as the H710's, sixty "
                "3.5-inch drives at fifteen per node, and the node is not: an "
                "8-core processor and 96 GB against 16 cores and 192 GB. The path "
                f"is still {FILE_PATH}. The read ceiling falls from "
                f"{_n(prev.read_mbps)} to {rate} MB/s on identical disks, and the "
                f"binding ceiling flips from disk to processor: eight cores per "
                f"node carry {rate} MB/s where the disks could deliver "
                f"{_n(p.disk_ceiling_mbps)}. The tier is the computer in front of "
                "the disks."
            ),
            expert=(
                f"Rule 2 restripes the file to the A310 pool: same sixty drives, "
                f"8 cores a node against 16. Path unchanged. Ceiling "
                f"{_n(prev.read_mbps)} to {rate} MB/s; binding ceiling flips disk "
                f"to cpu (disk ceiling {_n(p.disk_ceiling_mbps)})."
            ),
        )
    if phase == "recall":
        return "A read burst finds the file where it is", L(
            novice=(
                "More than a year after it was written, a new study needs the "
                "file. People open it sixty times in a day, using the same path "
                "they always used. On many archive systems this is the awkward "
                "moment: the old address holds only a pointer, and the file must "
                "be fetched back before anyone can read it. Nothing like that "
                "happens here. The file is in the same file system it was always "
                "in, on the A310 pool, and it is read straight from there. It "
                f"reads at {rate} megabytes a second, so the whole {size} takes "
                f"about {secs:.0f} seconds. The limit is still {by}."
            ),
            standard=(
                f"On day 400 the file is read 60 times through {FILE_PATH}. It is "
                "read in place on the A310 pool. Dell's SmartPools paper is "
                "explicit that file pool tiering involves no file stubbing, so "
                "there is no recall step and no pointer to follow. The cost of "
                f"having been archived is the ceiling: {rate} MB/s, bound by "
                f"{by}, about {secs:.0f} seconds for the whole file."
            ),
            expert=(
                f"Day 400: 60 reads via the unchanged path, served in place from "
                f"A310 at {rate} MB/s ({lim}-bound). No stub, no recall."
            ),
        )
    assert prev is not None
    return "The job moves the file back to the H710 pool, same path", L(
        novice=(
            "That night the job runs once more. The file was read today, so it "
            "no longer counts as cold, and the rules send it back to the H710 "
            "pool. It has now changed hardware three times: flash to H710, H710 "
            "to A310, and back to H710. Its path has changed zero times. It is "
            f"{FILE_PATH}, exactly as on the day it was written. Its read limit "
            f"is back to {rate} megabytes a second and the limit is {by} again. "
            "Whether a real cluster moves a file back like this depends on the "
            "rules its administrator writes. This is one set of rules, chosen to "
            "show a move in each direction."
        ),
        standard=(
            "The job runs again. The file was accessed a day ago, so rule 2 no "
            "longer matches and rule 3 returns it to the H710 pool. Three moves, "
            f"zero path changes: it is still {FILE_PATH}. The ceiling returns to "
            f"{rate} MB/s, bound by {by}. Moving a file back on access is this "
            "twin's stated policy, built from the Access Time attribute; Dell's "
            "paper shows only moves toward the archive tier, and a real "
            "administrator may prefer to leave the file where it is."
        ),
        expert=(
            f"Job run: last access 1 day ago, rule 3 returns the file to H710. "
            f"Three moves, zero path changes. Ceiling {rate} MB/s ({lim}-bound). "
            "Promotion on access is this twin's policy choice."
        ),
    )


def _prose_atime_off(
    phase: str, p: Pool, prev: Pool | None, secs: float, tracked: Pool,
) -> tuple[str, str]:
    """Label and leveled description for one step of ``atime-off``. ``tracked``
    is the pool the same rules would keep the file on with tracking on."""
    rate, lim = _n(p.read_mbps), p.read_limiter
    size = f"{FILE_SIZE_GB / 1000:g} TB"
    n = BUSY_READS_PER_DAY
    if phase == "ingest":
        return "The same file is written; access time tracking is off", L(
            novice=(
                f"The same {size} file is written to the same cluster, at "
                f"{FILE_PATH}, and lands in the flash pool. One setting is "
                "different. Access time tracking is the cluster writing down when "
                "each file was last read, and here it is off, which is how OneFS "
                f"arrives. This file will be read {n} times every day. The file "
                f"reads at {rate} megabytes a second, an illustrative figure."
            ),
            standard=(
                f"An instrument writes the same {size} file at {FILE_PATH} to the "
                "flash pool. Access time tracking is off, the OneFS default. The "
                f"file will be read {n} times a day for the whole story. Read "
                f"ceiling {rate} MB/s (illustrative). This model assumes the "
                "recorded access time now stays at the day of creation."
            ),
            expert=(
                f"{FILE_PATH} to flash, atime tracking off (default). {n} reads a "
                f"day throughout. Ceiling {rate} MB/s. Assumed: recorded atime "
                "stays at creation."
            ),
        )
    if phase == "age-flash":
        return "Thirty days on, read every day", L(
            novice=(
                f"A month goes by. The file has been read {n} times a day and it "
                "still is. The cluster has written none of those reads down. As "
                "far as its records show, nobody has opened the file since the "
                f"day it was made. It still reads at {rate} megabytes a second."
            ),
            standard=(
                f"Day 30: {n} reads a day, ceiling {rate} MB/s. True days since "
                "the last read: 0. Recorded: 30, the file's age. Rule 1 has "
                "expired, so the next job run will re-place the file."
            ),
            expert=(
                f"Day 30: {rate} MB/s; true idle 0 d, recorded 30 d. Rule 1 "
                "expired."
            ),
        )
    if phase == "policy-h":
        assert prev is not None
        return "The job moves the file to the H710 pool, as expected", L(
            novice=(
                "The nightly job finds a file older than thirty days. Its records "
                "say the last read was 31 days ago, which is not yet six months, "
                "so it goes to the H710 pool. That is the right place for a busy "
                f"file, reached on wrong information. It now reads at {rate} "
                f"megabytes a second, limited by the disks, at the same path."
            ),
            standard=(
                "Rule 3 places the file on the H710 pool. The result is right and "
                "the input is not: the job sees 31 days since the last read, the "
                f"truth is 0. Ceiling {_n(prev.read_mbps)} to {rate} MB/s, bound "
                f"by the disks; path unchanged."
            ),
            expert=(
                f"Rule 3 to H710, {rate} MB/s ({lim}-bound). Recorded idle 31 d, "
                "true 0 d."
            ),
        )
    if phase == "age-hybrid":
        return "One day short of the cold rule", L(
            novice=(
                f"For months the file is read {n} times a day on the H710 pool, at "
                f"{rate} megabytes a second. The cluster's record still says it "
                "has not been touched since the day it was written, and that "
                f"record is now {COLD_DAYS - 1} days old. The rule for cold files "
                f"takes effect at {COLD_DAYS} days. Tomorrow it will."
            ),
            standard=(
                f"Day {COLD_DAYS - 1}: {n} reads a day on H710 at {rate} MB/s. "
                f"Recorded days since access {COLD_DAYS - 1}, true 0. Rule 2 "
                f"matches at {COLD_DAYS}, and nothing on the cluster disagrees "
                "with the record."
            ),
            expert=(
                f"Day {COLD_DAYS - 1}: {rate} MB/s on H710; recorded idle "
                f"{COLD_DAYS - 1} d, true 0 d."
            ),
        )
    if phase == "policy-a":
        assert prev is not None
        return "The job moves a busy file to the A310 pool", L(
            novice=(
                f"The job runs on day {COLD_DAYS}. By its records the file has "
                "not been read for six months, so the rule sends it to the A310 "
                f"archive pool. In fact it was read {n} times today. It now reads "
                f"at {rate} megabytes a second instead of {_n(prev.read_mbps)}, "
                "and the limit is the processors, half the size of the H710's. "
                "The rule did exactly what it says. It was told the wrong thing. "
                "How a real cluster treats this rule with tracking off is an "
                "assumption here: we found no Dell page that says."
            ),
            standard=(
                f"Day {COLD_DAYS}: rule 2 matches on a recorded age of {COLD_DAYS} "
                f"days, and the file goes to the A310 pool while it is read {n} "
                f"times a day. Ceiling {_n(prev.read_mbps)} to {rate} MB/s, now "
                "bound by the processors. Path unchanged. With tracking on, rule "
                f"3 would have kept it on the H710 pool at {_n(tracked.read_mbps)} "
                "MB/s. That the recorded time stays at creation is this model's "
                "assumption."
            ),
            expert=(
                f"Day {COLD_DAYS}: rule 2 on recorded atime; busy file to A310, "
                f"{_n(prev.read_mbps)} to {rate} MB/s ({lim}-bound). Tracked: "
                f"H710, {_n(tracked.read_mbps)}. Stale atime assumed."
            ),
        )
    if phase == "recall":
        return "Still read every day, still on the archive pool", L(
            novice=(
                f"More than a year on, people still open the file {n} times a "
                "day. Each read works, at the same path, from the A310 pool, at "
                f"{rate} megabytes a second. The whole {size} takes about "
                f"{secs:.0f} seconds. No amount of reading brings it back, "
                "because no read is written down."
            ),
            standard=(
                f"Day 400: {n} reads a day served in place from A310 at {rate} "
                f"MB/s, about {secs:.0f} seconds for the whole file. Recorded days "
                "since access 400, true 0. Reading it changes neither."
            ),
            expert=(
                f"Day 400: {rate} MB/s ({lim}-bound), recorded idle 400 d, true 0 d."
            ),
        )
    return "The job runs again and leaves it on the A310 pool", L(
        novice=(
            "The job runs again, as it has every night. Its records say the file "
            "has been cold for more than a year, so it stays on the A310 pool at "
            f"{rate} megabytes a second. The file moved twice and its path never "
            "changed. The fix is the setting: turn access time tracking on. It "
            "records reads from then on, not the ones already missed, and it "
            "costs some extra writing to the file's records."
        ),
        standard=(
            "Every later run matches rule 2 again, so the file stays on A310 at "
            f"{rate} MB/s. Two moves, zero path changes. The policy is unchanged "
            "and right about what it was told. Turning access time tracking on "
            "applies from then forward, at the price of extra metadata writes."
        ),
        expert=(
            f"Job run: rule 2 again, stays on A310 at {rate} MB/s. Two moves, zero "
            "path changes. Enabling atime is not retroactive."
        ),
    )


def simulate(access_time_tracking: bool = True) -> list[FileState]:
    """One file's life: flash, H710, A310, read in place, and back.

    With ``access_time_tracking`` False it is the ``atime-off`` scenario: the
    file is read daily, the policy is told the recorded idle time instead of
    the true one, and each step is an :class:`AccessTimeState`."""
    timeline = _TIMELINE if access_time_tracking else _TIMELINE_ATIME_OFF
    by_id = {p.id: p for p in pools()}
    cluster_raw = round(sum(p.raw_tb for p in by_id.values()), 2)
    file_tb = FILE_SIZE_GB / 1000
    trace: list[FileState] = []
    current: NodeKind = target_pool(0, 0)
    moves = 0
    # The path is carried through every move and compared, not assumed: a
    # restripe hands back the path it was given. The counterfactual is a
    # separate system per tier, where the system is part of the address.
    path, cf_path = FILE_PATH, separate_system_path(current)
    path_changes = cf_path_changes = 0
    for step, (phase, day, idle, reads, job_runs, dwell) in enumerate(timeline):
        prev_pool = by_id[current]
        moved = False
        # What the policy is told. It differs from the truth only when the
        # cluster is not recording reads.
        recorded = idle if access_time_tracking else recorded_days_since_access(day)
        if job_runs:
            want = target_pool(day, recorded)
            if want != current:
                new_path = restripe(path, want)
                path_changes += new_path != path
                path = new_path
                new_cf = separate_system_path(want)
                cf_path_changes += new_cf != cf_path
                cf_path = new_cf
                current, moved = want, True
                moves += 1
        pool = by_id[current]
        secs = round(FILE_SIZE_GB * 1000 / pool.read_mbps, 1)
        moved_from = prev_pool if moved else None
        if access_time_tracking:
            label, description = _prose(phase, pool, moved_from, secs)
        else:
            tracked = by_id[target_pool(day, idle)]
            label, description = _prose_atime_off(phase, pool, moved_from, secs, tracked)
        active = ["namespace", *_pool_regions(current)]
        if job_runs:
            active += ["policy", "interconnect"]
            if moved:
                active.append(f"pool-{prev_pool.id}")
        used = {
            pid: round(_BASE_USED_TB[pid] + (file_tb if pid == current else 0.0), 2)
            for pid in POOL_IDS
        }
        model, extra = FileState, {}
        if not access_time_tracking:
            model = AccessTimeState
            extra = dict(recorded_days_since_access=recorded, true_days_since_access=idle)
        trace.append(
            model(
                step=step,
                phase=phase,
                label=label,
                description=description,
                active_regions=active,
                elapsed_days=day,
                cycle_cost=dwell,
                file_path=path,
                file_size_gb=FILE_SIZE_GB,
                file_pool=current,
                moved=moved,
                path_changes=path_changes,
                cf_path_changes=cf_path_changes,
                moves_done=moves,
                days_since_access=idle,
                reads_per_day=reads,
                disk_ceiling_mbps=pool.disk_ceiling_mbps,
                cpu_ceiling_mbps=pool.cpu_ceiling_mbps,
                network_ceiling_mbps=pool.network_ceiling_mbps,
                read_mbps=pool.read_mbps,
                read_limiter=pool.read_limiter,
                read_seconds=secs,
                flash_used_tb=used["flash"],
                h710_used_tb=used["h710"],
                a310_used_tb=used["a310"],
                used_tb=round(sum(used.values()), 2),
                cluster_raw_tb=cluster_raw,
                **extra,
            )
        )
    return trace


def scenario_infos() -> list[ScenarioInfo]:
    """The what-ifs of the trace, with their end states read off the runs."""
    off = simulate(access_time_tracking=False)[-1]
    by_id = {p.id: p for p in pools()}
    tracked = by_id[target_pool(off.elapsed_days, off.true_days_since_access)]
    return [
        ScenarioInfo(
            id=SCENARIO_ATIME_OFF,
            title="Access time tracking is off, so a busy file looks cold",
            summary=L(
                novice=(
                    f"The same file and the same rules, but the file is read "
                    f"{BUSY_READS_PER_DAY} times every day and the cluster is not "
                    "writing down when files are read. That is how OneFS arrives. "
                    f"On day {COLD_DAYS} the six-month rule sends the busy file to "
                    f"the archive pool, where it reads at {_n(off.read_mbps)} "
                    f"megabytes a second instead of {_n(tracked.read_mbps)}. That "
                    "the cluster's record stays at the day the file was made is an "
                    "assumption of this twin, not something Dell states. Speeds "
                    "are illustrative."
                ),
                standard=(
                    f"The same file and policy, read {BUSY_READS_PER_DAY} times a "
                    "day on a cluster with access time tracking off, the OneFS "
                    f"default. Rule 2 moves it to the A310 pool on day {COLD_DAYS}: "
                    f"{_n(off.read_mbps)} MB/s where it should have had "
                    f"{_n(tracked.read_mbps)}. Assumption, not from Dell: with "
                    "tracking off the recorded access time stays at creation. "
                    "Rates are illustrative."
                ),
                expert=(
                    f"atime off, {BUSY_READS_PER_DAY} reads/day: A310 on day "
                    f"{COLD_DAYS}, {_n(off.read_mbps)} vs {_n(tracked.read_mbps)} "
                    "MB/s. Stale-at-creation atime is assumed."
                ),
            ),
            final_pool=off.file_pool,
            final_read_mbps=off.read_mbps,
            tracking_on_pool=tracked.id,
            tracking_on_read_mbps=tracked.read_mbps,
        )
    ]
