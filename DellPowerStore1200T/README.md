# DellPowerStore1200T

A twin of PowerStore 1200T. Its one idea: **Two storage arrays that keep one volume in two buildings and have settled beforehand which one gives way: when the preferred side burns and there is no witness, everything stops beside a complete copy of the data.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerStore1200T.md`](../product_specs/DellPowerStore1200T.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerStore1200T        # backend :8196, frontend :5369
```

Trace endpoint: `GET /api/metro` (9 steps, the last 6 of them the act, `metro`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `who-gives-way` (`#tour/who-gives-way`); the beat before it, `the-cut-line`, carries the question.

## The act

Where the virtual machines are, in machines. The rows add to the last column on every step.

| Step | Label | Running in building A | Running in building B | Stopped | All of them |
|---|---|---|---|---|---|
| 3 | An ordinary day | 50 | 50 | 0 | 100 |
| 4 | A digger cuts the line | 50 | 0 | 50 | 100 |
| 5 | Started again in A | 100 | 0 | 0 | 100 |
| 6 | The preferred building burns | 0 | 0 | 100 | 100 |
| 7 | The same fire, with a witness | 0 | 100 | 0 | 100 |
| 8 | What it costs on every other day | 50 | 50 | 0 | 100 |

Under the map the reader sets "What goes wrong" (4 choices) and "The witness stands" (3 choices) and "Preferred side" (2 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Both sides of a Metro Volume can be written to. A server gets its answer only after the data is stored on both arrays. [Dell Info Hub, PowerStore Metro Volume](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-volume-1), read 2026-12-29.
- When a side stops answering, the preferred one goes on. The other stops, and its paths become unavailable to the servers. Dell calls this polarization. [Dell Info Hub, PowerStore Metro Volume](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-volume-1), read 2026-12-29.
- Without a witness, if the preferred array is lost, the volumes on the other one stay out of reach until a person promotes them. Doing that while the other side still works "can result in data corruption". [Dell Info Hub, PowerStore Metro Volume](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-volume-1), read 2026-12-29.
- The two arrays may be at most 5 ms apart, there and back. No distance is given. Copies that lag behind have no such limit and are "primarily used to replicate data over long distances". [Dell Info Hub, PowerStore replication technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-replication-technologies), read 2026-12-29.
- The 1200T has "Native Metro Volume" with a "3rd-site Witness", two active nodes in 2U and 21 drive slots. No price is on the page. [Dell, PowerStore 1200T product page](https://www.dell.com/en-us/shop/ipovw/powerstore-1200t), read 2026-12-29.

**Read elsewhere**

- With a witness the other side stays online when the preferred one is lost, so long as the witness was "Engaged" at that moment. Once the two sides have parted, "the witness can't be used for any decision". If only the line breaks, the preferred side goes on. (A Dell engineer's blog.) [Itzik Reich's blog, PowerStoreOS 3.6 and the witness](https://itzikr.wordpress.com/2023/10/05/dell-powerstore-3-6-is-here-winning-with-the-witness/), read 2026-12-29.
- In glass fibre, light travels at about two thirds of its speed in empty space, or roughly 200,000 km a second. [Dissecting latency in the internet's fiber infrastructure, arXiv](https://arxiv.org/pdf/1811.10737), read 2026-12-30.

**Worked out from those**

- 50 km there and back is 100 km of glass, which light crosses in half a millisecond. Every write waits at least that long. 800 km makes 8 ms, more than Dell allows. 5 ms is 500 km at the very best, and real lines are slower.

**Chosen for this example**

- 100 virtual machines, half at each site, 50 km between the sites, and room at either site to run all 100. Servers use the array in their own building only.
- The two customers on the use-case page. How long it takes to start the machines again was not found, so no time is given.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had found no limit for the distance. A paper of Dell's gives one in time, 5 ms there and back, so the second customer's 800 km is now ruled out by Dell and not only a bad idea.
- Building A burns down in both of the last failures. The spec had it lose its power there and burn in the question, and one story is easier to follow.
- A sixth step returns to an ordinary day and shows the price, the wait on each write. The spec only mentioned it.
- The panel under the map adds three cases that the spec left open: a witness that stands in building A, a line that breaks before A burns, and B as the preferred side. When the line breaks first the witness is no longer asked, so B stays off even with one.
- Dell's two drawings are not shown. Nobody has measured the outlines on them.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for 100 machines
- the days read as the rule says
- the two sides never both write once they have parted
- when the preferred side is lost only a witness in touch helps
- the witness is not asked after the line has broken
- on the worst day a copy is whole and nothing runs
- the distance fits dells limit and 800 km does not

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
