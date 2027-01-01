# PowerSwitch access list: ends with a line that nobody wrote, so forbidding one thing forbids everything

- **Twin:** `DellOS10AccessList` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellFortZero` is built on nobody getting in unless allowed, and says so on the first page. The spec for `DellPortSecurity` lets devices in by their address. This one is about a list that looks as if it only forbade something.

## The idea

A switch is to stop one thing, say the old and unsafe Telnet. So one writes a list with one line: Telnet, no. The list is put on the port, and the network is dead. Not only Telnet. Everything. For every such list has one more line at its end, which isn't shown and which nobody wrote. It says: and all the rest, no. The makers meant well by it. Whoever makes a list of what is allowed doesn't have to think of all that is forbidden. But whoever makes one of what is forbidden has to write at the end that the rest may pass. And there is a second thing. The list is read from the top, and the first line that fits decides. The rest isn't read any more. So the same two lines in another order do the opposite. If "all may pass" stands on top, nothing below it was ever written.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "If the packet does not match any of the filters in the ACL, the packet drops (implicit deny)" | read in a copy of Dell's guide to OS10, summarised ([S4148U-ON guide, 10.4.0](https://www.manualowl.com/m/Dell/S4148U-ON/Manual/664893?page=477)) |
| The filters are worked through in order, and the one that fits decides. The order matters | read in the same guide |
| One can number the lines, or OS10 numbers them in the order in which they are written | read in the same guide |
| A list takes up no room in the hardware until it is put on a port | read in the same guide |
| On Dell's SONiC it is the same. Reading ends at the first match, and Dell advises a line at the end that allows all the rest | read from Dell, summarised ([article 000222478](https://www.dell.com/support/kbdoc/en-us/000222478/dsa-2024-22459)) |
| A customer with two S4128F-ON put such a list on the servers' network, and file shares and sign-in stopped. Dell pointed to the unwritten line, and a permit for everything at the end helped | read in Dell's forum, summarised ([thread of 2020](https://www.dell.com/community/en/conversations/networking-general/dell-s4128f-on-vlan-acl-help/647f8ca8f4ccf8a8decfe687)) |
| 1,000 packets a second, of which 50 are Telnet and 100 go to a server that is to be closed off | illustrative |

**Added up:** Of 1,000 packets 50 are Telnet. With one line, those 50 are stopped by the line, and 950 by the line that isn't there. With a second line, "allow the rest", 950 pass.

## The picture

No address of a picture was seen. Use a drawing of a doorman with a slip of paper. Do not copy anything.

## The map

At a gate stands a doorman with a long slip of paper. **He holds it so that one can see the lines, and at the bottom his thumb covers something.** Guests come in single file, each with a sign on the hat. **He runs a finger down from the top, stops at the first line that fits, and doesn't read on.** A lamp shows at which line the finger stopped. **If it reaches the thumb, the thumb is lifted for a moment, and there stands: all others, no.** To the left goes the way in, to the right the way out, and at the way out two baskets count, one for each sort of refusal. **On the table lie scissors and glue, with which the lines can be put in another order.** The slip lies in a drawer at first. As long as it is there, everyone goes in. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `under-the-thumb`. **Ledger:** 1,000 packets in a second: let through, stopped by a written line, stopped by the unwritten one. The total is 1,000 on every step.

| Step | What happens | Through / by a line / by the unwritten one | Unwanted ones that got through |
|---|---|---|---|
| 1 | No list on the port | 1,000 / 0 / 0 | 50 |
| 2 | A list with one line: Telnet, no | 0 / 50 / 950 | 0 |
| 3 | A second line at the end: all others, yes | 950 / 50 / 0 | 0 |
| 4 | The same two lines the other way round | 1,000 / 0 / 0 | 50 |
| 5 | Step 3, and later a third line is added at the bottom, for the server that is to be closed off | 950 / 50 / 0 | 100 |

Step 2 makes the claim: one line against one twentieth of the traffic, and nothing goes any more. Steps 4 and 5 are the cost of an order that counts. In both the list says the right thing, and the doorman never gets that far. Step 5 is the more dangerous, since nobody calls. Everything works, also what shouldn't.

## Components, builds and tour

- **Categories:** doorman, slip, line, thumb, finger, hat, basket, scissors.
- **Builds:** A list of what is forbidden. A list of what is allowed, where the unwritten line is just right. A list that has grown for ten years.
- **Signature step:** `the-line-nobody-wrote`
- **Question:** An access list holds a single line, and it forbids Telnet. What happens to web pages? A: they pass. B: they are stopped. C: they are only logged. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- Each packet is decided by exactly one line.
- With "all others, yes" at the end, the unwritten line stops nothing.
- Changing the order never changes the number of lines.

## Open questions

- Does OS10 count what falls to the unwritten line, so that one could see it? It would help more than any explanation, and it wasn't read.
- The guide read is for 10.4.0. Dell's article on SONiC is newer and says the same, so a change is unlikely. It should still be checked.
- The forum thread shows that such a list also stops traffic within one network on these switches. That is a second surprise and would need a picture of its own.
