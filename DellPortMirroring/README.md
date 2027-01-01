# DellPortMirroring

A twin of PowerSwitch port mirroring. Its one idea: **A switch that sends a copy of one line to a watching computer: a busy line carries traffic both ways, the copy has one way to go, and what doesn't fit is missing from the recording and not from the line.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPortMirroring.md`](../product_specs/DellPortMirroring.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPortMirroring        # backend :8412, frontend :5585
```

Trace endpoint: `GET /api/copy` (7 steps, the last 5 of them the act, `copy`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `two-lanes-up-one-ramp` (`#tour/two-lanes-up-one-ramp`); the beat before it, `half-full`, carries the question.

## The act

What the line can carry both ways, in Gb/s. The rows add to the last column on every step.

| Step | Label | In the copy | Missing from the copy | Not there, or not asked for | Both directions of the line |
|---|---|---|---|---|---|
| 2 | A quiet morning | 6 | 0 | 14 | 20 |
| 3 | Half full, and it just fits | 10 | 0 | 10 | 20 |
| 4 | The busy hour | 10 | 6 | 4 | 20 |
| 5 | Copy only one lane | 8 | 0 | 12 | 20 |
| 6 | A wider way out | 16 | 0 | 4 | 20 |

Under the map the reader sets "Busy in each direction" (6 choices) and "What is copied" (2 choices) and "Port for the copies" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The older OS9 has the same three directions. "There may only be one destination port in a monitoring session", and several sources. [Dell article 000118038, port monitoring on OS9](https://www.dell.com/support/kbdoc/en-in/000118038/dell-networking-powerswitch-os9-poortbewaking-configureren?lang=en), read 2027-01-01.
- On the S4112, S4128 and S4148 models, mirroring on a switch that belongs to a VLT pair can bring the link between the two down, and then traffic is lost. A restart helps for a time, and there is no lasting repair. Dell says to switch mirroring off or to use an S5200. [Dell article 000228204, S4100 with VLT and port mirroring, changed 3 February 2026](https://www.dell.com/support/kbdoc/en-uk/000228204/&), read 2027-01-01.
- On OS10 a bundle of two cables can be copied as one source. In a pair of switches each needs its own session and its own listener, unless the remote kind is used. [Dell community, port mirroring of a port channel on an S4148T](https://www.dell.com/community/en/conversations/networking-general/port-mirroring-of-port-channel-s4148t/6800baf4d6362f7d56aaa421), read 2026-12-30.

**Read elsewhere**

- On OS10, "The switch forwards a copy of incoming and outgoing traffic from one port to another port for further analysis." The direction is set with "both | rx | tx": both, incoming or outgoing. [Dell OS10 User Guide 10.5.1 for the MX9116n, page 555 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=555), read 2027-01-01.
- The port for the copies has to be on the same switch, and nothing else may be set on it. [Dell OS10 User Guide 10.5.1 for the MX9116n, page 555 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=555), read 2027-01-01.
- "Mirrored traffic is not guaranteed. If the MTP is congested, mirrored packets might be discarded." The MTP is the port where the copies leave. "The original packet is still switched." Written about Cumulus Linux, another system for switches. [NVIDIA Cumulus Linux 4.3 guide, SPAN and ERSPAN](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-43/Monitoring-and-Troubleshooting/Network-Troubleshooting/SPAN-and-ERSPAN), read 2027-01-01.
- When a 40G port is copied to a 10G one, "the 10G port drops traffic that exceeds the 10G rate". Another maker's switches. [Extreme Networks SLX-OS guide, Port Mirroring](https://documentation.extremenetworks.com/slxos/SW/20xx/monitoring/GUID-0E72472D-A648-4470-BB57-AC67DC058B81.shtml), read 2027-01-01.
- A line of 100 Mb/s with both directions in use brings 200 to the port that listens, which then drops at least half. Short bursts can be lost even below that. [Cisco community, port span monitor and full duplex, 2002](https://community.cisco.com/t5/other-security-subjects/port-span-monitor-and-full-duplex-issue/td-p/105537), read 2027-01-01.

**Worked out from those**

- Both directions of a 10 Gb/s line make 20 Gb/s. At half load they are 10, and they just fit. With 8 in each direction they are 16, and 6 of the 16 are missing: 37.5% of the copy. A port of 25 Gb/s takes all 20. Four such lines make 80.

**Chosen for this example**

- A line of 10 Gb/s, equally busy in both directions, and an even flow without bursts. With bursts, packets go missing a little before the port is full.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had from memory that OS10 knows the same three directions as OS9. It is now read, in a copy of the OS10 guide.
- What happens to the copies that don't fit is now read in two makers' guides, and that the original is still sent in one. Dell's own pages don't say it, and the facts name whose words they are.
- Whether a PowerSwitch counts the copies it couldn't send was not found, so the twin doesn't say where to look it up.
- The steps for one direction and for the faster port are drawn with the same busy hour, so that only the setting or the port differs.
- The warning about the S4100 models stands in the facts and the options, and isn't a step.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- both directions are the total on every step
- the five hours
- more than a third of the busy hour is missing
- the line itself never loses anything
- nothing is missing up to half load and something is from there on
- one direction never loses anything at the same speed and 25 takes both

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
