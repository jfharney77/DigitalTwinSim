# DellLatitude7455

A twin of Latitude 7455. Its one idea: **A business laptop with an Arm processor that runs programs built for Intel by translating them as they go, which cannot be done for a driver: a company's forty programs fall into three piles, and the smallest sets the date.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLatitude7455.md`](../product_specs/DellLatitude7455.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLatitude7455        # backend :8220, frontend :5393
```

Trace endpoint: `GET /api/move` (7 steps, the last 5 of them the act, `move`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-translation-for-a-driver` (`#tour/no-translation-for-a-driver`); the beat before it, `kept-for-tomorrow`, carries the question.

## The act

Where the 40 programs stand, in programs. The rows add to the last column on every step.

| Step | Label | Built for this processor | Translated as they run | Can't run until the maker ships a driver | Programs the company uses |
|---|---|---|---|---|---|
| 2 | Forty programs, three piles | 22 | 16 | 2 | 40 |
| 3 | Translated at the first start | 22 | 16 | 2 | 40 |
| 4 | The second start is quicker | 22 | 16 | 2 | 40 |
| 5 | A driver cannot be translated | 22 | 16 | 2 | 40 |
| 6 | A year on, thanks to other people | 27 | 12 | 1 | 40 |

Under the map the reader sets "Programs with an Arm version" (6 choices) and "Programs with a driver and no Arm version of it" (5 choices) and "The laptop's processor" (2 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **All parts:** 7 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-ng/latitude-14-7455-laptop/latitude-7455-owners-manual/major-components-of-latitude-7455-computers-shipped-with-wwan-support?guid=guid-79d29656-0277-4392-998e-11734214be47&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/latitude-7455-owners-manual/images/GUID-6238856B-AD0F-4B7F-B73C-C8A499BFEB69-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- Snapdragon X Elite X1E-80-100 with 12 cores, 32 GB of memory on the board, a 54 Wh battery and Windows 11 Pro in its ARM64 build. On sale from $2,258 to build your own, on a stored copy of the page from 2026-11-30. The page doesn't say which programs run. [Latitude 7455, Dell shop](https://www.dell.com/en-us/shop/laptop-computers/spd/latitude7455), read 2026-12-30.
- Dell keeps a list of 118 programs for its Arm laptops, the 7455 among them, each marked supported or not. Some large design programs and one security product are marked not supported. NordVPN and Cisco AnyConnect are marked supported. [Dell article 000242885, compatibility of games and applications with ARM64 laptops](https://www.dell.com/support/kbdoc/en-us/000242885), read 2026-12-30.
- An HP printer may not print from the 7455, because its driver "may be incompatible with ARM processors". The cure is a driver from HP made for ARM64. [Dell article 000267953, HP printer cannot print from an Arm laptop](https://www.dell.com/support/kbdoc/he-il/000267953/hp-printer-connected-to-latitude-or-xps-with-an-arm-processor-cannot-print), read 2026-12-30.

**Read elsewhere**

- Windows runs other processors' programs by "just-in-time compiling blocks of x86 instructions into Arm64 instructions". A service keeps the translated blocks for the next time. [How emulation works on Arm, Microsoft Learn](https://learn.microsoft.com/windows/arm/apps-on-arm-x86-emulation), read 2026-12-30.
- "Emulation only supports user mode code and doesn't support drivers. Any kernel mode components must be compiled as Arm64." [How emulation works on Arm, Microsoft Learn](https://learn.microsoft.com/windows/arm/apps-on-arm-x86-emulation), read 2026-12-30.
- From Windows 11 24H2 on, translated programs can use AVX and AVX2, two groups of fast instructions that some programs insist on. [Program compatibility settings on Arm, Microsoft Learn](https://learn.microsoft.com/en-us/windows/arm/apps-on-arm-program-compat-troubleshooter), read 2026-12-30.
- In one test of two laptops the Intel one was 13% faster in translated Lightroom Classic and up to 47% faster in translated MATLAB, and Photoshop built for Arm scored 14% higher on the Arm one. Intel paid for the test. It compares two laptops and not translation alone. [Prowess Consulting, Windows x64 or Windows on Arm, 2024](https://prowessconsulting.com/wp-content/uploads/2024/09/230293-intel-windows-x64-or-windows-on-arm-best-user-experience-technical-research-report.pdf), read 2026-12-27.

**Worked out from those**

- 40 programs less 22 built for Arm and 2 that need a driver leaves 16 to translate. A year on: 22 + 4 + 1 = 27, 16 - 4 = 12 and 2 - 1 = 1.

**Chosen for this example**

- The company, its 40 programs and how they split, and the 1,000 and 50 blocks. No page gives a count of blocks; the two numbers only show that a second start translates far less.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether Dell keeps a list of tested software. It does, and the twin cites it. The invented VPN client carries no name, because Dell's list marks two well-known ones as supported.
- The first ledger row reads "Built for this processor" and not "Built for Arm", so that the panel can set the same 40 programs on an Intel laptop beside it.
- No page was found that gives the same program native and translated on this processor, so the twin says slower and gives no figure of its own.
- The shop still had the laptop with Buy buttons on a copy of 2026-11-30, the newest that would open. Check that it is still sold before showing the price as current.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the three piles hold all forty
- the only way out of the last pile is a version for arm
- a second start translates less and changes no pile
- a driver never passes through the translator
- on an intel laptop all forty run

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
