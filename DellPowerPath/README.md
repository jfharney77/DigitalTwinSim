# DellPowerPath

A twin of Dell's PowerPath. Its one idea: **Multipathing software that benches a path which fails one request in a hundred: nothing reports such a path as broken, a quarter of the traffic keeps meeting it, and three good paths carry all 36,000 requests a second better than four.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerPath.md`](../product_specs/DellPowerPath.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerPath        # backend :8193, frontend :5366
```

Trace endpoint: `GET /api/flaky` (8 steps, the last 5 of them the act, `flaky`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nearly-fine-is-worse` (`#tour/nearly-fine-is-worse`); the beat before it, `a-worn-cable`, carries the question.

## The act

What the requests of one second met, in requests. The rows add to the last column on every step.

| Step | Label | Sent down a clean path | Sent down a failing path, answered | Failed there and sent again | Asked for in one second |
|---|---|---|---|---|---|
| 3 | Four clean paths | 36,000 | 0 | 0 | 36,000 |
| 4 | One cable goes bad, a little | 27,000 | 8,910 | 90 | 36,000 |
| 5 | PowerPath benches the path | 36,000 | 0 | 0 | 36,000 |
| 6 | A fault that is allowed | 24,000 | 11,996 | 4 | 36,000 |
| 7 | The bench is not a repair | 27,000 | 8,910 | 90 | 36,000 |

Under the map the reader sets "The bad path fails" (6 choices) and "Bench a path that fails more than" (4 choices) and "Paths to the storage" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Dell's drawing of the paths:** 10 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/automatic-path-failover?guid=guid-677cbfad-b93e-45ad-b791-9e5fd0a2afc5&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/pp_product_guide_8x/images/GUID-E0E72D97-2113-426B-B5B5-6770F4AF8477-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- PowerPath finds paths with intermittent failures and marks them by itself. Paths marked that way "are not used for IOs". It also tells a PowerMax array, so that a port which several servers complain about stands out. [PowerPath for Linux Product Guide, Flaky path reporting](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/flaky-path-reporting?guid=guid-b0076f84-1ee3-4331-b1a0-2bf33352e5e6&lang=en-us), read 2026-12-29.
- A benched path "will not be used unless all other active paths are dead". (Read in a stored copy from October.) [Dell support article 000047102, What asb:iopf stands for](https://www.dell.com/support/kbdoc/en-us/000047102/powerpath-what-does-asb-iopf-stand-for-in-powermt-display-dev-all), read 2026-12-29.
- A sample screen shows the check switched on, a limit of 1,000 requests per failure and an ageing period of one day. The paper calls one day the default. It doesn't say that 1,000 is. It also says it would be "preferable for these components to just completely fail". (Read in a stored copy from 7 December.) [Dell Info Hub, Fabric Notifications with Dell PowerMax](https://www.dell.com/en-us/infohub/articles/fabric-notifications-with-dell-powermax), read 2026-12-29.
- A path "stays in the autostandby until the aging period expires", or until someone resets it by hand. [Dell support article 000171056, A dead path is placed in autostandby](https://www.dell.com/support/kbdoc/en-us/000171056/powerpath-for-linux-6-2-a-dead-path-is-placed-in-autostandby), read 2026-12-29.
- Five kinds of part can break a path: the card, the cable, the switch, the storage interface and its port. When a path fails outright its traffic moves to the others, and the path is tested until it works. [PowerPath for Linux Product Guide, Automatic path failover](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/automatic-path-failover?guid=guid-677cbfad-b93e-45ad-b791-9e5fd0a2afc5&lang=en-us), read 2026-12-29.
- PowerPath shares requests out over all available paths and picks the least burdened one each time. [PowerPath for Linux Product Guide, Dynamic multipath load balancing](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/dynamic-multipath-load-balancing?guid=guid-8dafa7ec-8727-4822-9297-0472711508bd&lang=en-us), read 2026-12-29.
- Offered for PowerMax, VMAX, PowerStore and Unity XT, on Linux, Solaris, Windows, ESXi and Hyper-V. Price by quote, with a trial to download. (Read in a stored copy from 13 December.) [Dell, PowerPath product page](https://www.dell.com/en-us/shop/software/lp/storage-powerpath-intelligent-multipathing-software), read 2026-12-29.

**Read elsewhere**

- Linux's own multipath software has a check for paths that fail now and then. PowerPath is not alone in this. [Linux multipath developers' list, Intermittent IO error accounting](https://listman.redhat.com/archives/dm-devel/2017-September/032320.html), read 2026-12-29.

**Worked out from those**

- 36,000 requests over four paths are 9,000 each. One failure in 100 of 9,000 is 90 a second. Over three paths it is 12,000 each, and one in 3,000 of those is 4.
- 90 in 36,000 is one request in 400. A screen that needs 100 answers misses all of those failures 78 times in 100, so about 22 screens in 100 have to wait for one.

**Chosen for this example**

- The booking program, its 36,000 requests a second, and how often the two faulty cables fail. The second try of a failed request is extra work and is not counted in the 36,000.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The map has four storage ports and not two, because Dell's drawing has four and each path then has one cable of its own to go bad.
- The spec had to guess what happens when the ageing period ends. A Dell support article says that the path stays on the bench until then, and Dell's paper calls it a periodic reset, so the last step rests on Dell and not on a guess.
- Whether 1,000 is the limit PowerPath ships with is still open. The command reference has a page for it, and its text could not be read. The twin says that 1,000 comes from a sample screen.
- How many requests PowerPath counts before it judges a path was not found, so the twin gives no time between the second step and the third.
- The spec's 90 failures a second are also shown as screens that have to wait, because that is what a person at the desk would notice.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for 36000 requests
- so does every answer under the map
- the five steps read as the arithmetic says
- a path is benched exactly when it is under the limit
- a benched path carries nothing and is still drawn as connected
- the first and third step differ only in what each path carries
- no split of the load beats leaving the bad path out
- about 22 screens in 100 wait
- every path has a cable and a port of its own

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
