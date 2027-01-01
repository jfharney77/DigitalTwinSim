# PowerSwitch S5296F-ON: serves two racks from one box, and so one restart silences both

- **Twin:** [`DellPowerSwitchS5296F/`](../DellPowerSwitchS5296F/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS5448F` shows two switches of which one may always be missing. The spec for `DellPowerSwitchS5248F` counts what a pair costs in speed. This one asks what happens to the neighbour when two racks share a single box.

## The idea

Most switches at the top of a rack have 48 ports, because that is what one rack needs. This one has 96 and is twice as tall. The obvious use is to let it serve the rack next door as well. The cables go over the top, and there is one box to buy, one to name and one to look after. On quiet days nothing speaks against it. But every switch needs a new version of its software some time, and then it is away for a few minutes. With a switch in each rack, that is one rack at a time. With one for both, it is everything at once. There is a second price that is paid every day: all 96 ports share eight fast ones to the outside, so in the worst case three servers want to use the way out that is there for one.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 96 ports for 25 Gb/s and eight for 100 Gb/s, in two rack units | read in a review, summarised ([ServeTheHome, 2021](https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/)) |
| The eight can be split, which makes 128 ports of 25 Gb/s | read in the same review |
| Two power supplies of 1,100 watts, four fan modules that can be changed in use | read in the same review |
| 457 watts typical and 893 at most by Dell's figures. The reviewer measured about 350 with some of the ports in use | read in the review's [last part](https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/4), summarised |
| Dell still lists the model with its series, and gives one packet rate for it and the S5232F-ON together | read from Dell, summarised ([series page](https://www.dell.com/en-uk/shop/povw/networking-s-series-25-100gbe)), in a copy from 2026-12-09. No page of its own was found |
| It is meant for two racks | inferred from the number of ports. Neither page says so |
| 20 servers in each rack with two cables each | illustrative |
| A restart takes some minutes | from memory, and it depends on the software |

**Added up:** 96 times 25 are 2,400 Gb/s, and eight times 100 are 800, which is three to one. Forty servers with two cables take 80 ports and leave 16. They could ask for 2,000 Gb/s, which is two and a half times what can leave. Two switches with 48 ports and 800 Gb/s each would come to 1.25 to one with the same servers.

## The picture

Dell's series page names a picture at `https://i.dell.com/is/image/DellContent//content/dam/images/products/networking/s-series/s5296f-on/dellemc-s5296f-on-lf-bk.psd?fmt=pjpg&pscan=auto&scl=1&hei=402&wid=1276&qlt=85,0&resmode=sharp2&op_usm=1.75,0.3,2,0&size=1276,402`. The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the two racks. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two racks side by side, each with 20 servers. **At the top of the left one sits the switch, and from it a bundle of 40 cables goes down and another goes over the wall into the right rack.** In the right rack the place at the top is empty and is drawn with a dotted line. **On the front of the switch are 96 small lamps, the left half in the colour of one rack and the right half in the colour of the other.** Eight larger lamps lead to the outside, and a gauge shows how much is wanted and how much fits. **In front of the switch hangs a small sign that says "restart".** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `share`. **Ledger:** the 96 ports: working for the left rack, working for the right, silent. The total is 96 on every step.

| Step | What happens | Left / right / silent | Servers that can be reached |
|---|---|---|---|
| 1 | The left rack is connected | 40 / 0 / 56 | 20 |
| 2 | The right rack follows, with cables over the top | 40 / 40 / 16 | 40 |
| 3 | All servers send at once. Of 2,000 Gb/s only 800 get out | 40 / 40 / 16 | 40 |
| 4 | New software needs a restart, and nobody has anywhere else to go | 0 / 0 / 96 | 0 |
| 5 | A second switch is bought, and each server moves one of its cables to it | 20 / 20 / 56 | 40 |

Step 2 makes the claim: one box does the work of two. Step 4 is the cost. The right rack goes dark because of something that was done in the left one. After step 5 the next restart stops nobody, and there are two boxes again after all. But now each of them stands for the other, and before that they would only have stood next to each other.

## Components, builds and tour

- **Categories:** switch, 25 Gb/s ports, 100 Gb/s ports, cables, optics, power supplies, fans, racks, servers, software version.
- **Builds:** One switch for two racks. Two of them as a pair across both racks. One with 48 ports in each rack, each on its own.
- **Signature step:** `the-neighbour-goes-dark-too`
- **Question:** One switch serves two racks, and it restarts. How many racks lose their network? A: none. B: the one it stands in. C: both. Answer: C.

## Tests that only this twin has

- The three figures add to 96 on every step.
- With one switch, a restart always brings the number of servers to nought.
- With a pair, and one cable from each server to each switch, a restart never does.
- What leaves the box is never more than 800 Gb/s.

## Open questions

- Is it still sold as new? Only the series page shows it. The improvement catalog had looked at the model and passed it over, because Dell gives so few figures.
- Which packet rate is right? Dell's pages seem to give different ones, and the twin shows none.
- How long may a copper cable be from one rack to the next? With longer ways, optics are needed, and they cost more and draw power.
