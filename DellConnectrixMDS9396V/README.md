# DellConnectrixMDS9396V

A twin of Dell's Connectrix MDS-9396V. Its one idea: **A 96-port Fibre Channel switch divided by number into networks that never meet: production grows by eight ports without a cable moving, a wrong cable becomes a wrong number, and both networks still stop with the one box.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellConnectrixMDS9396V.md`](../product_specs/DellConnectrixMDS9396V.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellConnectrixMDS9396V        # backend :8192, frontend :5365
```

Trace endpoint: `GET /api/divide` (7 steps, the last 5 of them the act, `divide`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-border-is-a-number` (`#tour/the-border-is-a-number`); the beat before it, `divided`, carries the question.

## The act

Which network the ports are in, in ports. The rows add to the last column on every step.

| Step | Label | Production's network | Test network | Parked | Ports on the front |
|---|---|---|---|---|---|
| 2 | One network for all, and a bad night | 80 | 0 | 16 | 96 |
| 3 | The box is divided, and the night repeats | 60 | 20 | 16 | 96 |
| 4 | Production grows by typing | 68 | 20 | 8 | 96 |
| 5 | One wrong number | 69 | 19 | 8 | 96 |
| 6 | The whole box stops | 68 | 20 | 8 | 96 |

Under the map the reader sets "Ports for production" (5 choices) and "Ports for test" (3 choices) and "How they are kept apart" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 48 ports at the start, up to 96 in steps of 16, in two rack units. 420 W idle, 650 W with 96 optical modules at half load. [Dell Connectrix MDS 64G switch spec sheet](https://www.delltechnologies.com/asset/en-id/products/storage/technical-support/h19458-connectrix-mds-64g-switch-spec-sheet.pdf), read 2026-12-29.
- A port changes sides when it is given another number. To take it out, you put it back into number 1, the one every port starts in. [Dell support 000019489, Configuring and managing VSANs](https://www.dell.com/support/kbdoc/000019489/connectrix-cisco-mds-series-configuring-and-managing-vsans), read 2026-12-29.

**Read elsewhere**

- VSANs are "hardware-based isolated environments with a single physical SAN fabric or switch". Crossing from one to another, called IVR, needs a license. [Cisco MDS 9396V data sheet](https://www.cisco.com/c/en/us/products/collateral/storage-networking/mds-9300-series-multilayer-fabric-switches/nb-06-mds-9396v-64-gbps-96-port-fiber-ds-cte-en.html), read 2026-12-29.
- Two power supplies that cover for each other, and one tray of fans. Ports run at 8, 16, 32 or 64 Gb/s. [Cisco MDS 9396V data sheet](https://www.cisco.com/c/en/us/products/collateral/storage-networking/mds-9300-series-multilayer-fabric-switches/nb-06-mds-9396v-64-gbps-96-port-fiber-ds-cte-en.html), read 2026-12-29.
- "Each VSAN runs its own set of fabric services", and a port belongs to a single one. "Events causing traffic disruptions in one VSAN are contained within that VSAN." Up to 256 on a switch. The paper is older than this switch. [Cisco MDS 9000 security white paper](https://www.cisco.com/web/KR/products/pc/snp/iq/pdf/mds_security_whitepaper16.pdf), read 2026-12-29.
- The same paper advises a VSAN of its own for unused ports, with everything in it forbidden. [Cisco MDS 9000 security white paper](https://www.cisco.com/web/KR/products/pc/snp/iq/pdf/mds_security_whitepaper16.pdf), read 2026-12-29.
- A Cisco employee: changing a server's VSAN is "a disruptive process for each path you're acting on". The server has to log in again, as if its cable had been moved to another switch. [Cisco community, Is moving all active ports to another VSAN disruptive](https://community.cisco.com/t5/storage-networking/is-moving-all-active-ports-to-another-vsan-disruptive/m-p/1726696/highlight/true), read 2026-12-29.

**Worked out from those**

- 60 + 20 + 16 = 96. Eight parked ports given to production make 68 + 20 + 8 = 96. Two switches of 48 leave production 12 ports short while 28 stand free in the other box.

**Chosen for this example**

- Which department has how many ports, and which ones. Every port in use on a network is counted as able to feel trouble there. Good rules inside the network make that fewer.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked what a server notices when its port moves. A Cisco employee answered that in Cisco's forum: it loses that path and logs in again. So the eight ports in the act are parked ones with new servers on them, and the slip at the keyboard does hurt the server it hits.
- Whether this model carries as many as 256 VSANs was not settled. Cisco's sheet for it gives no number, and the 256 is from the older paper.
- The twin counts every port in use as able to feel trouble in its network. That is the most it could be, and the page says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every port is in exactly one network on every step
- the specs numbers
- a move changes numbers and no cable
- trouble stays in its network unless the box itself fails
- the departments do not follow the rows
- two boxes of 48 run short past 48

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
