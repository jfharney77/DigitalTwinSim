# DellSwitchMTU

A twin of PowerSwitch MTU. Its one idea: **Two switches between a server and its storage, replaced and never set for large packets: the ping comes back, the disk is visible, and every file vanishes, because all that was tested is small.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSwitchMTU.md`](../product_specs/DellSwitchMTU.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSwitchMTU        # backend :8417, frontend :5590
```

Trace endpoint: `GET /api/low-bridge` (8 steps, the last 6 of them the act, `low-bridge`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-ping-works-and-the-file-does-not` (`#tour/the-ping-works-and-the-file-does-not`); the beat before it, `one-forgotten`, carries the question.

## The act

The file of 1,000 MB, in MB. The rows add to the last column on every step.

| Step | Label | Arrived in large packets | Arrived in small packets | Vanished | What was sent |
|---|---|---|---|---|---|
| 2 | Both bridges are high enough | 1,000 | 0 | 0 | 1,000 |
| 3 | One switch is replaced, and nobody sets it | 500 | 0 | 500 | 1,000 |
| 4 | The ping works, and the file does not | 0 | 0 | 1,000 | 1,000 |
| 5 | A ping as large as the file's packets | 0 | 0 | 1,000 | 1,000 |
| 6 | The server makes itself small | 0 | 1,000 | 0 | 1,000 |
| 7 | Every place is set, and then the server | 1,000 | 0 | 0 | 1,000 |

Under the map the reader sets "The server's packets" (3 choices) and "Switch 1 lets through" (3 choices) and "Switch 2 lets through" (3 choices). The page looks up one of 27 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "The default MTU value is 9216 bytes starting from Release 10.5.4.4. Previously, it was 1532 bytes." MTU, short for maximum transmission unit, is the largest packet that a port lets through. [Dell article 000228459, OS10: introduction to MTU configuration](https://www.dell.com/support/kbdoc/en-au/000228459/os10-mtu), read 2027-01-01.
- After an update to that release, ports that nobody ever set take the new figure. The article was last changed on November 7, 2025. [Dell article 000228459, OS10: introduction to MTU configuration](https://www.dell.com/support/kbdoc/en-au/000228459/os10-mtu), read 2027-01-01.
- "If the MTU is set too low, larger packets are dropped". Cutting them into pieces "is not supported on most Dell Power Switches". The S4200-ON and the S5148-ON are named as exceptions. [Dell article 000228459, OS10: introduction to MTU configuration](https://www.dell.com/support/kbdoc/en-au/000228459/os10-mtu), read 2027-01-01.
- A VLAN, which is a network inside the network, takes the smallest figure set on it or on any of its ports. [Dell article 000228459, OS10: introduction to MTU configuration](https://www.dell.com/support/kbdoc/en-au/000228459/os10-mtu), read 2027-01-01.
- PowerStore, one of Dell's storage boxes, tests its own networks with two pings. When the small one comes back and the one of full size doesn't, it raises an alert. Dell says that usually a switch port on the way is set too low. [Dell article 000124926, PowerStore alerts on network MTU](https://dell.com/support/kbdoc/000124926), read 2027-01-01.
- On a PowerVault ME5 a ping of 8,972 bytes that must not be cut comes back, and one of 8,973 doesn't. A customer measured it. [Dell Community, PowerVault, ping testing jumbo frames](https://www.dell.com/community/en/conversations/powervault/ping-testing-jumbo-frames-not-behaving-as-expected/6b045e43328d50c45ea91b4c), read 2027-01-01.
- Some older switches of another Dell family have a counter for it, "Received packets dropped > MTU". It was seen on an N4032F and an N2048. On OS10, Dell's sample of an interface's counters has a line called giants, and the article doesn't say what it counts. [Dell Community, networking, packets dropped above MTU](https://www.dell.com/community/en/conversations/networking-general/packets-dropped-mtu/647f46b1f4ccf8a8deed560f), read 2027-01-01.

**Read elsewhere**

- The same trouble is known from networks at large. Small packets get through, so "pings and some interactive TCP connections to the destination host work", and the first large packet makes the connection hang. [RFC 2923, TCP problems with path MTU discovery](https://datatracker.ietf.org/doc/rfc2923/), read 2027-01-01.
- A packet of a file carries its own size minus 40 bytes, for two heads of 20 bytes each. [RFC 879, the TCP maximum segment size](https://www.rfc-editor.org/rfc/rfc879), read 2027-01-01.

**Worked out from those**

- 1,000 MB are 111,608 packets of 9,000 bytes, with 8,960 bytes of the file in each, or 684,932 packets of 1,500 with 1,460 in each. That is 6.1 times as many. A ping has 28 bytes of heads, so 9,000 less 28 are 8,972.

**Chosen for this example**

- A file of 1,000 MB, half of it over each of two switches, both on a release before 10.5.4.4 where the largest packet is 1,532 unless somebody sets it. A small ping of 60 bytes. Only the first attempt is shown. In life the server sends the lost packets again, and they are lost again. That finding the box, signing in and listing a disk are small packets is taken from that, and no page says it for storage in particular. The two customers are made up too.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step with the large ping was added after the signature step, because it is the answer to the question and the only test in the story that finds the fault.
- The spec asked whether a switch counts what it drops. A forum thread shows such a counter on two older switches of the N family. For OS10 Dell's article only shows a line called giants in a sample and doesn't explain it, so the twin says no more than that.
- That a switch sends no message back when it drops a packet isn't said in so many words on Dell's pages. They say that larger packets are dropped and that most of these switches can't cut them. PowerStore has to compare two pings to find out, which fits. The twin says that the server isn't told.
- The sizes of the heads, which the spec had from memory, are now read in RFC 879 or worked out from the measured 8,972.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the file is the total on every step
- the small ping comes back on every step
- the figures of the story
- a way is as high as its lowest place
- no packet is ever cut
- the large ping is exactly as large as a packet of the file
- small packets take six times as many

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
