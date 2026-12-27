"""The three clocks of a backup box: ingest, restore, verify. Pure.

All three are rates in megabytes a second of **stored chunk bytes** (what is
on the disks and on the wire: Proxmox Backup Server sends and stores a chunk
compressed), and each is the smallest of what the disks, the network and the
processor can do:

* **Ingest** writes new chunks in arrival order, so the disks run at their
  streaming rate: ``data drives x one drive's whole-platter mean``.
* **Restore** and **verify** read chunks in the order an index names them,
  which is scattered across the platters, so every chunk costs a positioning
  time on each drive it touches. Those rates are ``SEEK_BOUND_MBS``, a table
  computed by the repo's drive model (``twinkit.hdd.chunk_read_stats``,
  DCI-278) for this array and pinned here so the engine imports nothing but
  its own package. ``tests/test_clocks.py`` recomputes it from the model.
* **The processor** is counted in cores: the stored rate times the expansion
  back to plain bytes, over a per-thread rate.

Everything in this module is an estimate except where a comment names a page.
"""

from __future__ import annotations

from .models import BackupClock, Binding, Build, StageCpu
from .product import (
    CPU_BY_ID,
    PBS_CHUNK_MIB,
    PBS_SAMPLE_TLS_MBS,
    PBS_SAMPLE_VERIFY_MBS,
    TESTED_DRIVE_TB,
    TESTED_DRIVES,
)

# --- The array (StorageReview's test build, on Dell's InfoHub) ----------------
DRIVES = TESTED_DRIVES              # 12
DRIVE_TB = TESTED_DRIVE_TB          # 20
PARITY_DRIVES = 2                   # RAID 6
DATA_DRIVES = DRIVES - PARITY_DRIVES

# --- The drive: twinkit.hdd.EXOS_X20_CLASS ------------------------------------
# 285 MB/s at the outer edge is the Seagate Exos X20 datasheet's figure as
# twinkit.hdd records it; Dell's pages do not name the drive's maker. The
# whole-platter mean follows from an inner/outer radius ratio of 0.45, which is
# an estimate.
DRIVE_OUTER_MBS = 285.0
DRIVE_MEAN_MBS = 206.625            # twinkit.hdd.streaming_mbs(EXOS_X20_CLASS)
DISKS_SEQUENTIAL_MBS = DATA_DRIVES * DRIVE_MEAN_MBS   # 2,066.25

# --- Chunk reads: twinkit.hdd.chunk_read_stats, 2 MiB chunks, ten seeds -------
# {strip KiB: {chunks kept outstanding: MB/s}}. Seek 0.5 to 16 ms, 7,200 rpm,
# chunk starts uniform over the set (the pessimistic case). Estimates.
SEEK_BOUND_MBS: dict[int, dict[int, float]] = {
    64: {1: 121.55, 4: 170.40, 16: 235.77, 32: 273.33},
    256: {1: 113.45, 4: 190.61, 16: 284.39, 32: 334.63},
    1024: {1: 106.85, 4: 288.95, 16: 542.23, 32: 666.65},
}
STRIPS_KIB = tuple(SEEK_BOUND_MBS)
READER_COUNTS = (1, 4, 16, 32)

# --- The scenario (all estimates) ---------------------------------------------
FILL_FRACTION = 0.70                # how full the datastore is
NIGHTLY_TB = 1.5                    # new chunks a night
RESTORE_TB = 1.0                    # one virtual machine's stored chunks
RESTORE_READERS = 4                 # chunks a restore keeps outstanding
STORED_CHUNK_MIB = 2.0              # a 4 MiB chunk after compression
EXPANSION = PBS_CHUNK_MIB / STORED_CHUNK_MIB   # plain bytes per stored byte: 2.0
NETWORK_EFFICIENCY = 0.94           # frames and protocol

# --- The processor -------------------------------------------------------------
# Per-thread rates from the sample output in Proxmox's documentation, which the
# page scores at about 100% of a Ryzen 7 2700X. A Zen 5 core is assumed to be
# no slower, so the core counts below are upper estimates.
TLS_MBS_PER_CORE = PBS_SAMPLE_TLS_MBS          # stored bytes through TLS
CHECK_MBS_PER_CORE = PBS_SAMPLE_VERIFY_MBS     # plain bytes decompressed and hashed

STAGES = ("ingest", "restore", "verify")


def usable_tb() -> float:
    """Data capacity before the file system: ten drives of twenty terabytes."""
    return float(DATA_DRIVES * DRIVE_TB)


def stored_tb() -> float:
    return usable_tb() * FILL_FRACTION


def network_mbs(build: Build) -> float:
    """What the ports carry, in megabytes a second: line rate over eight, less overhead."""
    return build.nic_gbe * build.ports * 1000.0 / 8.0 * NETWORK_EFFICIENCY


def seek_bound_mbs(strip_kib: int, readers: int) -> float:
    return SEEK_BOUND_MBS[strip_kib][readers]


def disk_mbs(build: Build, stage: str) -> float:
    """What the twelve drives can do for one stage, with nothing else in the way."""
    if stage == "ingest":
        return DISKS_SEQUENTIAL_MBS
    if stage == "restore":
        return seek_bound_mbs(build.strip_kib, RESTORE_READERS)
    if stage == "verify":
        return seek_bound_mbs(build.strip_kib, build.verify_readers)
    raise KeyError(stage)


def cores_per_mbs(stage: str) -> float:
    """Cores one megabyte a second of stored chunks occupies in a stage.

    Ingest takes each chunk off TLS and checks it (the server decompresses and
    hashes an unencrypted chunk as it is uploaded: ``upload_chunk.rs``).
    Restore reads a chunk and sends it as stored, so TLS only. Verify
    decompresses and hashes and sends nothing.
    """
    tls = 1.0 / TLS_MBS_PER_CORE
    check = EXPANSION / CHECK_MBS_PER_CORE
    return {"ingest": tls + check, "restore": tls, "verify": check}[stage]


def cpu_mbs(build: Build, stage: str) -> float:
    """The rate at which every core of the build's processor would be busy."""
    return CPU_BY_ID[build.processor].cores / cores_per_mbs(stage)


def stage_rate(build: Build, stage: str) -> tuple[float, Binding]:
    """The stage's rate and what sets it. Verify never touches the network."""
    limits: list[tuple[float, Binding]] = [
        (disk_mbs(build, stage), "disks-sequential" if stage == "ingest" else "disks-seek"),
    ]
    if stage != "verify":
        limits.append((network_mbs(build), "network"))
    limits.append((cpu_mbs(build, stage), "processor"))
    return min(limits, key=lambda x: x[0])


def seconds(tb: float, mbs: float) -> float:
    return tb * 1_000_000.0 / mbs


def clock(build: Build) -> BackupClock:
    """The three times for one build, what binds each, and the processor's share."""
    cores = CPU_BY_ID[build.processor].cores
    rates = {s: stage_rate(build, s) for s in STAGES}
    cpu = []
    for s in STAGES:
        busy = rates[s][0] * cores_per_mbs(s)
        cpu.append(StageCpu(stage=s, busy_cores=round(busy, 2), idle_cores=round(cores - busy, 2),
                            busy_pct=round(100.0 * busy / cores, 1)))
    ingest, restore, verify = (rates[s][0] for s in STAGES)
    return BackupClock(
        usable_tb=usable_tb(),
        stored_tb=stored_tb(),
        nightly_tb=NIGHTLY_TB,
        restore_tb=RESTORE_TB,
        network_mbs=round(network_mbs(build), 1),
        disks_sequential_mbs=DISKS_SEQUENTIAL_MBS,
        ingest_mbs=round(ingest, 2),
        restore_mbs=round(restore, 2),
        verify_mbs=round(verify, 2),
        ingest_minutes=round(seconds(NIGHTLY_TB, ingest) / 60.0, 1),
        restore_hours_per_tb=round(seconds(1.0, restore) / 3600.0, 2),
        verify_days=round(seconds(stored_tb(), verify) / 86400.0, 2),
        binding={s: rates[s][1] for s in STAGES},
        cores=cores,
        cpu=cpu,
        cpu_busy_cores=cpu[2].busy_cores,
        cpu_peak_cores=max(c.busy_cores for c in cpu),
        cpu_bound_stages=sum(1 for s in STAGES if rates[s][1] == "processor"),
    )
