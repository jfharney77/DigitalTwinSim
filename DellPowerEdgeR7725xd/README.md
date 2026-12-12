# DellPowerEdgeR7725xd: the drives outrun the wire

Dell's storage-dense 2U two-socket server on AMD EPYC 9005: 24 front U.2 Gen5 NVMe bays, no RAID controller, and the first server Dell names for its software-defined storage. Built from `duet_claw_improvements/DCI-177`.

The one idea: **the drives outrun the wire.** Twenty-four drives at 14 GB/s read 336 GB/s; 800 GbE carries 100 GB/s. The ratio is 3.36, so a storage node is held back by its network, and the spare drive bandwidth is what a rebuild spends without touching it.

Backend 8146, frontend 5319 (`scripts/dev.sh DellPowerEdgeR7725xd`). Pages: the trace (`#scenario=network-rebuild` for the other rebuild), `#anatomy`, `#components`, `#usecases`, `#tour` (signature step `drives-outrun-the-wire`).

API: `GET /api/bandwidth?scenario=local-rebuild|network-rebuild`, `/api/scenarios`, `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`; all take `?level=1..5`.

Phases: `idle, client-burst, saturate, drive-fail, rebuild, steady`.

## Invariants (backend/tests)

- The wire never carries more than 100 GB/s; drives never read more than they can; the drive side never passes 24 x 15.75 GB/s.
- `driveToWireRatio` is computed on every step as drive side over wire ceiling.
- A local rebuild puts 0 GB/s on the wire. A network rebuild puts exactly its rate on the wire and takes it from the clients.
- The 24 bays are one row across the front with the fans behind them and nothing between.
- The lane gap is a question (`app/lanes.py`, `TOPOLOGY_DECIDED = False`): no region or line claims a topology.

## Sourced, illustrative, open

**Read for the spec on 2026-12-10 through a summariser, and refused (HTTP 403) on 2026-12-11:** Dell's US product page (two EPYC 9005 to 192 cores, 24 RDIMM slots to 6400 MT/s and 3 TB, 24 x U.2 and 40 x E3.S/L, no PERC, BOSS-N1, up to five x16 slots while listing six, OCP 3.0, 1500 to 3200 W, size and weight) and the Technical Guide Rev. A03 ("up to 128 lanes of High Speed I/O", riser configurations, thermal limits, six fans). The guide's last 12,553 characters have still not been read, so no statement is made about a block diagram.

**Read through a summariser on 2026-12-11:** StorageReview's review and first look: each drive on its own Gen5 x4 link with no switch, 160 lanes (96 to drives, 64 to four rear slots), one inter-processor link per processor given up, Micron 9550 PRO 15.36 TB rated 14,000 MB/s read, about 314 GB/s read locally and 160 GB/s over the network with four dual-port 200 GbE cards. These are a reviewer's statements about a review unit.

**Seen in a search excerpt only:** AMD's EPYC 9005 datasheet giving 160 lanes for two sockets (amd.com did not answer).

**The 800 GbE** is the figure the Exascale twin quotes from Dell's blog; the blog was not reopened.

**Illustrative:** the two 400 GbE cards, the client demand (60 then 150 GB/s), the 8+2 erasure code, the network rebuild's 25 GB/s, and every time. Rebuild times are bandwidth alone.

## Open: the lanes

24 x4 drives are 96 lanes and five x16 slots are 80: 176, against "up to 128". StorageReview's 160 covers four slots, not five. AMD's figure was not read from AMD, and no Dell block diagram was read, so no topology is drawn.

## Photos

None. No openly licensed photograph was searched for.

Cross-references: `DellPowerEdgeR7725/` (the same processors, memory outside the slots), `DellExascale/` and `DellObjectScale/` (the software these servers run), `DellPowerEdgeR670/` (lanes wired to one socket).
