# DellIDRACSharedPort

A twin of iDRAC shared network port. Its one idea: **A server's repair computer sharing the server's own network socket: it saves a cable on every ordinary day, and on the day the network fails both are out of reach.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIDRACSharedPort.md`](../product_specs/DellIDRACSharedPort.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIDRACSharedPort        # backend :8362, frontend :5535
```

Trace endpoint: `GET /api/door` (7 steps, the last 5 of them the act, `door`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-same-door` (`#tour/the-same-door`); the beat before it, `twenty-cables-less`, carries the question.

## The act

What answers, server by server, in servers. The rows add to the last column on every step.

| Step | Label | Server and iDRAC | Only the iDRAC | Neither | Servers in the rack |
|---|---|---|---|---|---|
| 2 | Every iDRAC has a cable of its own | 20 | 0 | 0 | 20 |
| 3 | All of them share, and 20 cables come out | 20 | 0 | 0 | 20 |
| 4 | Five servers are switched off for the night | 15 | 0 | 5 | 20 |
| 5 | A wrong setting at the switch | 0 | 0 | 20 | 20 |
| 6 | The same mistake, with a second switch | 0 | 20 | 0 | 20 |

Under the map the reader sets "The iDRACs use" (4 choices) and "What happens" (4 choices) and "The switch can go down to 100 Mb/s" (2 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The setting is called NIC Selection. "Dedicated" is the iDRAC's own socket, which "is not shared with the host operating system". LOM1 to LOM4 are the server's own. [Dell support, How to configure iDRAC9 and Lifecycle Controller network settings](https://www.dell.com/support/kbdoc/en-us/000177212/idrac-user-guide), read 2026-12-30.
- On the newest servers with iDRAC10, Dedicated is the default. A shared socket is still there, if one was ordered. If it isn't connected, the iDRAC uses its own. [Dell support, Set up the iDRAC10 IP address and login to iDRAC10](https://www.dell.com/support/kbdoc/en-us/000374138), read 2026-12-30.
- Another of the server's sockets can be named to step in: "If a network fails, the traffic is routed through the failover network." With Dedicated this can't be set. [Dell support, How to configure iDRAC9 and Lifecycle Controller network settings](https://www.dell.com/support/kbdoc/en-us/000177212/idrac-user-guide), read 2026-12-30.
- Stepping in should be tried out. On the XR4510C it once failed until a newer firmware came. [Dell support, XR4510C, iDRAC failed path does not fail over to remaining available LOM ports](https://www.dell.com/support/kbdoc/ro-ro/000208220/dell-apex-cloud-platform-for-microsoft-azure), read 2026-12-30.
- Over a shared socket a server can't reach its own iDRAC if both are in the same VLAN, a VLAN being a separate network on the same cable. The switch sends nothing back out of the socket it came in by. Dell recommends a VLAN for each. [Dell support, host operating system can't reach the iDRAC over a shared LOM](https://www.dell.com/support/kbdoc/en-us/000139059), read 2026-12-30.
- On the C6520 and C6620 a shared socket slows down to 10 or 100 megabits when the server is switched off. If the switch can't go that slow, "the iDRAC drops network connectivity". Dell calls this "Working as Designed" and names the iDRAC's own socket as a way out. [Dell support, PowerEdge C6520 and C6620, iDRAC9 connectivity lost to shared LOM after server powered off](https://www.dell.com/support/kbdoc/en-za/000215514/poweredge-c6520-c6620-&), read 2026-12-30.
- On iDRAC8 and iDRAC9 neither way needs a dearer licence. Dell's table ticks the iDRAC's own socket, the shared one and VLANs from the Basic licence up, except that blade servers have no shared one. [Dell EMC iDRAC8 and iDRAC9 feature comparison](https://dl.dell.com/manuals/common/dell-emc-idrac8-9-feature-comparison.pdf), read 2026-12-30.

**Worked out from those**

- 20 servers with two cables each take 40 ports, and with one cable each 20. That is 20 ports and 20 cables less, and 20 of a switch's 48 ports are nearly half of it.
- With one cable for both, whatever cuts the server off cuts its iDRAC off too. With a cable of its own in the same switch, a fault of the cable no longer does that, but a fault of the switch still does.

**Chosen for this example**

- The rack of 20 servers with one network cable each, the switches with 48 and 24 ports, the five servers off at night, the wrong setting, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec said without a source that the iDRAC's own socket is the usual setting. Dell's page on iDRAC10 says that it is the default, and that sharing is still possible with a socket ordered for it.
- The houses with one or two doors became two rows of squares, servers above and their iDRACs below, so that all twenty can be followed.
- In the first step both cables of a server end in the same switch. The try-it panel shows that this alone doesn't help against a fault of the switch, which the spec left open.
- The tour's question asks about a fault of the switch, not of the cable, so that the next step answers it.
- Whether step in also helps when the server is off, and whether other models than the C6520 and C6620 fall silent at night, wasn't found. The page names only those two.
- Dell's licence table came from a stored copy of 26 December 2026, and covers iDRAC8 and iDRAC9 only.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- there are twenty servers on every step
- the steps say what the spec says
- with one shared socket no fault of cable or switch leaves an idrac
- with a second switch no idrac is ever silenced
- a cable of its own in the same switch is only half a way out
- the servers that answer never depend on the idracs socket
- from its own system a shared idrac needs a vlan
- sharing saves one port a server
- the reader finds a silent rack and a way out

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
