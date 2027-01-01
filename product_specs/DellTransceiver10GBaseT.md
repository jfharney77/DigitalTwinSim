# Dell SFP+ 10GBASE-T transceiver: gives a fibre switch a copper socket, with an arm a third as long as a real one

- **Twin:** [`DellTransceiver10GBaseT/`](../DellTransceiver10GBaseT/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellPowerSwitchS4348T`](DellPowerSwitchS4348T.md) is a whole switch with copper sockets and is about the watts at each plug. [`DellTransceiver100GSR12`](DellTransceiver100GSR12.md) saves glass. This one is about metres.

## The idea

A switch for fibre has empty cages, and into each goes a module for whatever is to be connected. Most are for glass. One of them has an ordinary network socket at the front, the kind that is in every wall. With it a server that knows only copper can be connected to a switch that knows only glass, and nobody has to buy a second switch. It looks like the same socket, takes the same cable and lights up the same green. But ten gigabits over copper is hard work, and a module the size of a finger has little power for it. A socket built into a switch reaches 100 metres. This one is made for 30. That is ample for the next rack. For the far end of the hall it is too little, and nothing on the plug tells you so.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A Dell module for SFP+ with 10GBASE-T, for up to 30 m on Cat6a or Cat7 cable, at $1,089 | read from Dell, summarised ([product page 407-BCWZ](https://www.dell.com/en-us/shop/p/APD/407-BCWZ/)). This one is for the older software OS9 |
| A newer one, "Gen3.5", also for up to 30 m | seen as the title of a [Dell shop page](https://dell.com/en-us/shop/dell-networking-transceiver-sfp-10gbase-t-up-to-30-m-gen35/apd/407-bdcy/wifi-and-networking). The page itself showed a general list, so it may be off that shop |
| The number of such modules in a switch "may be limited due to power constraints" | read in Dell's forum, summarised, where Dell's own sheet is quoted ([thread](https://dell.com/community/en/conversations/networking-general/max-sfp-1g-t-on-dell-s4128f-on-switches/667156c21097f472abbe4ee2)). No figure was settled there |
| The S4128F has 28 SFP+ cages and draws 160 W as a rule. Its sister S4128T has 28 copper sockets and draws 250 W | read from Dell, summarised ([spec sheet S4100](https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-networking-s4100-series-spec-sheet.pdf)) |
| A built-in 10GBASE-T socket reaches 100 m on Cat6a | from memory, from the standard |
| What the module draws, in watts | not known. Dell's sheet on transceivers could not be opened |
| 24 servers with copper, 14 of them within 30 m | illustrative |

**Added up:** 14 servers within 30 m and 10 beyond make 24. For 14 modules at the older one's price that is $15,246, for 24 it would be $26,136, and the ten added ones buy nothing that can be relied on.

## The picture

`https://snpi.dell.com/snp/images/products/large/en-us~407-BCWZ/407-BCWZ.jpg`

The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the hall. Show it live from Dell (skill, step 8). Do not copy it.

## The map

One looks down on a hall with racks in rows. In one corner stands the switch with its cages. **Around it is a circle with a radius of 30 metres.** From the switch a cable runs to each of the 24 servers. **Inside the circle the cables are green, and those that leave it change to grey at the edge.** A second circle is drawn thinly around it, with 100 metres, and it takes in the whole hall. **It belongs to a switch with copper sockets of its own, and stands there only for comparison.** At the side, much enlarged, lie the module and a built-in socket. From the front they can't be told apart. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `reach`. **Ledger:** 24 servers with a copper socket: connected safely, connected but too far away, not connected. The total is 24 on every step.

| Step | What happens | Safe / too far / not connected | Modules bought |
|---|---|---|---|
| 1 | The switch has only cages for glass | 0 / 0 / 24 | 0 |
| 2 | 14 modules for the servers close by | 14 / 0 / 10 | 14 |
| 3 | It went well, so ten more are ordered for the far ones | 14 / 10 / 0 | 24 |
| 4 | The ten get cards for glass instead | 24 / 0 / 0 | 24 |
| 5 | In spring a rack with four servers is moved to the other side | 20 / 4 / 0 | 24 |

Step 2 makes the claim: 14 servers are on a switch that has no socket for them. Step 3 is the cost. Every plug fits, and ten of them promise more than they can hold. In step 5 nobody has touched the network, and yet four connections are worse than before.

## Components, builds and tour

- **Categories:** cage, module, cable, length, heat, limit for each switch, software version, card for glass, switch with copper sockets.
- **Builds:** A fibre switch with three old servers beside it. A hall in which half the servers have copper. The S4128T, which has the sockets built in.
- **Signature step:** `thirty-metres-not-a-hundred`
- **Question:** A copper cable of 60 metres ran well on a switch with built-in sockets. Now it goes into this module. What is to be expected? A: the same. B: a connection beyond what the module is made for. C: the plug doesn't fit. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- No server beyond 30 m is ever counted as safe with a module.
- With built-in sockets, all within 100 m are safe.
- Moving a rack can change the count even if nothing was bought or plugged in differently.

## Open questions

- What does happen at 60 metres? It may stay dark, make errors or run at a lower speed. Before a build this needs a source, and until then the page should only say "beyond what it is made for".
- How many modules may be in one switch, and must the cage beside one stay empty? Dell's sheet says that there is a limit. The figure for each switch has to be found.
- Is the newer module still sold, and for which switches? The older one is named only for the S4048.
