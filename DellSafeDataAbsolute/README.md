# DellSafeDataAbsolute

A twin of Dell SafeData with Absolute. Its one idea: **A watching program that comes back after the disk is wiped or replaced, because a small part of it sleeps in the firmware: it wakes only if somebody installed the program once before the laptop was lost.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSafeDataAbsolute.md`](../product_specs/DellSafeDataAbsolute.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSafeDataAbsolute        # backend :8263, frontend :5436
```

Trace endpoint: `GET /api/regrow` (8 steps, the last 6 of them the act, `regrow`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-seed-has-to-be-planted` (`#tour/the-seed-has-to-be-planted`); the beat before it, `back-again`, carries the question.

## The act

Where the company's laptops are, in laptops. The rows add to the last column on every step.

| Step | Label | Reporting | Silent, can still come back | Lost to the owner | Bought by the company |
|---|---|---|---|---|---|
| 2 | Handed out, and heard from once | 100 | 0 | 0 | 100 |
| 3 | Five are stolen and wiped | 95 | 5 | 0 | 100 |
| 4 | It grows back | 99 | 1 | 0 | 100 |
| 5 | Stolen while still in the box | 95 | 0 | 5 | 100 |
| 6 | Started once before the shelf | 99 | 1 | 0 | 100 |
| 7 | One is sold and not let go | 99 | 1 | 0 | 100 |

Under the map the reader sets "Before the theft, the laptops were" (2 choices) and "Laptops stolen" (4 choices) and "Thieves who go online" (4 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The BIOS has an entry called Absolute with three settings: enabled, disabled, and permanently disabled, which can't be changed again. New laptops come with it enabled. [Computrace: replaced by the Absolute module in newest BIOS revisions](https://www.dell.com/support/kbdoc/de-de/000142862/computrace-replaced-by-absolute-module-in-newest-bios-revisions?lang=en), read 2026-12-30.
- Enabled isn't awake. Absolute's server has to send a signed packet, and only if the BIOS accepts it is the part activated. From then on the entry is greyed out. [Computrace: replaced by the Absolute module in newest BIOS revisions](https://www.dell.com/support/kbdoc/de-de/000142862/computrace-replaced-by-absolute-module-in-newest-bios-revisions?lang=en), read 2026-12-30.
- Dell's article on Absolute lists Windows as the system it is about, and says that the program is installed again after the laptop is reimaged or the program is removed. [What is Absolute](https://www.dell.com/support/kbdoc/000130396/what-is-absolute), read 2026-12-30.
- Dell sells it under the name SafeData in three plans: Visibility, Control and Resilience. Locking a laptop and deleting its data from afar need Control or Resilience. [Dell SafeData, Absolute data sheet](https://www.delltechnologies.com/asset/en-ee/products/security/technical-support/absolute-visibility-control-resilience-datasheet.pdf), read 2026-12-30.
- Dell can install and enable the program at the factory. Absolute can also put back other programs, among them Dell Trusted Device, Dell Encryption and CrowdStrike. [Dell, Visibility is an Absolute must for security](https://www.dell.com/en-us/blog/visibility-is-an-absolute-must-for-security/), read 2026-12-30.
- The program is removed from a laptop with "Unenroll Device" in Absolute's console, and not at the laptop. [How to uninstall Absolute](https://www.dell.com/support/kbdoc/en-us/000131245/how-to-uninstall-absolute), read 2026-12-30.

**Read elsewhere**

- The part becomes active when the program is installed and connects to Absolute's server for the first time. The program needs an internet connection and nothing else. [Absolute, Installing and managing the Secure Endpoint Agent](https://help.absolute.com/corporate/html5/en/Content/AgentInstallation/Introduction.htm), read 2026-12-30.
- "A BIOS setting of Enabled only means the device is ready." A license and the program can be added at purchase. [Absolute, Dell as a device manufacturer](https://absolute.com/partners/device-manufacturers/dell), read 2026-12-30.
- The program comes back "even if the firmware is flashed, the device is reimaged, or the hard drive is replaced". It calls in every 15 minutes. This page is about the home version. [Absolute Home & Office, How our technology works](https://help.eu2.absolute.com/consumer/HTML5/en/GettingStarted/Technology.htm), read 2026-12-30.
- An order to lock a laptop is logged with date and time, and so is the moment at which the laptop reports that it is locked. [Absolute, events logged to a SIEM application](https://help.absolute.com/corporate/html5/en-us/Content/PDFs/EN/ABSSIEMEventDetails.en.pdf), read 2026-12-31.
- The state of an order to delete files can be followed in the console's History. A laptop carries the order out the next time it connects. [Absolute, Deleting files from devices](https://help.absolute.com/corporate/html5/en/Content/Device%20Actions/DA_DeleteFiles.htm), read 2026-12-31.

**Worked out from those**

- 95 laptops that were never stolen and 5 that were make 100. Of the five, the four that go online report, so 99 report and 1 is silent.

**Chosen for this example**

- The 100 laptops, the 5 that are stolen each time, the 4 thieves who go online, and the two customers. Every thief here wipes the disk and installs Windows again.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature step is the theft from the box (step 4 of the act), because the question and the id are about the condition. The spec put the claim on the step before it.
- The spec closes the gap by having the program planted at the factory. Absolute's help says the part wakes at the first connection to its server, and no page says that this happens at the factory. So the twin has every laptop started once and online before it goes on the shelf, and names the factory as an option to ask about.
- Added a sixth step in which a laptop is sold without being released. It shows the price in trust that the spec only mentions.
- Settled: SafeData is Dell's name on its own data sheet, with the plans Visibility, Control and Resilience. The sheet has no date that could be read.
- Open: what happens when a thief installs something other than Windows. The pages read describe the return only for Windows.
- Open: whether the part in the firmware can bring the program back without the internet. It makes no difference here, since a laptop that is offline can't report either way.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the laptops add to 100 on every step
- the counts of each step
- no laptop comes back that was never woken
- wiping the disk changes nothing in the firmware
- a laptop that never goes online stays silent
- the entry says enabled while the part sleeps
- the panel never loses a woken laptop

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
