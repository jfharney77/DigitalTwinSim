# DellUplinkFailureDetection

A twin of PowerSwitch Uplink Failure Detection. Its one idea: **A switch that puts out forty good lights when its own way up is dead, so that the servers take their other cable: it helps only if the other switch still has a way out.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellUplinkFailureDetection.md`](../product_specs/DellUplinkFailureDetection.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellUplinkFailureDetection        # backend :8378, frontend :5551
```

Trace endpoint: `GET /api/honest` (7 steps, the last 5 of them the act, `honest`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `forty-lights-out-on-purpose` (`#tour/forty-lights-out-on-purpose`); the beat before it, `a-room-with-no-exit`, carries the question.

## The act

What the servers' traffic comes to, in servers. The rows add to the last column on every step.

| Step | Label | Reach the rest of the network | Send into a dead end | See no light at all | Servers in the row |
|---|---|---|---|---|---|
| 2 | Both switches have a way up | 40 | 0 | 0 | 40 |
| 3 | The left one loses both ways up | 20 | 20 | 0 | 40 |
| 4 | The same cut, and the lights go out | 40 | 0 | 0 | 40 |
| 5 | The right one loses its ways up as well | 0 | 0 | 40 | 40 |
| 6 | The left way up is back | 40 | 0 | 0 | 40 |

Under the map the reader sets "Ways up that are cut" (5 choices) and "Uplink failure detection" (2 choices) and "Cables to each server" (2 choices). The page looks up one of 20 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Dell Technologies recommends enabling UFD, which detects the loss of upstream connectivity." UFD is short for Uplink Failure Detection. [Dell, leaf and spine deployment and best practices with OS10, published 20 October 2026](https://www.dell.com/en-us/infohub/articles/dell-networking-layer-3-leaf-spine-deployment-and-best-practices-with-os10-release-10-5-3-0-44), read 2026-12-30.
- Without it, "by default the attached hosts continue to send traffic to that leaf without a direct path to the destination". A leaf is a switch that servers plug into. [Dell, leaf and spine deployment and best practices with OS10, published 20 October 2026](https://www.dell.com/en-us/infohub/articles/dell-networking-layer-3-leaf-spine-deployment-and-best-practices-with-os10-release-10-5-3-0-44), read 2026-12-30.
- Dell's example puts two ways up and the ports to the servers into one group, on each of two switches. [Dell, leaf and spine deployment and best practices with OS10, published 20 October 2026](https://www.dell.com/en-us/infohub/articles/dell-networking-layer-3-leaf-spine-deployment-and-best-practices-with-os10-release-10-5-3-0-44), read 2026-12-30.
- The two switches can also be joined by cables of their own, and traffic can cross there when one loses its ways up. Dell writes that "this is not considered a best practice". [Dell, leaf and spine deployment and best practices with OS10, published 20 October 2026](https://www.dell.com/en-us/infohub/articles/dell-networking-layer-3-leaf-spine-deployment-and-best-practices-with-os10-release-10-5-3-0-44), read 2026-12-30.
- Dell's older switch system had up to 16 such groups, and none existed as delivered. [Dell article HOW10716, uplink failure detection on Force10 switches](https://www.dell.com/support/article/how10716), read 2026-12-30.
- The sheet for Dell's other switch system, Enterprise SONiC, doesn't name this function. [Dell Enterprise SONiC spec sheet, version 4.4.1](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-networking-spec-sheet-sonic.pdf), read 2026-12-30.

**Read elsewhere**

- By default, when all the ways up in a group are down, all the ways down in it are turned off. When only some are down, a set number of ports can be turned off. [Dell OS10 User Guide 10.4.3, page 1071 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=1071), read 2026-12-30.
- "You can configure automatic recovery of downstream ports", so that they come on again when a way up returns. [Dell OS10 User Guide 10.4.3, page 1071 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=1071), read 2026-12-30.
- It also works for two switches that act as a pair, called VLT. There the group holds the links that both switches share. [Dell OS10 User Guide 10.4.3, page 1075 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=1075), read 2026-12-30.
- It is meant to go with servers whose two network ports work as a team. [Dell S4820T configuration guide, page 1017 (copy at manualslib.com)](https://www.manualslib.com/manual/1190661/Dell-S4820t.html?page=1017), read 2026-12-30.
- How a team of two network ports behaves, as Linux does it: "Only one slave in the bond is active. A different slave becomes active if, and only if, the active slave fails." It looks at the state of the link to find out. [Linux kernel documentation, bonding driver](https://docs.kernel.org/networking/bonding.html), read 2026-12-31.

**Worked out from those**

- Without the function, a switch with a dead way up cuts off the 20 servers that use it. With it, 40 working ports are turned off and all 40 servers go by the other switch.

**Chosen for this example**

- Forty servers, half of them sending by each switch, and the two customers. The two switches here have no cable between them.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Each switch has two ways up and not one, as in Dell's own example. That lets the reader see that losing one of the two turns nothing off.
- The sources differ on a partial loss. The twin follows the newer system, OS10, as delivered: nothing is turned off until all the ways up in the group are gone.
- The spec says that without the function the servers could at least still reach each other in the fourth step. With two switches that share no cable that is only true within each switch, so the map shows how many other servers each one can reach: 19 and not 39.
- The spec asks whether a joined pair of switches still needs the function. Dell's article from October 2026 recommends it and calls the cable between the two switches not a best practice for this.
- How long the switch waits before it turns the ports off was not found, so the twin says nothing about a way up that comes and goes.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every server is counted once in every case
- the five steps of the story
- with the function nobody sends into a dead end
- ports go dark only when the last way up is gone
- a server with one cable is never better off with it
- with both cut off the function costs the neighbours

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
