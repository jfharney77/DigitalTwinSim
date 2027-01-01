# DellVirtualEdgePlatform1400

A twin of Virtual Edge Platform 1400. Its one idea: **A small box that becomes a router or a firewall by loading a program: a shop changes its trade from afar, and up to sixteen cores have to be enough for all of them together.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellVirtualEdgePlatform1400.md`](../product_specs/DellVirtualEdgePlatform1400.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellVirtualEdgePlatform1400        # backend :8325, frontend :5498
```

Trace endpoint: `GET /api/load` (8 steps, the last 6 of them the act, `load`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `it-came-through-the-cable` (`#tour/it-came-through-the-cable`); the beat before it, `first-program`, carries the question.

## The act

Who sits on the cores, in cores. The rows add to the last column on every step.

| Step | Label | Way to head office | Firewall | Faster line | Free | Cores in the box |
|---|---|---|---|---|---|---|
| 2 | Plugged in, and nothing yet | 0 | 0 | 0 | 16 | 16 |
| 3 | The first program finds head office | 4 | 0 | 0 | 12 | 16 |
| 4 | A firewall arrives through the cable | 4 | 6 | 0 | 6 | 16 |
| 5 | The third program follows | 4 | 6 | 4 | 2 | 16 |
| 6 | An attack, and the firewall takes more | 3 | 10 | 3 | 0 | 16 |
| 7 | The same attack with fixed shares | 4 | 6 | 4 | 2 | 16 |

Under the map the reader sets "The box" (3 choices) and "The firewall wants" (7 choices) and "The cores are shared" (2 choices). The page looks up one of 42 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Four sizes with 4, 4, 8 and 16 cores and 8, 8, 16 and 32 GB of memory. All use Intel Atom C3000 processors. [Dell Virtual Edge Platform 1400 spec sheet, March 2024](https://delltechnologies.com/asset/en-us/products/networking/technical-support/dell-virtual-edge-platform-1400-specsheet.pdf), read 2026-12-30.
- Six sockets of 1 Gb/s and two of 10 Gb/s. The smallest, the VEP1420N, has four of 1 Gb/s and no fan. [Dell Virtual Edge Platform 1400 spec sheet, March 2024](https://delltechnologies.com/asset/en-us/products/networking/technical-support/dell-virtual-edge-platform-1400-specsheet.pdf), read 2026-12-30.
- The largest draws 40 W typically and 50 W at most. The box is 20.8 x 20.0 x 5.2 cm and works in rooms of 0 to 40 °C. [Dell Virtual Edge Platform 1400 spec sheet, March 2024](https://delltechnologies.com/asset/en-us/products/networking/technical-support/dell-virtual-edge-platform-1400-specsheet.pdf), read 2026-12-30.
- Versa's FlexVNF is put on in the factory, and its licence comes from Versa. Adtran's Ensemble Connector and VMware vSphere are tested on it too. KVM and ESXi are supported. [Dell Virtual Edge Platform 1400 spec sheet, March 2024](https://delltechnologies.com/asset/en-us/products/networking/technical-support/dell-virtual-edge-platform-1400-specsheet.pdf), read 2026-12-30.
- Such boxes take on "SD-WAN and Virtual Network Functions such as WAN optimization, load-balancers and firewalls to replace legacy routers", with "access to dozens of third-party VNFs". [Dell EMC VEP solution overview](https://www.delltechnologies.com/asset/da-dk/products/networking/briefs-summaries/dell-emc-vep-solution-overview.pdf), read 2026-12-30.
- "A high-value open compact uCPE optimized to host VNFs." The page gives no price and says to contact sales. It has no notice of an end of sale. [Dell shop, Virtual Edge Platform 1400](https://www.dell.com/en-us/shop/povw/virtual-edge-platform-1400), read 2026-12-30.

**Read elsewhere**

- A program can be given a reserved part of the machine, an upper limit, or a larger share than its neighbours. So both ways of sharing on this page can be set up. [VMware vSphere 7.0, resource management](https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.resmgmt.doc/GUID-14102AB7-2CF9-42E3-9642-3EB6629EF530.html), read 2026-12-30.
- A firewall sold as a program handles more with more cores: 3 Gb/s with 2, 5 with 4, 10 with 8 and 17 with 16. These are Palo Alto Networks' figures for its VM-Series in Amazon's cloud, not on this box. [Palo Alto Networks, VM-Series on AWS, performance and capacity](https://docs.paloaltonetworks.com/vm-series/11-0/vm-series-performance-capacity/vm-series-performance-capacity/vm-series-on-aws-performance-and-capacity), read 2026-12-31.

**Worked out from those**

- 4, 6 and 4 cores are 14 of 16. If the firewall wants 10, the three want 18, which is 2 more than there are. It takes its 10, the other two share 6 and get 3 each, three quarters of what they need.

**Chosen for this example**

- How many cores each program wants, and that the firewall goes first when they are shared by need. The core or so that the sharing program needs for itself is left out.
- That the box replaces three devices. Dell speaks of replacing old routers and gives no number.
- That each of the three programs here does as much less as it has fewer cores.
- The shop, the attack, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step repeats the attack with fixed shares. The spec left open how the cores are shared, and VMware's page says that both ways can be set.
- The first program is started from the box's own disk and not sent, because Dell's sheet says that Versa's is loaded in the factory.
- The spec's question was about the attack, which comes after the signature step. The question here asks what must travel to the shop for a firewall.
- The comparison of 75 with 40 watts was left out, because the 25 watts of an old device were a guess.
- What the box costs with three licences stays open. Dell gives no price for it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- sixteen cores on every step
- nobody gets more than was asked or than there is
- shared by need nothing is free while someone waits
- fixed shares never lose a core to a neighbour
- the others suffer from the firewalls ninth core on
- one trip however many programs
- the seats on the map are the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
