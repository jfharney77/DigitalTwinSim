# DellBreakoutCable100To25

A twin of Dell 100GbE to 4x25GbE breakout cable. Its one idea: **A cable that turns one 100G switch port into four 25G links for four servers: each has a port of its own, but one damaged wire means pulling the plug that all four share.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellBreakoutCable100To25.md`](../product_specs/DellBreakoutCable100To25.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellBreakoutCable100To25        # backend :8327, frontend :5500
```

Trace endpoint: `GET /api/plug` (7 steps, the last 5 of them the act, `plug`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-plug-four-servers` (`#tour/one-plug-four-servers`); the beat before it, `one-loose`, carries the question.

## The act

Two possible links for each of four servers, in links. The rows add to the last column on every step.

| Step | Label | First links, working | Second links, working | Broken or pulled | Not cabled | Possible links |
|---|---|---|---|---|---|---|
| 2 | One cable, four servers | 4 | 0 | 0 | 4 | 8 |
| 3 | A thin plug comes loose | 3 | 0 | 1 | 4 | 8 |
| 4 | The whole cable has to come out | 0 | 0 | 4 | 4 | 8 |
| 5 | A new cable, and one to a second switch | 4 | 4 | 0 | 0 | 8 |
| 6 | The first cable comes out again | 0 | 4 | 4 | 0 | 8 |

Under the map the reader sets "What happens" (3 choices) and "A second cable" (3 choices) and "The links to each switch are" (2 choices). The page looks up one of 18 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "100GbE QSFP28 to 4xSFP28 Passive Direct Attach Breakout Cable - 2 Meter", $459.00. QSFP28 is the thick plug, SFP28 the thin ones. [Dell US shop, 470-ABQF, 2 m copper breakout cable](https://www.dell.com/en-us/shop/p/APD/470-ABQF/), read 2026-12-30.
- It is listed for the S5212F-ON, S5224F-ON, S5448F-ON, Z9264F-ON, Z9432F-ON and Z9864F-ON switches, among others. [Dell US shop, 470-ABQF, 2 m copper breakout cable](https://www.dell.com/en-us/shop/p/APD/470-ABQF/), read 2026-12-30.
- With optics built in it is 10 metres long and costs $1,407.60. [Dell US shop, 470-ACIJ, 10 m optical breakout cable](https://www.dell.com/en-us/shop/p/APD/470-ACIJ/), read 2026-12-30.
- The copper cable is also sold with 3 metres. [Dell Ireland shop, 470-ABQB, 3 m copper breakout cable](https://www.dell.com/en-ie/shop/dell-networking-cable-100gbe-qsfp28-to-4xsfp28-passive-direct-attach-breakout-cable-3-meter/apd/470-abqb/wifi-and-networking), read 2026-12-30.
- The switch must be told to split the port, for example as 4x25G. "All breakout interfaces must have the same speed." Each part gets a name of its own, such as Eth1/2/1. [Dell support article 000218535, breakout ports in SONiC](https://www.dell.com/support/kbdoc/en-in/000218535/c&), read 2026-12-30.
- Not every switch can split a port. The article names eight, among them the S5212F-ON, S5224F-ON and S5248F-ON. [Dell support article 000218535, breakout ports in SONiC](https://www.dell.com/support/kbdoc/en-in/000218535/c&), read 2026-12-30.

**Read elsewhere**

- Linux, for one, can join two network sockets into one. In the simplest way one is in use, and the other takes over if it fails. [Linux kernel documentation, bonding driver](https://docs.kernel.org/networking/bonding.html), read 2026-12-31.

**Worked out from those**

- Four times 25 is 100, so no speed is lost or shared. The copper cable comes to $114.75 for each server, the optical one to $351.90.
- The plugs are fixed to the wires at both ends, so one damaged wire means a new cable, and the thick plug has to come out for that: four links. It follows from how the cable is made; no Dell page says it.

**Chosen for this example**

- Four servers, two switches, the damaged wire at server 2, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The servers stand in the middle of the map with a switch on either side, and not below one switch, so that both cables can be followed without crossing.
- The hands over the plugs became a count of servers that are off although nothing was wrong with them.
- The spec's 128 links from a switch with 32 ports were left out. Whether every port of a switch may be split depends on the model and wasn't found on a page.
- A copper cable of 5 metres was left out, because only its title had been seen. The one of 3 metres was read in Dell's Irish shop.
- Whether splitting a port interrupts what runs on it, and whether longer copper needs error correction switched on, stay open. Dell's pages don't say.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- eight possible links on every step
- servers on the network
- a thin plug changes one link and the thick one always four
- three servers are off with nothing wrong
- with two switches no single plug takes a server off
- separate cables lose one link in the same repair
- every working wire has the same speed
- the prices in the prose

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
