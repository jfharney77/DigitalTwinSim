# PowerSwitch port security: lets each socket know one device, and can't tell that device from another that uses its name

- **Twin:** [`DellPortSecurity/`](../DellPortSecurity/README.md) · **Family:** network · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchE3200` and `DellPowerSwitchN2248PX` are switches for offices, and they ask how much a device draws and not who it is. The spec for `DellStormControl` limits how much a port may say, and this one how many may speak on it.

## The idea

In every office there are more sockets in the walls than people think of. Behind a cupboard, in the meeting room, in the corridor by the lift. Whoever plugs something in is on the network. The simplest guard against it sits in the switch. Each network device has an address of its own, and the switch hears it with the first word. It can note it down and say: on this socket only this one. If a second comes, it isn't heard. On Dell's newer switches the limit is one if nobody sets another. That is stricter than it looks. A telephone on the desk with the computer plugged in behind it makes two. A docking station may make two. So on the first morning it isn't the thieves who are shut out but the people with telephones. When that is put right, the guard is a good one, against everybody who doesn't know how it works. For the address isn't a face. It is a name badge that every device writes for itself.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On Dell's switches with SONiC it is off at first. Once on, one address is allowed on each port, and the limit can be set from 1 to 4,097 | read from Dell, summarised ([article 000218833](https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security)) |
| When the limit is reached, the port learns no more addresses, drops what comes from unknown ones and writes a warning | read in the same article |
| On OS10 one can choose: note it, drop it, let it through without learning, or turn off the port | read in Dell's guide to OS10 at a manuals site, summarised ([page 1191](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=1191)) |
| A learned address that turns up on another guarded port counts as a breach too, if nothing else is set | read in the same guide |
| Learned addresses are forgotten at a restart. With "sticky" they stay, if one saves the settings | read in the same guide |
| A device's address can be changed by its owner in a minute | from memory, widely known |
| 48 ports with 56 rightful devices, eight of them computers behind a telephone, and 4 strangers | illustrative |

**Added up:** 40 ports with one device and 8 with two make 56. With one address a port, 48 get in and 8 don't. With two on those eight ports all 56 do. The four strangers are kept out in both cases.

## The picture

No address of a picture was seen. Use a drawing of a wall socket with a doorman who reads name badges. Do not copy anything.

## The map

Below is a row of 48 sockets, and behind each stands a small doorman with a list. **On most lists there is room for one name.** At one socket a telephone is let in, and behind it a computer holds up its badge. **The doorman shakes his head, because the list is full.** At the end of the row somebody has put a small box on a socket, with four strange devices on it. They stay outside. **On the right a stranger is writing something on an empty badge, and copies it from the badge of a colleague.** The doorman nods. **Above hangs a sheet on which a line is written whenever somebody was refused, and for this one there is no line.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-name-a-socket`. **Ledger:** 60 devices: rightful and in, rightful and shut out, strangers in, strangers shut out. The total is 60 on every step.

| Step | What happens | Rightful in / rightful out / strangers in / strangers out | Addresses the switch knows |
|---|---|---|---|
| 1 | Nobody watches | 56 / 0 / 4 / 0 | 60 |
| 2 | One address on every port | 48 / 8 / 0 / 4 | 48 |
| 3 | Two on the ports with telephones | 56 / 0 / 0 / 4 | 56 |
| 4 | Somebody moves to another desk and takes the computer along | 55 / 1 / 0 / 4 | 56 |
| 5 | That is put right. A stranger takes the place of a computer and uses its address | 55 / 1 / 1 / 3 | 56 |

Step 3 makes the claim: with two small numbers all the strangers are out, and nobody else is. Step 5 is the cost. The list is in perfect order, 56 names, and one of them isn't who it says.

## Components, builds and tour

- **Categories:** port, address, limit, breach, what follows from it, moving, sticky, telephone in between.
- **Builds:** SONiC, where the only answer is not to listen. OS10, where the port can also be turned off. A network that asks for a certificate, for which this is no substitute.
- **Signature step:** `a-badge-is-not-a-face`
- **Question:** Port security is on with one address a port. A telephone is plugged in, and a computer behind it. What happens? A: both work. B: only the one that spoke first. C: neither does. Answer: B.

## Tests that only this twin has

- The four figures add to 60 on every step.
- The number of addresses known on a port is never above its limit.
- Raising a limit never shuts out a rightful device.
- A stranger with a copied address is never written down as a breach, as long as the real one is unplugged.

## Open questions

- What happens on SONiC if somebody moves to another desk? The article read doesn't say. Step 4 follows the guide to OS10.
- How long does a port remember an address after the cable was pulled? In a meeting room everything depends on it.
- One device can use several addresses, for example with virtual machines on it. Then a limit of one shuts out part of a single rightful computer.
