# PowerSwitch S5248F-ON: offers its servers half as much again as it can carry away, and joining it to a partner makes that three to one

- **Twin:** `DellPowerSwitchS5248F` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS5448F`: a pair that hides a reload. This one counts what the pairing costs.

## The idea

The S5248F-ON has 48 ports for servers at 25 Gb/s, which is 1,200 Gb/s. Its larger ports add up to 800 Gb/s. If every server talks at once, a third of it has to wait. That is normal and usually fine. When two of these switches are paired, the two fastest ports are often used to join them, and what is left for the uplink is 400. The ratio doubles.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 48 x 25 GbE, 4 x 100 GbE, 2 x 200 GbE | from memory |
| 1U top-of-rack switch | from memory |
| Runs OS10 or another network OS | from memory |
| The 200 GbE ports are the usual choice for the pair link | to check with Dell before building |

## The picture

Installation guide: front (port side) view and rear view with fans and supplies. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **48 server ports**, **4 x 100 GbE**, **2 x 200 GbE**, switch chip, management port, fans, supplies. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ratio`. **Ledger:** Gb/s of the large ports: uplink, pair link, unused. The total is 800.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Forty-eight servers | 1,200 down |
| 2 | Every large port as uplink | 800 / 0 / 0, 1.5 to 1 |
| 3 | The switch gets a partner | 400 / 400 / 0, 3 to 1 |
| 4 | Everyone talks at once | a third of the traffic gets through |
| 5 | A normal day | the uplinks are not half full |

## Components, builds and tour

- **Categories:** server ports, uplinks, pair link, network OS, cables, airflow direction, power, management.
- **Builds:** A virtualization rack that is rarely busy. A storage rack that is, and needs a switch with more uplink.
- **Signature step:** `three-to-one`
- **Question:** The two 200 GbE ports are used to join a partner. What is the new ratio of server ports to uplinks? A: 1.5 to 1. B: 2 to 1. C: 3 to 1. Answer: C.

## Tests that only this twin has

- Uplink, pair and unused add to 800.
- The ratio is 1,200 over uplink on every step, computed.
- Traffic delivered never exceeds the uplink.

## Open questions

- Dell's design guide on which ports to use for the pair link. If it uses 100 GbE ports the numbers change.
