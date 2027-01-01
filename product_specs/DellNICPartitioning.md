# PowerEdge NIC partitioning: shares out what a server sends, and has no say in what it is sent

- **Twin:** [`DellNICPartitioning/`](../DellNICPartitioning/README.md) · **Family:** server · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `NvidiaMIG` cuts a graphics chip into slices, and each slice is closed on every side. `DellPowerEdgeMX7000` hands out identities in a chassis. The spec for `DellIDRACSharedPort` puts two users on one socket. Here one cable becomes four, and the fence stands on one side only.

## The idea

A server needs a network for its disks, one for its guests, one for moving guests from server to server, and one for the people who look after it. That would be four cards and four cables. A card can also pretend. It tells the operating system that it is four cards, and for each of them there is a rule: at least this much, at most that much. So the move of a large guest can't push the disks aside. It works well, and everybody believes that the port has now been divided. But a card can only hold back what it sends itself. What comes in from the other end has already been sent when it gets here. If another server moves a guest to this one, it pushes in with all it has, and the disks wait outside, just as if nobody had ever made a rule. The rule for that would have to stand at the other end of the cable, in the switch, and that is somebody else's department.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A port is divided into several functions, which Dell calls partitions, and each looks like a card of its own | read from Dell, summarised ([article 000202342](https://www.dell.com/support/kbdoc/en-py/000202342/intel-x710?lang=en)) |
| On the Intel X710 the guaranteed shares must add to 100. With four partitions each can be 1 to 97, and 0 isn't accepted | read in the same article |
| The upper limits needn't add to anything | read in the same article |
| Both settings are for sending | read in the same article |
| On an older Broadcom card Dell's own questions and answers say it plainly: what is received isn't weighed or limited, and the switch at the other end decides | read from Dell, summarised ([57712 FAQ](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Broadcom-57712-k-FAQ.pdf)) |
| On that card the upper limit is 25% for each partition if nothing is set, and a share that nobody uses goes to the others | read in the same paper |
| Two partitions of one port must not be joined into a team. They hang on the same cable, and Dell doesn't support it | read from Dell, summarised ([article 000179202](https://www.dell.com/support/kbdoc/en-id/000179202/what-is-a-common-network-partition-and-teaming-mode-mistake-that-may-result-in-unexpected-network-issues)) |
| A bundle by LACP with the switch isn't possible with partitions | read from Dell, summarised ([article on the MX](https://www.dell.com/en-us/infohub/articles/dell-technologies-poweredge-mx-platform-npar)) |
| Not every card can do it. The Intel XXV710 and the ConnectX-4 Lx can't | read in the same article |
| A port of 10 Gb/s with four partitions. A move takes what it can get, and the three others together want 3 Gb/s | illustrative |

**Added up:** Four guaranteed shares of 25% are 2.5 Gb/s each. The three others want 1 each and are well within that. With an upper limit of 25% the move gets 2.5, and 4.5 of the 10 lie idle. Without it the move gets 7.

## The picture

No address of a picture was seen. Use a drawing of a road with four lanes one way and none the other. Do not copy anything.

## The map

On the left stands a server and on the right a switch, and between them lies one cable, drawn as a road with two sides. **On the side that leads out, white lines are painted: four lanes, and at the head of each a small gate with a number.** Lorries of the move stand at the first gate, and the small vans of the disks drive past them. **On the side that leads in, there is not a single line on the road. The lorries drive three abreast, and the vans stand behind them.** The gates belong to the server. **At the far end, where the lorries come from, there is a place for a gate too, and it is empty. A sign on it says "switch".** Under the road lie two bars, one for out and one for in, both cut into three colours. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `four-lanes`. **Ledger:** the 10 Gb/s of one direction: the move, the three others, unused. The total is 10 on every step.

| Step | What happens | Move / the others / unused (Gb/s) | Direction |
|---|---|---|---|
| 1 | One undivided port, and a guest is moved away | 9 / 1 / 0 | out |
| 2 | Four partitions, each held to 25% | 2.5 / 3 / 4.5 | out |
| 3 | Four partitions with 25% guaranteed and no upper limit | 7 / 3 / 0 | out |
| 4 | The same, and all four want everything | 2.5 / 7.5 / 0 | out |
| 5 | The same settings, and a guest is moved here | 9 / 1 / 0 | in |

Step 5 makes the claim: with every rule in place, it looks like step 1. Step 2 is the cost of a rule that is too strict, for almost half the road is empty while the lorries queue. That the move takes nine tenths when nobody holds it back is an assumption, and it stands for many streams against a few.

## Components, builds and tour

- **Categories:** port, partition, share, upper limit, gate, move, disk traffic, switch.
- **Builds:** Undivided. Held tight. Guaranteed and open at the top. With a gate at the switch as well.
- **Signature step:** `no-gate-on-the-way-in`
- **Question:** The shares are set on both servers. A guest is moved from A to B, and B's disks get slow. Where can that be put right? A: on B's card. B: at the switch, or by a limit on A. C: with a second partition on B. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- The guaranteed shares add to 100, or the build is refused.
- Changing any setting on the card changes nothing on an incoming step.
- When the cable is pulled, all four partitions go down together.

## Open questions

- The sentence on receiving is from a paper on an old card. For the X710 the article speaks only of sending. Nobody has said in what was read that a current card is the same.
- Which cards in today's PowerEdge servers still offer it? The three names above come from an article on the MX chassis.
- A limit on A's sending would protect B. The twin should offer it as the way out, and say that A then needs to know about B.
