# DellPowerEdgeR960

A digital twin of the Dell PowerEdge R960, Dell's four-socket 4U rack server, as a scale-up memory lesson. Four processors share one 16 TB memory image, and for any core three quarters of that memory belongs to another socket. The twin powers the server on, trains 64 DIMMs, loads a 12 TB in-memory database, and runs the same queries twice: once with memory interleaved over all four sockets and once with NUMA-aware placement. Then a socket goes offline and a quarter of the memory goes with it.

It is the other end of `DellPowerEdgeR9810/` (one socket, nothing to cross). Spec: `duet_claw_improvements/DCI-032-poweredge-r960-twin.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR960        # backend :8120, frontend :5293
```

Pages: the placement trace (`/`), the power cap (`#cap`), the map (`#anatomy`), components and options (`#components`), use cases (`#usecases`) and the guided tour (`#tour`). `#phase=<name>` and `#step=N` open the trace at a step. The trace is served at `GET /api/placement?level=1..5`.

## The trace

| Step | Phase | What happens |
|---|---|---|
| 0 | `standby` | AC applied; only iDRAC is awake. 16 TB installed, none online |
| 1 | `post` | Four processors out of reset: 240 cores |
| 2 | `train` | 64 DIMMs trained, sixteen per processor. The longest stage |
| 3 | `boot` | One address space, four NUMA nodes of 4 TB |
| 4 | `load` | The database loads 12 TB, striped over all four sockets |
| 5 | `interleaved` | Queries: 25% local, 1.525 x local latency, 160 GB/s per socket (links bind) |
| 6 | `reload` | Restarted NUMA-aware; the memory ledger is unchanged |
| 7 | `numa-aware` | The same queries: 90% local, 1.07 x, 281.6 GB/s per socket (channels bind) |
| 8 | `service` | Socket 4 offline: 12 TB online, 4 TB not online |
| 9 | `restored` | Four sockets again |

The tour's signature step is `most-of-it-is-remote`, pinned to step 5. The beat before it asks the reader what share of accesses is local when pages are striped over four nodes.

## A power cap across the four sockets (`#cap`, `GET /api/cap`)

DCI-253. One cap on the four processors, two ways to split it (evenly, or by load), three workloads (even load NUMA-aware, even load interleaved, a hot shard on socket 4). The page draws each socket's clock and watts as two bars on the map; `#cap=<watts>,<even|by-load>,<even|interleaved|hot-shard>` links a choice. Derivation, proofs, tables and the differences from the catalog spec: [`spec_cap.md`](spec_cap.md).

- **Every watt and timing share is an estimate**, tagged in the answer and on the page: 100 W static and 250 W dynamic a socket, a clock floor of 0.4, a compute share of 0.45, a hot socket with twice the load. Dell and Intel publish no per-socket power curve for this server. The interleaved memory term is the trace's own latency ratio (1.525 / 1.07, illustrative).
- **Even load.** The rate is concave in a socket's watts, so the equal split is optimal: 1,400 to 1,000 W (29%) costs 7.7% NUMA-aware and 6.3% interleaved.
- **Hot shard.** An even 1,000 W gives a service level of 0.4615 against 0.5 uncapped; by load, socket 4 keeps 350 W and the other three sit at 116 W, 698 W in all, and the service stays 0.5 down to 698 W (22.2% above the even cap at 700 W).
- **Sensitivity.** Over a compute share of 0.2 to 0.7 and a dynamic-to-static ratio of 1.5 to 4 the 29% cut costs 3.1% to 14.4%.
- **Checked twice.** `python3 tools/r960_cap_tables.py` works the tables by another method and shares no code; `tests/test_powercap_tool.py` compares the two. The law and the splits are `twinkit/dvfs.py`.
- **Not claimed.** That iDRAC or the processors accept a cap target per socket. The page calls it a policy question. The placement trace still states no wattage.

## Invariants (all pytest, `backend/tests/`)

- **Slots.** 64 slots = 4 sockets x 8 channels x 2 DIMMs per channel; 16 slots and 4 TB per socket; 256 GB per DIMM. The map draws the same sum: two banks of eight slots on four channels beside each socket, and no other region has memory.
- **Bus rate.** `channels x MT/s x 8 bytes`: 307.2 GB/s per socket at 4800 MT/s and 281.6 at 4400. The trace uses 4400 because every slot is full, and no step's bandwidth exceeds it.
- **Local share.** Interleaved is `1/n`; NUMA-aware is `1 - s`. Local plus remote equals 10,000 per 10,000 on every query step, and all three are zero when no query runs.
- **Latency.** `p + (1 - p) r`: 1.525 interleaved and 1.07 NUMA-aware at the defaults. All local costs 1, all remote costs `r`, `r = 1` makes placement irrelevant, and more local is never slower.
- **Bandwidth.** `min(B, C (n - 1) / (1 - p))`. Never above the channel bus rate, never falling as the local share rises, and the limiter flips where the two bounds meet (42.6% remote at the defaults).
- **Only placement differs.** The interleaved and NUMA-aware query steps are equal field for field except the policy and the numbers derived from it (local and remote share, latency, bandwidth, its limiter, and the link fill and link ceiling). A policy changes only on a load step: pages do not move by themselves.
- **Links.** `linkUtilPermille = B (1 - p) / ((n - 1) C)` and `linkCeilingGbs = C (n - 1) / (1 - p)`: 1,000 and 160.0 interleaved, 235 and 1,200.0 NUMA-aware, 352 and 800.0 with one socket out; both 0 while no query runs. The trace page draws them beside the map (`AccessTraffic.tsx`, `accessGlyphs.ts`); `npm test` in `frontend/` checks the drawing arithmetic against a fixture the backend keeps equal to the engine.
- **One placement model.** The share, latency and bandwidth arithmetic is `twinkit/numa.py`, shared with the R9810 and R7725; this twin passes its own rule (every shared access is remote).
- **Memory ledger.** Used + free = online, online + not online = installed (16 TB) on every step. Used never exceeds online. No memory is online before it is trained. No data sits on an offline socket's memory.
- **A socket offline removes exactly a quarter.** 4,096 GB and 60 cores, and that socket and its two banks are the only regions that go dark.
- **Power cap** (`test_powercap.py`, `test_powercap_tool.py`): both tables to 0.001; equal split optimal under perturbation; service never falls as the cap rises; by load never below even; no split spends more than the cap; every assumption tagged; numbers identical at every reading level.
- **Training is the longest stage**, by playback dwell only. The trace has no clock field and states no duration or wattage (a test rejects both in the prose).
- **Sourcing.** Every cited URL is in `sources.json` with how it was read; a source that was not opened says so in its label; no accelerator model and no price appears; the socket links are labelled "to confirm".
- **Tour.** The shared tour invariants, plus: the signature step pins the interleaved query step by label and quotes its numbers; the question sits on the beat before it; no beat lights a region the trace has dark; illustrative figures are labelled at every level.
- **Reading levels.** Trace steps, the overview, region descriptions, the intro, the tour and its question are authored at levels 1, 3 and 5.

## Sourced, derived, illustrative, unpublished

Read on 2026-12-05. `sources.json` has the claim-by-claim list.

**Sourced from Dell, pages opened**

- Product page, [US](https://www.dell.com/en-us/shop/ipovw/poweredge-r960) and [Canada](https://www.dell.com/en-ca/shop/ipovw/poweredge-r960): 4U; up to four 4th Generation Intel Xeon Scalable processors, up to 60 cores each; 64 DDR5 RDIMM slots, up to 4800 MT/s, 16 TB; up to 12 PCIe Gen5 slots; up to four 400 W double-wide accelerators; the drive bay options; controllers and BOSS-N1; LOM and OCP cards; iDRAC9; dimensions and weight. The page offers Contact Sales and no price.
- Installation and Service Manual, [processor specifications](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/processor-specifications?guid=guid-eba87302-35e9-4f80-9acc-84260f1141a2&lang=en-us): "H" SKUs, up to four.
- [Inside the system](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/inside-the-system?guid=guid-fe6ba293-c24b-474e-b3a6-e35e4d6f0a6f&lang=en-us): processors 1 and 2 on the system board, 3 and 4 on the processor expansion module; PSU1 to PSU4; risers 1 to 4; liquid cooling modules.
- [PSU specifications](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/psu-specifications?guid=guid-cb2e6800-d103-4b9d-aa53-df483e8db34d&lang=en-us): the 1100 W to 2800 W supply list and its input-voltage notes.
- [Cooling fan specifications](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/cooling-fan-specifications?guid=guid-59268eb8-2f27-40b2-bda5-94c21a02596c&lang=en-us): up to six sets of standard fans.
- [General memory module installation guidelines](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/general-memory-module-installation-guidelines?guid=guid-841ca5c9-cf8d-4c22-9ea0-761296b8c5d7&lang=en-us): the bus speeds the platform can run at.

**Sourced from Intel, page opened**

- [Xeon Platinum 8490H specifications](https://www.intel.com/content/www/us/en/products/sku/231747/intel-xeon-platinum-8490h-processor-112-5m-cache-1-90-ghz/specifications.html): 60 cores, 8 memory channels, 4800 MT/s at one DIMM per channel and 4400 MT/s at two, up to 4 UPI links, 4 TB per processor. The twin takes this as the 60-core H SKU; Dell's own list of supported SKUs was not read.

**Not opened**

- Dell's [R960 Technical Guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r960-technical-guide.pdf) returned HTTP 403. A search summary of it gave the same two memory speeds and "up to four UPI links per processor". Nothing the engine computes rests on the summary alone.
- The manual's [memory specifications](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/memory-specifications?guid=guid-79fcf6c1-46cd-4224-b45a-d61276340cc6&lang=en-us) page returned no table (not opened). The riser table and the thermal restriction matrix were not read either.

**Derived** (labelled "derived" in the UI): 16 DIMMs and 4 TB per socket, two DIMMs per channel, 256 GB per DIMM, 240 cores, and the bus rates 281.6 and 307.2 GB/s per socket. The spec proposed 307.2 GB/s as the per-socket figure; that needs one DIMM per channel, and the full 64-DIMM build runs at 4400 MT/s, so the trace uses 281.6 and serves 307.2 beside it.

**Illustrative** (labelled in the UI wherever quoted):

- Remote-to-local latency ratio, 1.7. No Dell or Intel figure was found.
- Capacity of the path between two sockets, 40 GB/s each way. Chosen so the default shows both limiters.
- Shared-data fraction, 10%, counted as remote in full (the worst case for NUMA-aware placement).
- The workload: a 12 TB database, one thread per core, and the order of events.
- Whether the server runs on three processors. The `service` step shows who owns the memory; it is not a Dell service procedure.

**Unpublished or unread, so absent**: the UPI topology (the map draws one block marked "to confirm"), which PCIe slot belongs to which processor, accelerator models, the redundancy mode of the four supplies, any build wattage, any training or load time, and any price.

## The model and what it leaves out

`backend/app/engine.py` carries the derivation in its docstring. With `n` sockets online, threads spread evenly, local probability `p`, latency ratio `r`, channel bus rate `B` and pair capacity `C`:

- latency multiple = `p + (1 - p) r`
- a socket's channels serve its own local traffic `X p` plus `X (1 - p) / (n - 1)` from each of the other `n - 1` sockets, which sums to `X`, so `X <= B`
- each directed pair carries `X (1 - p) / (n - 1)`, so `X <= C (n - 1) / (1 - p)`

Hand checks in the tests: interleaved `40 x 3 / 0.75 = 160`; NUMA-aware `40 x 3 / 0.1 = 1,200`, so the channels bind at 281.6.

Not captured: the real link topology (the model assumes an equal path between every pair), coherency traffic on the links, the gap between a bus rate and measured bandwidth, latency rising under load, sub-NUMA clustering, and any access pattern that is not uniform over the remote sockets. `simulate()` takes no scenario input; the pure functions take the socket count, shared fraction, ratio and capacities as arguments and are tested over their range.

## Memory mirroring is not offered (TI-114, not built)

`twin_improvements_2026-12/TI-114` asked for a planner showing full memory mirroring halving 16 TB to 8 TB, so that the 12 TB database no longer fits. Its first step says to stop if this server does not offer mirroring. Read on 2026-12-12, it does not, so there is no `protection.py`, no `/api/protection` route and no card, and the trace is unchanged.

- The manual's [memory settings page](https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/memory-settings?guid=guid-a00c86b4-1194-430a-8de6-0d5f19118c1f&lang=en-us) describes three values of Memory Operating Mode: Optimizer Mode, Dell Fault Resilient Mode and Dell NUMA Fault Resilient Mode. The word "mirror" does not appear on it. The page was read through a fetch tool that summarises.
- A reseller-hosted [copy of Dell's Technical Guide](https://cdn.shopify.com/s/files/1/0248/8539/5502/files/Dell_PowerEdge_R960_Technical_Guide.pdf) was searched as text for "mirror", "fault resilient" and "operating mode". Its memory chapter lists DIMM types and speeds and names no protection mode.
- A generic Dell [article on BIOS memory modes](https://www.dell.com/support/kbdoc/en-us/000138771/poweredge-how-to-configure-the-memory-in-the-bios) is reported by a search summary to list a Mirror Mode among PowerEdge modes. The article itself returned HTTP 404, and nothing ties that list to the R960.

What the settings page does offer is different from mirroring, and none of the halving arithmetic applies to it:

- **Dell FRM and NUMA FRM** set aside a percentage of installed memory, chosen by the user, as a zone that select hypervisors use. The guidelines page limits it to eight or sixteen DIMMs per processor.
- **ADDDC** maps out failing DRAMs. It applies to x4 DIMMs only and is on by default.
- **DIMM Self Healing (PPR) on Uncorrectable Memory Error** is on by default.

No page read here says which errors the server survives in any mode, so the twin makes no such claim. The same settings page says Node Interleaving is disabled and unsupported with four processors. That is a BIOS setting, not the database's page placement that the trace's `interleaved` steps compare.

## Not done

- No photographs: none are licensed.
- The anatomy's year field reads 2023, which is Intel's launch quarter for the processor. The R960's own launch date was not read.
