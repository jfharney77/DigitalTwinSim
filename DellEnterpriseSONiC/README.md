# DellEnterpriseSONiC

A twin of Enterprise SONiC Distribution by Dell. Its one idea: **Switch software made of ten separate parts around one small database: seven can be restarted while the chip forwards from the table it has, and three stop the traffic because the table is written anew.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellEnterpriseSONiC.md`](../product_specs/DellEnterpriseSONiC.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellEnterpriseSONiC        # backend :8252, frontend :5425
```

Trace endpoint: `GET /api/parts` (8 steps, the last 6 of them the act, `parts`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-chip-keeps-its-map` (`#tour/the-chip-keeps-its-map`); the beat before it, `a-small-part`, carries the question.

## The act

The parts of the software, in parts. The rows add to the last column on every step.

| Step | Label | Running | Restarting | Parts in Dell's edition |
|---|---|---|---|---|
| 2 | A normal day | 10 | 0 | 10 |
| 3 | The part for fans and heat hangs | 9 | 1 | 10 |
| 4 | The part for routes is replaced | 9 | 1 | 10 |
| 5 | In that minute, a neighbour goes away | 9 | 1 | 10 |
| 6 | The part that gives the chip its orders | 8 | 2 | 10 |
| 7 | The whole switch, the fast way | 0 | 10 | 10 |

Under the map the reader sets "What restarts" (9 choices) and "The neighbours" (2 choices) and "In that minute" (2 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell's edition has nine containers, DHCP-relay, Pmon, Snmp, Lldp, Bgp, Teamd, Database, Swss and Syncd, which use the Redis database to work with each other. Its management framework runs in a container of its own. [Dell InfoHub, Enterprise SONiC Distribution by Dell Technologies, Lifecycle Management](https://www.dell.com/en-us/infohub/articles/enterprise-sonic-distribution-by-dell-technologies-lifecycle-management), read 2026-12-30.
- SONiC is "an open source network operating system built on Debian Linux around a containerized architecture". Dell sells it in three bundles, Enterprise, Cloud and Edge, for PowerSwitch models of the Z, S, N and E series. [Dell spec sheet, Enterprise SONiC Distribution 4.2](https://www.delltechnologies.com/asset/en-rs/products/networking/technical-support/dell-networking-spec-sheet-sonic.pdf), read 2026-12-30.

**Read elsewhere**

- What each container does, the database's tables, and the way of a route: from bgp into the database, from there to swss, back into the database, to syncd and into the chip. [SONiC project, Architecture](https://raw.githubusercontent.com/wiki/sonic-net/SONiC/Architecture.md), read 2026-12-30.
- "Restarting bgp regenerates FRR from ConfigDB without affecting routing on the ASIC." "The database and syncd containers are exceptions — restarting them triggers full ASIC reprogramming." [GSI, an administrator's notes on SONiC](https://web-docs.gsi.de/~vpenso/notes/posts/network/sonic/overview.html), read 2026-12-30.
- Restarting swss restarts syncd too, and syncd then sets the chip up anew. A part of swss needs syncd before it can start. [SONiC project, Technical FAQ](https://github.com/Azure/SONiC/wiki/technical_faq), read 2026-12-30.
- A fast restart of the whole switch stops the traffic for about 25 to 30 seconds, a warm one does not, and a cold one stops it until everything runs again. Dell's edition checks a new version against a list before it allows a warm or a fast one. [GSI, an administrator's notes on SONiC](https://web-docs.gsi.de/~vpenso/notes/posts/network/sonic/overview.html), read 2026-12-30.
- One faulty container can be replaced by a corrected one "without data plane downtime", says Microsoft, which wrote SONiC. [Microsoft Azure blog, SONiC, 2017](https://azure.microsoft.com/en-gb/blog/sonic-the-networking-switch-software-that-powers-the-microsoft-global-cloud/), read 2026-12-30.
- Graceful restart, RFC 4724: a neighbour keeps the routes of a restarting switch if that switch had announced the ability to it before. Otherwise it deletes them when the connection breaks. [RFC 4724, Graceful Restart Mechanism for BGP](https://rfc-editor.org/rfc/rfc4724), read 2026-12-31.
- A cable from which no LACP message comes for 90 seconds is taken out of its bundle, or after 3 seconds with the short setting. The page is about SonicWall's switches. Teamd sends those messages in SONiC, so a neighbour may act like this while it is away. [SonicWall, switch guide, LACP timeout](https://www.sonicwall.com/support/technical-documentation/docs/switch-admin_guide/Content/Switch_System_Management/switch-system-management-lacp-timeout.htm), read 2026-12-31.

**Worked out from those**

- 10 parts. Database, syncd and swss stop the traffic when they restart. 10 - 3 = 7 can go one at a time.

**Chosen for this example**

- The table with 40 known places, ten of them behind each of four neighbours. The neighbours have agreed to wait.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec counted nine parts. A Dell page lists those nine and says that its management framework runs in a tenth container, so the ledger adds to ten.
- The spec had two parts with everything leaning on them. The project's own FAQ says that restarting swss restarts syncd as well, so there are three, and step 6 of the trace shows two parts away and not one.
- The price of step 3, an old map in the chip, has a step of its own: a neighbour goes away in the same minute.
- Left open: Dell's own word on which parts may be restarted in service was not found. The twin follows the notes of the project and of one administrator, and says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the parts add to ten on every step
- the counts of the story
- seven parts can go alone and three cannot
- packets stop only when the table is written anew
- a place that disappears stays in the chip only while bgp is away
- every part speaks only to the database

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
