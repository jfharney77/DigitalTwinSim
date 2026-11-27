# NvidiaBlueField3 — bare-metal tenant digital twin

A digital twin of the **NVIDIA BlueField-3 DPU** (data processing unit): a PCIe
card that takes the place of a server's network adapter and is a second
computer, with up to 16 Arm cores, 16 GB of memory, its own operating system, a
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
  step, and the mode table is on the page beside the zero.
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
  flashing), which means a card in plain DPU mode leaves them with the host.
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
- **The longest stage is the DPU's own boot,** with the host off. That is the
  honest cost: a second computer per server to boot, patch and power.
- **BlueField-4** is announced (28 October 2025), with early availability
  expected "as part of NVIDIA Vera Rubin platforms in 2026" (NVIDIA). No
  general-availability notice or datasheet was found on 2026-11-16, so it is a
  catalog entry and a sentence in the trace, not a model.

## Invariants (`backend/tests/`, 93 tests)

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
- Mode table: (0, 0, 0), (0, 3, 2), (5, 4, 2) for zero-trust, dpu, nic.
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
- The DPU's boot is the unique longest stage and the longest stretch of time.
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
fastpath → compromise → quarantine → limits → aftermath` (13 steps).

## Run

```
./NvidiaBlueField3/scripts/start_all.sh     # backend :8099, frontend :5272
./NvidiaBlueField3/scripts/stop_all.sh
cd NvidiaBlueField3/backend && . .venv/bin/activate && python -m pytest -q
cd NvidiaBlueField3/frontend && npm run build
```

Trace endpoint: `GET /api/tenant` (`TenantResponse`: the trace, the mode
comparison rows, the host's illustrative core count and the card's Arm core
count). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
`/api/levels`, `/api/health`. Pages: `/` (one tenant), `#anatomy`,
`#components`, `#usecases`, `#tour` and `#tour/<stepId>`; `#phase=<name>` and
`#step=N` deep links.

## Sourced, illustrative, unpublished

**Sourced (all NVIDIA's statements)**

- BlueField-3 DPU datasheet: up to 16 Armv8.2+ A78 cores; 16 GB on-board DDR5;
  1, 2 or 4 ports up to 400 Gb/s Ethernet, or NDR InfiniBand; 32 lanes of PCIe
  Gen 5; 1GbE out-of-band management port; programmable datapath accelerator
  (16 cores, 256 threads); ASAP2; VXLAN/GENEVE/NVGRE; connection tracking;
  MACsec/IPsec/TLS; SNAP NVMe and virtio-blk emulation; secure boot with a
  root of trust; M.2/U.2 options.
- BlueField Modes of Operation (DOCA documentation, read 2026-11-16): the three
  modes; DPU SKUs ship in DPU mode, SuperNIC SKUs in NIC mode; Zero Trust is a
  variation of DPU mode; the five restrictable host capabilities; mlxprivhost
  run from the Arm side; Arm cores inactive in NIC mode on BlueField-3; no
  direct move from Zero Trust to NIC mode.
- DOCA Platform Framework 26.4.1, Zero Trust guide: the host is untrusted and
  sees a standard NIC with no access to the DPU's management plane; DPUs are
  managed through their BMC with Redfish over the out-of-band network.
- Security bulletin, July 2026 (answer 5815): CVE-2026-65094, description,
  CVSS 9.0 vector, fixed versions 25.10.6, 25.10.2, 24.10.50, 23.10.23.
- April 2021 press release: the "up to 300 CPU cores" claim.
- BlueField-4 blog (28 October 2025): Grace CPU plus ConnectX-9, 800 Gb/s,
  "6x the compute power", early availability with Vera Rubin platforms in 2026.

**Illustrative (the twin's stand-ins, labelled in the copy)**

- The host's 64 cores; the cores each task occupies (1, 2, 2); 12 and 2 policy
  rules; every packet and flow count; every timing.
- The three organizations in the use cases (all representative).

**The twin's reading, labelled as such**

- Which attempts count as "changes" (RShim image push, firmware flash, port
  ownership) and which as "reads" (counters, tracer). NVIDIA lists the five
  capabilities; the classification is the twin's.
- That a host in unrestricted DPU mode holds all five (inferred from NVIDIA
  listing them as what restricted mode can remove).
- The tenant booting from a SNAP-emulated NVMe volume; the quarantine response;
  forbidden first packets being denied on the Arm cores with a drop rule
  offloaded; the operator powering the host through the server's BMC only
  after the DPU is ready.
- The block diagram. It is a functional map, not a board layout.

**Unpublished or not found**

- Any NVIDIA sizing for Arm cores per service; boot time of the DPU.
- BlueField-4 general availability, datasheet, and whether its modes differ.
- Whether the Zero Trust restriction needs a reset to take effect (the twin
  does not say).

**Sources: opened, second-hand, not opened**

- Opened: the datasheet (PDF, text extracted locally), the modes page, the DPF
  Zero Trust page, the security bulletin, the 2021 press release, the
  BlueField-4 blog, ServeTheHome's BlueField-4 article, and Cyber Security
  News's article on the CVE (used only to find the bulletin).
- Second-hand (search-result summaries only, not relied on for any figure in
  the trace): HPCwire/Converge Digest BlueField-4 specifications (64 Neoverse
  V2 cores, 128 GB, PCIe Gen 6) — the twin says only "trade reporting gave a
  64-core Arm processor", which ServeTheHome confirms; Armada, Netris and
  Mirantis pages on BlueField-3 tenant isolation; NVIDIA's mention of Baidu's
  bare-metal deployment (not used).
- Not opened: Dell's DSA-2026-119/121 advisories for BlueField, earlier NVIDIA
  BlueField bulletins, the DPF prerequisites pages, and any Dell page for the
  XE9680's BlueField-3 option (that cross-reference rests on the
  `DellPowerEdgeXE9680/` twin's own catalog).
- No source failed to open.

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
