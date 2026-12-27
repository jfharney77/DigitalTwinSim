# DellPowerScale protection model

What the `#protection` page (`GET`/`POST /api/protection`,
`backend/app/protection.py`) computes, where each input comes from, how it was
checked, and which way each assumption leans. Added for DCI-008 on 2026-12-10.
Every figure is the twin's illustration. None is a Dell durability figure, and
the page says so beside the numbers.

The arithmetic is shared: `twinkit/durability.py` holds the RAID chains that
PhysicsME5 uses (derived in `PhysicsME5/MODEL.md`) and the cross-node chain
below. Read both before changing a rate.

## What is computed

For one node pool (the default is the trace's final state: six nodes, 20
drives each, 5 TB drives, 57% full) and every erasure-coding policy in Dell's
protection table:

- **MTTDL** in years, as a range: the low figure treats the drive datasheet's
  unrecoverable-read-error (URE) ceiling as a real rate, the high one ignores
  unreadable sectors. A third figure applies a correlated-failure factor.
- **P(loss in 1 year)** and **P(loss in 5 years)**, `1 − exp(−t / MTTDL)`.
- **The most likely way to lose data**, in words.
- The stripe (data + parity units) and the share of raw space it leaves usable.

Beside them, a comparison row: the same drives as one RAID 6 group per node,
each inside its own box, rebuilt onto one spare at PhysicsME5's rate.

The page rounds every figure to one significant figure.

## The policies

Dell's table (High Availability and Data Protection white paper, read
2026-12-10) states what each policy tolerates. The twin encodes each as `u`,
the stripe units one node holds, and `m`, the parity units:

| Policy | Dell: tolerates | u | m | Note |
|---|---|---|---|---|
| +1n | 1 drive or 1 node | 1 | 1 | |
| +2d:1n | 2 drives or 1 node | 2 | 2 | "double stripe width"; Dell's default for node pools |
| +2n | 2 drives or 2 nodes | 1 | 2 | |
| +3d:1n | 3 drives or 1 node | 3 | 3 | "triple stripe width" |
| +3d:1n1d | 3 drives, or 1 node and 1 drive | 3 | 4 | drive limit 3 (below) |
| +3n | 3 drives or 3 nodes | 1 | 3 | Dell: needs seven or more nodes |
| +4d:1n | 4 drives or 1 node | 4 | 4 | read by analogy |
| +4d:2n | 4 drives or 2 nodes | 2 | 4 | read by analogy |
| +4n | 4 nodes | 1 | 4 | |

A node failure costs a stripe `u` units and a drive failure one, so a state
with `a` failed nodes and `b` failed drives survives while `u·a + b ≤ m`. This
reproduces every row of Dell's table. For +3d:1n1d it would also allow four
drives on four different nodes; Dell states three, so the twin caps drives at
three (`drive_limit`). The `u` for +4d:1n and +4d:2n is not stated in the
paper; it is the reading that matches the table.

The mirroring policies (2x to 8x) are priced on `/api/durability` ("Mirroring,
neighborhoods and outages that end" below). Small files are mirrored under
every policy: see "File size" below.

**Stripe width.** A stripe spreads `u` units over each node, so it has
`u·nodes − m` data units, capped at 16 (an estimate: the white paper says a
stripe spans the nodes, N+M, but states no maximum).

**Minimum nodes.** The paper states one case: "seven or more nodes are needed
for a cluster to support a +3n configuration". The twin reads it as a rule,
more data units than parity units (`u·nodes − m > m`), which gives 3 nodes for
+1n, 5 for +2n, 7 for +3n and 9 for +4n. That generalisation is the twin's.

## File size

Added for TI-134 on 2026-12-12. `file_footprint(size_bytes, policy, nodes)` in
`protection.py`; `GET /api/protection?file_kib=` or a POST with `fileKib`
(and optionally `policy` and `mix`). Without `fileKib` the response is what it
was before.

The stripe figure in the table above holds only for large files.

- **Blocks.** A file takes whole 8 KiB blocks.
- **At or below 128 KiB** the blocks are mirrored: one copy more than the
  drive failures the policy tolerates (3x for +2d:1n). That is `m + 1` except
  for +3d:1n1d, which has `m = 4` here and tolerates three drives, so 4x. Only
  the 3x case has a Dell worked example; the other counts are the twin's
  reading.
- **Above 128 KiB** the blocks fill 128 KiB stripe units (16 blocks). A stripe
  has `min(u * nodes - m, 16)` data units and `m` parity units. Each parity
  unit is as long as the stripe's longest data unit, so a short last stripe
  carries its own parity.
- **Efficiency** is logical bytes over disk bytes.

Six nodes, +2d:1n, by hand:

| File | Layout | On disk | Efficiency |
|---|---|---|---|
| 4 KiB | 1 block, 3 copies | 24 KiB | 17 % |
| 128 KiB | 16 blocks, 3 copies | 384 KiB | 33 % |
| 1,280 KiB | 10 + 2 units | 1,536 KiB | 83 % |

A mix is shares of logical bytes: the raw space needed per logical byte is
`sum(share / efficiency)`, and usable TB is raw TB over that. The page's mix
(10 % in 4 KiB files, 20 % in 64 KiB, 70 % in 1 GiB) is an illustration; on
600 TB raw it holds 294 TB against 500 TB for large files alone. Neither
figure takes off metadata, spare capacity or headroom.

**The middle of the curve is arithmetic, not measurement.** The one check
there is Dell's: files of 150 KB to 300 KB "typically see utilization of
around 50%" unpacked; the model gives 37 % to 54 % at those two sizes. The
spec for this view proposed striping in 8 KiB blocks, which would give about
80 % there; that is why the stripe is built from 128 KiB units.

**Left out, so read the small-file figures as the case where none applies.**
Small File Storage Efficiency (packing into parity-protected containers; off
until enabled; Dell: "80% or better" when containerized), inline data in the
inode (OneFS 9.3 and later, 8 KB inode pools; no size limit was read),
metadata (itself mirrored), and inline compression and deduplication. Node
placement in the drawing is schematic.

Sources, all read 2026-12-12 through a fetch tool that summarises the page:

- Dell Info Hub, PowerScale OneFS Best Practices: files of 128 KB or larger
  are "large"; smaller ones are "essentially mirrored".
  https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices
- Dell Info Hub, OneFS Technical Overview: 8 KB block; 16 blocks, 128 KB, per
  stripe unit.
  https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-technical-overview
- Dell Info Hub, OneFS Data Reduction and Storage Efficiency: a 24 KB file
  with two mirrors takes 72 KB; packing, its default and the 150-300 KB
  figure; inline data.
  https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-data-reduction-and-storage-efficiency
- Dell Community, 2015, a forum answer: "any file <= 128 KiB" is mirrored, and
  N+3 needs four copies.
  https://www.dell.com/community/en/conversations/isilon/space-calculation/647f50d6f4ccf8a8de9c65dd

## The chain

`twinkit.durability.node_chain`. A continuous-time Markov chain over
`(a, b)`, failed nodes and failed drives:

    (a, b) → (a+1, b)     at (nodes − a − b')·λn·c     a node with no failed drive
    (a, b) → (a+1, b−1)   at b'·λn·c                   the node holding a failed drive (b' = min(b, nodes − a))
    (a, b) → (a, b+1)     at ((nodes − a)·D − b)·λd·c  a drive on a surviving node
    (a, b) → (a−1, b)     at μn·(1 − pn)               a node reprotect finishes
    (a, b) → (a, b−1)     at μd·(1 − pd)               a drive reprotect finishes
    any move outside the tolerated set                  → loss (labelled node or drive)
    a reprotect from a state with no parity left        → loss at μ·p (URE)

`c` is 1 in state (0, 0) and the correlated factor elsewhere. One node
reprotect and one drive reprotect run at a time, side by side.

**URE.** A reprotect rebuilds each lost unit from `k` others, so a drive
reprotect reads `k` times the drive's data and a node reprotect reads `k/u`
times the node's data. With a ceiling of one unreadable sector per B bits,
`p = 1 − exp(−bits / B)`. The term applies only where `u·a + b = m`: with any
parity left, a bad sector is rebuilt from it.

**Repair times.** OneFS reprotects only data, in parallel: "file
reconstruction [is] a highly parallelized process" (white paper). Drive:
the drive's data over (every other drive × the per-drive reprotect rate).
Node: a wait before anyone gives up on the node, plus the node's data over
(the other nodes' drives × the same rate). The RAID row rebuilds a whole
drive, empty or not, onto one spare at 50 MB/s.

For the default pool: a drive holds 5 TB × 0.57 = 2.85e6 MB, so a drive
reprotect takes 2.85e6 / (119 × 5) / 3600 = 1.33 h, a node 24 + 20 × 2.85e6 /
(100 × 5) / 3600 = 55.7 h, and a RAID rebuild 5e6 / 50 / 3600 = 27.8 h.

**The RAID row.** `group_durability` for a 19-drive RAID 6 group (20 drives,
one hot spare), divided by the number of boxes, because any one box losing
data is a loss and the rates add. It prices drive failures only: a dead box
is an outage until it is repaired, not in the row.

## How it was verified

`twinkit/tests/test_durability.py` (the chain) and
`backend/tests/test_protection.py` (this twin's use of it):

1. **Reductions.** With no drive failures and `u = 1` the chain is
   `parity_chain(nodes, m)`; with no node failures it is
   `parity_chain(nodes·D, m)`. Both to 1e-9 over random parameters, URE share
   included.
2. **Exact rational solve** of (−Q)t = 1 with `fractions`, sharing no code
   with `absorb()`, over every policy and random rates.
3. **Seeded Monte Carlo**, 20,000 walks of two chains: mean within 3 %, each
   loss path's share within 1.5 points.
4. **By hand.** +1n on three one-drive nodes solved by substitution in the
   test; the repair hours above.
5. **Properties.** Lower failure rates raise MTTDL; the URE term and the
   correlated factor never raise it; without the URE term faster reprotects
   raise it; a policy that tolerates a superset of states never does worse.
6. **Dell's table.** The tolerated states of every policy are pinned.

## What the default pool shows

On six nodes with Dell's default +2d:1n the model gives about 9 years with the
URE ceiling and about 800 without, against Dell's stated aim of "an MTTDL of at
least 5,000 years or higher, depending on the configured protection level".
The reason is structural, and the page names it: +2d:1n (like +3d:1n and
+4d:1n) tolerates one node, so a node failure spends all its parity, and the
55-hour node reprotect then reads about 2e15 bits with none left. +2n keeps a
unit through the same failure and comes out near 4,000 to 900,000 years;
+4d:2n higher still. Dell's figure and the model's are not the same claim:

- the model treats every node failure as permanent (2 % a year, an estimate)
  where most real node outages end with the node back and nothing to rebuild;
- it uses the URE ceiling as a rate, where drives generally do better and
  OneFS scans media in the background;
- it assumes every stripe touches every failed component.

The page lets the reader move the node failure rate and the reprotect speed,
the two estimates the answer leans on hardest.

## Where the model is optimistic

- Independent, constant-rate failures (see PhysicsME5/MODEL.md).
- Only drives and nodes fail; no software, network, people or site.
- Reprotect at a steady rate; a busy cluster reprotects slower.

## Where it is pessimistic

- Every node failure is permanent.
- Every stripe touches every failed node and drive. True on six nodes; on a
  pool wider than the stripe, most stripes miss a given failure.
- Each failed drive costs a unit, even two on one node under `u = 1`, where
  they cost one.
- Any URE in a reprotect with no parity left loses the pool, where in practice
  it loses part of one stripe.
- No virtual hot spare or scrubbing credit.

## Inputs and their sources

| Constant | Value | Source |
|---|---|---|
| `drive_afr_pct` | 1.57 % / year | Backblaze Drive Stats for 2024, "The 2024 AFR for all drives listed was 1.57%", 298,954 drives. https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/ (read 2026-12-10). Estimate for PowerScale drives. |
| `node_afr_pct` | 2 % / year | Estimate; adjustable on the page. |
| `ure_bits` | 1e15 bits | As PhysicsME5 carries it from Seagate's Exos X20 datasheet (read there 2026-12-05; the PDF could not be text-extracted on 2026-12-10). Estimate. |
| `reprotect_mbps_per_drive` | 5 MB/s | Estimate; adjustable on the page. |
| `node_wait_h` | 24 h | Estimate. |
| `max_data_units` | 16 | Estimate. |
| `correlated_failure_factor` | 2 | Estimate, as PhysicsME5. |
| `raid_rebuild_mbps` | 50 MB/s | Estimate, PhysicsME5's `hdd_rebuild_mbps`. |

Dell: https://www.dell.com/en-us/infohub/articles/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas
(read 2026-12-10): the protection table, the stripe-width captions, the +3n
seven-node minimum, the +2d:1n default, the parallel reprotect, and the
5,000-year aim.

## Mirroring, neighborhoods and outages that end

Added 2026-12-26 (DCI-008, second pass). `GET`/`POST /api/durability`,
`backend/app/durability_views.py`, the "Mirroring, neighborhoods and outages
that end" card on `#protection`. A route of its own: `/api/protection` answers
byte for byte as before, at every level. Its query is the explorer's
pool plus `nodeStyle` (`stand-alone`, the default, since the twin draws F600
nodes; or `chassis`), `permanentSharePct` (10) and `returnHours` (24).

**Sources, read 2026-12-26.** Dell's Info Hub and delltechnologies.com
returned 403 to curl and to a headless browser today, so nothing below was
re-read from a Dell page. Four posts on Nick Trimbee's blog (a Dell
engineer's own site, not a Dell page) were opened:

- "OneFS Protection Overhead": the protection table, now including "2x to
  8x: Mirrored over 2 to 8 nodes, depending on configuration"; beyond the
  protection level OneFS "will re-protect everything possible and report
  errors on the individual files affected"; neighborhoods are "fault domains
  within a node pool".
- "OneFS Neighborhoods": each file is "fully contained within a single disk
  pool"; neighborhood sizes (stand-alone smallest 3, ideal 20, maximum 39;
  chassis smallest 4, ideal 10, maximum 19), the split at the 40th and 20th
  node, the growth patterns, partner nodes in different neighborhoods from
  20 nodes, each node of a chassis in its own neighborhood at 40.
- "PowerScale H and A-series Journal Mirroring and Hardware Resilience": after
  a persistent reset the node reboots and "the journal is marked as intact
  and no further repair action is needed".
- "OneFS FlexProtect": FlexProtect repairs smartfailed and dead devices; a
  "temporarily unavailable device" is a separate case.

**Mirroring.** `k`x is `node_chain` with `u = 1`, `m = k − 1` and one data
unit, so a reprotect reads one unit per unit it rebuilds. "k copies on k
nodes survive k − 1 drives or nodes" is the twin's reading of the blog's
one line. Needs `k` nodes. Without the URE term 3x and +2n are the same
chain on six nodes (pinned); with it, 3x does better, because +2n's
reprotect reads four units for each one it rebuilds. On the default pool:

| Policy | MTTDL, URE ceiling to none | Usable |
|---|---|---|
| 2x | about 10 to 500 years | 50 % |
| 3x | about 10,000 to 900,000 years | 33 % |
| 4x | about 2 × 10^7 to 2 × 10^9 years | 25 % |

**Neighborhoods.** `neighborhoods(nodes, style)`: stand-alone pools are one
neighborhood to 39 nodes, then twenty to a neighborhood with the last one
growing; chassis pools are one to 19, two grown evenly from 20 to 39 (the
blog's own pattern ends "(19, 20)", one over its stated maximum; the twin
follows the pattern), four of ten at 40. The page stops at 40 nodes, so no
rule past it is encoded. Each neighborhood is priced as its own chain, on
its own nodes, with its own stripe width (`min(u·n − m, 16)`) and with
reprotect work shared only by its own drives (each file lives in one disk
pool). Neighborhoods fail independently, so loss rates add:
`1/MTTDL = Σ 1/MTTDL_i`. Below the split the answer equals the one-group
figure (pinned). Above it, splitting always helps without the URE term
(pinned at 40 nodes); with the URE ceiling, policies where one node takes all
the parity stay URE-bound either way (40 chassis nodes, +2d:1n: about one
year both ways). A chassis failure, which takes up to four nodes of one
neighborhood below 20 nodes, two from 20 and one at 40, is stated in words
and not priced.

**Outages that end.** `twinkit.durability.node_chain_transient`, state
`(a, c, b)`: nodes lost for good, nodes out for a while, failed drives.

    (a, c, b) → (a+1, c, b) / (a+1, c, b−1)   lost for good, as node_chain, from nodes up
    (a, c, b) → (a+1, c−1, b)                 a node that is out turns out lost, c·λp
    (a, c, b) → (a, c+1, b)                   an outage that will end, (nodes − a − c)·λt
    (a, c, b) → (a, c, b+1)                   a drive on any node not lost, ((nodes − a)·D − b)·λd
    (a, c, b) → (a, c−1, b)                   a node comes back, c·μr
    reprotects as node_chain, only while u(a+c) + b ≤ m
    URE loss only when c = 0 and u·a + b = m
    loss only when u·a + b > m or b > drive limit

`λp + λt` is the explorer's node rate (2 %/yr); `permanentSharePct` splits
it. A stripe that cannot be read while a node is out is unavailable, not
lost (the blog: beyond its protection level OneFS reports errors on the
files affected; a node back from a reset needs "no further repair action").
At most `m//u + 1` nodes are out at once; one more outage then is dropped,
which is optimistic at order `(λt/μr)^(m//u+2)`. The page also reports the
expected hours a year in which some stripe cannot be read
(`unavailable_share`, computed with `absorb` by making the unreadable
states instantaneous and differencing).

What it does to the default pool (one significant figure, as the page):

| Policy | Every outage permanent | 10 % permanent, back in 24 h |
|---|---|---|
| +1n | 3 to 500 years | 5 to 1,000 |
| +2d:1n | 9 to 800 | 90 to 8,000 |
| +2n | 4,000 to 900,000 | 20,000 to 5,000,000 |
| +3d:1n1d | 2,000 to 10,000 | 30,000 to 1,000,000 |
| +4d:2n | 20,000 to 1,000,000 | 2,000,000 to 200,000,000 |

So for Dell's default the 5,000-year aim falls inside the bracket only once
most outages end, and then only at the "no unreadable sectors" end. With
the datasheet ceiling as a rate, +2d:1n stays URE-bound: one node lost for
good spends all its parity, and the reprotect then reads about 2 × 10^15 bits
with none left. The two inputs are estimates with no published figure.

**When outages that end are worse.** An outage longer than a reprotect
leaves stripes short of parity for longer and stalls the drive reprotects
behind it, so with long outages the "ends" model can come out below the
permanent one (pinned: +1n on three one-drive nodes with three-week outages,
and +1n on the default pool with half the outages lasting 30 days). It needs
an outage much longer than a reprotect: at the slider's 168 hours, with a
tenth permanent, every policy on the default pool still comes out ahead. The
page says "can" beside the sliders for that reason.

**How it was verified.**

- `twinkit/tests/test_durability.py`: with no outages that end the chain is
  `node_chain` transition by transition, absorption split included
  (property test); exact rational solve over random layouts; a seeded
  random walk (20,000 walks, mean within 3 %, each loss path within 1.5
  points); one layout by hand, every transition pinned; the URE term never
  helps; splitting the rate lands between "all permanent" and "outages left
  out" when nodes come back no slower than a reprotect and without the URE
  term (with it, a stalled reprotect that was bound to meet a bad sector
  delays the loss, the same effect that lets a slower rebuild raise MTTDL);
  the inversion above.
- `tools/onefs_durability_check.py`, a second implementation sharing no
  code: it places every node and drive of one configuration and adds each
  one's events, solves `(−Q)t = 1` over the rationals, prices the default
  pool from first principles, and re-grows the neighborhoods one node at a
  time from the blog's patterns. `backend/tests/test_durability_views.py`
  holds the two to 1e-9 on ten cases (four small layouts with arbitrary
  rates, six default-pool cases), on the split and one-group figures of a
  40-node stand-alone and a 21-node chassis pool, and to equality on
  neighborhood sizes for 4 to 40 nodes of both styles.

## Not built

- Small-file packing, inode inlining, metadata and data reduction ("File
  size" below).
- A chassis failure (several nodes of one neighborhood at once) as a priced
  event; disk pools inside a neighborhood as separate failure domains, and
  sled protection (each drive of a sled in a different disk pool).
- Partial stripe overlap on pools wider than the stripe.
- Expected bytes lost per mission (Greenan, Plank and Wylie's alternative to
  MTTDL).
- A field rate for unreadable sectors to replace the datasheet ceiling.
