# DellDHCPSnooping

A twin of PowerSwitch DHCP snooping. Its one idea: **A switch that believes an offer of a network address only if it comes through a door marked as trusted: a stranger's box is ignored, and so is the real server if nobody marked its door.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDHCPSnooping.md`](../product_specs/DellDHCPSnooping.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDHCPSnooping        # backend :8407, frontend :5580
```

Trace endpoint: `GET /api/right-door` (7 steps, the last 5 of them the act, `right-door`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `trust-the-door-not-the-voice` (`#tour/trust-the-door-not-the-voice`); the beat before it, `a-quicker-voice`, carries the question.

## The act

The 40 computers, in computers. The rows add to the last column on every step.

| Step | Label | Right address | False address | No address | All computers |
|---|---|---|---|---|---|
| 2 | A normal morning | 40 | 0 | 0 | 40 |
| 3 | Somebody plugs in a box from home | 14 | 26 | 0 | 40 |
| 4 | Answers count only from one port | 40 | 0 | 0 | 40 |
| 5 | The real server moves, and nobody tells the switch | 0 | 0 | 40 | 40 |
| 6 | The new port is marked | 40 | 0 | 0 | 40 |

Under the map the reader sets "DHCP snooping" (2 choices) and "Marked as trusted" (3 choices) and "The box from home is first for" (4 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "The system drops any DHCP-server-to-client messages that it receives on untrusted interfaces." Computers go on untrusted ports and DHCP servers on trusted ones. [Dell, PowerSwitch SONiC: Dynamic Host Configuration Protocol Snooping](https://www.dell.com/support/kbdoc/en-us/000218723/dell-networking-sonic-dynamic-host-configuration-protocol-dhcp-snooping), read 2027-01-01.
- "By default, all ports are untrusted." The port that leads to the real server has to be marked by hand. The function is turned on for the switch and for each virtual network (VLAN). [Dell, PowerSwitch SONiC: Dynamic Host Configuration Protocol Snooping](https://www.dell.com/support/kbdoc/en-us/000218723/dell-networking-sonic-dynamic-host-configuration-protocol-dhcp-snooping), read 2027-01-01.
- It also compares the sender of a request with the address written inside it. That check is on from the start and can be turned off, for example where a router passes requests on. [Dell, PowerSwitch SONiC: Dynamic Host Configuration Protocol Snooping](https://www.dell.com/support/kbdoc/en-us/000218723/dell-networking-sonic-dynamic-host-configuration-protocol-dhcp-snooping), read 2027-01-01.
- The switch keeps a list of which address belongs to which computer on which port. Entries can also be made by hand. [Dell, PowerSwitch SONiC: Dynamic Host Configuration Protocol Snooping](https://www.dell.com/support/kbdoc/en-us/000218723/dell-networking-sonic-dynamic-host-configuration-protocol-dhcp-snooping), read 2027-01-01.
- The owner of a pair of S5232F-ON switches turned the function on, and no computer got an address any more. With it off, all was well. The thread ended without a cause. [Dell community, DHCP Snooping on OS10](https://www.dell.com/community/Networking-General/DHCP-Snooping-on-OS10/td-p/8399499), read 2027-01-01.

**Read elsewhere**

- In Dell's guide for OS10 the same function is off until somebody turns it on. A DHCP server on an untrusted port is called a rogue server, and its packets are dropped. The list holds at most 4,000 entries, and the management network is left out. [OS10 User Guide, Release 10.5.0, page 206, at a manuals site](https://www.manualowl.com/m/Dell/PowerSwitch-S4112F-ON/Manual/591950?page=206), read 2027-01-01.

**Worked out from those**

- Without the function 26 of 40 computers believe the wrong server, 65%. With it those 26 answers are dropped. If the real server moves to an unmarked port, its 40 answers are dropped as well, which makes 66.

**Chosen for this example**

- 40 computers that all ask on the same morning, a small router from home that answers 26 of them and is always the first, and the port numbers 17, 47 and 48. In reality a computer keeps an address for a while, so a mistake like the one in the fourth step would show bit by bit. The two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's question, what was forgotten when nobody gets an address, gives away the step after the signature step and not the signature step itself. The tour asks what the switch can go by instead. The forgotten port is shown in the next step and in the second use case.
- The switch drops answers by their port. Whether it also keeps the requests away from unmarked ports isn't said on the pages read, so the twin lets the box from home hear them and answer.
- The cause of the trouble in the forum was still not found, and the chapter for pairs of switches couldn't be read. The twin shows one switch and names the pair as an open point in the options.
- Whether the list survives a restart of the switch isn't said on the pages read. The twin says nothing about it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every computer is counted once
- with the function on nobody has a false address unless the box is marked
- without any mark nobody gets an address at all
- forgetting the mark is worse than no protection
- the bin holds 26 false answers and then 40 right ones as well
- the mark is on one port only
- marking the wrong port lets the false server in

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
