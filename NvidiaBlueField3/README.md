# NvidiaBlueField3 — bare-metal tenant digital twin

A digital twin of the **NVIDIA BlueField-3 DPU** (data processing unit): a PCIe
card that takes the place of a server's network adapter and is a second
computer, with up to 16 Arm cores, 32 GB of memory, its own operating system, a
hardware packet pipeline, its own management controller and a 1GbE out-of-band
management port.

## The one idea

**The infrastructure runs on its own computer.** A cloud operator's virtual
switch, storage virtualisation and security policy run on the card, so a
bare-metal tenant can own the host outright, with root, and the policy is still
not the tenant's to change. The trace follows one tenant: the DPU boots first
and on its own, the operator restricts and programs it over the out-of-band
port, the host is handed over, packets are processed in the card's hardware,
and then root on the host turns on the card.

Two hero counters, both computed from ledgers that ride on every step:

- `hostCoresSpentOnInfrastructure`, which exists to be 0. Every infrastructure
  task is a record with the one region it runs in and the cores it occupies;
  the counter is the sum over tasks placed in a host-zone region of the map.
  The same function over the NIC-mode placement of the same tasks gives 5.
- `policyChangesFromHost`, which exists to be 0 after six attempts are made
  and counted (`hostAttemptsTotal` reaches 6). Each attempt is a record with a
  channel and an effect, and `adjudicate(mode, channel)` decides its outcome
  from the card's operating mode alone. The same six attempts under the mode
  the card ships in give 3 changes and 2 reads; under NIC mode, 4 and 2.

The twin is deliberately not a claim that the card cannot be broken:

- **The second zero belongs to a mode.** It holds in Zero Trust (restricted)
  mode, which the operator has to set from the card's own side. DPU models ship
  in DPU mode and SuperNIC models in NIC mode. The lockdown is its own trace
  phase of two steps, the command and the power cycle that puts it in force,
  and the mode table is on the page beside the zero.
- **The card is a computer with software on it.** NVIDIA's July 2026 bulletin
  (CVE-2026-65094, Virtio-Net on BlueField-3, CVSS 9.0) is in the limits step,
  the tour and the catalog. It is not on this trace's path, and the copy says
  so. The counters cannot see inside the card: a compromised DPU would still
  report 0.
- **The protection runs one way.** Operator's policy from the tenant; not the
  tenant's data from a host compromise, and not the tenant from the operator.

## Where research changed the brief

- **"The tenant cannot touch them" is true in one of three modes, and it is
  not the default.** NVIDIA's documentation lists what Zero Trust mode takes
  from the host (port ownership, hardware counters, the tracer, RShim, firmware
  flashing). Its mode table lists plain DPU mode as "Host-trusted" and says the
  host administrator can update the firmware and change the card's mode there,
  so a card in plain DPU mode leaves them with the host.
  The trace gained a `lockdown` phase before the host is powered, the attempts
  are the documented channels, and the counterfactual table runs them under
  all three modes.
- **NIC mode does not move the packet work onto host cores.** A plain adapter
  still offloads encapsulation, connection tracking and encryption. So the
  counterfactual for the first counter moves only the three software tasks to
  the host (5 illustrative cores), not the hardware ones. NVIDIA's "up to 300
  CPU cores" claim (2021) is quoted as NVIDIA's and not used.
- **A second half was added to the idea.** The host cannot change the policy,
  and it also cannot stop the operator changing it: a `quarantine` step
  installs a new policy over the out-of-band port under a live hostile host.
  `policyVersion == policyChangesFromOperator + policyChangesFromHost` on every
  step.
- **The longest stage is the power cycle after the lockdown command,** with
  the host off. NVIDIA says the restriction takes effect only after the Arm
  and NIC components are reset and recommends a power cycle, so the card
  starts a second time before the host is powered once. That is the honest
  cost: a second computer per server to boot (twice, in Zero Trust mode),
  patch and power. Until 5 December 2026 the trace stated the restart in
  prose and did not draw it; see "Trace decision" below.
- **BlueField-4** is announced (28 October 2025), with early availability
  expected "as part of NVIDIA Vera Rubin platforms in 2026" (NVIDIA). NVIDIA's
  datasheet for it is dated June 2026 (the first version of this twin said no
  datasheet was found; that was wrong). No notice of general availability as a
  card was found on 2026-11-27, so it is a catalog entry and a sentence in the
  trace, not a model.
- **The verification pass of 2026-11-27 changed four things.** See
  `VERIFICATION.md`. The twin had been written from the April 2021 launch
  datasheet: the current one (July 2025) and the user guide give DPU models
  32 GB, not 16 GB, and one or two ports, not up to four. The restriction is
  not live when the command returns: NVIDIA says the card must be reset and
  recommends a power cycle. That pass left the restart out of the trace and
  said so in the copy; DCI-020 drew it on 5 December 2026. The "host holds all five in DPU mode"
  reading now rests on NVIDIA's "Host-trusted" label and its mlxprivhost
  manual, not on inference alone. And BlueField-4 has a datasheet.

## Invariants (`backend/tests/`, 164 tests)

- `hostCoresSpentOnInfrastructure == 0` on every step, recomputed from the task
  ledger and the drawing's geometry; the engine's zone table agrees with the
  drawing; the counter is not vacuous (a task on `host-cpu` is counted).
- The infrastructure is real: six tasks once the host is up, 5 of 16 Arm cores
  busy, every task right of the link. Tenant cores + infrastructure cores on
  the host = 64, exactly.
- Same tasks in NIC mode: 5 host cores; hardware tasks stay in the pipeline.
- Six attempts made, covering all five channels NVIDIA lists plus the data
  path; every outcome equals `adjudicate(mode, channel)`; 0 changes, 0 reads.
- The same attempts in DPU mode: 3 changes, 2 reads. Adjudicated against the
  mode of the step just before `lockdown`, the trace's own attempts succeed.
  Lockdown precedes host power.
- Mode table: (0, 0, 0), (0, 3, 2), (5, 4, 2) for zero-trust, dpu, nic. The
  dpu and nic rows say "host-trusted" (NVIDIA's label) and say which part is
  the twin's reading.
- The lockdown command step says at every level that the restriction needs a
  restart of the card and keeps `dpuMode` at `dpu`. The next step is the power
  cycle: it carries NVIDIA's sentence verbatim, changes `dpuMode` to
  `zero-trust`, relights the card's own computer and nothing of the host's,
  and lasts exactly as long as the two start-up steps together (240 s,
  computed from them, illustrative). `tests/test_trace_decision.py` holds the
  trace to `trace_decision.json`.
- Policy version is a ledger of who changed it; rules do not move during the
  attack.
- The DPU is up, restricted and programmed before the host has power, and no
  host-side region or the link is lit before the handover.
- Operator changes light the operator, the out-of-band port, the DPU's OS and
  the pipeline; the first lights nothing of the host's.
- Packets: sent = forwarded + dropped = via Arm + in hardware on every step
  (1,007,001 = 1,000,001 + 7,000 = 51 + 1,006,950). First packet via the Arm
  cores, the rest not; every step with packets lights the pipeline; forbidden
  traffic is all dropped and the ports are dark.
- Signature step: five management attempts refused, lit set is the host plus
  the link and the devices the host sees, nothing of the DPU's own computer
  lit, policy unchanged.
- The power cycle is the unique longest stage and the longest stretch of time.
- Limits step names Zero Trust and CVE-2026-65094 at every level, cites the
  fixed versions, and says it is not a break of this trace.
- Geometry: the boundary is drawn and the sides are separate; the link is the
  thinnest shape and spans the full height; the DPU has a processor, memory,
  OS and controller of its own on its side; the pipeline sits between the host
  and every network port; the devices the host sees are the DPU's nearest
  face; the operator, out-of-band port and DPU controller are all right of the
  link and share a row; the management port is apart from the data ports; the
  server's controller is on the host's board but outside the host outline; the
  DPU is drawn at least as big as the host.
- Tour: signature step `host-owned-policy-holds` pinned to the refused-attempts
  step by label; beats light only what the trace lights; the longest stage and
  the limits each have a beat.

Phase order: `off → dpuboot → lockdown → program → handover → firstpacket →
fastpath → compromise → quarantine → limits → aftermath` (14 steps; `dpuboot`,
`lockdown` and `compromise` have two each).

## Trace decision, 5 December 2026 (DCI-020)

Verdict: **rebuild**, to draw a missing beat. The record is
`trace_decision.json`; `VERIFICATION.md` has the row. It is the spec's
suggested verdict, carried out and awaiting the owner's confirmation.

- New step 4, phase `lockdown`: "The card is power cycled, and only then is
  the restriction in force". Old step N is new step N for N ≤ 3 and N + 1 for
  N ≥ 4. No phase was added or renamed.
- `dpuMode` becomes `zero-trust` on step 4, not on the command (step 3).
- Sourced: that a reset is required and a power cycle recommended (modes
  page); that disabling RShim needs a power cycle and the other three flags a
  firmware reset (mlxprivhost manual).
- The twin's own: the 240 s (its 60 s of standby and 180 s of boot, repeated;
  NVIDIA publishes no duration); that the operator issues the power cycle out
  of band with the host off (NVIDIA's page does not say who or how); and
  holding `dpuMode` at `dpu` until the power cycle. The mlxprivhost manual
  says "Restrict configuration takes effect immediately, but
  disabling/enabling RShim requires power cycle", and marks the other three
  flags "requires FW reset to be applied", so the level is set at once and
  the channels the six attempts test are not closed until the restart.
- The failure scenario skips both steps and so reaches the tenant 240 s
  sooner than the happy path, which is the twin's reading of why the omission
  is easy to miss.

## When it goes wrong: `left-in-dpu-mode`

`GET /api/tenant?scenario=left-in-dpu-mode` (listed by `GET /api/scenarios`,
`#scenario=left-in-dpu-mode` in the UI, 404 for an unknown id) is the same
tenancy with one step missing: the operator never runs the restriction, so
the card stays in DPU mode. `app/scenarios.py` takes the happy path's step
records, changes only the mode, and folds them with the engine's own
`run_steps`, so the outcomes change because `adjudicate` is given a different
mode and for no other reason. The happy path is pinned by digest in
`tests/test_scenarios.py`.

- What fails: the same six attempts give 3 policy changes from the host and
  2 reads, the DPU-mode row of the mode table.
- What still holds: all six attempts are counted, and
  `policyVersion == policyChangesFromOperator + policyChangesFromHost` on
  every step (5 = 2 + 3 at the end). Host cores spent on infrastructure
  stays 0, which is why nothing looks wrong before the breach.
- Documented (NVIDIA's modes page and mlxprivhost manual): DPU models default
  to DPU mode, the mode is listed host-trusted, the host administrator can
  update the firmware and change the mode, an unrestricted host reads
  PRIVILEGED.
- This twin's reading, and labelled so in the copy: that each of the five
  channels succeeds individually, the three-change and two-read split, the
  forbidden burst still being dropped by the rules already in the pipeline
  (the weakest claim: a host that has pushed its own image can rewrite them,
  and the trace does not play that move), and the quarantine landing.

## How long must a connection be? (TI-065)

The trace's 1-to-1,000,000 split between the Arm cores and the pipeline is a
property of its traffic. `app/slowpath.py` (pure) varies it: a panel on the
`firstpacket` and `fastpath` steps, served by `GET /api/slowpath`, with a
slider for packets per flow and a choice of frame size. At 400 Gb/s of
1,538-byte frames (32.5 M packets/s), with the 11 cores the trace leaves free
and 20 µs of core time per new flow, the cores accept 550,000 flows/s and the
break-even is about 59 packets per flow. The free-core count is read from
`_TASK_SPECS`. The trace is unchanged.

- **The 20 µs is this twin's estimate.** No NVIDIA connection-setup rate for
  BlueField-3 was found, so there is no sourced figure and no second
  (rule-insertion) ceiling.
- **One slow-path packet per flow**, as the trace draws it. NVIDIA's Virtual
  Switch on BlueField page says only established connections can be offloaded,
  so a real TCP handshake sends more.
- 400 Gb/s is the fastest port rate in the datasheet; one such port is
  modelled. The hardware pipeline's own packet-rate limit is not.

## What the pipeline is worth (DCI-400)

The first counter is 0 in DPU mode and 5 in NIC mode, and both come from a
task list. The three tasks the pipeline does (overlay encapsulation, the
stateful firewall, encryption on the wire) are 0 cores in every mode, and they
are the ones whose cost grows with traffic. `app/datapath.py` (pure) prices
them as host software, served by `GET /api/datapath` and drawn as a panel
under the charts and as a fourth row in the mode table. The trace, the three
mode rows and both hero counters do not read it; `/api/tenant` is byte for
byte what it was.

    packets/s         = link rate x load / (8 x (mean frame bytes + 20))
    switching cores   = packets/s / packets/s per core
    encryption cores  = packets/s x 8 x mean frame bytes / crypto rate per core

| 400 Gb/s of | Packets/s | Switching (3 M/core, estimate) | Encryption (Intel, measured) | Data path | With the 5 control cores |
|---|---|---|---|---|---|
| 1,518-byte frames | 32.5 M | 10.8 | 5.4 | 16.2 | 21.2 of 64 |
| 7:4:1 mix of 64, 594, 1,518 B (mean 361.8 B) | 130.9 M | 43.6 | 9.7 | 53.4 | 58.4 of 64 |
| 64-byte frames | 595.2 M | 198.4 | 22.3 | 220.7 | 225.7: 161.7 short, 27% carried |
| the mix at 50% load (the default) | 65.5 M | 21.8 | 4.9 | 26.7 | 31.7 of 64 |

- **The switching rate is a setting, and its default is an estimate.** Measured:
  Open vSwitch 3.0.0 with DPDK on one 2.3 GHz Xeon Gold 5118 core forwarded
  1.8 M packets/s with connection tracking and 4.2 M without, on long-lived
  connections with no overlay encapsulation
  (https://people.redhat.com/~rjarry/posts/conntrack-benchmarking/). No
  per-core figure with encapsulation and connection tracking together was
  found, so 3 M packets/s is the twin's estimate, placed between the two. At
  the measured 1.8 M the mix at full rate needs 82.5 data-path cores and the
  host is 23.5 short.
- **The encryption rate is measured, and it is a floor on cores.** Intel's DPDK
  25.11 crypto report, Test Case 3, one core of a Xeon Platinum 8468H,
  AES-GCM-128: 73.26 Gb/s of 1,500-byte buffers, 39.02 Gb/s at a 7:4:1 mix
  and 13.65 Gb/s at 64 bytes
  (https://fast.dpdk.org/doc/perf/DPDK_25_11_Intel_crypto_performance_report.pdf).
  The test encrypts buffers in memory and moves no packets.
- **"No offload" is the twin's third case, not what NIC mode means.** A
  ConnectX adapter offloads virtual switching itself
  (https://network.nvidia.com/files/doc-2020/sb-asap2.pdf), and NVIDIA says a
  BlueField-3 in NIC mode functions as one.
- **NVIDIA's own figure is shown, not used.** Its 2021 announcement says "up
  to 300 CPU cores" and states no traffic, services or processor.
- One direction of one 400 Gb/s port, all of it encrypted, cores scaling
  without loss. The 64 host cores and the 5 control cores are the trace's
  illustrative figures. The card's own small-packet limit is not modelled.
- Where the catalogue item's table differs: it charged encryption on the wire
  rate at a flat 5 GB/s per core (10.0 cores at every size). Preamble and gap
  are never encrypted, so that rate gives 9.9, 9.5 and 7.6 cores, and Intel's
  measured rates give 5.4, 9.7 and 22.3. The item's "about 21" data-path cores
  at 1,518 bytes is 16.2 here; its "about 54" at the mix is 53.4.

## Flow markers

The anatomy carries two `flowPaths` (`twinkit.flow`): packets forwarded to
the network, and packets dropped in the card, which stop inside the pipeline
block. Their rates are `packetsForwardedAtStep` and `packetsDroppedAtStep`,
two additive trace fields summed from each step's packet batches.

## Run

```
./NvidiaBlueField3/scripts/start_all.sh     # backend :8099, frontend :5272
./NvidiaBlueField3/scripts/stop_all.sh
cd NvidiaBlueField3/backend && . .venv/bin/activate && python -m pytest -q
cd NvidiaBlueField3/frontend && npm run build
```

Trace endpoint: `GET /api/tenant` (`TenantResponse`: the trace, the mode
comparison rows, the host's illustrative core count and the card's Arm core
count). Also `/api/slowpath`, `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
`/api/levels`, `/api/health`. Pages: `/` (one tenant), `#anatomy`,
`#components`, `#usecases`, `#tour` and `#tour/<stepId>`; `#phase=<name>` and
`#step=N` deep links.

## Sourced, illustrative, unpublished

**Sourced (all NVIDIA's statements; every one re-read as raw text or PDF text on 2026-11-27)**

- BlueField-3 Networking Platform datasheet, July 2025 edition (the one
  NVIDIA's product page links today): up to 16 Armv8.2+ A78 cores; 32 GB
  on-board DDR5; 128 GB on-board SSD; 1 or 2 ports up to 400 Gb/s Ethernet or
  NDR InfiniBand; 32 lanes of PCIe Gen 5; integrated BMC; 1GbE out-of-band
  management port; programmable datapath accelerator (16 cores, 256 threads);
  ASAP2; VXLAN/GENEVE/NVGRE; connection tracking; MACsec/IPsec/TLS; SNAP NVMe
  and Virtio-blk emulation; secure boot with a hardware root of trust.
- BlueField-3 DPU datasheet, April 2021 launch edition: superseded. It lists
  16 GB, 1, 2 or 4 ports and M.2/U.2 options, which is where the twin's
  earlier figures came from. The M.2/U.2 catalog entry is labelled as 2021 only.
- BlueField-3 user guide, ordering table (page updated 24 November 2026): every
  DPU model has 16 Arm cores, 32 GB and two ports; every SuperNIC model has 8
  Arm cores and 16 GB.
- BlueField Modes of Operation (DOCA 3.6.0, page updated 16 November 2026): the
  three modes; NIC and DPU mode both "Host-trusted"; DPU SKUs ship in DPU mode,
  SuperNIC SKUs in NIC mode; Zero Trust is "a specialized variation of DPU
  Mode"; the five restrictable host operations; mlxprivhost run from the Arm
  side and "Always blocked" from the host; "For the configuration to take
  effect, Arm and NIC components must undergo a reset. Power cycle is
  recommended."; in DPU mode the host administrator can update the firmware
  and change the mode; Arm cores inactive in NIC mode on BlueField-3; no direct
  move from Zero Trust to NIC mode.
- mlxprivhost manual (NVIDIA Firmware Tools 4.38.0): four flags (RShim, tracer,
  counter read, port owner) and none for firmware flashing; RShim needs a power
  cycle and the others a firmware reset; an unrestricted host is shown as
  PRIVILEGED with every flag FALSE.
- DOCA Platform Framework, Zero Trust guide (26.8.0, and 26.4.1 which reads the
  same): the host is untrusted and sees a standard NIC with no access to the
  DPU's management plane; DPUs are managed through their BMC with Redfish over
  the out-of-band network.
- Security bulletin, July 2026 (answer 5815, read from NVIDIA's GitHub copy):
  CVE-2026-65094, description, CWE-123, CVSS 9.0 and its vector, updated
  versions 25.10.6, 25.10.2, 24.10.50, 23.10.23. The CVE record is on cve.org
  and NVD (published 20 November 2026). The bulletin says the identifier
  replaced a withdrawn CVE-2025-33209.
- April 2021 press release: "One BlueField-3 DPU delivers the equivalent data
  center services of up to 300 CPU cores".
- BlueField-4 blog (28 October 2025): Grace CPU plus ConnectX-9, 800 Gb/s,
  "6x the compute power", early availability with Vera Rubin platforms in 2026.
- BlueField-4 datasheet (June 2026): 64 Neoverse V2 cores, up to 128 GB
  LPDDR5x, PCIe Gen 6 x16.
- Vera Rubin release (31 May 2026): the platform integrates BlueField-4 DPUs;
  "Production shipments of Vera Rubin are set to begin starting this fall."

**Illustrative (the twin's stand-ins, labelled in the copy)**

- The host's 64 cores; the cores each task occupies (1, 2, 2); 12 and 2 policy
  rules; every packet and flow count; every timing, including the 20 seconds
  for the lockdown command.
- The three organizations in the use cases (all representative).
- In the data-path panel: 3 M packets/s per core for a software switch doing
  overlay encapsulation and connection tracking together (an estimate between
  two measured rates); one direction of traffic; every packet encrypted;
  cores that scale without loss.

**The twin's reading, labelled as such**

- Which attempts count as "changes" (RShim image push, firmware flash, port
  ownership) and which as "reads" (counters, tracer). NVIDIA lists the five
  capabilities; the classification is the twin's.
- That a host in unrestricted DPU mode holds all five. NVIDIA publishes no
  per-capability table for that mode. The reading rests on three documented
  statements: the mode is "Host-trusted"; the host administrator can "update
  the firmware, change the mode of operation"; and mlxprivhost shows an
  unrestricted host as PRIVILEGED with all four disable flags FALSE.
- The NIC-mode row (4 changes, 2 reads). NVIDIA calls NIC mode host-trusted
  and says the card functions as a ConnectX adapter; the per-attempt outcomes
  are the twin's.
- The duration of the post-lockdown power cycle (240 s, the twin's two
  start-up stages repeated) and who issues it. NVIDIA documents that a reset
  is needed and recommends a power cycle; it publishes no time and names no
  actor.
- The tenant booting from a SNAP-emulated NVMe volume; the quarantine response;
  forbidden first packets being denied on the Arm cores with a drop rule
  offloaded; the operator powering the host through the server's BMC only
  after the DPU is ready; the DPU's controller installing the card's operating
  system without the host (not checked against NVIDIA's BMC documentation).
- The block diagram. It is a functional map, not a board layout.

**Unpublished or not found**

- Any NVIDIA sizing for Arm cores per service; boot time of the DPU.
- A measured per-core rate for a software switch with overlay encapsulation
  and connection tracking together; the traffic and services behind NVIDIA's
  "up to 300 CPU cores".
- BlueField-4 general availability as a card, and whether its modes differ.
- How firmware flashing is restricted individually: NVIDIA's modes page lists
  it among the five, and the mlxprivhost manual has no flag for it.
- NVIDIA's modes page contradicts itself on one point: its summary table marks
  setting Zero Trust through the DPU's BMC (Redfish) as "Roadmap", and its
  command section gives a Redfish request for it ("Power cycle is required to
  apply configuration"). The twin's trace uses the Arm-side command.

**Sources: opened, second-hand, not opened** (per-source detail in
`VERIFICATION.md` and `sources.json`)

- Opened as raw text or locally extracted PDF text on 2026-11-27: both
  BlueField-3 datasheets, the user guide's ordering table, the modes page, the
  mlxprivhost manual (4.36.0 and 4.38.0), the DPF Zero Trust page (26.4.1 and
  26.8.0), the security bulletin (NVIDIA's GitHub copy) with the cve.org and
  NVD records, the 2021 press release, the BlueField-4 blog and datasheet, the
  Vera Rubin release, and ServeTheHome's BlueField-4 article.
- Second-hand (search-result summaries only, not relied on for any figure):
  a GCN article said to report Vera Rubin systems shipping in July 2026;
  Armada, Netris and Mirantis pages on BlueField-3 tenant isolation.
- Not opened: the bulletin on NVIDIA's support site (HTTP 403 to a raw fetch;
  the same bulletin was read from GitHub), Dell's DSA-2026-119/121 advisories
  for BlueField, earlier NVIDIA BlueField bulletins, the DPF prerequisites
  pages, NVIDIA's BlueField BMC documentation, and any Dell page for the
  XE9680's BlueField-3 option (that cross-reference rests on the
  `DellPowerEdgeXE9680/` twin's own catalog).

## Related twins

- `DellSafeID/`: the template and the same shape of argument. There the host
  never holds a credential; here the host never holds the policy.
- `DellFortZero/`: network location authorizes nothing. For a bare-metal host
  the DPU is where that is enforced.
- `DellPowerEdgeXE9680/`: its catalog carries both kinds of BlueField-3, the
  per-GPU SuperNICs (NIC mode, outside this twin's claim) and the DPU option.
- `DellPowerSwitchSN6000/`: the fabric the ports plug into.
- `DellIDRAC/`: the server's own management controller, which also wakes on
  standby power with the host off, and which the operator uses to power the
  host only after the DPU is ready.
- `DellProMaxPlus/`: another boundary drawn as a PCIe strip.

## Photos

No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "BlueField DPU", "BlueField-3", "BlueField-2", "Mellanox BlueField", "Nvidia DPU", "SmartNIC" and "data processing unit DPU card", and through the categories "Mellanox", "Nvidia products" and "NVIDIA ConnectX-7 SmartNIC". Nothing showing a BlueField card of any generation was found, and no look-alike adapter is shown in its place.

## The refusals on the map

From the compromise on, the tenant page draws each attempt in the trace's
`attempts` as an arrow from the host OS: a refused one stops at the PCIe link,
the dropped packets cross it and stop in the pipeline, and in the
left-in-DPU-mode scenario the allowed ones run on to what they reach. Sixteen
cells in the Arm-cores block show `dpuArmCoresBusy`, and a bar on the pipeline
shows `packetsViaArm` against `packetsFromHost`. The geometry is
`frontend/src/attemptGlyphs.ts`, tested by `npm test`. Which region each channel
reaches is the twin's reading; NVIDIA publishes no such map.
