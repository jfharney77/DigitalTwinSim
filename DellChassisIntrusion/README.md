# DellChassisIntrusion

A twin of PowerEdge chassis intrusion detection. Its one idea: **A switch under a server's lid that remembers being opened, even with the plug out: it lives on a coin cell, and once that is flat such an opening leaves no trace, while the log still looks complete.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellChassisIntrusion.md`](../product_specs/DellChassisIntrusion.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellChassisIntrusion        # backend :8377, frontend :5550
```

Trace endpoint: `GET /api/watch` (7 steps, the last 5 of them the act, `watch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-plug-was-out` (`#tour/the-plug-was-out`); the beat before it, `ten-years`, carries the question.

## The act

Twenty openings of a lid, in openings. The rows add to the last column on every step.

| Step | Label | Noted, power on | Noted, power off | Not noted | Every opening in ten years |
|---|---|---|---|---|---|
| 2 | The plug was out, and it is in the log | 14 | 6 | 0 | 20 |
| 3 | The same in servers without a switch | 0 | 0 | 20 | 20 |
| 4 | The cells go flat, and the log looks fine | 14 | 0 | 6 | 20 |
| 5 | Changed when somebody noticed | 14 | 5 | 1 | 20 |
| 6 | Changed on a date, before they go flat | 14 | 6 | 0 | 20 |

Under the map the reader sets "Cells are changed" (5 choices) and "A cell lasts" (4 choices) and "When a lid is opened" (2 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Two messages: "The chassis is open while the power is on" (SEC0031) and "The chassis is open while the power is off" (SEC0033). [Dell support 000136481, How to troubleshoot chassis intrusion errors](https://www.dell.com/support/kbdoc/en-uk/000136481/poweredge-r&), read 2026-12-30.
- Detection works "even when no AC power is available". A server opened on its way "generates an entry in the iDRAC Lifecycle log after power is supplied". [Dell EMC PowerEdge cyber resilient security, white paper](https://dl.dell.com/manuals/common/dell-emc-poweredge-cyber-resilient-security.pdf), read 2026-12-30.
- When mains power is removed, a coin cell keeps the detection and the clock going. [Dell support 000227413, Coin-cell (CMOS) battery changes](https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes), read 2026-12-30.
- If the cell is flat, the log says so after the next start: "until the coin-cell battery is replaced, chassis intrusion detection may not work when main input power is removed". It is filed as information and not as a warning (BAT0022). [Dell support 000227413, Coin-cell (CMOS) battery changes](https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes), read 2026-12-30.
- Before that there is a warning at about 2.7 volts and a critical message at about 2.6. On older firmware a flat cell showed itself after a restart as a lost clock and lost settings. [Dell support 000227413, Coin-cell (CMOS) battery changes](https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes), read 2026-12-30.
- Changing the cell "requires an outage window". [Dell support 000227413, Coin-cell (CMOS) battery changes](https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes), read 2026-12-30.
- It is a CR2032 from any shop. With a basic contract the customer changes it once the server is older than a year. [Dell support 000227359, CMOS battery customer replaceable and basic warranty handling](https://www.dell.com/support/kbdoc/en-bn/000227359/cmos-battery-customer-replaceable-and-basic-warranty-handling), read 2026-12-30.
- A badly seated cover or bezel, or a loose cable, also sets the alarm off. On some servers the switch sits on the card riser. [Dell support 000136481, How to troubleshoot chassis intrusion errors](https://www.dell.com/support/kbdoc/en-uk/000136481/poweredge-r&), read 2026-12-30.
- A Dell moderator, on the R7525: "there isn't an option" to turn the detection off. [Dell community, R7525 chassis intrusion detection](https://dell.com/community/en/conversations/rack-servers/dell-r7525-chassis-intrusion-detection/65f22142b93cd3723ca37a18), read 2026-12-30.

**Worked out from those**

- Of 20 openings 14 happen with the plug in and 6 with it out. If the cells are never changed, all 6 fall in the years after they went flat.

**Chosen for this example**

- The row of servers, its 20 openings in 10 years, when they happened, and that a cell lasts 5 years. Dell gives no life for it. In a server that always has mains it may well last longer. The two customers on the use-case page are made up too.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that a flat cell is reported like a trifle about the clock. That holds for older firmware. Since 2024 and 2025 the log names the detection itself, but files the message as information. The twin tells it that way, and the notice on the map no longer shows a clock.
- The openings are spread over ten years, one in each half-year, so that the map can show each opening above the state of the cell at that time. The six with the plug out fall in the second half.
- In step 4 the cells are changed in the seventh year, a year after they went flat, and not in the third. One opening falls into the gap, as in the spec.
- The question about the time is partly settled: for an opening without power the entry is written when power returns. Whether it also gives the time of the opening isn't said anywhere, so the twin says that it isn't known.
- Open: how long a cell lasts, and whether several openings during one time without power are noted once or each. The twin has one opening at a time.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twenty openings on every step and a square for each
- the numbers of the story
- the cell never changes the first figure
- with a good cell nothing goes unnoted
- only openings without the plug can be lost
- a schedule no longer than the cells life loses nothing
- no step and no square says who it was

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
