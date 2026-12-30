# PowerStore 1200T: keeps one volume in two sites at once, and has settled beforehand which site gives way

- **Twin:** [`DellPowerStore1200T/`](../DellPowerStore1200T/README.md) · **Family:** storage · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerStore` starts one appliance with two nodes in step. The spec for `DellPowerEdgeXR4000` puts a third vote in one box with two servers. Here two whole arrays stand in two buildings, and the third vote is in neither.

## The idea

With Metro Volume two PowerStore arrays in two sites hold the same volume. Servers at either site write to it, and a write counts only when both arrays have it. If one building burns, the other has every byte. The hard moment is a smaller one. The line between the sites breaks, and each array sees only silence. Both carrying on would give two different truths. So one side is called preferred when the volume is made. On silence it goes on and the other stops. That is safe, and it has a hole: if it was the preferred side that burned, the other one, with all the data, has stopped as well. A witness at a third place closes the hole.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Both sides are active. A server gets its answer only after the write is on both | read from Dell, summarised ([Metro Volume paper](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-volume-1)) |
| When a side stops answering, the preferred one goes on. On the other, writes are refused and the paths go away. Dell calls it polarization | read from the same paper |
| VMware can start the machines again at the site that goes on | read from the same paper |
| Without a witness, the non-preferred side stays off when the preferred one is lost, until a person promotes it. With one it stays online, as long as the witness is "Engaged" | read in a Dell engineer's blog, summarised ([PowerStoreOS 3.6](https://itzikr.wordpress.com/2023/10/05/dell-powerstore-3-6-is-here-winning-with-the-witness/)) |
| A wrong promotion can give two truths and lose data | read from Dell's paper |
| The 1200T has "Native Metro Volume" with a "3rd-site Witness", two active nodes in 2U and 21 drive slots | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/powerstore-1200t)) |
| How far apart the sites may be | not found. The pages read say "metro distance" and no figure |
| 100 virtual machines, half at each site. 50 km between them | illustrative |

**Added up:** 50 km there and back is 100 km of glass, about half a millisecond, and every write waits for it. That is general physics and not Dell's figure.

## The picture

- **The two roles, and what happens in a failure:** [Dell's page](https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-volume-1), [the drawing](https://i.dell.com/assetlink/img/global/guid-78864479-1fd9-4dc5-873e-ed429570be90-low-v1-dl12zu29-original.png), titled as polarization during a failure.
- **Servers with paths to both sites:** the same page, [the drawing](https://i.dell.com/assetlink/img/global/guid-a0950791-7cf1-4551-a98c-73747d4107f8-low-v1-dl12zu2l-original.png).

The addresses come from Dell's page; the drawings were not looked at. They show a layout and not a machine. Pair the two arrays, the servers and the line between them. Show them live from Dell (skill, step 8). Do not copy them.

## The map

Two buildings, A and B, each with servers and one array. One volume drawn **as a single shape that lies across both**. Between the buildings the line. **A small flag on the preferred array.** Far above, at a third place, **the witness**, with a thin thread to each. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `metro`. **Ledger:** virtual machines: running at A, running at B, stopped. The total is 100 on every step. A is preferred.

| Step | What happens | At A / at B / stopped |
|---|---|---|
| 1 | Both sites work on the same volume | 50 / 50 / 0 |
| 2 | The line between them breaks. A goes on, B gives way, and the 50 machines there lose their disk | 50 / 0 / 50 |
| 3 | VMware starts them again at A | 100 / 0 / 0 |
| 4 | Another day, no witness. Building A loses its power. B hears silence, and gives way as agreed | 0 / 0 / 100 |
| 5 | The same with a witness. It cannot reach A either and tells B to go on. All 100 run there | 0 / 100 / 0 |

Step 4 makes the claim: everything is stopped beside a complete copy of the data, and by the rule that is right. Step 5 is the way out. The cost is on every other day, when each write waits for the other building.

## Components, builds and tour

- **Categories:** the volume on both sides, the preferred role, the witness, servers with paths to one site or both, how far, what VMware does, promotion by hand, coming back, copies that are a little behind.
- **Builds:** A hospital with two buildings and a third small room for the witness. A company whose second site is 800 km away, where every write would wait 8 ms and a copy that lags is the better answer.
- **Signature step:** `who-gives-way`
- **Question:** The preferred site has burned down. The other array has every byte. There is no witness. What do its servers see? A: nothing has changed. B: the volume is offline. C: an older copy. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The two arrays never both accept writes while they cannot hear each other. The test tries every order of failures.
- In step 4 no byte is lost and no machine runs.
- With the witness out of reach the engine behaves as if there were none.

## Open questions

- The largest distance or delay that Dell allows. Find it before the build, because the builds depend on it.
- How long steps 3 and 5 take. No time was found, and the page must not invent one.
- What happens when the witness and the line fail together. By the rule above step 4 applies.
- Any PowerStore can do this. The 1200T is chosen because it is sold today and has no twin.
