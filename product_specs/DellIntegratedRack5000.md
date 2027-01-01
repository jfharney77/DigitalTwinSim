# Dell Integrated Rack 5000: keeps the width that all your other servers have, and pays for it in height and in waiting for the newest chips

- **Twin:** [`DellIntegratedRack5000/`](../DellIntegratedRack5000/README.md) · **Family:** facility · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIR7000` is the wide rack and shows its cooling water. `DellPowerEdgeXE9685L` is one of the servers that go into this one. `DellPowerRack` follows racks from the factory to the hall. This one asks a question that comes before all that: how wide?

## The idea

Server racks have been 19 inches wide for as long as anybody can remember. Every server, switch and shelf fits every rack. For the big AI machines a wider one has come up, 21 inches. In it the same eight graphics cards lie flatter, because there is more room beside them. A server that is 174 mm high in the old width is 140 in the new one. In a full rack that adds up. So why keep the old one? Because next to the AI servers there are switches, storage and ordinary servers, and they are all 19 inches wide. And because a rack outlives what is in it. In four years the old one takes whatever is bought then. The price is paid twice. Fewer cards fit in, and the newest ones with water cooling come for the wide rack.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The IR5000 is a rack of the ordinary 19 inches, for servers cooled by air or by water | read from Dell, summarised ([brochure](https://www.delltechnologies.com/asset/en-sg/products/servers/briefs-summaries/dell-integrated-rack-scalable-systems-brochure.pdf)) |
| With the XE9680L it is laid out for 64 or 72 graphics cards in 48 or 52 rack units | read from the same brochure |
| XE9680L and XE9685L: eight B200 cards, 4 rack units or 174.3 mm, for the IR5000 | read from Dell, summarised ([overview of AI servers](https://www.delltechnologies.com/asset/en-ie/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf), March 2026) |
| XE9780L: eight B300 cards, 140.5 mm, for the IR7000 | read from the same overview |
| XE9780: eight B300 cards, cooled by air, 10 rack units or 439.5 mm. No rack is named for it | read from the same overview |
| Up to 32 cards with the XE9780 in a rack. Which rack is meant isn't clear from the page | read from the brochure |
| Dell's shop page now speaks of PowerRack and doesn't mention the name IR5000 | read from Dell, summarised ([page on racks](https://www.dell.com/en-us/shop/dell-poweredge-integrated-rack-scalable-systems/sf/integrated-rack-scalable-systems), December 2026) |
| 9 units for switches and cooling | illustrative |

**Added up:** 9 servers x 4 units = 36 units, and 9 x 8 = 72 cards. 48 less 36 leaves 12 for the rest. Per card that is 174.3 / 8 = 21.8 mm of height in the old width and 140.5 / 8 = 17.6 in the new one, or 19% less. With the air-cooled XE9780 four servers take 40 units and bring 32 cards.

## The picture

Dell's page on racks shows [a rack with XE9780 servers](https://i.dell.com/assetlink/img/en/dell-integrated-server-racks-xe9780-still-1930x1016-dl111nco-original.png), seen from the left.

The address comes from Dell's page; the picture was not looked at, and the page doesn't say that it is an IR5000. Pair it with the tall servers of step 4, and say that the rack may be another one. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two racks from the front, drawn to scale, the narrow one large and the wide one pale beside it. **In both lies the same server with eight cards. In the narrow rack the cards are close together and it is tall, and in the wide one they lie apart and it is flat.** Under them in the narrow rack come switches, a storage shelf and an ordinary server. **A hand tries to push that ordinary server into the wide rack, and a gap stays at each side.** At the edge a scale with 48 marks. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fill`. **Ledger:** the 48 rack units: servers with graphics cards, everything else, empty. The total is 48 on every step.

| Step | What happens | AI servers / the rest / empty | Cards |
|---|---|---|---|
| 1 | Nine XE9680L are put in | 36 / 0 / 12 | 72 |
| 2 | Switches and the cooling unit follow | 36 / 9 / 3 | 72 |
| 3 | Another firm needs only four of them, and puts storage and its old servers below | 16 / 30 / 2 | 32 |
| 4 | Somebody wants the newer B300 cards in this width. They come in tall servers with air | 40 / 6 / 2 | 32 |
| 5 | Years later the AI servers have gone, and ordinary ones take their place | 0 / 46 / 2 | 0 |

Step 3 makes the claim: AI and everyday machines in one rack, with nothing left over that doesn't fit. Step 4 is the cost. The same 32 cards need 40 units and not 16. Step 5 is what the old width is kept for.

## Components, builds and tour

- **Categories:** width, rack units, AI servers with water, AI servers with air, switches, cooling unit, storage, old servers, the wide rack.
- **Builds:** A university that adds four AI servers to an existing hall. A cloud firm that fills whole halls with one kind of server and should take the wide rack.
- **Signature step:** `nothing-left-that-does-not-fit`
- **Question:** Eight cards lie in a server 174 mm high. In a wider rack the same number needs 140 mm. What was gained? A: watts. B: height. C: weight. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- The number of cards follows from the servers and from nothing else.
- A server made for the wide rack never appears in the ledger of this one.
- An ordinary 19-inch device always fits if its units are free.

## Open questions

- Is the IR5000 still sold under this name, or has it become a PowerRack? Somebody at Dell has to say.
- How much power can it take? No figure was read, so the twin leaves watts out.
- Will the next cards with water cooling come in 19 inches again? The overview from March shows none.
