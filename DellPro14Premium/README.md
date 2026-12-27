# DellPro14Premium — out-of-band repair digital twin

A narrative twin of the **Dell Pro 14 Premium (2026, model PA14260)**, Dell's
flagship commercial 14-inch laptop on Intel Core Ultra Series 3 ("Panther
Lake") with vPro. Dell Pro is the line that used to be Latitude (see
`PhysicsClient/`'s `#brands` page).

## The one idea

**The fleet laptop can be reached when its operating system cannot.**
Ordinary management is in-band: an agent inside Windows, which dies with
Windows. Intel Active Management Technology (AMT), the out-of-band half of
vPro, runs on the management engine (CSME), a separate microcontroller in the
chipset that needs only standby power. It borrows the Intel Wi-Fi card and the
screen, and gives a technician power control and a hardware KVM below the
operating system.

The trace is a repair, not a power-on: an update leaves a remote worker's
laptop in a boot loop; the user powers it off and calls the help desk; IT
finds it reachable out-of-band, reads the firmware's inventory, powers it on
into the Windows Recovery Environment, gets a consent code from the user,
removes the update over KVM, restarts it and hands it back.

Hero counter: **`devicesShipped`, which exists to be 0**, and is computed.
`engine.reachable()` is a truth table over host power, AC, operating-system
state, network kind and provisioning; each step states what it needs; a step
no channel can serve is a laptop in a box. `shippedWithoutOob` runs the same
steps with no out-of-band channel and ends at 1. A second computed counter,
`osHopsOnPath`, counts the Windows and SSD hops on the active management path
from the path data in the anatomy: 1 in-band, 0 on every out-of-band step.

It is deliberately not the `DellXPS14/` lesson (same silicon family, battery
day and low-power island). Related twins: `DellIDRAC/` (the same always-on
idea in a server, with its own port and power), `DellThinClient/` (the
opposite answer: nothing on the endpoint to repair), `DellProRugged14/`,
`DellOpenManageEnterprise/`, `DellThunderboltDock/`, and the sibling
Trusted Workspace twins `DellSafeBIOS/` and `DellSafeID/` (named in the copy,
not depended on).

## Run

```
./DellPro14Premium/scripts/start_all.sh     # backend :8091, frontend :5264
./DellPro14Premium/scripts/stop_all.sh
cd DellPro14Premium/backend && . .venv/bin/activate && python -m pytest -q
cd DellPro14Premium/frontend && npm run build
```

Trace endpoint: `GET /api/repair` (`RepairResponse`);
`?model=pb14250&config=<id>` runs it on a Pro 14 Plus card. Also
`GET /api/models` and `GET`/`POST /api/fleet`. Pages: the repair
trace, `#build=<id>`, `#fleet`, `#anatomy`, `#components`, `#usecases`, `#tour` and
`#tour/<stepId>`; `#phase=<name>` and `#step=N` deep links. Signature tour
step: `reached-below-the-os`.

## Which builds can be reached (DCI-222)

The Dell Pro 14 Plus (PB14250) is the tier below. `backend/app/models_catalog.py`
transcribes the 15 configuration cards of Dell's US product page as read on
2026-12-11; a picker on the repair page runs the same ten steps on any of them.

- 11 cards carry the Intel vPro label and 4 do not. All four 200U cards are
  labelled; 7 of the 11 200V cards are. The catalogue spec recorded 10 and 5,
  with the $1,764 235U card unlabelled; the page's markup on the read date
  puts the label on that card too.
- Two cards at $2,015.00 list the same processor, memory, storage and display,
  and only one has the label.
- The 266V pair ($2,083 without, $2,311 with) also differs in the display, so
  $228 is not the price of vPro.
- A card without the label ships: no step below the operating system has a
  channel. The twin does not model a help desk talking the user through the
  recovery menu by phone, which sometimes works.
- **Tier unconfirmed.** The listing and the manual pages read name no vPro
  tier. The repair needs AMT's hardware KVM; a labelled card is assumed to
  have it (vPro Enterprise), which is why the pages say so.
- **Wired AMT is the twin's reading** of three statements: Dell's manual lists
  an Intel I219-LM for vPro configurations (I219-V otherwise), Intel marks the
  I219-LM as supported under vPro, and Intel's AMT guide runs AMT over a shared
  Intel Ethernet adapter with AC required in sleep and off. `reachable()` takes
  `network="ethernet"` on that basis.
- Memory: the manuals give 200U two SODIMM slots of DDR5 and 200V memory on
  package, not upgradeable. The map is still the Premium's.

## Encrypted drive (TI-009)

Reaching the laptop is half the repair. `GET /api/repair?scenario=<id>`
(`GET /api/scenarios`, 404 for an unknown id, `#scenario=<id>` in the UI, a
picker on the repair page) plays the Premium's repair with BitLocker on. The
plain repair is the default, is unchanged, and does not model encryption.

- `escrowed-key`: an added `unlock` step. WinRE asks for the recovery key,
  IT reads it from the directory and types it over KVM. 0 shipped, three
  minutes longer.
- `no-escrowed-key`: the same prompt with nothing to type. The laptop is
  still reachable out-of-band and one is shipped. The trace says shipping
  does not recover the files.

States carry `driveLocked` and `recoveryKeySource` only in these two traces
(`"user-printout"` is in the type; no trace uses it). `check_script` refuses
any script that removes an update from a locked drive. The fleet page has an
escrow slider (`keyEscrowed`, default 1.0): rescued = reachable x escrow,
before the deadline cap; 90% gives 826 and 1,309 of 2,000. The share is
assumed independent of reachability, and the 37-minute rescue leaves out the
time to type the key.

**Assumptions.** TPM protector. Microsoft Support says the key is needed for
"most" WinRE recovery options and lists uninstalling updates among them; that
this one asks is the twin's reading. Microsoft Learn says a joined device
using device encryption starts protection only after backing the key up, so
"no key" is a management failure, not the normal state. A wipe by "Remove
everything" may be possible without the key on a TPM-only drive; Learn only
says when it does ask, and the twin does not play it. Dell's general article
says BitLocker turns on when Windows is first set up; nothing model-specific
was read. Escrow share and minutes are illustrative.

Read 2026-12-12:

- <https://support.microsoft.com/en-us/windows/experience/backup-recovery/recovery-options-in-windows>
- <https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/recovery-overview>
- <https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/>
- <https://www.dell.com/support/kbdoc/en-us/000124701/automatic-windows-device-encryption-bitlocker-on-dell-systems>

## The fleet page (DCI-194)

`backend/app/fleet.py` scales the story. The share of boot-looped laptops
reachable out-of-band is computed by enumerating `reachable()` over
provisioned, Wi-Fi, powered on and on AC (it equals
`p_prov * p_wifi * (p_on + (1 - p_on) * p_ac)` if the shares are
independent). One rescue costs a technician 37 minutes, summed from the trace
from the first out-of-band step to the hand-back (35 of them are out-of-band;
the hand-back is in-band). Every fleet share is an illustrative default. With
2,000 laptops, 90% provisioned, 85% on Wi-Fi and 20 technicians: 60% on AC
rescues 918 and ships 1,082; "plug it in before you call" (95%, an estimate)
rescues 1,454 and ships 546. Two working days cap the team at 500 either way.
The 12-minute scripted repair is an illustration: Intel's Device Management
Toolkit documentation makes KVM optional for a remote boot into WinRE and
does not say the repair inside it runs unattended.

## Invariants (`backend/tests/`)

Fleet (`test_fleet.py`): the share comes from `reachable()`, the worked case is
pinned, and the module is pure. Builds (`test_models_catalog.py`): the card
counts and strings, the label deciding `devicesShipped` on every card, the
default trace untouched, and the full truth table with `vpro` and Ethernet.

Engine (`test_engine.py`):

- Phase order `working → failure → off → connect → poweron → consent →
  repair → reboot → handback` never regresses; engine is pure (AST-checked,
  `random` banned) and deterministic.
- `devicesShipped` is 0 on every step and equals `shipments(**FLEET)`,
  recomputed from reachability.
- The same steps with no out-of-band channel ship one laptop, at the first
  step that needs anything below the operating system. A cellular-only
  laptop ships one too.
- Reachability truth table: off and on AC is reachable, off and on battery
  is not; out-of-band needs Wi-Fi and provisioning and does not depend on
  Windows; in-band needs Windows and works over cellular.
- `osHopsOnPath` is counted from `anatomy.paths`: 0 on every out-of-band
  step, at least 1 on every in-band step.
- The channel follows the operating system: in-band while Windows runs,
  out-of-band in every phase where IT acts with Windows down.
- The management engine and the AC adapter are lit on every step; with the
  host off nothing in the host band is lit; IT connects and reads inventory
  while the host is off.
- The 5G modem and the battery never light.
- Remote power-on is the only step that lights the embedded controller.
- The KVM session never opens before the user's consent step, and is closed
  at hand-back.
- The repair over KVM is the unique longest stage (`cycleCost` and minutes).
- The outage is about an hour; the shipping round trip is more than ten
  times longer.

Anatomy (`test_anatomy.py`):

- The laptop is two bands with a gap: host above, always-on below.
- **Only the Wi-Fi card and the screen span both bands** — the two things
  the management engine borrows — the radio on the network side, the screen
  on the human side.
- The 5G modem sits in the host band only and is on no management path.
- Every path crosses the radio; out-of-band paths go radio → management
  engine and never include Windows, the SSD, the cores or the memory; the
  in-band path ends in Windows.
- The limits (no out-of-band over 5G, AC-only when off, tandem OLED not
  available at launch) are in the headline stats.

Tour (`test_tour.py`): the shared `assert_tour_invariants`, plus: the
signature step's cursor is the repair step (KVM open, Windows down, 0 OS
hops, 0 shipped) and is also the longest stage; its camera frames radio,
management engine and screen and lights nothing in the host band.

## Sourced, illustrative, unpublished

**Sourced**

- Dell's PA14260 product page (en-ca): Core Ultra 7 365 vPro (8 cores, up to
  4.8 GHz, 49 TOPS NPU), 32 GB LPDDR5X up to 8533 MT/s (not upgradable),
  512 GB SSD, Intel Wi-Fi 7 BE211, Bluetooth 5.4, 2 x Thunderbolt 4, USB-A,
  HDMI 2.1, no RJ45, optional nanoSIM slot, 60 Wh 3-cell battery, weights
  from 1.15 kg, panel list including a tandem OLED.
- Notebookcheck (1 April 2026): US release 31 March 2026, global release
  reported the next day; base processors by region and the 366H at the top;
  the tandem OLED not available at launch; launch panels are 1200p and 1600p
  IPS at 400 nits.
- Intel's AMT developer guide, Wi-Fi connections page: the wireless
  interface is disabled until enabled and needs a profile; infrastructure
  networks only; DHCP and a shared IP with the host; the firmware drives the
  radio when the OS is off, failed or asleep and hands it back when the
  driver loads; profile synchronization with the host.

**Read as search-result summaries, not opened** (cited in the anatomy
`sources` so a reader can check them; treat as weaker)

- That AMT has no cellular path: an Intel community answer ("no provision
  for cellular connections") and the Open AMT Cloud Toolkit Wi-Fi
  documentation. No official Intel statement for current platforms was
  found. This is the basis for "out-of-band does not work over the 5G
  modem".
- The mobile power policy ("ME wake in S3, S4-5 (AC only)"): Intel community
  threads and vendor BIOS manuals. Basis for "off and on battery is
  unreachable".
- One-Click Recovery targets (HTTPS boot, WinRE, local pre-boot
  application) and that HTTPS boot was wired-only in Device Management
  Toolkit 2.27 documentation, with wireless planned. Newer behaviour was
  not confirmed.
- That out-of-band over Wi-Fi is unavailable in Client Control Mode: a
  single Intel community thread.
- Processor list (335, 365, 336H, 366H), 64 GB maximum, 40 Wh battery
  option, 5G: Notebookcheck and other trade coverage via search summaries.

**The twin's reading, labelled as such in the copy**

- The fleet's configuration: Admin Control Mode, CIRA, Wi-Fi profile sync,
  consent required for KVM only. Not a Dell default.
- That the CIRA tunnel is held over Wi-Fi with the host off on AC. This is
  the documented behaviour of a correctly provisioned laptop and the part
  community threads most often report as fragile; the copy says so.
- That firmware without a browser cannot pass a captive portal.
- The phone-hotspot fallback in the 5G use case.
- What the AMT event log records for a Windows boot loop is not claimed.

**Illustrative**

- Every duration (74 minutes in total, 25 for the repair), the five
  working-day shipping round trip, the fault itself (a bad update), and all
  three use cases (representative, not reported deployments).

**Unpublished or unconfirmed**

- Which vPro tier (Enterprise or Essentials) each PA14260 processor option
  carries. Dell's page says "vPro enabled"; the twin assumes the tier with
  AMT.
- The 5G modem model, and whether eSIM is offered.
- Whether AMT is reachable through a Thunderbolt dock's Ethernet port on
  this model. Not modelled.
- Whether the tandem OLED option has shipped since launch.
- The power adapter wattage (not on the page read).

**Where research changed the brief**

- The brief suggested IT "re-images or fixes". Over Wi-Fi the trace only
  fixes: the recovery target is the local Windows Recovery Environment,
  because network (HTTPS) boot was documented as wired-only and this laptop
  has no Ethernet port. A dead SSD is outside the trace.
- "Usable when the machine is off but powered" holds on AC only.
- AMT does not run over the 5G modem; the map, a use case and two tests say
  so.
- The repair is not hands-free: under the modelled consent policy the user
  must read out a code, so `userActions` ends at 2.

**Sources that could not be opened or were not opened**

- Dell's US product page and any Dell spec-sheet PDF (the Canadian product
  page was read instead); no Dell press release for the PA14260 was found.
- The Intel community, Open AMT and Device Management Toolkit pages listed
  above were used through search summaries only.

No product photos ship. The management map is drawn from backend data.

## Read for DCI-222 and DCI-194 (2026-12-11)

- Product page: <https://www.dell.com/en-us/shop/dell-laptops/spd/dellproplus14laptoppb14250>
- Owner's manual, 200U memory: <https://www.dell.com/support/manuals/en-us/dell-pro-pb14250-2-in-1-laptop/dellpro-14-plus_om_arl/memory>
- Owner's manual, 200V memory: <https://www.dell.com/support/manuals/en-mz/dell-pro-pb14250-2-in-1-laptop/dell_pro_plus14_pb-14250_om/memory>
- Owner's manual, Ethernet: <https://www.dell.com/support/manuals/en-us/dell-pro-pb14250-2-in-1-laptop/dellpro-14-plus_om_arl/ethernet>
- Owner's manual, BIOS setup (lists "Intel AMT Capability"): <https://www.dell.com/support/manuals/en-us/dell-pro-pb14250-2-in-1-laptop/dellpro-14-plus_om_arl/system-setup-options>
- Intel I219-LM specifications: <https://www.intel.com/content/www/us/en/products/sku/82185/intel-ethernet-connection-i219lm/specifications.html>
- Intel AMT developer guide, getting started: <https://www.intel.com/content/www/us/en/docs/active-management-technology/developer-guide/2021/getting-started-with-intel-active-management.html>
- Device Management Toolkit, One-Click Recovery: <https://device-management-toolkit.github.io/docs/2.29/Reference/Console/Features/ocr>

The service manual was not read. vPro tiers were looked for in search results
only (Intel community answers that Standard Manageability has no KVM).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
