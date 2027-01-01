# DellPortSecurity

A twin of PowerSwitch port security. Its one idea: **A switch socket that lets in one device by its address and turns away the next: it stops the box somebody brought from home, and can't tell a stranger who uses the same address.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPortSecurity.md`](../product_specs/DellPortSecurity.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPortSecurity        # backend :8397, frontend :5570
```

Trace endpoint: `GET /api/one-name-a-socket` (8 steps, the last 6 of them the act, `one-name-a-socket`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-badge-is-not-a-face` (`#tour/a-badge-is-not-a-face`); the beat before it, `swapped-desks`, carries the question.

## The act

All devices on the floor, in devices. The rows add to the last column on every step.

| Step | Label | Ours, and in | Ours, and shut out | Strangers who are in | Strangers kept out | Devices in all |
|---|---|---|---|---|---|---|
| 2 | Nobody watches | 56 | 0 | 4 | 0 | 60 |
| 3 | One name for each socket | 48 | 8 | 0 | 4 | 60 |
| 4 | Two names where there is a phone | 56 | 0 | 0 | 4 | 60 |
| 5 | Two colleagues swap desks | 54 | 2 | 0 | 4 | 60 |
| 6 | A stranger says our number | 55 | 1 | 1 | 3 | 60 |
| 7 | Ask for a proof and not for a name | 56 | 0 | 0 | 4 | 60 |

Under the map the reader sets "The rule" (4 choices) and "Sockets with a phone" (4 choices) and "Strangers who copy an address" (4 choices). The page looks up one of 64 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On switches with SONiC port security is "Disabled" until somebody switches it on. Then one address is allowed on each port, and the limit can be set from 1 to 4,097. [Dell article 000218833, SONiC: how to configure port security, changed 27 June 2025](https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security), read 2027-01-01.
- At the limit the port learns no more addresses. "All packets with unknown source addresses on the port are dropped at this stage." The log says "Port Mac Security violation". [Dell article 000218833, SONiC: how to configure port security, changed 27 June 2025](https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security), read 2027-01-01.
- An administrator can make a port forget what it has learned. [Dell article 000218833, SONiC: how to configure port security, changed 27 June 2025](https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security), read 2027-01-01.
- With 802.1X a device may neither send nor receive until it has proved who it is, for example with a user name and password, to a server that the switch asks. Written for OS9, Dell's older switch software. [Dell article 000120215, 802.1X on PowerSwitch with OS9](https://www.dell.com/support/kbdoc/en-us/000120215/how-to-enable-802-1x-authentication-on-dell-networking-force10-switches), read 2027-01-01.

**Read elsewhere**

- On switches with OS10 somebody can choose what follows: drop and write it down, drop in silence, let it through without learning the address, or shut the port. [Dell SmartFabric OS10 User Guide 10.5.1, page 1191 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=1191), read 2027-01-01.
- An address that was learned on one guarded port and turns up on another counts as a violation on OS10 unless something else is set. [Dell SmartFabric OS10 User Guide 10.5.1, page 1191 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=1191), read 2027-01-01.
- On OS10 learned addresses don't grow old by themselves. A restart forgets them, unless the "sticky" setting is on and the configuration has been saved. [Dell SmartFabric OS10 User Guide 10.5.1, page 1191 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=1191), read 2027-01-01.
- An attacker "uses a simple command in the operating system" to change the address of a network card. "The change is usually instantaneous and requires no reboot." The same page calls port security "a common, though weak, physical security measure". [EC-Council, MAC address spoofing](https://www.eccouncil.org/cybersecurity-exchange/ethical-hacking/mac-address-spoofing/), read 2027-01-01.

**Worked out from those**

- 40 sockets with one device and 8 with two make 56 devices. With one name for each socket 48 get in and 8 don't. With two on the eight phone sockets all 56 do.

**Chosen for this example**

- 48 sockets that are all in use, eight phones, four strange devices on a small box, two colleagues who swap desks, one stranger who copies an address, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour's question is about the stranger with the copied address, because it has to stand right before the signature step. The spec's question about the telephone is answered by the step before it.
- In the spec one person moves to another desk. On a floor where every socket is taken that leaves open what happens to the device already there, so here two colleagues swap desks, and both are shut out.
- After the copied address one more step was added: a check that asks for a proof and not for a name. Dell's page on it is about OS9, and the twin says so.
- The four strange devices hang on a small box at a socket whose own computer had already been heard. On an unused socket the first stranger would simply be learned. The options say so.
- What SONiC does when a device moves to another guarded port was not found. The step follows the guide to OS10.
- How long a port remembers an address after the cable is pulled is answered for OS10 only: addresses don't grow old there by default.
- That an address can be changed in a moment was from memory in the spec. A page by the EC-Council now says it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story is the one told
- no list holds more names than it has room for
- a higher limit never shuts out one of ours
- every copied name gets in and pushes out its owner
- the switch notices nothing

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
