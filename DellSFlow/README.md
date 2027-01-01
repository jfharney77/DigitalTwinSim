# DellSFlow

A twin of sFlow on a Dell PowerSwitch. Its one idea: **A switch that shows a counting computer one packet in 32,768: enough to know within half a minute who fills a busy line, and almost never enough to show a visitor who sent only a few.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSFlow.md`](../product_specs/DellSFlow.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSFlow        # backend :8390, frontend :5563
```

Trace endpoint: `GET /api/ask-a-few` (7 steps, the last 5 of them the act, `ask-a-few`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-in-32768-is-enough` (`#tour/one-in-32768-is-enough`); the beat before it, `a-first-guess`, carries the question.

## The act

What can be said about the traffic, in percent. The rows add to the last column on every step.

| Step | Label | Surely backup | Surely something else | Can't be said yet | All the traffic |
|---|---|---|---|---|---|
| 2 | Nobody looks | 0 | 0 | 100 | 100 |
| 3 | 100 samples | 61 | 21 | 18 | 100 |
| 4 | 1,000 samples, and it is good enough | 67.2 | 27.2 | 5.6 | 100 |
| 5 | 10,000 samples | 69.1 | 29.1 | 1.8 | 100 |
| 6 | A stranger sends 20 packets | 69.1 | 29.1 | 1.8 | 100 |

Under the map the reader sets "One packet in" (4 choices) and "Time" (5 choices) and "The line is" (4 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On Dell's switches with SONiC the usual rate follows the port's speed: 1 in 10,000 at 10G and 1 in 100,000 at 100G. "It is recommended not to change the sFlow sampling rate." [Dell support, Dell Networking SONiC sFlow configuration](https://www.dell.com/support/kbdoc/en-us/000218295/dell-networking-sonic-sflow-configuration), read 2026-12-30.

**Read elsewhere**

- OS10, one of the two systems on Dell's switches, takes one packet in 32,768 if nothing is set. It can be set from 4,096 to 65,535. [Dell OS10 User Guide for the S4128F-ON at Manual Owl, page 783](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=783), read 2026-12-30.
- 128 bytes of the packet are sent on if nothing is set, and from 64 to 256 can be chosen. The switch also sends its counters at a steady interval. [Dell OS10 User Guide for the S4128F-ON at Manual Owl, page 782](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=782), read 2026-12-30.
- sFlow is off until it is switched on, for one port or for all. The samples can go to two collecting computers at most. [Dell OS10 User Guide for the S4128F-ON at Manual Owl, page 781](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=781), read 2026-12-30.
- "The accuracy of measurements doesn't depend on the total number of frames". It depends on the number of samples. The packets are picked at random, so that a steady beat in the traffic can't hide. [sFlow.org, Packet sampling basics](https://sflow.org/packetSamplingBasics/), read 2026-12-30.
- The error, 19 times out of 20, is 1.96 times the root of p times 1 minus p, divided by the number of samples, where p is the share. [Emory University, Confidence intervals for proportions](https://math.oxford.emory.edu/site/math117/confidenceIntervalsProportions/), read 2026-12-31.

**Worked out from those**

- 10 Gb/s in packets of 1,000 bytes are 1.25 million packets a second. 1,000 samples at 1 in 32,768 take 32.8 million packets, or 26 seconds. The error is 9.0 points with 100 samples, 2.8 with 1,000 and 0.9 with 10,000.
- 38 samples a second of 128 bytes are about 0.04 Mb/s, before the samples are wrapped for the journey. 20 packets are seen with a chance of about 20 in 32,768, once in 1,638 such nights.

**Chosen for this example**

- The line: 10 Gb/s and full, packets of 1,000 bytes, 70% of them backup, and the stranger with 20 packets. In the panel, fewer than 30 samples count as no answer.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question on the tour asks how close the answer is after half a minute, because the signature stop follows directly after it. The spec's question about a single message is answered on the last stop.
- The spec asked whether it is every 32,768th packet or one at random. sFlow.org says at random; Dell's OS10 guide speaks only of packets skipped. The twin counts with chance and says so.
- The spec gives 20 seconds for the switch's counters. The OS10 page says 30, a display in another OS10 guide says 20, and SONiC uses 20, so no figure is shown.
- The shares are kept to one decimal, so that the three rows add to 100.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all the traffic is the total on every step
- four times the samples halve what cannot be said
- a thousand samples take half a minute
- a visitor is found by their own packets only
- the strangers step changes nothing in the answer
- the dark squares get fewer with every step
- the drawn packets are seven in ten backup
- every packet goes on

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
