# DellControlledTurbo

A twin of Dell Controlled Turbo. Its one idea: **A setting that gives up the processor's top speed so that its clock stops changing: the best answer comes a little later, and the late ones no longer come late.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellControlledTurbo.md`](../product_specs/DellControlledTurbo.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellControlledTurbo        # backend :8376, frontend :5549
```

Trace endpoint: `GET /api/steady` (8 steps, the last 6 of them the act, `steady`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-load-changes-and-the-clock-does-not` (`#tour/the-load-changes-and-the-clock-does-not`); the beat before it, `six-less`, carries the question.

## The act

The forty steps up to the top speed, in steps. The rows add to the last column on every step.

| Step | Label | Always there | Comes and goes | Not used | Steps of 0.1 GHz up to 4.0 GHz |
|---|---|---|---|---|---|
| 2 | As delivered, the speed keeps changing | 34 | 6 | 0 | 40 |
| 3 | The setting takes six steps away | 34 | 0 | 6 | 40 |
| 4 | All cores get work at once | 34 | 0 | 6 | 40 |
| 5 | One step lower, to be safe | 33 | 0 | 7 | 40 |
| 6 | Turbo off, to compare | 26 | 0 | 14 | 40 |
| 7 | One long calculation on one core | 34 | 0 | 6 | 40 |

Under the map the reader sets "How it runs" (3 choices) and "Extra steps off, by licence" (4 choices) and "Busy cores" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Dell Controlled Turbo helps to keep core frequency at the maximum all-cores Turbo frequency, which reduces jitter." It is off as delivered. [Dell Info Hub, BIOS settings for optimized performance on next-generation Dell PowerEdge servers](https://www.dell.com/en-us/infohub/articles/bios-settings-for-optimized-performance-on-next-generation-dell-poweredge-servers), read 2026-12-30.
- Dell advises it for low latency, and leaves it off for computing centres and general business. [Dell Info Hub, BIOS settings for optimized performance on next-generation Dell PowerEdge servers](https://www.dell.com/en-us/infohub/articles/bios-settings-for-optimized-performance-on-next-generation-dell-poweredge-servers), read 2026-12-30.
- It works only with processor power management at maximum performance and turbo on. The guide also turns it on for AI work, and leaves it off for databases and virtual machines. Only the tables for Intel processors have it. [Dell Info Hub, PowerEdge BIOS performance and workload tuning guide for 16G](https://www.dell.com/en-us/infohub/articles/poweredge-bios-performance-and-workload-tuning-guide-for-16g), read 2026-12-30.
- With a licence for one server, one, two or three further steps can be taken off. A trial runs for 30 days. [Dell support 000129434, Dell Processor Acceleration Technology](https://www.dell.com/support/kbdoc/en-us/000129434), read 2026-12-30.
- Dell names high-frequency trading as an example, and says that the technique "may provide a better performing solution than turning the turbo off". [Dell support 000129434, Dell Processor Acceleration Technology](https://www.dell.com/support/kbdoc/en-us/000129434), read 2026-12-30.
- "There is some latency in stepping frequency." How far turbo goes depends on the number of cores, power and temperature. [Dell support 000129434, Dell Processor Acceleration Technology](https://www.dell.com/support/kbdoc/en-us/000129434), read 2026-12-30.
- The article's list of servers goes up to the R670 and R770 of the 17th generation. It was last changed in October 2024. [Dell support 000129434, Dell Processor Acceleration Technology](https://www.dell.com/support/kbdoc/en-us/000129434), read 2026-12-30.

**Read elsewhere**

- Intel calls a step of 0.1 GHz a bin. [Intel support 000056901, turbo bins](https://www.intel.com/content/www/us/en/support/articles/000056901.html), read 2026-12-31.

**Worked out from those**

- 6 of 40 steps are 15%. Turning turbo off altogether gives up 14. A calculation of 60 minutes at 4.0 GHz takes 71 at 3.4, which is 18% longer.

**Chosen for this example**

- The processor with 16 cores, 2.6 GHz as its base, 3.4 with all cores in turbo and 4.0 with a few. The answer that takes 13,600 turns of the clock, and the pause of 0.8 microseconds when the clock changes. The two customers on the use-case page. Dell gives no figure for how much more even the answers become.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The clock alone doesn't make an answer late: at 3.4 GHz every answer is as slow as the slowest of the uneven ones. What makes some later still is the pause while the clock changes. Dell says that there is some, and not how long. The twin draws it as 0.8 microseconds and says that this is drawn.
- The spec says that Dell doesn't recommend it for throughput. The tuning guide also turns it on for AI work, so the twin names that beside low latency.
- The licence is needed only for the one, two or three further steps and not for the setting itself.
- A sixth step was added: one long calculation on one core, which takes 71 minutes in place of 60. That is who pays for the evenness.
- The newest servers: the licence article lists the R670 and R770. Whether each of today's processors offers all three steps wasn't found.
- Open: whether the setting holds the speed on a hot day. Dell says that it helps to, and that turbo depends on power and temperature. The twin says that heat can still break the row.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- forty steps on every step
- the numbers of the story
- held the clock is the same for any number of busy cores
- free it falls from the top to the all core speed
- with turbo off the setting changes nothing
- the best answers go and so do the late ones
- turbo off is even and slower than holding
- what a lone calculation pays

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
