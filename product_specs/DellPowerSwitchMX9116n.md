# PowerSwitch MX9116n: is the only switch in a row of ten chassis, because the others hold a part that does not switch

- **Twin:** `DellPowerSwitchMX9116n` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS5448F`: a pair of ordinary switches in every rack. Here most racks have none.

## The idea

A blade chassis normally has its own pair of switches, and ten chassis mean twenty switches to set up. Dell's MX fabric puts the switching engine in one chassis and an expander module in each of the others. The expander has no switching in it. It passes each server's traffic straight to the engine. There is less to configure and no extra hop, and more riding on the engine.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| MX9116n is the switching engine, MX7116n the expander | from memory |
| The expander does no switching and needs no management | from memory |
| Up to ten chassis on one pair of engines | from memory |
| Double-density ports carry eight 25 GbE lanes | from memory |
| Exact limits by server and card type | to check with Dell before building |

## The picture

Dell's MX networking guide and the MX9116n manual: front view with port groups; the expander's front view. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **engine A**, **engine B**, uplink ports, chassis link ports, **expander modules x 18**, sleds. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `row`. **Ledger:** Devices with a configuration: engines. Devices without: expanders. Together they are two for each chassis.

| Step | What happens | Ledger |
|---|---|---|
| 1 | One chassis, two engines | 2 / 0 |
| 2 | A second chassis with expanders | 2 / 2 |
| 3 | Ten chassis | 2 / 18 |
| 4 | One frame's journey | through an expander, one switch, out; not three switches |
| 5 | An engine fails | every chassis loses half its bandwidth at once |

## Components, builds and tour

- **Categories:** engines, expanders, cables, server cards, uplinks, software mode, management.
- **Builds:** Ten chassis run by one small team. Two chassis for two tenants who must not share a switch.
- **Signature step:** `a-switch-that-is-not-there`
- **Question:** Ten chassis, two network modules in each. How many switches are there to configure? A: 20. B: 10. C: 2. Answer: C.

## Tests that only this twin has

- Engines plus expanders is twice the chassis count.
- A frame between chassis crosses exactly one switch.
- Losing one engine halves every chassis's bandwidth and disconnects none.

## Open questions

- Limits when servers have four ports each.
- The failure story when both engines are in different chassis.
