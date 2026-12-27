#!/usr/bin/env python3
"""A second, independent implementation of DCI-278's drive and stripe model.

It shares no code with ``twinkit/hdd.py`` or any backend: it imports only the
standard library, draws its random numbers from Python's ``random`` (the
module under test uses its own SplitMix64), finds the mean seek by quadrature
and the streaming mean by summing zones (the module uses closed forms), walks
a chunk byte range strip by strip through an explicit table of each row's
roles (the module computes drive numbers by modular arithmetic), and keeps
platter angles in degrees. Agreement between the two is the check;
``PhysicsME5/backend/tests/test_hdd_model.py`` runs it.

Run it to print the tables::

    python3 tools/hdd_stripe_tables.py            # the pinned grid, 10 seeds
    python3 tools/hdd_stripe_tables.py --quick    # 2 seeds, 1,500 chunks
    python3 tools/hdd_stripe_tables.py --json

The model: seek ``t_min + (t_full - t_min) sqrt(d)``; bytes laid out by area
between radius 1 and ``rho``; the platter turns with the clock; a free drive
serves the queued read it can reach soonest; a chunk on RAID 6 forks into one
contiguous read per drive and finishes with its slowest.
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import random
import statistics

KIB = 1024
MIB = 1024 * KIB


class Drive:
    """A drive's constants. Times in seconds, rates in bytes a second."""

    def __init__(self, rpm=7200, track_s=0.0005, full_s=0.016, inner_ratio=0.45,
                 outer_bps=285e6, size=20e12):
        self.turn_s = 60.0 / rpm
        self.track_s = track_s
        self.full_s = full_s
        self.inner_ratio = inner_ratio
        self.outer_bps = outer_bps
        self.size = size

    def radius_of_byte(self, byte):
        """Bytes fill annuli from the outside in, at constant areal density:
        the area outside radius r is proportional to the bytes before it."""
        whole = 1.0 - self.inner_ratio ** 2          # area of the data band
        return (1.0 - whole * (byte / self.size)) ** 0.5

    def arm_of_byte(self, byte):
        return (1.0 - self.radius_of_byte(byte)) / (1.0 - self.inner_ratio)

    def bps_of_byte(self, byte):
        return self.outer_bps * self.radius_of_byte(byte)

    def seek_s(self, a, b):
        if a == b:
            return 0.0
        return self.track_s + (self.full_s - self.track_s) * abs(a - b) ** 0.5


def mean_seek_s(drive, steps=600):
    """Mean seek between two uniformly random bytes, by midpoint quadrature
    over both byte positions."""
    arms = [drive.arm_of_byte((i + 0.5) / steps * drive.size) for i in range(steps)]
    total = 0.0
    for a in arms:
        for b in arms:
            total += drive.seek_s(a, b)
    return total / steps ** 2


def mean_seek_uniform_arm_s(drive, steps=600):
    """The same with the arm positions themselves uniform (the spec's 8/15)."""
    total = 0.0
    for i in range(steps):
        for j in range(steps):
            total += drive.seek_s((i + 0.5) / steps, (j + 0.5) / steps)
    return total / steps ** 2


def streaming_bps(drive, zones=20000):
    """Whole-drive sequential rate: total bytes over the summed zone times."""
    seconds = 0.0
    for z in range(zones):
        seconds += (drive.size / zones) / drive.bps_of_byte((z + 0.5) / zones * drive.size)
    return drive.size / seconds


class Spindle:
    """One drive in a simulation: where its arm is, what it owes."""

    def __init__(self, drive, rnd):
        self.drive = drive
        self.arm = drive.arm_of_byte(rnd.random() * drive.size)
        self.start_deg = rnd.uniform(0.0, 360.0)     # platter angle at t = 0
        self.pending = []
        self.working = False

    def angle_at(self, t):
        return (self.start_deg + 360.0 * t / self.drive.turn_s) % 360.0

    def soonest(self, t):
        """(delay to first byte, index) of the pending read reached first."""
        choice = None
        for idx, job in enumerate(self.pending):
            move = self.drive.seek_s(self.arm, job["arm"])
            behind = (job["deg"] - self.angle_at(t + move)) % 360.0
            delay = move + behind / 360.0 * self.drive.turn_s
            if choice is None or delay < choice[0]:
                choice = (delay, idx)
        return choice

    def start(self, t, heap, counter):
        if self.working or not self.pending:
            return
        delay, idx = self.soonest(t)
        job = self.pending.pop(idx)
        self.arm = job["arm"]
        self.working = True
        heapq.heappush(heap, (t + delay + job["read_s"], next(counter), self, job))


def single_drive_iops(drive, size_bytes, depth, seed=0, served=20000, warm=2000):
    rnd = random.Random(seed)
    sp = Spindle(drive, rnd)

    def job():
        byte = rnd.random() * drive.size
        return {"arm": drive.arm_of_byte(byte), "deg": rnd.uniform(0.0, 360.0),
                "read_s": size_bytes / drive.bps_of_byte(byte)}

    sp.pending = [job() for _ in range(depth)]
    t = 0.0
    t_warm = 0.0
    for k in range(warm + served):
        if k == warm:
            t_warm = t
        delay, idx = sp.soonest(t)
        j = sp.pending[idx]
        t += delay + j["read_s"]
        sp.arm = j["arm"]
        sp.pending[idx] = job()
    return served / (t - t_warm)


def row_roles(n, row):
    """Role of each drive in a row: 'P', 'Q' or the data strip's index.
    Left-symmetric RAID 6: P starts on the last drive and steps back one
    drive a row, Q sits after P, data strips follow Q in order, wrapping."""
    roles = [None] * n
    p = n - 1 - (row % n)
    roles[p] = "P"
    roles[(p + 1) % n] = "Q"
    k = 0
    at = (p + 2) % n
    while roles[at] is None:
        roles[at] = k
        k += 1
        at = (at + 1) % n
    return roles


def reads_for_chunk(n, strip, begin, length, dead=()):
    """{drive: (first byte, one past the last byte)} on each drive.

    Walks the chunk piece by piece. A piece on a dead drive marks its row for
    reconstruction: with one drive dead every survivor except Q's holder
    reads its whole strip of that row; with two dead, every survivor."""
    data = n - 2
    extent = {}

    def need(drive, a, b):
        if drive in extent:
            extent[drive] = (min(extent[drive][0], a), max(extent[drive][1], b))
        else:
            extent[drive] = (a, b)

    rebuild = []
    at = begin
    end = begin + length
    while at < end:
        strip_no = at // strip
        row = strip_no // data
        index = strip_no % data
        inside = at - strip_no * strip
        take = min(strip - inside, end - at)
        roles = row_roles(n, row)
        drive = roles.index(index)
        if drive in dead:
            if row not in rebuild:
                rebuild.append(row)
        else:
            need(drive, row * strip + inside, row * strip + inside + take)
        at += take
    for row in rebuild:
        roles = row_roles(n, row)
        for drive in range(n):
            if drive in dead:
                continue
            if len(dead) == 1 and roles[drive] == "Q":
                continue
            need(drive, row * strip, (row + 1) * strip)
    return extent


def chunk_rate_bps(drive, n, strip, chunk, readers, seed=0, measured=5000, warm=500,
                   dead=()):
    """Bytes a second of chunk reads with ``readers`` chunks outstanding."""
    rnd = random.Random(seed)
    spindles = [Spindle(drive, rnd) for _ in range(n)]
    heap = []
    counter = iter(range(10 ** 12))
    data_bytes = (n - 2) * int(drive.size // strip) * strip
    open_parts = {}
    serial = [0]

    def new_chunk(t):
        cid = serial[0]
        serial[0] += 1
        begin = rnd.randrange(0, data_bytes - chunk)
        extent = reads_for_chunk(n, strip, begin, chunk, dead)
        open_parts[cid] = len(extent)
        for d, (a, b) in extent.items():
            spindles[d].pending.append({
                "arm": drive.arm_of_byte(a), "deg": rnd.uniform(0.0, 360.0),
                "read_s": (b - a) / drive.bps_of_byte(a), "chunk": cid})

    for _ in range(readers):
        new_chunk(0.0)
    for sp in spindles:
        sp.start(0.0, heap, counter)
    finished = 0
    t_warm = None
    while True:
        t, _, sp, job = heapq.heappop(heap)
        sp.working = False
        open_parts[job["chunk"]] -= 1
        if open_parts[job["chunk"]] == 0:
            del open_parts[job["chunk"]]
            finished += 1
            if finished == warm:
                t_warm = t
            if finished == warm + measured:
                return measured * chunk / (t - t_warm)
            new_chunk(t)
        for each in spindles:
            each.start(t, heap, counter)


def interval(values):
    """Mean and 95% half-width (Student's t) of a list of seed results."""
    mean = statistics.fmean(values)
    if len(values) < 2:
        return mean, 0.0
    t95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447,
           8: 2.365, 9: 2.306, 10: 2.262}.get(len(values), 1.96)
    return mean, t95 * statistics.stdev(values) / len(values) ** 0.5


GRID_CHUNKS = (2 * MIB, 4 * MIB)
GRID_STRIPS = (64 * KIB, MIB)
GRID_READERS = (1, 4, 16, 64)
DEPTHS = (1, 2, 4, 8, 16, 32)
SIZES = (4 * KIB, 256 * KIB, MIB)


def tables(outer_mbs=285.0, seeds=10, measured=5000, warm=500, drives=12):
    drive = Drive(outer_bps=outer_mbs * 1e6)
    out = {
        "outerMbs": outer_mbs,
        "meanSeekMs": mean_seek_s(drive) * 1000,
        "meanSeekUniformArmMs": mean_seek_uniform_arm_s(drive) * 1000,
        "streamingMeanMbs": streaming_bps(drive) / 1e6,
        "streamingInnerMbs": drive.bps_of_byte(drive.size) / 1e6,
        "iops": [], "chunks": [],
    }
    for size in SIZES:
        for depth in DEPTHS:
            runs = [single_drive_iops(drive, size, depth, seed) for seed in range(min(seeds, 3))]
            out["iops"].append({"sizeBytes": size, "queue": depth,
                                "iops": statistics.fmean(runs)})
    for chunk in GRID_CHUNKS:
        for strip in GRID_STRIPS:
            for readers in GRID_READERS:
                runs = [chunk_rate_bps(drive, drives, strip, chunk, readers, seed,
                                       measured, warm) / 1e6 for seed in range(seeds)]
                mean, half = interval(runs)
                out["chunks"].append({"chunkBytes": chunk, "stripBytes": strip,
                                      "readers": readers, "mbs": mean, "half": half})
    return out


def queue_time_ms(rate, depth, depths, rates, states=20000):
    """Queue depth on one drive (DCI-278), worked a second way: the mean time
    an I/O spends at a drive whose service rate with n commands present is
    the simulated rate at min(n, depth), interpolated as a power law between
    simulated depths. Summed state by state to a large population (the
    backend uses the closed geometric tail), then Little's law."""

    def rate_at(n):
        n = min(max(n, depths[0]), depths[-1])
        for (x0, y0), (x1, y1) in zip(zip(depths, rates), zip(depths[1:], rates[1:])):
            if x0 <= n <= x1:
                return y0 * (n / x0) ** (math.log(y1 / y0) / math.log(x1 / x0))
        return rates[-1]

    if rate <= 0:
        return 1000.0 / rate_at(1)
    weight, mass, mean = 1.0, 1.0, 0.0
    for n in range(1, states):
        weight *= rate / rate_at(min(n, depth))
        mass += weight
        mean += n * weight
        if weight < 1e-300:
            break
    return 1000.0 * (mean / mass) / rate


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--outer", type=float, default=285.0,
                    help="outer-zone rate, MB/s (285 Exos X20; 270 the spec's scratch)")
    ap.add_argument("--quick", action="store_true", help="2 seeds, 1,500 chunks")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    t = tables(a.outer, 2, 1500, 300) if a.quick else tables(a.outer)
    if a.json:
        print(json.dumps(t, indent=1))
        return 0
    print(f"outer rate {t['outerMbs']:.0f} MB/s (every other constant an estimate)")
    print(f"mean seek, random bytes      {t['meanSeekMs']:.3f} ms")
    print(f"mean seek, uniform arm       {t['meanSeekUniformArmMs']:.3f} ms")
    print(f"streaming mean / inner       {t['streamingMeanMbs']:.1f} / "
          f"{t['streamingInnerMbs']:.1f} MB/s")
    for size in SIZES:
        row = [r for r in t["iops"] if r["sizeBytes"] == size]
        print(f"{size // KIB:5d} KiB random, QD " + "/".join(str(r["queue"]) for r in row)
              + ": " + " / ".join(f"{r['iops']:.0f}" for r in row) + " IOPS")
    for chunk in GRID_CHUNKS:
        for strip in GRID_STRIPS:
            row = [r for r in t["chunks"]
                   if r["chunkBytes"] == chunk and r["stripBytes"] == strip]
            print(f"{chunk // MIB} MiB chunks, {strip // KIB:5d} KiB strips, readers "
                  + "/".join(str(r["readers"]) for r in row) + ": "
                  + " / ".join(f"{r['mbs']:.0f}±{r['half']:.0f}" for r in row) + " MB/s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
