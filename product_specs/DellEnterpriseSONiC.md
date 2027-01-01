# Enterprise SONiC Distribution by Dell: restarts one part of a switch while the traffic runs on, except for the two parts everything leans on

- **Twin:** [`DellEnterpriseSONiC/`](../DellEnterpriseSONiC/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchE3200` installs a system like this one on an empty switch and stops when it runs. `DellPowerSwitchS5448F` reloads a whole switch while its neighbour carries on. This twin looks inside one switch that is not reloaded at all.

## The idea

The chip in a switch forwards packets by itself. It has a table and needs nobody. The software beside it learns routes, talks to the neighbours, watches the fans, and writes the results into that table. For a long time this software was one piece, and to mend a small thing in it the whole switch had to start again. SONiC is made of separate parts, each in its own container. They do not speak to each other. They write what they know into a small database and read there what they need. So the part that learns routes can stop, be changed and come back, while the chip goes on with the table it has. Two parts are different. The database is everybody's memory, and one part holds the chip itself.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell's edition is built on Debian Linux "around a containerized architecture" and runs on PowerSwitch models from the N, E, S and Z series | read from Dell, summarised ([spec sheet for 4.2](https://www.delltechnologies.com/asset/en-rs/products/networking/technical-support/dell-networking-spec-sheet-sonic.pdf)) |
| Nine containers: dhcp-relay, pmon, snmp, lldp, bgp, teamd, database, swss and syncd | read in the project's own documentation, summarised ([architecture](https://raw.githubusercontent.com/wiki/sonic-net/SONiC/Architecture.md)). Dell's edition may have more |
| They exchange what they know only through the database | read in an administrator's notes, summarised ([GSI](https://web-docs.gsi.de/~vpenso/notes/posts/network/sonic/overview.html)) |
| Restarting bgp leaves the routes in the chip. Restarting database or syncd writes the chip anew | read in the same notes |
| A "fast" restart of the whole switch stops traffic for about 25 to 30 seconds, and a "warm" one does not | read in the same notes |
| One faulty container can be replaced "without data plane downtime" | read from Microsoft, which wrote SONiC, summarised ([blog of 2017](https://azure.microsoft.com/en-gb/blog/sonic-the-networking-switch-software-that-powers-the-microsoft-global-cloud/)) |
| Dell's own word on which of its parts may be restarted in service | not found. The pages read do not say |

**Added up:** nine parts, two of them with everything leaning on them. That leaves seven.

## The picture

This is software, and its pictures are drawings. The project's documentation has one of the containers around the database, and no address of it was seen. Pair the nine boxes, the database in the middle and the chip below. Show it live (skill, step 8). Do not copy it. A switch from `DellPowerSwitchS5448F` can stand around it.

## The map

A switch cut open into two floors. Below, **the chip with its table and packets that run through without pause**. Above, **eight rooms around a ninth, the database**, with a door from each room to the middle and none between the rooms. One room, syncd, has a stair to the floor below. A room that restarts goes grey. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `parts`. **Ledger:** the nine parts: running, restarting. The total is 9 on every step. Beside it: whether packets go through.

| Step | What happens | Running / restarting | Packets |
|---|---|---|---|
| 1 | A normal day | 9 / 0 | yes |
| 2 | The part that reads fans and temperatures hangs and is restarted | 8 / 1 | yes |
| 3 | The part that learns routes gets a corrected version. The chip keeps the routes it has | 8 / 1 | yes |
| 4 | The part that holds the chip is restarted. The table is written anew | 8 / 1 | no |
| 5 | The whole switch starts again, the fast way | 0 / 9 | no, for 25 to 30 seconds |

Step 3 makes the claim, and step 4 is its limit: the ledger is the same and the packets stop. The cost is hidden in step 3 as well. As long as routes are not learned, the chip follows an old map, and if a neighbour goes away in that minute, packets run into nothing.

## Components, builds and tour

- **Categories:** the nine parts, the database and its five tables, the chip and the layer above it, four ways to restart a switch, editions, which switches it runs on, own containers of the customer.
- **Builds:** A hosting firm with 200 switches, which mends a fault in one part on a Tuesday noon. A shop with two switches, for which a restart at night is easier to explain.
- **Signature step:** `the-chip-keeps-its-map`
- **Question:** The part that learns routes is stopped for a minute. What happens to packets for known places? A: they stop. B: they go on. C: they go to another switch. Answer: B.

## Tests that only this twin has

- The parts add to 9 on every step.
- No part passes anything to another part except through the database.
- Packets stop only when the chip's table is written anew.
- A route that disappears while bgp is stopped stays in the chip, and the engine counts the packets that are lost by it.

## Open questions

- Dell's own list of what may be restarted in service, and its name for it. Without that the page speaks of SONiC in general and says so.
- What the neighbours do while bgp is away. They keep the routes only if both sides have agreed on that before, and the trace assumes it.
- Whether syncd takes other parts down with it. In the public version it probably does, and then step 4 has more than one part restarting.
