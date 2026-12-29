# DellPowerSwitchSN5610

A twin of Dell's PowerSwitch SN5610. Its one idea: **A 64-port 800GbE switch with one 160 MB buffer for every port: one jammed port may hold 80 MB of it, twice what a divided buffer could give, and each further port that jams shrinks that share, on the twin's sharing rule.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchSN5610.md`](../product_specs/DellPowerSwitchSN5610.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchSN5610        # backend :8189, frontend :5362
```

Trace endpoint: `GET /api/lend` (7 steps, the last 5 of them the act, `lend`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-tank-for-every-port` (`#tour/one-tank-for-every-port`); the beat before it, `no-jam`, carries the question.

## The act

Who holds the buffer, in MB. The rows add to the last column on every step.

| Step | Label | The first jammed port | Other jammed ports | Free | The whole buffer |
|---|---|---|---|---|---|
| 2 | Nothing is waiting | 0 | 0 | 160 | 160 |
| 3 | One port jams on its own | 80 | 0 | 80 | 160 |
| 4 | Two more ports jam | 40 | 80 | 40 | 160 |
| 5 | Seven ports are jammed | 20 | 120 | 20 | 160 |
| 6 | Six clear, and the loan is back | 80 | 0 | 80 | 160 |

Under the map the reader sets "Ports jammed at once" (8 choices) and "Each may hold" (5 choices) and "Inside the store" (3 choices). The page looks up one of 120 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "A fully shared and monolithic packet buffer across all ports", 160 MB, said of the SN5600, which has the same chip. [NVIDIA Spectrum SN5600 data sheet, on Dell's site](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/nvidia-spectrum-sn5600-datasheet.pdf), read 2026-12-29.
- Sold through Dell's sales desk, with no price shown. [Dell shop, PowerSwitch SN5610](https://www.dell.com/en-us/shop/ipovw/powerswitch-sn5610), read 2026-12-27.

**Read elsewhere**

- 64 cages of 800 Gb/s in 2U, two small 25 Gb/s ports, and a "fully shared 160 megabyte" packet buffer. This is Dell's sheet, read at a reseller. [Dell PowerSwitch SN5610 spec sheet, at a reseller](https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf), read 2026-12-29.
- A queue may grow while it is smaller than a set number, called alpha, times the space still free in the pool. Alpha runs from 1/128 to 64, and that older system set most ports to 8. [NVIDIA Onyx user manual, Shared Buffers](https://networking-docs.nvidia.com/onyxum/3103100/shared-buffers), read 2026-12-29.
- Dell's own network software has the same kind of setting for a buffer, a "dynamic threshold" from -6 to 3. The page does not say what is set at the factory. [Dell Enterprise SONiC modules for Ansible, QoS buffers](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/enterprise_sonic/sonic_qos_buffer_module.html), read 2026-12-29.
- NVIDIA's network software gives all of the buffer to one pool by default. It can also mark data early by how much of the shared buffer is in use. [NVIDIA Cumulus Linux 5.19, Quality of Service](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Layer-1-and-Switch-Ports/Quality-of-Service/), read 2026-12-29.
- At most 256 ports: a cage splits in two or in four. [NVIDIA SN5000 hardware manual, Introduction](https://networking-docs.nvidia.com/sn5000hw/introduction), read 2026-12-27.
- Four power supplies, of which two may fail, five fans, of which one may, and 200 to 240 V only. [Dell PowerSwitch SN5610 spec sheet, at a reseller](https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf), read 2026-12-29.
- 900 W typical with copper cables, 2.08 kW with 64 optical modules. NVIDIA allows a room of up to 35 °C; Dell's sheet says 40 °C. [NVIDIA SN5000 hardware manual, Specifications](https://networking-docs.nvidia.com/sn5000hw/specifications), read 2026-12-29.

**Worked out from those**

- With n ports jammed and alpha a, each settles at 160 × a / (1 + n × a) MB. With a wall down the middle, 80 takes the place of 160.
- Two senders at 800 Gb/s into one port of 800 Gb/s leave 800 Gb/s over. That is 100 MB in every millisecond.

**Chosen for this example**

- Alpha of 1 on every port, the whole 160 MB in one pool with nothing set aside, and which ports jam. The switch with a wall is drawn for comparison. It is no product.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- What Dell sets alpha to on this switch, and how much of the 160 MB is set aside before sharing starts, was not found. The twin uses an alpha of 1 and says so. The older system of the same maker used 8 on most ports, so 8 is one of the choices in the panel.
- The spec's data sheet is Dell's but was read on a reseller's site, so its numbers are marked as not read from Dell.
- The panel can also put the other jammed ports on the first port's own side of the wall. There the wall is worse than one pool every time.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the buffer is the total on every step
- the specs numbers
- a port never holds more than alpha times what is free
- the first share never grows when another port jams
- the rule is the one physicsfabric uses
- the wall shields the first port and wins from the fourth jam on
- with the others on its own side the wall never helps

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
