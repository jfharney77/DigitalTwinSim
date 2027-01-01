# Dell SafeData with Absolute: grows back after the disk has been wiped, provided somebody has planted it

- **Twin:** [`DellSafeDataAbsolute/`](../DellSafeDataAbsolute/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeBIOS` checks from outside whether the firmware is still the right one. `DellSafeID` keeps a key off the disk. Here the firmware does something. It puts back a program that somebody has removed.

## The idea

Security programs on a laptop share one weakness. They are files on a disk, and whoever has the laptop can wipe the disk. A thief does it in the first hour. With Absolute, a small part sits in the firmware, where Dell puts it at the factory, and a new disk does not touch it. When Windows starts and the watching program is missing, that part fetches it again. The laptop reports where it is, and the owner can lock it. There is a condition, and it is easy to miss. In the firmware the part is asleep. It wakes when the program is installed once and has spoken with its server. A laptop that is stolen from the box has nothing that could grow back.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The BIOS of Dell laptops has an entry called Absolute with three settings: enabled, disabled, and disabled for ever. It is delivered enabled | read from Dell, summarised ([KB 000142862](https://www.dell.com/support/kbdoc/de-de/000142862/computrace-replaced-by-absolute-module-in-newest-bios-revisions?lang=en)) |
| Enabled does not mean active. The program must be installed, and the server sends a signed packet that the BIOS checks. After that the entry is grey and cannot be changed | read from the same article |
| The program comes back when "the device is reimaged, or the hard drive is replaced", and even when the firmware is flashed | read from Absolute, summarised ([how it works](https://help.eu2.absolute.com/consumer/HTML5/en/GettingStarted/Technology.htm)) |
| The program reports every 15 minutes | read from the same page |
| It can also put back other programs, among them Dell's own Trusted Device and CrowdStrike | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/visibility-is-an-absolute-must-for-security/), 15 November 2024) |
| Dell can plant it at the factory on request | read from the same blog |
| SafeData is Dell's name for this group of programs | from memory. Check whether Dell still uses it |
| 100 laptops, of which five are stolen | illustrative |

**Added up:** 95 + 5 = 100. A stolen laptop that is online for 15 minutes has reported once.

## The picture

There is little to photograph. Dell's article shows the entry in the BIOS, and no address of the picture was seen. Pair the three settings. The twin draws the layers of the laptop itself. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A laptop in section, as layers of earth: on top the programs, below them Windows and the disk, and at the bottom **the firmware with a seed in it**. The seed is **grey while it sleeps and green when it has been woken**. A spade takes away the upper layers. **From the green seed a stem grows back through the new earth.** A thin line leads to the server. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `regrow`. **Ledger:** laptops: reporting, silent but able to come back, lost to the owner. The total is 100 on every step.

| Step | What happens | Reporting / silent / lost |
|---|---|---|
| 1 | All have been handed out, and the program has spoken with its server on each | 100 / 0 / 0 |
| 2 | Five are stolen. The disks are wiped and Windows is set up anew | 95 / 5 / 0 |
| 3 | Four of them go online. The firmware fetches the program, and they report | 99 / 1 / 0 |
| 4 | Another company, the same theft, and the five were still in their boxes | 95 / 0 / 5 |
| 5 | That company has it planted at the factory from then on. The next five report as in step 3 | 99 / 1 / 0 |

Step 3 makes the claim. Step 4 is the condition. The cost is one of trust: something in the machine cannot be removed by the one who holds it, and that is also true of the one who buys it second hand.

## Components, builds and tour

- **Categories:** the part in the firmware, the program, the server, reporting, locking and wiping from afar, other programs that are put back, the three settings, setting up at the factory, giving a laptop away.
- **Builds:** A hospital that has to prove that a lost laptop was locked. A school that sells its old laptops and must release each one first, or the new owner has a laptop that belongs to somebody else.
- **Signature step:** `the-seed-has-to-be-planted`
- **Question:** A new laptop with "Absolute: enabled" in its BIOS is stolen in its box. The thief sets it up. Does it report? A: yes. B: no. C: only from the same country. Answer: B.

## Tests that only this twin has

- Laptops add to 100 on every step.
- No laptop comes back that has not been woken before.
- Wiping the disk changes nothing in the firmware.
- A laptop that is never online stays silent, and the engine never calls it found.

## Open questions

- Whether the part needs the internet to bring the program back. It probably does, and the page read does not say so.
- Which operating systems it works with. The source speaks of Windows, and a thief who installs something else may get around it.
- What Dell sells today, under which name and in which plans. Dell's pages for it came back without their content.
