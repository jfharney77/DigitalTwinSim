# DellObjectScaleX560

A twin of Dell's ObjectScale X560. Its one idea: **Object storage whose third site makes room: the same 24 nodes hold 864 TB in two places and 1,152 TB in three, because the third keeps the other two mixed together, and reading a lost site then means asking two.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellObjectScaleX560.md`](../product_specs/DellObjectScaleX560.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellObjectScaleX560        # backend :8195, frontend :5368
```

Trace endpoint: `GET /api/spread` (7 steps, the last 5 of them the act, `spread`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-third-place-makes-room` (`#tour/a-third-place-makes-room`); the beat before it, `two-buildings`, carries the question.

## The act

What the disks are spent on, in TB. The rows add to the last column on every step.

| Step | Label | Your data | Protection inside each building | Protection against losing a building | Burnt with a building | All the disks that were bought |
|---|---|---|---|---|---|---|
| 2 | Everything in one building | 1,728 | 576 | 0 | 0 | 2,304 |
| 3 | Two buildings, everything twice | 864 | 288 | 1,152 | 0 | 2,304 |
| 4 | A third building makes room | 1,152 | 384 | 768 | 0 | 2,304 |
| 5 | A fourth makes a little more | 1,296 | 432 | 576 | 0 | 2,304 |
| 6 | One of the four burns down | 972 | 324 | 432 | 576 | 2,304 |

Under the map the reader sets "Buildings" (4 choices) and "What each keeps for the others" (2 choices) and "New data comes in" (2 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Raw disk needed for each byte stored, for one to eight sites: 1.33, 2.67, 2.00, 1.77, 1.67, 1.60, 1.55, 1.52. The guide is for ECS 3.5, the earlier name of this software. [Dell ECS 3.5 Administration Guide, ECS data protection](https://www.dell.com/support/manuals/en-us/ecs-appliance-/ecs_p_adminguide_3_5_0_1/ecs-data-protection?guid=guid-50b2aed0-96e1-4df0-bae0-9f6f813d6b3d&lang=en-us), read 2026-12-29.
- With more than two sites and "Replicate to All Sites" off, copies are mixed (XOR) "to reduce overhead significantly". At most eight sites. While a site is down some listings and writes may be interrupted. Cutting data in 12 and 4 needs five nodes, in 24 and 2 at least 14. [Dell Info Hub, ObjectScale technical FAQ](https://www.dell.com/en-us/infohub/articles/dell-objectscale-technical-faq), read 2026-12-29.
- A third site mixes what was written at two others, and a program that writes at one site only gets nothing from it. "Replicate to all sites" is off by default. Keep the total under 80% full: at 90% the pool stops taking writes. (Read in a stored copy from 23 December.) [Dell Info Hub, ObjectScale best practices](https://www.dell.com/en-us/infohub/articles/dell-objectscale-best-practices), read 2026-12-29.
- "To obtain the lower overhead, the same amount of data must be written at each site." [Dell support article 000009497, Storage efficiency](https://www.dell.com/support/kbdoc/en-in/000009497/ecs-storage-efficiency), read 2026-12-29.
- When a site is lost, the site that holds the mix fetches the other parts from their own sites and works the lost part out again. This takes longer the more sites there are. (A paper on ECS, read in a stored copy.) [Dell ECS High Availability Design paper](https://www.delltechnologies.com/asset/en-in/products/storage/industry-market/h16344-ecs-high-availability-design.pdf), read 2026-12-29.
- Inside a site data is cut into 12 pieces with 4 more for protection. Newer releases also offer 24 and 4, and 24 and 2. [Dell Info Hub, ObjectScale overview and architecture](https://www.dell.com/en-us/infohub/articles/dell-objectscale-overview-and-architecture-1), read 2026-12-29.
- X560: 2U nodes on the PowerEdge R760xd2, with 6, 12 or 24 disks and 48 to 576 TB each, one 1.6 TB cache drive, 256 GB of memory, two 1,400 W supplies and 25 GbE. At least five nodes. (Read in a stored copy.) [Dell ObjectScale spec sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/objectscale-spec-sheet.pdf), read 2026-12-29.
- Beside the X560 there are the XF960, all flash, and the X7700 with up to 102 disks in a node. No prices, only "Contact Sales". (Read in a stored copy from 14 December.) [Dell, ObjectScale product page](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/objectscale), read 2026-12-29.

**Worked out from those**

- 24 nodes of 96 TB are 2,304 TB. Twelve pieces of 16 are data, so one building holds 1,728. Two keep a whole copy and hold 864. With three, each keeps the other two mixed, and 1,152 fit. With four, 1,296. Raw divided by data gives 1.33, 2.67, 2.00 and 1.78. Dell prints the last one as 1.77.
- With one of four buildings gone, 1,728 TB of disk are left. Keeping 1,296 TB safe in three places takes 2,592, so 864 are missing until a fourth building stands.

**Chosen for this example**

- 24 nodes of 96 TB, drawn as 24 disks of 4 TB each, and new data coming in evenly at every building. All sizes are for full disks. A real cluster is kept under 80% full.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The ledger has a fourth row for disks that burned. The spec left the last step at the numbers of the plan, which would have shown 1,296 TB on disks that no longer exist.
- Reading a lost building's data by asking the others was the spec's own inference. A paper of Dell's on ECS describes it, so the twin now cites that. In the last step there were four buildings, so three are asked and not two.
- The table of overheads is still the one from the ECS 3.5 guide. Dell's papers on ObjectScale describe the same mixing, and no table could be read in them.
- The panel under the map adds a case the spec only mentions: everything written in one building. There a third building makes less room and not more.
- The squares in the drawing stand for 12 TB each, and in the step with three buildings two of the three colours are rounded by a third of a square.
- No picture of the node is shown, because no address of one was confirmed.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every plan spends the same 2304 tb
- the plans read as the arithmetic says
- raw over data is dells table
- what is kept for others is one share of the rest
- no plan puts fewer than five nodes in a building
- whole copies or writing in one place undo the gain
- after the fire 864 tb are missing
- the squares fill each buildings share

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
