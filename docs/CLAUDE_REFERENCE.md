# Reference moved out of CLAUDE.md

These sections were in the repo-root `CLAUDE.md` and are kept here word for word. The root file carries a short summary of each and points here. Read the relevant section before working on the area it covers.

## The November 2026 ten — thirty-second through forty-first components

Ten narrative twins built in one parallel round (one subagent each), all on the current full pattern: pure AST-checked engine, five reading levels on the overview and every trace step, a `tour.py` with a test-pinned signature step, `smoke.json`, and `api.ts` through `apiFetch`. Each directory's `README.md` holds its invariant list and its sourced / illustrative / unpublished split — read it before editing the twin. Run, test and build exactly as the other twins (`./<Dir>/scripts/start_all.sh`, `cd <Dir>/backend && . .venv/bin/activate && python -m pytest -q`, `cd <Dir>/frontend && npm run build`).

| Twin | Ports | Trace | The one idea | Hero counter | Template |
|---|---|---|---|---|---|
| `DellPowerEdgeR770/` | 8054/5227 | `/api/poweron` | The motherboard stops being the server (OCP DC-MHS): the DC-SCM wakes alone and verifies host firmware before the processor module gets power | `unverifiedHostWatts`, exists to be 0 | XE9785L |
| `DellPowerEdgeM9825/` | 8055/5228 | `/api/poweron` | Density without GPUs: a core is online only if shelves and coolant can both pay for it | `coresOnline` ≤ `coresSupported` every step | XE8812 |
| `DellPowerEdgeC6600/` | 8056/5229 | `/api/poweron` | Four sleds share power and cooling and nothing else; they never boot in lockstep | `sharedBeyondPlant` and `neighboursDisturbed`, both 0 | XE9785L |
| `DellPowerProtectOne/` | 8057/5230 | `/api/policy` | One control plane: the life of a protection policy, not of the data | `controlPlanes` = 1, `manualHandoffs` = 0 | Z9964F |
| `DellDataLakehouse/` | 8058/5231 | `/api/query` | The query travels to the data; the source with no pushdown ships everything | `copiedToWarehouseGb`, exists to be 0 | Exascale / Z9964F |
| `DellConnectrixDCX7/` | 8059/5232 | `/api/fabric` | A device must log in before it can speak, and only to what it was zoned with | `framesOutsideZone`, exists to be 0 | QuantumX800 |
| `DellThunderboltDock/` | 8060/5233 | `/api/dock` | One cable, and the handshake decides the wattage | `cablesToHost`, 0 then 1, never 2 | XPS14 |
| `DellProMaxTowerT2/` | 8061/5234 | `/api/budget` | The PSU chosen at purchase decides which GPUs the machine can ever run | `overBudgetWatts`, exists to be 0 | ProMaxGB300 |
| `DellThinClient/` | 8062/5235 | `/api/session` | Nothing lives on the endpoint | `userDataOnDeviceMb`, exists to be 0 | NativeEdge / XPS14 |
| `DellPowerScaleAzure/` | 8063/5236 | `/api/extend` | The same file system with the hardware deleted (OneFS on Azure VMs) | `formatConversions`, `applicationChanges` = 0; `namespaces` = 1 | PowerScale |

Things that outlive this note:

- **Announced, not shipping:** the M9825 had no Dell spec sheet or product page when built; nodes and cores per rack are the twin's arithmetic on the M7725's geometry, and the copy says so. (The M7725 belongs to the IR7000, per Dell's release and spec sheet.)
- **Names that moved:** `DellPowerScaleAzure` is now sold as Dell PowerScale for Microsoft Azure; `DellDataLakehouse` is titled "Dell AI Data Platform" on Dell's current spec sheet and so overlaps in name (not in idea) with the unbuilt `DellAIDataPlatform/` spec. The copy states both. The first was renamed from `DellAPEXFileAzure` (the old name is an alias in `components.json`); `DellDataLakehouse` keeps its name, because the twin is the lakehouse query and the platform name is broader.
- **The twin's reading, labelled as such:** R770's verify → inventory → main-rails order, PowerProtect One's six hand-offs, C6600's "hottest sled wins" fan arbitration, Connectrix's slow-drain recovery, and the Tower T2's card-versus-supply fit (Dell publishes no such table).
- **Open question raised, not acted on:** the Tower T2 research reads Dell's March 2026 release as announcing "Dell Pro Precision" without saying Pro Max is renamed — narrower than `PhysicsClient/`'s brand-map wording. Check before relying on either.
- **Parallel-build gotchas:** the root `package.json` makes every `*/frontend` an npm workspace, so a copied `package.json` name collides with its template's until renamed, and `npm install` inside a new frontend rewrites the root `package-lock.json`. The committed root lockfile was restored after this round and does not list these ten (nor the five twins before them).

## The November 2026 second ten — forty-second through fifty-first components

Ten more narrative twins built in a second parallel round (one subagent each) on the same full pattern as the ten above. Each directory's `README.md` holds its invariant list and its sourced / illustrative / unpublished split — read it before editing the twin. Run, test and build as the other twins.

| Twin | Ports | Trace | The one idea | Hero counter | Template |
|---|---|---|---|---|---|
| `DellPowerEdgeXR9700/` | 8064/5237 | `/api/poweron` | A sealed outdoor server: no outside air crosses the electronics, and ambient is the only heat sink | `outsideAirThroughEnclosureCfm`, exists to be 0 | XE8812 |
| `DellPowerEdgeXR8720t/` | 8065/5238 | `/api/cellsite` | A Cloud RAN distributed unit in one sled; no sector on air before the clock locks | `serversPerSite` = 1 (computed), `acceleratorCards` = 0, `unsyncedSectors` = 0 | R770 |
| `DellPowerEdgeXE9780/` | 8066/5239 | `/api/poweron` | The network moves onto the GPU board (HGX B300's embedded ConnectX-8) | `pcieSlotsUsedForGpuNetworking`, exists to be 0 | XE9785L |
| `DellPowerEdgeR7725/` | 8067/5240 | `/api/memory` | Memory outside the 24 DIMM slots: CXL add-in cards as a processor-less NUMA node | `applicationChanges` = 0, `swappedToDiskGb` = 0 | ProMaxGB300 |
| `DellProMaxGB10/` | 8068/5241 | `/api/pair` | Two boxes on one cable run a model neither holds alone; two address spaces, never one | `switchesBetweenUnits` = 0; `memoryPoolGb` 128 then 256 | ProMaxGB300 |
| `DellDesksideAgenticAI/` | 8069/5242 | `/api/agent` | The agent's work stays on the desk and inside a policy; the queue is the price | `tokensSentToCloud` = 0, `actionsOutsidePolicy` = 0 | ThinClient |
| `DellProRugged14/` | 8070/5243 | `/api/shift` | Hot-swapped batteries: the machine never turns off | `powerInterruptions`, exists to be 0 | XPS14 |
| `DellAlienwareOLED39/` | 8071/5244 | `/api/session` | Every pixel is its own light; wear is the budget | `backlightWatts`, exists to be 0 | XPS14 |
| `DellOpenManageEnterprise/` | 8072/5245 | `/api/baseline` | A fleet managed against a declared firmware baseline; compliance proven by a fresh inventory | `unplannedReboots` = 0; `devicesOutOfBaseline` computed | PowerProtectOne |
| `DellPERC13/` | 8073/5246 | `/api/write` | An acknowledged write survives a power cut | `acknowledgedWritesLost`, exists to be 0 (ledger) | ThunderboltDock |

Things that outlive this note:

- **Research changed four briefs, and the twins follow the research.** R7725's CXL memory is Dell's add-in card in a riser slot, not E3.S modules. The GB10 pair is slower because the larger model reads more memory per token and the halves run in turn — the cable carries about 0.002% of its capacity. Deskside Agentic AI's "nothing leaves" holds only for NemoClaw's local-route, no-egress, telemetry-off configuration. The XR8720t's in-processor accelerator predates the sled by a Xeon generation, and "one sled" holds for the twin's illustrative three-sector site only with the 72-core part.
- **Shipping status not confirmed:** XR9700 (announced; Dell said 2H 2026) and XR8720t (Dell said Q1 2026). The copy says so.
- **Names that moved:** Dell's US store titles the GB10 machine "Dell Pro Precision with GB10", and Dell's Deskside Agentic AI page uses "Dell Pro Precision" for the GB10 and GB300 systems. That bears on the Pro Max → Pro Precision question noted above.
- **Unpublished figures stood in for, and labelled:** the PERC H975i's cache size (Dell says only "Integrated RAID cache"; 8 GB is the H965's and is used as a worst case), every OLED wattage and wear rate, the Pro Rugged 14's load-sharing between packs (modelled one pack at a time) and any Dell runtime figure, the XR9700's cold-start sequence, XR8720t sectors per sled.
- **Second-hand sourcing:** the PERC 13, OpenManage Enterprise and R7725 agents had a helper open their sources; Dell's PERC user's guide was read from a third-party mirror. Several Dell press releases (Business Wire, investor relations) returned 403/404 and are listed in the READMEs as unopened.
- **No `npm install` was needed this round** — dependencies resolve from the root `node_modules` — so the root `package-lock.json` was not touched. None of these ten frontends has its own lockfile.

## The November 2026 twenty — fifty-second through seventy-first components

Twenty more narrative twins built in a third parallel round (one subagent each) on the same full pattern. Each directory's `README.md` holds its invariant list and its sourced / illustrative / unpublished split — read it before editing the twin. Run, test and build as the other twins.

| Twin | Ports | Trace | The one idea | Hero counter | Template |
|---|---|---|---|---|---|
| `DellPowerEdgeR9825/` | 8074/5247 | `/api/consolidate` | One 18th-generation server takes over a row of thirteen; the trace is the consolidation project, not a power-on | `workloadsStranded`, exists to be 0; old + new + stranded = 104 every step | R770 |
| `DellPowerEdgeR9810/` | 8075/5248 | `/api/placement` | One socket, so nothing to cross: the second socket is deleted, not empty | `crossSocketAccessesM`, exists to be 0 (computed, with a two-socket counterfactual) | R770 |
| `DellPowerEdgeXE9685L/` | 8076/5249 | `/api/poweron` | Liquid takes 70% of the heat and the other 30% still needs fans | `liquidWatts + airWatts == powerWatts` exactly; `airWatts` exists to be above 0 | XE9785L |
| `DellPowerEdgeT560/` | 8077/5250 | `/api/office` | A server with no data hall under it: a wall socket and a person within earshot are the limits | `dataHallRequirements`, exists to be 0 (a computed list of four tests) | R770 |
| `DellProPrecision7R1/` | 8078/5251 | `/api/session` | The workstation leaves the desk: only pixels and input cross the link | `projectDataAtDeskGb` and `workstationWattsAtDesk`, both 0 (ledgers) | ThinClient |
| `DellPowerEdgeMX7000/` | 8079/5252 | `/api/replace` | The identity belongs to the slot, not the sled (the narrative companion to `PhysicsMX7000/`) | `identitiesChanged`, `settingsReEntered`, `neighboursDisturbed`, all 0 | C6600 |
| `DellPowerRack/` | 8080/5253 | `/api/delivery` | The rack is the product: the trace is a delivery from order to production | `inRackConnectionsMadeOnSite`, exists to be 0; 70 factory + 8 site = 78 | XE8812 |
| `DellPowerSwitchSN6600/` | 8081/5254 | `/api/bringup` | The switch joins the coolant loop: coolant, then power, then links | `airWatts` and `fansInRack`, both 0; `liquidWatts == itWatts` | Z9964F |
| `DellPowerSwitchS5448F/` | 8082/5255 | `/api/pair` | Two leaves look like one switch to every server (VLT / MC-LAG) | `bondsDown`, exists to be 0; `capacityPercent` falls to 50 | Z9964F |
| `DellSmartFabricManager/` | 8083/5256 | `/api/intent` | The fabric is declared, and checked against its cables before anything is pushed | `switchesConfiguredByHand` and `miscabledLinksCarryingTraffic`, both 0 | OpenManageEnterprise |
| `DellPowerScaleMetadataIQ/` | 8084/5257 | `/api/index` | The question never walks the file system; the index is never current | `directoriesWalkedByQuery`, exists to be 0; `indexAgeMinutes` never 0 | DataLakehouse |
| `DellPowerScaleCybersecurity/` | 8085/5258 | `/api/incident` | The account is cut off, not the cluster | `unaffectedUsersInterrupted`, exists to be 0; `filesEncrypted` is 640 and shown | PowerProtectOne |
| `DellSecureConnectGateway/` | 8086/5259 | `/api/support` | Every connection across the firewall is opened from the inside | `inboundConnectionsFromDell` and `sessionsWithoutPolicyApproval`, both 0 | ThinClient / CloudIQ |
| `DellSafeBIOS/` | 8087/5260 | `/api/verify` | The firmware cannot vouch for itself: the reference and the verdict are off the machine | `verdictsDecidedOnHost`, exists to be 0 (adversarial, both halves asserted) | R770 / CyberDetect |
| `DellSafeID/` | 8088/5261 | `/api/signin` | The operating system never holds the secret | `credentialBytesOnHost`, exists to be 0; `sessionBytesOnHost` deliberately is not | ThunderboltDock |
| `DellUltraSharp52/` | 8089/5262 | `/api/desk` | The monitor is the desk's hub: four computers, one panel, one keyboard | `docksOnDesk` and `extraMonitors`, both 0; regions sum to 15,728,640 pixels | ThunderboltDock |
| `DellAlienwareArea51/` | 8090/5263 | `/api/airflow` | Positive pressure: every fan blows in | `exhaustFans` = 0; `intakeCfm == exhaustCfm` every step | ProMaxTowerT2 |
| `DellPro14Premium/` | 8091/5264 | `/api/repair` | The fleet laptop can be reached when its operating system cannot | `devicesShipped`, exists to be 0 (a reachability truth table) | XPS14 |
| `DellPro5Micro/` | 8092/5265 | `/api/workday` | The brick is the budget: the external adapter bounds everything, USB ports included | `overBudgetWatts` and `internalPowerSupplies`, both 0 | ThinClient |
| `DellProPrecision5/` | 8093/5266 | `/api/upgrade` | The memory comes out and the mainboard stays (LPCAMM2) | `mainboardsReplaced`, exists to be 0, with a soldered counterfactual | ProMaxGB300 |

Things that outlive this note:

- **Research changed the suggested idea on most of these, and the twins follow the research.** R9825: the old row is Intel and the new server AMD, so every workload restarts once (no live migration), and the honest ratio is 13 to 2 because one host is one failure domain. S5448F: the counter is bonds down, not packets lost — Dell itself warns of traffic loss during a VLT upgrade. UltraSharp 52: "one cable" holds for one computer of four, and the upstream is Thunderbolt 4. Secure Connect Gateway: two outbound ports (443 and 8443), and policy approval exists only with Policy Manager on the Virtual and Container editions. SafeBIOS: the measurement is taken on the host; only the reference and the comparison are off it, and detection is on a 24-hour schedule. SafeID: no source says the chip's answer is signed, and the 2025 ReVault vulnerabilities have their own trace step. Pro 14 Premium: out-of-band management works on AC and known Wi-Fi only, never over the 5G modem. PowerScale Cybersecurity: Multi-Party Authorization is a OneFS feature, not part of the suite, and Dell does not name the detection engine's maker (the mechanics are Superna's, the link is the twin's inference). T560: Dell calls it "appropriate for attended data center environment" — the office is something it is configured into.
- **Announced, not confirmed shipping:** R9810 (Dell says 2027; no spec sheet — the whole floorplan is illustrative), R9825/R9815 (2H 2026; product pages show no price), PowerRack for networking and for storage, the SN6600 in Dell's racks, and SmartFabric Manager's SC25 additions (latest version sourced by number is 1.4).
- **Names:** NVIDIA and Dell's channel write "SN6600-LD" (DCD printed "SN6600-L-D"); Dell's own sources say only "SN6600" for the eight-per-rack units. On Pro Max → Pro Precision: Dell's March 25, 2026 release brings back "Precision" as "Dell Pro Precision"; the tier-by-tier mapping (Pro Max → Precision 5, Premium → 7, Plus → a 2027 Precision 9) is Notebookcheck's reporting, and no agent found a Dell statement that every Pro Max product is renamed. That supports the narrower reading, not `PhysicsClient/`'s "confirmed" wording.
- **Unpublished figures stood in for, and labelled:** nearly every wattage, airflow figure and duration in all twenty; the XE9685L's per-part watts (chosen to match Dell's 70%); the 102.4 Tb/s per SN6600 (consistent with Dell's "more than 800" from eight, not on a Dell spec sheet); the S5448F's switching chip (Dell does not name it); PowerRack's 70/8 connection counts; the 9850X3D's figures (search summaries only).
- **The twin's own reading, labelled in the copy:** MX7000's Quick Deploy and reboot-through-iDRAC details and unchanged VLANs; SmartFabric Manager's LLDP validation and deploy gate; MetadataIQ's first cycle as a full listing; the SN6600 rack controller holding the busbar until flow is verified; SafeBIOS's "local self-report".
- **Sourcing:** many Dell PDFs and product pages returned 403, redirected or would not parse, so parts of several twins rest on reseller mirrors or search excerpts. Each README lists what was opened, what was read second-hand and what was not opened; sources listed but never opened say so in their anatomy labels (R7R1, PowerRack, Area-51).
- **Parallel-build gotcha, again:** while siblings were mid-copy, duplicate workspace package names made `npm run build` abort repo-wide. It cleared once every frontend had its own name. No `npm install` was run and the root `package-lock.json` was not touched.

## The November 2026 NVIDIA twenty — seventy-second through ninety-first components

Twenty narrative twins of NVIDIA products, built in a fourth parallel round (one subagent each) on the same full pattern as the Dell rounds above. Directories are `Nvidia*`; the house skin (`.app.dell`, `dell-body`) is kept as the repo's style, and no NVIDIA logos or product photos ship. Each directory's `README.md` holds its invariant list and its sourced / illustrative / unpublished split — read it before editing the twin. Run, test and build as the other twins.

| Twin | Ports | Trace | The one idea | Hero counter | Template |
|---|---|---|---|---|---|
| `NvidiaGeForceRTX5090/` | 8094/5267 | `/api/power` | One 16-pin connector carries the card, and two sense pins state its limit before the card draws | `wattsDrawnAboveSensedLimit` = 0; `pinsMonitoredIndividually` is 0 of 6, a stated limitation | ProMaxTowerT2 |
| `NvidiaJetsonAGXThor/` | 8095/5268 | `/api/loop` | The robot's control loop closes on the robot: one 50 ms policy cycle as a microsecond ledger | `deadlinesMissed` and `networkHopsInLoop`, both 0, with an offloaded counterfactual that is late | XPS14 |
| `NvidiaJetsonOrinNanoSuper/` | 8096/5269 | `/api/powermode` | The same silicon, a different power mode: "Super" was a software update | `hardwareChanged` and `wattsOverModeBudget`, both 0 | Pro5Micro |
| `NvidiaDRIVEHyperion/` | 8097/5270 | `/api/drive` | A fault at speed and no gap: the second computer was already computing, and it stops the car | `secondsWithoutASafeController` = 0; `handoverGapMs` is 120 and shown | C6600 |
| `NvidiaIGX/` | 8098/5271 | `/api/frame` | The part that stops the machine is not the part that runs the AI | `safetyActionsDependingOnAiStack` = 0, walked from a dependency graph | R770 |
| `NvidiaBlueField3/` | 8099/5272 | `/api/tenant` | The infrastructure runs on its own computer, in Zero Trust mode only | `hostCoresSpentOnInfrastructure` and `policyChangesFromHost`, both 0, with a three-mode table | SafeID |
| `NvidiaConnectX8/` | 8100/5273 | `/api/transfer` | The kernel leaves the data path: it sets up and tears down, and nothing in between | `hostMemoryCopies` and `kernelCrossingsPerMessage`, both 0; `controlPathKernelCalls` is counted | ProMaxGB300 |
| `NvidiaQuantumXPhotonics/` | 8101/5274 | `/api/lightpath` | The pluggable transceiver is deleted from the switch (drawn on the Quantum-X Photonics Q3450-LD) | `pluggableTransceivers` = 0 against `cfPluggableTransceivers` = 72 | Z9964F |
| `NvidiaGraceCPU/` | 8102/5275 | `/api/watts` | The memory is on the module: no DIMM slots, and a memory fault costs the whole module | `dimmSlots` and `memoryUpgradableGb`, both 0; 33 nodes against 27 in one budget | R9810 |
| `NvidiaKyber800VDC/` | 8103/5276 | `/api/powerpath` | Raise the voltage and delete the conversions: one megawatt at 1,250 A, not 18,519 A | `inRackAcDcConversions` = 0; every ledger row `in == out + loss` in integer watts | XE8812 |
| `NvidiaVeraRubinNVL72/` | 8104/5277 | `/api/assemble` | The compute tray has no cables: every module blind-mates to a midplane | `internalCablesInTray` = 0 against `cfInternalCables` = 10 and `cfInternalHoses` = 10 | PowerRack |
| `NvidiaGSync/` | 8105/5278 | `/api/frames` | The display waits for the GPU, inside the panel's range | `tornFrames` and `msWaitedForRefresh`, both 0 in range; edge waits counted separately | AlienwareOLED39 |
| `NvidiaDLSS/` | 8106/5279 | `/api/pixels` | Most of the pixels shown were never rendered: 1 in 16 at 4X, 1 in 24 at 6X | `renderedPixelShare` computed; `pixelsUnaccounted` = 0 | UltraSharp52 |
| `NvidiaReflex/` | 8107/5280 | `/api/click` | The render queue is deleted; the frame rate does not rise | `msWaitingInRenderQueue` = 0 against 10 ms; back pressure counted separately | ThunderboltDock |
| `NvidiaGeForceNOW/` | 8108/5281 | `/api/stream` | The round trip is the budget: seven stages sum exactly to 42,500 µs | `roundTripUs` exact; `framesPastDeadline` is a computed cost, not a zero | ProPrecision7R1 |
| `NvidiaMIG/` | 8109/5282 | `/api/slice` | One GPU cut into separate GPUs in hardware; idle capacity cannot be lent | `neighboursDisturbed` = 0; `idleCapacityStrandedPercent` is 30 and shown | C6600 |
| `NvidiaNIM/` | 8110/5283 | `/api/startup` | The container picks its profile after it sees the GPUs | `applicationCodeChanges` and `bytesDownloadedOnRestart`, both 0 | DesksideAgenticAI |
| `NvidiaTriton/` | 8111/5284 | `/api/batch` | Requests wait a little so they can ride together | `requestsDropped` and `maxQueueDelayExceeded`, both 0; a lone request is slower | DataLakehouse |
| `NvidiaRunAI/` | 8112/5285 | `/api/schedule` | A quota is a guarantee, not a fence: borrowed, then reclaimed | `gpusIdleWhileJobsWait` and `guaranteesViolated`, both 0; `lostGpuMinutes` is 200 | OpenManageEnterprise |
| `NvidiaOmniverse/` | 8113/5286 | `/api/compose` | Nobody overwrites anybody's file: the stronger OpenUSD layer wins when the stage is read | `sourceLayersModifiedByOthers` = 0 by SHA-256 digests; `fileConversions` = 0 between tools | PrivateCloud |

Things that outlive this note:

- **Research changed the suggested idea on most of these, and the twins follow the research.** BlueField-3: the isolation holds in Zero Trust (restricted) mode only, not in the mode either SKU ships in. IGX: the safety island is on the same die as the CPU and GPU (only the safety MCU is a separate chip), the BMC is not a safety part, and the twin draws IGX Thor, not Orin. NIM: a separate pre-built engine per GPU is the archived 1.x design; in NIM for LLMs 2.x an image carries one engine (vLLM or SGLang) and a profile is a configuration on it, chosen by a memory estimate that is advisory from 2.1.6 (verified against 2.1.6 on 2026-11-25; the twin was built against 2.0.13). DRIVE Hyperion: NVIDIA publishes no handover design, so the whole trace is a labelled model, and the redundant computer stops the car. DLSS: the current version is 4.5 with a 6X multiplier. GeForce NOW: late frames are a cost bounded by adaptation, never zero. Run:ai: the eviction is a *reclaim* (between projects), not a *preempt*, and Run:ai does not checkpoint for the workload. Triton: the queue delay bounds the batcher's hold, not total wait, and Triton's default delay is 0. Grace: the counterfactual is the same node with DIMMs, not x86. MIG: the drawn cut is 3 × `2g.20gb` + 1 × `1g.20gb` on an H100, because seven `1g.10gb` leave a memory slice unused.
- **Announced, not confirmed shipping:** Kyber and full 800 V DC (NVIDIA says 2027; a slip to 2028 was reported in July 2026), Reflex 2 / Frame Warp (announced January 2025, still "coming soon"), BlueField-4 (early availability only), Jetson T3000/T2000 (Q1 2027), the Omniverse `ov*` libraries (early access as of April 2026). No DRIVE Hyperion level 4 vehicle was found confirmed in public service.
- **Names that moved:** `NvidiaVeraRubinNVL72` was built as `NvidiaVeraRubinNVL144` (NVIDIA's March 2025 name, which counted GPU dies) and `NvidiaQuantumXPhotonics` as `NvidiaSpectrumXPhotonics` (it draws the InfiniBand Q3450-LD, the one whose internals are published; the Spectrum-X switches are catalog options). Both were renamed and the old names are aliases in `components.json`. `NvidiaTriton` keeps its directory; the product is "NVIDIA Dynamo-Triton, formerly Triton Inference Server".
- **The twin's own reading, labelled in the copy:** the DRIVE handover (hot standby, 120 ms hold), the IGX stop chain, the Vera Rubin cabled counterfactual (10 cables and 10 hoses; Jensen Huang's Blackwell figure is 43 cables), the Kyber bring-up sequence and every stage efficiency, the optical sub-assembly fault as a chassis repair, time-slicing's fault behaviour in MIG, NIM's first-compatible-profile rule, Run:ai's reclaim victim order, the ConnectX-8 socket-path count (4 writes, 2 system calls), the DLSS hold-back latency, and Grace's whole-module replacement.
- **Unreconciled, reported as found:** ASIL B (IGX Thor safety brief) against "ASIL D conformant" (Halos page); NIM licensing (no-charge terms against "production requires AI Enterprise"); NVIDIA's own 63x/64x and 3.5x/5x co-packaged-optics figures; the 5,581 against 5,511 FP4 TFLOPS for the T7000.
- **Sourcing:** most NVIDIA pages were read through a summarising fetch tool, so quoted phrases are as that tool returned them. Several primary documents were not opened (the 800 VDC white paper, the PCI-SIG CEM specification, the IGX Thor safety brief beyond its headings, NVIDIA's XDR switch manual, current NIM profile pages). Each README lists what was opened, read second-hand, and not opened.
- **No `npm install` was run** and the root `package-lock.json` was not touched. Most of these frontends have no `public/` directory because their templates had none.

## The physics suite (physics_specs/)

`physics_specs/` specs a second family of apps — interactive physics simulators in the
`DellPowerEdgeR760Thermal/` mold (scenario → deterministic trace, pure AST-checked engines,
conservation identities as pytest, constants with units + `source`, estimates labeled) — built
as `Physics*/` top-level directories. `physics_specs/BUILD_PLAN.md` maps spec files 01–08 to
eight apps (ports 8031–8038 / 5204–5211); `physics_specs/10-additional-products.md` is the
expansion roster, built as one app per product on ports 8039–8046 / 5212–5219. Registry of
record is `ports.json`, as always. Sections for the built physics apps follow.

## The physics suite (specs 01–08) — eight apps, products as personalities

`physics_specs/01..08-*.md` are second-generation specs: **interactive physics simulators** in the `DellPowerEdgeR760Thermal/` mold (Scenario → pure engine → per-tick `SimState[]` trace, timed events, constants with `source`/`estimated` fields, validation rules that warn-then-demonstrate, explain-mode equations with live substitution, guided scenarios, reading levels 1/3/5 on the teaching prose). Per `physics_specs/BUILD_PLAN.md` (owner-confirmed) they are built as **eight apps, one per spec file, with products as selectable personalities** — not one dir per product — because the specs' shared-engine instruction and the cross-product A/B scenarios need the products in one process. Engine sharing is **by copy, not import** (each app self-contained, own `.venv`, AST-checked purity, no randomness ever); the apps are **companions to the narrative twins, not replacements** (the R760 ↔ R760Thermal precedent), and the eight unbuilt `initial_spec.md` twins keep their port reservations.

| App | Spec | Products (personalities) | Ports | Tick | The one identity |
|---|---|---|---|---|---|
| `PhysicsClient/` | 07 | Alienware laptop/tower, Pro Max Plus (+NPU) | 8031/5204 | 1 s | adapter + battery = system + charge; PL2→PL1; 46 °C skin cap; NPU wins tok/J |
| `PhysicsCompute/` | 01 | XE7745, XE9680, XE9712+IR7000 (one model), iDRAC Redfish tab | 8032/5205 | 1 s | liquid + air = DC exact; ΔT = Q/(ṁ·cp); positional throttle order; `gpusThrottled ∈ {0,8}` on HGX |
| `PhysicsStorage/` | 02 | PowerStore, PowerMax, PowerScale, ObjectScale, PowerFlex, Exascale meta-sim | 8033/5206 | 1 h | the 1/(1−ρ) knee; raw→usable→effective; rebuild rate ∝ survivors (the inversion); sync SRDF = c in fiber |
| `PhysicsFabric/` | 03 | E3200 (PoE), SN6000 (ECMP/AR/RoCE/CPO), Quantum-X800 (credits/SHARP) | 8034/5207 | 1 s | demand = delivered + lost + deferred; IB drops structurally 0; gray failure = green ∧ FCT ×3 (both asserted) |
| `PhysicsFleet/` | 04 | VxRail, Private Cloud, APEX, NativeEdge, Automation Studio | 8035/5208 | 1 d | admin-hours ×10 by ops mode; N+1 branch 2/240/1440 min; APEX crossover pinned both ways (the 1.5× overage is a generic model; Dell states a single rate with no overage fees) |
| `PhysicsResilience/` | 05 | PowerProtect, Cyber Detect, MDR, Fort Zero (access graph) | 8036/5209 | 1 h | the air gap holds (asserted); RTO = decide + TB/BW; blast = rate × TTC; **hard scope boundary test-enforced** |
| `PhysicsData/` | 06 | AI Data Platform pipeline, Dell AIOps (formerly CloudIQ, then APEX AIOps) console | 8037/5210 | 1 h | throughput = min(stages), the constraint relocates; detector graded vs planted ground truth (P/R/MTTD) |
| `PhysicsLifecycle/` | 08 | Telecom Blocks, Circular Design | 8038/5211 | 1 d | carbon ledger closes (total = embodied + use, asserted); **no invented sustainability numbers** (test-enforced, PCF-pointing) |

Cross-app hooks are deliberate and load-bearing: PhysicsCompute's `data_feed_pct` slider ↔ PhysicsStorage's Exascale `gpu_idle_due_to_data` gauge ↔ PhysicsData's north-star instrument; PhysicsFabric's gray-failure toggle is PhysicsData's green-but-sick payoff; PhysicsResilience's sensitivity knob and PhysicsData's anomaly-k are the same ROC trade on purpose (spec 06 asks for the rhyme). Run/tests/build per app: `./PhysicsX/scripts/start_all.sh`, `cd PhysicsX/backend && . .venv/bin/activate && python -m pytest -q`, `cd PhysicsX/frontend && npm run build`. All eight are registered in `ports.json`. (A parallel expansion — `physics_specs/10-additional-products.md` and `PhysicsAIFactory/`, `PhysicsCDU/`, `PhysicsDataDomain/`, `PhysicsDisplay/`, `PhysicsME5/`, `PhysicsMX7000/`, `PhysicsRackPower/`, `PhysicsXR/`, plus PhysicsClient's `#brands` page — follows the same rules; see those apps' sections/READMEs.)

## Failure scenarios (narrative twins)

Ten narrative twins serve one failure trace beside the happy path. The pattern is the same in each: `GET /api/<trace>?scenario=<id>` (Alienware: `POST /api/simulate?scenario=<id>`), `GET /api/scenarios` lists the ids, an unknown id is a 404, and the UI opens it with `#scenario=<id>`, which composes with `&phase=<name>` or `&step=N`. The extra `SimState` fields are additive. **The happy path is pinned byte-identical (or by digest) in every one of these twins — a failure scenario must never change it.** Failed regions are drawn dashed in the error colour, distinct from active ones. The scenario code lives in `scenarios.py` (CloudIQ, CyberDetect, iDRAC, NativeEdge, SN6000), `engine.py` (XE9712), `diagnostics.py` (Alienware), `cleaning.py` (PowerProtect), `failover.py` (PowerStore) or `nodeadd.py` (VxRail). Numbers are illustrative unless the scenario's own sources say otherwise, and each scenario's prose states where it is the twin's reading and not documented vendor behaviour.

| Twin | Scenario id | Invariant | Test file |
|---|---|---|---|
| `DellAlienware` | `charge-taper-diagnostics` | Every zero-charge state has exactly one named limiter (cap, taper, temperature, adapter) and only the adapter one is a fault; charge stays 0 from the 45 °C trip until the 42 °C re-arm (hysteresis, both illustrative); charge power never rises on the taper; the energy identity holds on every state | `tests/test_diagnostics.py` |
| `DellCloudIQ` | `connected-no-data` | Never a green score on no data: `scoreState` is `no-data` and no analytics, security, assistant or action region runs until data has been delivered and analyzed; only customer-side regions light for the fix; collected = delivered + backlog on every step | `tests/test_scenarios.py` |
| `DellCyberDetect` | `dwell-exceeds-retention` | A corrupted copy is never certified clean: with all seven snapshots corrupted `lastCleanSnapshot` stays -1 and the verdict is `no-clean-copy-on-array`; recovery names the off-array `powerprotect-vault` at a strictly older recovery point | `tests/test_scenarios.py` |
| `DellIDRAC` | `firmware-update-rollback` | The host power state never changes while iDRAC is dark; nothing is written before the signature verifies and never to the active partition; `bootableImages` ≥ 1; the management outage is bounded (120 s against a 300 s ceiling); the running partition and version never change | `tests/test_firmware_rollback.py` |
| `DellNativeEdge` | `attestation-fails` | Nothing is deployed to an unattested device; the quarantined unit never delays the healthy three, which keep the happy path's clock; `operatorActions` stays 1 and the swap is counted separately as `recoveryActions`; the replacement attests from scratch | `tests/test_scenarios.py` |
| `DellPowerEdgeXE9712` | `coolant-fault` | No GPU draws power without verified flow on its branch (`gpusPowered <= 4 × branchesVerified`); `gpusInDomain` is 0 or 72, never 68; power drops on the step the leak sensor trips and GPU temperature never rises after it. The rack-wide bring-up hold is the modelled site's policy, not a hardware interlock, and no per-tray valve is invented | `tests/test_scenarios.py` |
| `DellPowerProtect` | `cleaning-gc` | Expiry alone never frees space; `storedTb` falls only during a clean, by exactly what was reclaimable; stored = live + reclaimable + held(replication) + held(snapshot) + held(lock) on every step; locked terabytes are never reclaimed early and never counted as cleanable | `tests/test_cleaning_scenario.py` |
| `DellPowerStore` | `node-loss-failover` | Zero acknowledged writes lost while node A is genuinely down (derived from the anatomy); writes stay mirrored on the shared NVRAM pair, with no write-through fallback; I/O never stops; node A rejoins and resyncs before anything fails back. Scoped to models with NVRAM drives, not the PowerStore 500 | `tests/test_failover.py` |
| `DellPowerSwitchSN6000` | `gray-link` | On every blind step the sick link reports up and is unlocated while the damage is present; `droppedPackets` stays 0 (corruption is counted as retransmits); throughput recovers only at `steer`, an operator action, never from adaptive routing unprompted; link status runs up → admin-down → training → up | `tests/test_gray_link.py` |
| `DellVxRail` | `node-add-mismatch` | A mismatched node never joins vSAN (`mismatchedNodesInVsan` is computed, and 0); the running cluster is untouched on every step; the datastore grows exactly once, after the recheck passes; the re-image is the unique longest stage | `tests/test_nodeadd.py` |

The course teaches each one as a "When it goes wrong" stop (`Learn/course.js`, a module's `failures` list; the `what-goes-wrong` track), and `Learn/tests/test_links.py` pins every id, paused phase or step and quoted number against the backend. If you rename a scenario, change a failure trace's numbers, or rename one of its tests, run `pytest Learn`.

## Loop-driven twin discovery

`LOOP_LOG.md` tracks a self-paced loop that researched untwinned Dell products, picking the three most interesting per iteration, speccing all three and fully building one. **The loop ran its five iterations and is complete.** Iteration 1 built `DellProMaxPlus/` and left specs at `DellNativeEdge/initial_spec.md` (8014/5187) and `DellAIDataPlatform/initial_spec.md` (8015/5188). Iteration 2 built `DellPowerFlex/` and left specs at `DellTelecomBlocks/initial_spec.md` (8017/5190) and `DellObjectScale/initial_spec.md` (8018/5191). Iteration 3 built `DellCyberDetect/` and left specs at `DellPowerEdgeXE7745/initial_spec.md` (8020/5193) and `DellAutomationStudio/initial_spec.md` (8021/5194). Iteration 4 built `DellFortZero/` and left specs at `DellPowerScale/initial_spec.md` (8023/5196) and `DellCircularDesign/initial_spec.md` (8024/5197). Iteration 5 built `DellPrivateCloud/` and left specs at `DellAPEX/initial_spec.md` (8026/5199) and `DellMDR/initial_spec.md` (8027/5200).

`DellPowerScale/` (July 2026) and `DellNativeEdge/` (August 2026) were built from their specs post-loop — see the notes at the end of `LOOP_LOG.md`. Eight specced-but-unbuilt twins now sit in the repo as `<Dir>/initial_spec.md` files, each with its ports reserved and its invariants worked out — see the summary table at the end of `LOOP_LOG.md`. Read that file before adding a twin so nothing is re-picked or given a colliding port. The strongest unbuilt candidate is `DellCircularDesign/`: the only twin whose trace would *close* rather than end, with a mass-conservation invariant modelled on the IR7000's heat balance.

## Static hosting — site/, built by scripts/build_site.sh

Every page here can be served as plain files: `scripts/build_site.sh` builds each
static-ready component (`VITE_STATIC=1 vite build --base=./`, then
`scripts/build_static.py` snapshots its `GET` routes, prebakes the guided
scenarios' `POST` bodies and bundles `backend/app/` + `twinkit/` for the
browser), copies the root `index.html`, `Learn/` and `CustomerSetup/` in, and
injects `scripts/static/twin-hosted.js` plus a `window.TWIN_HOSTED` map so their
`http://localhost:<port>/…` links resolve to sibling directories and their
liveness chips read "hosted". `site/` is generated and gitignored; CI publishes
it (`pages` + manual `pages-preview` in `.gitlab-ci.yml`,
`.github/workflows/pages.yml`).

**Read [`docs/STATIC_HOSTING.md`](docs/STATIC_HOSTING.md) before touching any of
it** — it holds the per-component recipe (one edit: route `api.ts` through
`apiFetch` from `@twinsim/twin-ui`), the three-copy file-naming contract
(`safe`/`queryName`/`bodyKey` in `staticApi.ts`, `build_static.py` and
`twinkit/static_dispatch.py` — all three must agree), and what cannot be static
(SSE, session CRUD and file import: GPU's live tab replays shipped recordings and
labels itself). Anything a snapshot cannot answer runs the component's real pure
`engine.py` under Pyodide, so the hosted physics apps are not reduced: they
compute, validate, level and grade exactly as the backend does, byte-identically
(`e2e/static_engine.check.mjs` asserts it). A twin whose `api.ts` does not use
`apiFetch` is skipped by the builder and its links are disabled on the hosted
pages rather than broken.

## Labs — do-mode beside the guided scenarios

A guided scenario sets the dials and narrates. A **lab** states a goal and its
constraints, the learner builds a `Scenario` with the app's existing controls,
the pure engine runs it, and a pure scoring function grades the trace. Sixteen
apps carry three labs each (rising difficulty 1–3), served at `GET /api/labs` and
`POST /api/labs/{id}/grade`, reachable at `#labs` / `#lab=<id>`. Shared code is
`twinkit/labs.py` (`Lab`, `Criterion`, `Objective`, `grade()`) plus
`twinkit.testing.assert_lab_invariants`; per app, `backend/app/labs.py` is pure
and AST-checked exactly like `engine.py`.

Two rules keep a lab honest, and the invariants helper enforces them: **delivered
work is always a criterion** (a rate averaged over the run, zero when the machine
is idle, throttled, tripped or dark — so an idle build cannot pass), and **every
stated constraint is a criterion measured from the trace**, never a claim about
what the learner did. Scoring is fixed across apps: all criteria pass →
`70 + 30 ×` how far the objective sits between `worst` and `par`; any criterion
fails → at most 69. Grading is data-only (`Lab` JSON + a metrics dict), which is
what lets the hosted site grade in the browser. The recipe, including how to
choose and calibrate three lessons, is [`docs/LAB_PATTERN.md`](docs/LAB_PATTERN.md);
the pilot is `DellPowerEdgeR760Thermal/`. The course links one lab per module
that has one and gathers them in its **Labs** track.

## compose/ — the twins coupled, with an identity across the seam

`compose/` (backend :8048, frontend :5221, in `components.json` and `ports.json`)
runs two engines at once: **one engine's trace becomes another engine's scenario,
and an identity is asserted across the seam.** Nine couplings (`c1`…`c9` in
`compose/catalog.py`, one module each under `compose/couplings/`; `c9`, a MIG partition becoming Run:ai's pool, was added in November 2026, and two proposed NVIDIA couplings were refused for having no quantity that crosses — see `compose/README.md`) and ten preset
chains (`compose/presets.py`): rack heat into the CDU's load and the CDU's cap
back into the rack — which closes a loop, so `compose/loop.py` runs it to a
deterministic fixed point — storage delivery into the GPUs' data feed, a gray
link into lost tokens, server wall watts onto the rack's phases, and the AI
factory fed by real engines instead of its own first-order aggregates.

House rules carry over and one is added: a coupling with no asserted identity is
a prose cross-reference with extra steps and **is not admitted**. The engines are
imported in-process (`compose/loader.py`), never reached over a socket, so no
twin needs to be running; resampling between time bases is integral-conserving
(`compose/resample.py`); tolerances are stated per coupling and tested
(`compose/tests/test_c*.py`, `test_seam_integrity.py`, `test_determinism.py`).
Design: [`docs/COMPOSITION_DESIGN.md`](docs/COMPOSITION_DESIGN.md); deviations are
recorded at the bottom of `compose/README.md`.

## Memory placement — `twinkit/numa.py` (DCI-220)

Shares, mean access cost and the channel-or-link bandwidth bound for the server twins that place memory (R960, R9810, R7725). A new memory twin uses it and passes its own choices as arguments (for example how shared data counts as remote) instead of writing the weighted sum again.

## CustomerSetup — structure and rules for adding or editing a setup

- **Shared template.** Pages link `shared/setup.css` + `shared/setup.js` (page-specific accent vars stay in a small inline `<style>`). The JS provides three opt-in features driven by markup: liveness chips (`data-twin-port`/`data-twin-start`/`data-twin-trace` on twin links — pinged, with a start-command hint when down and a step-count/phase-span readout fetched from the twin's trace endpoint when up), a stepped walkthrough (`window.WALKTHROUGH` + `data-wt` groups on the SVG), and a two-register reading level honoring the twins' shared `localStorage` key `twin-reading-level` (1–2 novice, 3–5 standard; prose is authored twice under `.lvl-novice`/`.lvl-standard`).
- **Sourced facts only in the prose; everything else labeled illustrative.** Each page carries a note box (in both registers) separating what the sources state from what the drawing invents, and per-block basis tags — `sourced` / `inferred` / `representative` — in the twin table. Representative blocks are drawn dashed; where a drawing shows fewer units than reality the ratio badge ("4 of ~1,500") sits on the SVG itself.
- **Every block that has a twin links two ways**: the twin's local frontend page (plus `#anatomy`/`#usecases`, and `#phase=<name>`/`#step=N` deep links — all 16 referenced twins' `App.tsx` open the playback cursor at that phase/step) and — for specced-but-unbuilt twins — a relative link to the spec file. A "What the twins would show you" section lists the specific paused steps that carry the setup's story.
- **The drawings follow the house style**: dell-clean-design chrome, dark diagram (`--bg` panel palette, monospace SVG labels), one accent per subsystem with a legend when colors multiply.
- Customers must be verifiable via web sources cited in both files. No backend, no build step; `./CustomerSetup/scripts/serve.sh` serves the pages at :5170 (reserved in `ports.json`).
- **Table rows cross-link to the diagram** via `data-wt-ref="group[,group]"` — hover a row to spotlight its blocks, click a block to flash its rows. Give every twin-table row a ref.
- **Keep `python3 CustomerSetup/tests/test_links.py` green** (also runs under pytest): it pins twin dirs, port↔`vite.config.ts` agreement, relative links, `#phase=` names against each twin's `engine.py`, `data-twin-trace` endpoints against each twin's `main.py`, walkthrough focus names and row refs against `data-wt` groups, the presence of sources/note box/basis tags/both registers on every page, per-folder `sources.json` coverage of every cited URL (title, publisher, access date, supported claims), and the repo-root port registry (below).

## Planning docs (moved from the root CLAUDE.md, word for word)

| Doc | Status |
|---|---|
| [`docs/IMPROVEMENT_SPEC_2026-09-22.md`](IMPROVEMENT_SPEC_2026-09-22.md) | record — 25 improvements from six parallel surveys, with measured evidence. Superseded by [`future_enhancements/README.md`](../future_enhancements/README.md) (52 specs, all built at least in part; each status line says what was left), which is in turn superseded as the plan by `duet_claw_improvements/CATALOG.md`. **Start there.** |
| [`docs/STUDENT_FINDINGS.md`](STUDENT_FINDINGS.md) | record — 39 simulated-student runs, 275 findings, what was fixed and what was declined. Rerunnable. |
| [`docs/LIFECYCLE.md`](LIFECYCLE.md), [`docs/STATIC_HOSTING.md`](STATIC_HOSTING.md), [`docs/LAB_PATTERN.md`](LAB_PATTERN.md), [`docs/COMPOSITION_DESIGN.md`](COMPOSITION_DESIGN.md), [`docs/COURSE_DESIGN.md`](COURSE_DESIGN.md) | live reference |
| `IMPROVEMENT_SPEC_2026-09-11.md`, `ACTIVE_TWIN_SPEC.md`, `LOOP_LOG.md` | built — history, not plans |
| `TWIN_IMPROVEMENTS.md`, `DEFERRED_ACTIONS.md`, `physics_specs/VISUAL_IMPROVEMENTS*.md` | mixed — items shipped without being struck through; check against reality before acting |

## Browser smoke tests (e2e/)

One generic Playwright spec, `e2e/smoke.spec.ts` (config `e2e/playwright.config.ts`, docs `e2e/README.md`), loads every route a component lists in its **`<Component>/frontend/smoke.json`** manifest and fails the route on uncaught page errors, `console.error`, `/api` responses ≥400, a visible error fallback, a missing diagram SVG, missing selectors or text, or an interaction (`play`: click a button N times and watch a selector change) that does nothing. A component opts in by writing the manifest — no test code. Every narrative twin's manifest carries `#tour` and `#tour/<signature-id>` routes.

- `scripts/smoke.sh <Component>` reads ports from `components.json`, starts the backend (`.venv/bin/python -m uvicorn app.main:app`) and the frontend (`npx vite --strictPort` with `API_TARGET`), waits for `/api/health`, runs the spec, and kills both process trees. `--keep` leaves them up; `--all` runs every reference/built/partial component one at a time and prints a table; anything after `--` goes to `playwright test` (e.g. `-- --grep tour`). `SMOKE_BACKEND_PORT` / `SMOKE_FRONTEND_PORT` move a single run off a port something else holds.
- Output (gitignored): screenshots and server logs in `e2e/artifacts/<Component>/`, Playwright traces in `e2e/test-results/<Component>/` (one directory per component so parallel runs do not delete each other's traces).
- `@playwright/test` is pinned to 1.63.0 in the root `package.json` to match the cached `chromium-1243` build; the config falls back to `/usr/bin/google-chrome`. Kill your own servers by PID, never with `pkill -f` (it matches the shell running it and other agents' servers).

## CustomerSetup — real deployments drawn with the twins

`CustomerSetup/` documents publicly reported customer deployments of Dell hardware and draws each one as a diagram assembled from this repo's twins. One folder per customer, each holding `setup.html` and `README.md` (the reported facts, a block→twin→port table, and source URLs). `CustomerSetup/index.html` is the gallery; `CustomerSetup/README.md` documents the mechanics.

Current setups: `xAI-Colossus/` (XE9680 · XE9712 · SN6000 · IR7000 · Exascale · GPU), `TACC-Horizon/` (XE9712 · QuantumX800 · IR7000 · SN6000 · iDRAC · GPU — the closest public match to the AI Factory quartet), `McLarenRacing/` (R760 · PowerStore · GPU · CloudIQ · NativeEdge, PowerScale), `RHB-Bank/` (PowerProtect · CyberDetect · PowerStore · PowerMax), `Rackspace/` (VxRail · PowerStore · R760 · PrivateCloud — both sides of the HCI-vs-disaggregation argument in one estate), `F1Soft/` (PowerFlex · R760 · SN6000 · CloudIQ), `DoD-FortZero/` (FortZero · iDRAC · PrivateCloud · R760 — the DoD Target Level validation, drawn with no perimeter per the twin's own idiom).

The template's mechanics and the rules for adding or editing a setup (sourced facts only, two-way twin links, house style, row refs, `python3 CustomerSetup/tests/test_links.py`) are in [`docs/CLAUDE_REFERENCE.md`](docs/CLAUDE_REFERENCE.md), moved there word for word.

## Learn — the twins as one course

`Learn/` is a static course over the twins (design and evidence: `docs/COURSE_DESIGN.md`, §9 records the as-built differences). Twelve core modules climb from the GPU roofline to the AI-factory capstone, plus seven electives; tracks (whole course, AI infrastructure, storage, power and cooling, security, operations, a predict-only short version, what goes wrong, electives) are ordered subsets. Ten modules' twins also carry a "When it goes wrong" stop (a module's `failures` list in `course.js`; see "Failure scenarios" below), and the `what-goes-wrong` track shows only those. Each module asks a predict-before-you-play question (entry links stay locked until the reader commits), links the tour beat, `#phase=`/`#step=` or `#scenario=` that settles it with CustomerSetup's liveness chips, then 2–4 checks with cites and a bridge to the next module.

- Serve: `./Learn/scripts/serve.sh` → `http://localhost:5172/Learn/` (repo root served, 5172 reserved as `reserved.learnPages` in `ports.json`). Start twins with `scripts/dev.sh <Twin>`.
- Data lives in `Learn/course.js` (`window.COURSE = <JSON>`); `learn.js` renders it synchronously before `CustomerSetup/shared/setup.js` (load order is load-bearing — setup.js wires chips and the reading level on DOMContentLoaded). `Learn/modules/<id>.html` are generated shells: run `python3 Learn/scripts/gen_pages.py` after adding a module.
- **Lab stops and the coupled chain (additive `course.js` fields).** Sixteen modules carry a `lab` object (`twin`, `port`, `id`, `title`, `difficulty`, `label`, `goal`/`lever`/`how` in both registers, `cite`) linking `#lab=<id>` in that app's graded labs, and the `labs` track (`labsOnly: true`) visits exactly those stops in course order. The course never grades — the app does, in its own pure engine — and the reader marks a stop passed, which is the only thing `localStorage` keeps. The capstone also carries `couplings`, whose section links `compose/`'s `factory-fed` chain and seam table. `test_lab_stops_name_real_labs`, `test_every_module_whose_app_has_labs_carries_the_lab_stop`, `test_the_labs_track_is_every_lab_stop_in_course_order` and `test_the_capstone_ends_on_the_coupled_chain` pin all of it against `backend/app/labs.py`, `compose/catalog.py` and `compose/presets.py`; `e2e/learn_clickthrough.check.mjs` clicks every module page, lab stop and the chain on the hosted build with no backend.
- **Keep `pytest Learn` green** (a `Learn` CI shard): it pins ports against `ports.json`, phase names against `engine.py`, `#step=N` against the trace's actual phase, tour ids against `TourStep` ids in `tour.py`, scenario ids and titles against `presets.py`, narrative-twin failure `#scenario=` ids against each backend (`GET /api/scenarios`, the scenario trace, a 404 for an unknown id, and the paused phase or step, through the twin's `.venv` and FastAPI's `TestClient`), the numbers each failure stop quotes, every `path::test_name` cite, and every quoted number (`pins`) read from each twin's trace through its own `.venv`. **If you change a number an engine emits, search `Learn/course.js` for the twin** — `test_quoted_numbers` will fail until the course's answer agrees.

## scenarios — buying products for a situation

`scenarios/` is a static section on the `Learn/` pattern: five invented buyers (hospital, AI pod, substations, law firm, private cloud), each with needs, site limits and a budget, and a basket the reader fills from every built twin that has a price. Serve with `./scenarios/scripts/serve.sh` → `http://localhost:5171/scenarios/` (5171 is `reserved.scenariosPages` in `ports.json`); `scripts/build_site.sh` copies it into `site/`. Read `scenarios/README.md` before editing.

- `data.js` (briefs) and `prices.json` are hand-authored; `catalog.js` is **generated** from `components.json` + `prices.json` by `python3 scenarios/scripts/gen_catalog.py` (`--check` in the tests). A new twin joins the catalog when it has a `prices.json` entry.
- **Every price, budget, quantity and kW figure is illustrative and the pages say so**; product descriptions come from `components.json` and each need links a twin's tour beat.
- `evaluate.js` is the pure basket check, shared by the page and by `pytest scenarios` (which runs it under node). If you rename a tour step or a twin, or change a price, run `pytest scenarios`.

## ports.json — repo-root port registry

`ports.json` records every built twin's `frontend` (vite), `backend` (uvicorn), and `proxyDefault` ports as scanned from disk, plus `knownCollisions`, which is empty and must stay empty, and `reserved` ports (5170 = CustomerSetup pages). `test_ports_registry` in `CustomerSetup/tests/test_links.py` fails on registry↔disk drift, on a vite proxy pointing at a foreign backend, or on any collision. **When adding a twin, pick free ports from this file and add the entry** — the prose port notes in this document remain, but the registry is the checked source of truth.

## The 2026-09-22 survey

**What the 2026-09-22 survey found broken, and where each stands (2026-11-27).** All seven are fixed.

- Fixed: CI builds every frontend (`build-frontends`, generated by `scripts/gen_ci.py`; locally `scripts/build_frontends.sh`). Not yet run on a real GitLab runner.
- Fixed: the `Learn` tests read twins in-process, print what they compared, and fail in CI (`LEARN_REQUIRE_TRACES=1`) when a twin cannot be read.
- Fixed: `PhysicsCDU`'s heat-balance test rebuilds each side independently and fails on a 1% error. Its cold-plate resistance is 0.5 K/kW and its trip 87 °C (estimates inside published ranges). **The lesson moved:** a +6 °C warm-water day is now absorbed, and the coordinated-versus-cascade lesson appears only at about 30 °C facility water. Still unrealistic and untouched: the heat exchanger's UA gives about a 30 K approach where real units run 2–5 K.
- Fixed: no app uses a bare `TraceProfile()` (it is refused), and `twinkit/testing.py` has 144 negative cases plus a mutation test with zero survivors. A new rule in a shared helper needs a negative case or the mutation test fails.
- Fixed (spec 17): every map is keyboard-operable and described to a screen reader through `MapFrame` / `useAccessibleMap`; `scripts/smoke.sh <C> --keyboard` checks it. Two exceptions remain: `DellAlienware`'s trace page and `compose`.
