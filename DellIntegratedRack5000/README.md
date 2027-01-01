# DellIntegratedRack5000

A twin of Dell Integrated Rack 5000. Its one idea: **An AI rack that keeps the usual 19 inches: every switch and ordinary server still fits beside the graphics servers, and the price is height, because the same eight cards stand 174 mm tall instead of 140.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIntegratedRack5000.md`](../product_specs/DellIntegratedRack5000.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIntegratedRack5000        # backend :8310, frontend :5483
```

Trace endpoint: `GET /api/fill` (7 steps, the last 5 of them the act, `fill`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nothing-left-that-does-not-fit` (`#tour/nothing-left-that-does-not-fit`); the beat before it, `the-rest-of-it`, carries the question.

## The act

The 48 units of the rack, in units. The rows add to the last column on every step.

| Step | Label | Graphics servers | Everything else | Empty | Rack units |
|---|---|---|---|---|---|
| 2 | Nine graphics servers go in | 36 | 0 | 12 | 48 |
| 3 | Switches and the cooling unit follow | 36 | 9 | 3 | 48 |
| 4 | AI and everyday machines in one rack | 16 | 30 | 2 | 48 |
| 5 | The newer cards come in tall boxes | 40 | 6 | 2 | 48 |
| 6 | Years later the rack stays | 0 | 46 | 2 | 48 |

Under the map the reader sets "Kind of graphics server" (2 choices) and "How many" (7 choices) and "Units for other machines" (6 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The IR5000 "is a standard 19-inch rack". The IR7000 is 21 inches wide and is made with 44 or 50 units. [Dell Integrated Rack Scalable Systems brochure](https://www.delltechnologies.com/asset/en-sg/products/servers/briefs-summaries/dell-integrated-rack-scalable-systems-brochure.pdf), read 2026-12-30.
- With the XE9680L it is laid out for 64 or 72 graphics cards in 48 or 52 rack units. [Dell Integrated Rack Scalable Systems brochure](https://www.delltechnologies.com/asset/en-sg/products/servers/briefs-summaries/dell-integrated-rack-scalable-systems-brochure.pdf), read 2026-12-30.
- XE9680L and XE9685L: eight B200 cards, cooled by water, 4 rack units or 174.3 mm. They are sold in the IR5000 only. [Dell PowerEdge XE servers, spec sheet, March 2026](https://www.delltechnologies.com/asset/en-ie/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf), read 2026-12-30.
- XE9780L: eight of the newer B300 cards, cooled by water, 3 units of the wide rack or 140.5 mm. It is sold in the IR7000 only. [Dell PowerEdge XE servers, spec sheet, March 2026](https://www.delltechnologies.com/asset/en-ie/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf), read 2026-12-30.
- XE9780: eight B300 cards, cooled by air, 10 rack units or 439.5 mm. No rack is named for it. [Dell PowerEdge XE servers, spec sheet, March 2026](https://www.delltechnologies.com/asset/en-ie/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf), read 2026-12-30.
- Servers in this rack are cooled by air or by water. Dell speaks of up to 96 cards in one rack with water cooling. The XE9685L has AMD processors. [Dell blog, New Servers and Integrated Rack Solutions](https://www.dell.com/en-us/blog/accelerating-ai-innovation-with-new-servers-and-racksolutions), read 2026-12-30.
- Dell's shop page now says PowerRack and doesn't use the name IR5000. It compares racks with nine XE9680L and with two air-cooled servers of 10 units. [Dell's shop page on racks](https://www.dell.com/en-us/shop/dell-poweredge-integrated-rack-scalable-systems/sf/integrated-rack-scalable-systems), read 2026-12-30.
- Up to 32 cards in a rack with the XE9780. The brochure doesn't make clear which rack it means. [Dell Integrated Rack Scalable Systems brochure](https://www.delltechnologies.com/asset/en-sg/products/servers/briefs-summaries/dell-integrated-rack-scalable-systems-brochure.pdf), read 2026-12-29.

**Read elsewhere**

- A unit of the wide kind of rack is 48 mm high, and a traditional one 44.45. Older 19-inch devices go into a 21-inch rack with adapters, which are sold separately. [ATEN, 48OU ORV3 rack](https://www.aten.com/us/en/products/racks/ocp-racks/rc8100/), read 2026-12-31.

**Worked out from those**

- 9 servers x 4 units = 36 units and 72 cards. Twelve such servers would fill all 48 units with 96 cards. 174.3 / 8 = 21.8 mm of height for a card in the usual width and 140.5 / 8 = 17.6 mm in the wide one. That is 19% less there, or 24% more here. Four air-cooled XE9780 take 40 units for 32 cards. In the wide rack 32 cards take 4 x 3 = 12 units.

**Chosen for this example**

- 9 units for switches and the cooling unit, and what the firms put into the rest of their racks.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The wide rack is drawn with 44 of its own units and holds the same 32 cards in the step about the newer ones, so that the price can be seen and not only read.
- The tour's question asks what can go into the units left over. The spec's question, about height, is answered by its own numbers and belongs to an earlier step than the signature.
- An ordinary server isn't refused by the wide rack, as the spec's drawing has it. It needs an adapter there, and the map says so.
- Dell's shop page compares nine water-cooled servers in a rack with two air-cooled ones. So heat and power may stop a rack long before its units are used up. The twin says this and counts units only, because no figure in watts was found for this rack.
- Whether the IR5000 is still sold under that name is open. The March 2026 overview names it and the shop page of December doesn't.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for 48 units
- the counts of the act
- cards follow from the servers
- other machines always fit while units are free
- the same 32 cards cost 40 units 16 or 12
- the flat server never enters this rack
- the three servers are drawn to one scale

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
