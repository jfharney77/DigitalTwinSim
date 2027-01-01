# PowerSwitch DHCP snooping: believes an address only if it comes through the right door, and so can lock out the real office that gives them

- **Twin:** [`DellDHCPSnooping/`](../DellDHCPSnooping/README.md) · **Family:** network · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellPortSignIn` asks who somebody is, and the one for `DellPortSecurity` how many there are. This one lets everybody in and looks at what they say.

## The idea

A computer that joins a network knows nothing. It calls into the room: who can give me an address? Whoever answers first is believed, and that one says as well where the way out is. Normally it is the office in the cellar that answers. Then somebody brings a small router from home, because there are too few sockets, and plugs it in the wrong way round. It gives addresses too. It is nearer, so it is quicker, and half a floor of people have an address with which nothing works. Nobody meant any harm. Somebody who does mean harm would do exactly the same. The switch can't tell a good answer from a bad one, as both look alike. But it knows by which cable they come. So one tells it: answers of this kind may only come from here. Everything else of the sort is thrown away. It is simple and works at once. It also believes the cable more than the office. If the office moves to another socket and nobody tells the switch, then its answers are thrown away too.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Ports are trusted or not. Answers of a DHCP server are let through only from trusted ones, and at the start no port is trusted | read from Dell, summarised ([article 000218723](https://www.dell.com/support/kbdoc/en-us/000218723/dell-networking-sonic-dynamic-host-configuration-protocol-dhcp-snooping)) |
| It is turned on for the whole switch and for each VLAN, and the port of the real server has to be marked by hand | read in the same article |
| It also compares the sender of a request with the address written inside it. That can be turned off, for instance when requests are passed on by a router | read in the same article |
| The switch keeps a list of who has which address, and entries can be made by hand | read in the same article |
| It is there on SONiC and on OS10 | read in the same article, and in [Dell's forum](https://www.dell.com/community/Networking-General/DHCP-Snooping-on-OS10/td-p/8399499) |
| A user with a pair of switches turned it on, and no computer got an address any more. Turned off, all was well. The cause wasn't found in the thread | read in the forum, summarised |
| 40 computers in the morning, and a false answer that is first in 26 cases | illustrative |

**Added up:** Without it, 26 of 40 believe the wrong one, 65%. With it, 26 false answers are thrown away, and all 40 are right. If the real server is moved to another port, its 40 answers are thrown away as well.

## The picture

No address of a picture was seen. Use a drawing of two counters that give out numbers, and a doorman between them. Do not copy anything.

## The map

On the left is a row of new computers, each with an empty card and a question on its lips. **On the right in the cellar is the real office with a pile of numbered cards. On the floor among the computers stands a small box from home with a pile of its own.** All cards run through the switch. **At every port hangs a sieve that catches only cards, and nothing else. At one port there is none. It has a green mark.** The false cards lie in a basket under the sieve. **In a second picture the office has moved to the next port, and there hangs a sieve. Now its own cards lie in the basket.** A list on the wall says who has got which number. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `right-door`. **Ledger:** 40 computers: right address, false address, none. The total is 40 on every step.

| Step | What happens | Right / false / none | Answers thrown away |
|---|---|---|---|
| 1 | A normal morning | 40 / 0 / 0 | 0 |
| 2 | Somebody plugs in a box from home | 14 / 26 / 0 | 0 |
| 3 | The function is on, and the port of the office is marked | 40 / 0 / 0 | 26 |
| 4 | The office moves to another port | 0 / 0 / 40 | 66 |
| 5 | The new port is marked | 40 / 0 / 0 | 26 |

Step 3 makes the claim: the box is still there and still answers, and nobody hears it. Step 4 is the cost. The switch does what it was told and shuts out the one it should protect.

## Components, builds and tour

- **Categories:** request, answer, trusted port, sieve, list of addresses, comparison of senders, pair of switches, false office.
- **Builds:** One switch with the server on it. Two switches, where the cable between them has to be marked as well. A network in which a router passes on the requests.
- **Signature step:** `trust-the-door-not-the-voice`
- **Question:** You turn on DHCP snooping, and nobody gets an address any more. What was forgotten? A: to restart the computers. B: to mark the port of the real server as trusted. C: to buy a licence. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- With the function on, no computer ever has a false address.
- Without any marked port, no computer gets an address at all.
- Other traffic from an unmarked port is never thrown away by it.

## Open questions

- Computers that already have an address keep it until it runs out. So step 4 would show only slowly, over hours or days. The twin should show the next morning.
- What was wrong with the pair of switches in the forum? The guide has a chapter on it that wasn't read. It is probably the most frequent mistake, and it would make a good fault for the twin.
- Does the list survive a restart of the switch? That wasn't read.
