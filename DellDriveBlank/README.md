# DellDriveBlank

A twin of PowerEdge drive blank. Its one idea: **A piece of plastic that closes an empty drive slot: air takes the easiest way, so open slots draw it away from the drives, and even fans at twice the speed don't make up for it in this simple model.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDriveBlank.md`](../product_specs/DellDriveBlank.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDriveBlank        # backend :8408, frontend :5581
```

Trace endpoint: `GET /api/easy-way` (7 steps, the last 5 of them the act, `easy-way`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-part-for-what-is-missing` (`#tour/a-part-for-what-is-missing`); the beat before it, `closed-slots`, carries the question.

## The act

Where the air goes, in parts of 100. The rows add to the last column on every step.

| Step | Label | Past the drives | Through open slots | Through the grille | All the air the fans move |
|---|---|---|---|---|---|
| 2 | A full server, for comparison | 75 | 0 | 25 | 100 |
| 3 | Eight drives, 16 blanks | 50 | 0 | 50 | 100 |
| 4 | The blanks stay on the shelf | 10 | 80 | 10 | 100 |
| 5 | The fans turn twice as fast | 10 | 80 | 10 | 100 |
| 6 | The blanks are back, and one drive is out | 36.8 | 21.1 | 42.1 | 100 |

Under the map the reader sets "Drives in the server" (7 choices) and "Blanks missing" (4 choices) and "An open slot passes" (3 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "To maintain proper system cooling, drive blanks must be installed in all empty drive slots." And: "All system bays and fans must always be populated with a component or a blank." [Dell, PowerEdge R650 Installation and Service Manual](https://dl.dell.com/topicspdf/poweredge-r650_owners-manual_en-us.pdf), read 2027-01-01.
- The same manual lets the R650 run without its cover for no more than five minutes. It gives no time for an open drive slot. [Dell, PowerEdge R650 Installation and Service Manual](https://dl.dell.com/topicspdf/poweredge-r650_owners-manual_en-us.pdf), read 2027-01-01.
- When a second processor is added, blanks have to come out and often a fan has to be added. Fans also get louder when a fan or the cover is missing, when a part isn't certified by Dell, when the air can't pass or when the room is warm. The article doesn't name a missing drive blank as a cause. [Dell, PowerEdge: How to identify and troubleshoot some common causes of fan noise](https://www.dell.com/support/kbdoc/en-aw/000227912/poweredge-how-to-identify-and-troubleshoot-some-common-causes-of-fan-noise?lang=en), read 2027-01-01.

**Read elsewhere**

- The R760xa has the same rule for its blanks. [PowerEdge R760xa manual, page 80, at a manuals site](https://www.manualowl.com/m/Dell/PowerEdge-R760XA/Manual/705342?page=80), read 2026-12-30.
- So has the T550, and there: "Mixing drive blanks from previous generations of PowerEdge servers is not supported." [PowerEdge T550 manual, page 55, at a manuals site](https://www.manualslib.com/manual/3262237/Dell-E76s.html?page=55), read 2027-01-01.
- Another maker gives the reasons: such panels "help control noise, EMI, and airflow", and a server that runs with an empty slot "might overheat due to improper airflow". EMI is radio noise. [Oracle Server X8-8 Service Manual, Component Filler Panels](https://docs.oracle.com/en/servers/x86/x8-8/service-manual/component-filler-panels-and-non-powered-components.html), read 2027-01-01.
- Air follows the speed of a fan almost in step, and the power it needs follows the cube of the speed. Twice as fast is about eight times the power. [Inverter Drive, Understanding Fan Power Increasing With Speed](https://inverterdrive.com/HowTo/Understanding-Fan-Power-Increasing-With-Speed), read 2027-01-01.

**Worked out from those**

- Eight drives count as 8, sixteen open slots as 64 and the grille as 8, together 80. So the drives get a tenth of the air, 1.25 parts each. With blanks it is 8 and 8, and each drive gets 6.25 parts, five times as much.

**Chosen for this example**

- How much more air goes through an open slot than past a drive was not found anywhere. Four times as much is assumed, a grille that passes as much as eight drives, and a blank that lets nothing through.
- The fans are taken to move the same amount of air whatever the front looks like. In a real server more holes also let in somewhat more air, so the loss for the drives would be smaller. What is right is the direction and not the size. The two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- In the spec's fourth step the fans turn five times as hard and make up for everything. By the cube law that would take 125 times the power. Here they turn twice as fast, which costs eight times the power and still gives the drives less than half of what the blanks would.
- The spec doesn't say that its shares hold only if the fans move the same amount of air through any front. The twin says so in its facts and in the overview.
- The assumed four times can be changed in the panel to two or eight, so the reader sees that the direction stays and the size doesn't.
- For how long a slot may stand open wasn't found. The R650 manual limits running without the cover to five minutes, which is another case and is named as such.
- Dell's article on noisy fans was read again. It names many causes and not a missing blank, and the twin says so.
- Whether iDRAC notices a missing blank wasn't found either. The twin makes no claim about it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all the air is accounted for
- taking out a blank never helps a drive
- with every slot closed no air goes through open slots
- without the blanks a drive has a fifth
- twice the speed costs eight times the power and is not enough
- a page says that the shares are a model
- half the blanks missing leaves about a third

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
