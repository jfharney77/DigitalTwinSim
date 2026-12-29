# DellPowerScaleSmartConnect

A twin of Dell's PowerScale SmartConnect. Its one idea: **One name that sends 600 callers to four storage nodes: with one address a node, a failure puts all 150 callers on one neighbour, and with three addresses a node they go three ways.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleSmartConnect.md`](../product_specs/DellPowerScaleSmartConnect.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleSmartConnect        # backend :8197, frontend :5370
```

Trace endpoint: `GET /api/answer` (7 steps, the last 5 of them the act, `answer`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `three-ways-and-not-one` (`#tour/three-ways-and-not-one`); the beat before it, `three-each`, carries the question.

## The act

Where the callers are, in callers. The rows add to the last column on every step.

| Step | Label | On node 1 | On node 2 | On node 3 | On node 4 | Everyone who asked for the name |
|---|---|---|---|---|---|---|
| 2 | One address for each node | 150 | 150 | 150 | 150 | 600 |
| 3 | All of them to one neighbour | 300 | 150 | 150 | 0 | 600 |
| 4 | Three addresses for each node | 150 | 150 | 150 | 150 | 600 |
| 5 | Three ways and not one | 200 | 200 | 200 | 0 | 600 |
| 6 | Coming home breaks things too | 150 | 150 | 150 | 150 | 600 |

Under the map the reader sets "Addresses for each node" (5 choices) and "When a node fails its addresses" (2 choices) and "Nodes that fail" (2 choices). The page looks up one of 20 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- SmartConnect answers the question for the cluster's name itself and returns the address of one of the nodes. (This page was read in a stored copy from 28 December.) [Dell Info Hub, PowerScale network design considerations](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations), read 2026-12-29.
- Addresses can be fixed or movable. A fixed one stays with its node, and if the node fails its callers have to ask again. A movable one goes to a node that still works. [Dell Info Hub, PowerScale network design considerations](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations), read 2026-12-29.
- Dell's example: four nodes with 150 callers each. With one address to a node, a failure leaves one node with 300 callers and the other two with 150. With three to a node, each of the three that are left has about 200. [Dell Info Hub, PowerScale network design considerations](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations), read 2026-12-29.
- The number in the example is the number of nodes times one less, so 12. Dell says that it illustrates the point and is not a rule for every cluster. [Dell Info Hub, PowerScale network design considerations](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations), read 2026-12-29.
- When an address moves, a Windows file session (SMB) ends and a new one starts. Reading is mostly unharmed, writing can be. Dell's SMB3 Continuous Availability works only with fixed addresses. [Dell Info Hub, PowerScale network design considerations](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations), read 2026-12-29.
- For fixed pools Dell advises that a computer should not keep the answer to a name at all (a time to live of zero). Some programs ask once and keep the address anyway. [Dell Info Hub, PowerScale network design considerations](https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations), read 2026-12-29.
- Four ways to choose a node for the next caller: in turn, by number of connections, by network traffic, by processor use. In turn is the default. It does not move anyone who is already connected. [Dell support article 000008416, SmartConnect connection policies](https://www.dell.com/support/kbdoc/en-lt/000008416/onefs-how-smartconnect-connection-policies-distribute-client-connections?lang=en), read 2026-12-29.
- Whether movable addresses go home is a setting. If it is "manual", they stay where they went until someone gives the command. [Dell support article 000242347, SmartConnect with a manual rebalance policy](https://www.dell.com/support/kbdoc/en-au/000242347/node-aggregate-link-down-with-smart-connect-manual-environment), read 2026-12-29.

**Worked out from those**

- 600 callers over 12 addresses are 50 each. If a node fails, three groups of 50 move, and 150 and 50 make 200. With one address to a node it is 150 and 150, so 300.

**Chosen for this example**

- One caller in ten is writing to a file from Windows, so 15 of the 150 on a node. The callers are taken to be spread perfectly evenly, and the pool is set to send addresses home by itself.
- The three customers on the use-case page. How many seconds pass before an address has moved was not found, so no time is given.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's house with doors is drawn as four nodes, and the numbers of the addresses are written on each. Blocks can't slide across this map, so an address that has moved shows up as a yellow square on its new node.
- The second, smaller house for comparison is left out. The first two steps of the act and the panel under the map do that job.
- The spec did not know whether addresses go home by themselves. A support article of Dell's shows that this is a setting. The last step now says that this pool is set to do it.
- The panel under the map also lets a second node fail and lets the addresses be fixed. In that case a fifth row counts the callers who are left waiting.
- No picture is shown. This is software, and no picture of it was found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for 600 callers
- the steps read as dells example says
- a failure moves addresses and never loses one
- in a fixed pool no address moves
- with three addresses no single failure puts more than 200 on a node
- three is the fewest that splits evenly and five does not
- each move cuts off about 15 windows writers

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
