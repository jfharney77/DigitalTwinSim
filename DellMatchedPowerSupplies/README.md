# DellMatchedPowerSupplies

A twin of PowerEdge matched power supplies. Its one idea: **Two power supplies that have to be alike: a stronger spare blinks five times and is turned off by the server, and pulling the old one to make a new pair can leave it dark.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMatchedPowerSupplies.md`](../product_specs/DellMatchedPowerSupplies.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMatchedPowerSupplies        # backend :8382, frontend :5555
```

Trace endpoint: `GET /api/pair` (7 steps, the last 5 of them the act, `pair`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `plugged-in-and-turned-off` (`#tour/plugged-in-and-turned-off`); the beat before it, `one-is-dead`, carries the question.

## The act

Where the server's power comes from, in W. The rows add to the last column on every step.

| Step | Label | From the left supply | From the right supply | From nowhere | What the server needs |
|---|---|---|---|---|---|
| 2 | Two alike share the work | 450 | 450 | 0 | 900 |
| 3 | The right one dies | 900 | 0 | 0 | 900 |
| 4 | The stronger spare goes in, and turns off | 900 | 0 | 0 | 900 |
| 5 | The old one comes out, to make a pair | 0 | 0 | 900 | 900 |
| 6 | The right spare arrives | 450 | 450 | 0 | 900 |

Under the map the reader sets "The spare from the cupboard" (4 choices) and "What the server needs" (3 choices) and "What you do" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A supply that doesn't match flashes green five times when it is plugged into a running server, and turns off. Dell names efficiency, features, health and voltage as reasons. [Dell article 000127944, how to troubleshoot a server power supply, changed 17 September 2026](https://www.dell.com/support/kbdoc/en-bf/000127944/), read 2026-12-30.
- Two like supplies of 1,100 W or more also count as unlike if one is on 90 to 140 V and the other on 180 to 264 V. Then "power redundancy is unavailable", which means that neither covers for the other. [Dell article 000198364, two supplies at different mains voltages, changed 30 October 2026](https://www.dell.com/support/kbdoc/en-us/000198364/), read 2026-12-30.
- In a running server only one supply at a time may be taken out. The server lives on the other one. [Dell article 000127944, how to troubleshoot a server power supply, changed 17 September 2026](https://www.dell.com/support/kbdoc/en-bf/000127944/), read 2026-12-30.
- Dell made supplies of 1,100 W and of 1,400 W for the same generation of servers. [Dell article 000198364, two supplies at different mains voltages, changed 30 October 2026](https://www.dell.com/support/kbdoc/en-us/000198364/), read 2026-12-30.

**Read elsewhere**

- "If two PSUs are used, they must be of the same type and have the same maximum output power." PSU is short for power supply unit. [Dell PowerEdge R760 Installation and Service Manual, page 325 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=325), read 2026-12-30.
- "When correcting a PSU mismatch, replace the PSU with the blinking indicator." [Dell PowerEdge R760 Installation and Service Manual, page 325 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=325), read 2026-12-30.
- "Swapping the PSU to make a matched pair can result in an error condition and an unexpected system shutdown." [Dell PowerEdge R550 manual, page 126 (copy at manualslib.com)](https://www.manualslib.com/manual/3419857/Dell-2wmyn.html?page=126), read 2026-12-30.
- "To change from a high output configuration to a low output configuration or vice versa, you must power off the system." [Dell PowerEdge R760 Installation and Service Manual, page 325 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=325), read 2026-12-30.
- Supplies from older generations of servers don't match, "even if the PSUs have the same power rating". [Dell PowerEdge R550 manual, page 126 (copy at manualslib.com)](https://www.manualslib.com/manual/3419857/Dell-2wmyn.html?page=126), read 2026-12-30.

**Worked out from those**

- 900 W on two supplies of 1,100 W are 450 W each, 41% of what one can give. On one alone they are 82%, and that is allowed. The spare of 1,400 W would carry them at 64%.

**Chosen for this example**

- A server that draws 900 W all the time, what lies in the cupboard, the days of the week, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The manual says that swapping "can result in" a shutdown, and not that it always does. The twin shows the case in which it does, and says so.
- Whether a refused supply would step in when the other one dies is not described anywhere that was read. The manual says that it turns off, and the twin takes it to stay off.
- The spare of 1,100 W arrives on Monday. In the spec it was there all along, and then nobody would have put the other one in.
- The spec asks which servers this holds for. The same words stand in the manuals of the R550 and the R760. For the newest ones, such as the R770, no manual page could be opened, but Dell's general article from September 2026 says the same without naming a generation.
- What the server's own management program reports in the third step was not found. The twin only shows the light on the supply.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the server needs the same on every step
- the five steps of the story
- two unlike supplies never share
- the size of a refused supply changes nothing
- from a small pair to a large one leads through a dark server
- the loads in percent that the prose gives

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
