# PowerEdge R450: puts one of its two power supplies to sleep, because one at half load wastes less than two at a quarter

- **Twin:** `DellPowerEdgeR450` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR760Thermal` for the physics of the watts. No built twin follows the loss inside a supply.

## The idea

Two supplies are there so that one can fail. Most of the time neither is busy, and a supply wastes the largest share of its power when it is nearly idle. Dell's hot spare setting lets one supply rest and the other carry the load. The first supply then works at a better point on its curve. If it fails, the resting one wakes.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 1U, two sockets, 3rd-generation Xeon Scalable | from memory |
| Two hot-plug supplies, from 600 W | from memory |
| iDRAC offers a hot spare setting for supplies | from memory |
| Efficiency at 10, 20, 50 and 100% load is published for 80 PLUS classes | from memory |
| How fast the resting supply takes over | to check with Dell before building |

## The picture

Service manual, "Inside the system" and the rear view. The two supplies are the parts to pair. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: drive bay, backplane, fans, shroud, memory, processors, system board, **iDRAC**, riser, OCP card, **PSU 1**, **PSU 2**, BOSS. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `sleep`. **Ledger:** Watts from the wall: what the server uses, lost in supply 1, lost in supply 2. The total is what the meter reads.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Two supplies, a quarter load each | server + loss 1 + loss 2 |
| 2 | One goes to sleep | server + a smaller total loss |
| 3 | A year of it | kWh saved, small and real |
| 4 | The working supply fails | the other wakes; no step has the server at 0 W |
| 5 | Under heavy load both work | the setting makes no difference |

## Components, builds and tour

- **Categories:** power supplies (size and class), power settings, processors, memory, front drives, controller, network, boot, management.
- **Builds:** Two hundred lightly used servers, where a few watts each add up. One busy server, where it does not matter.
- **Signature step:** `one-supply-sleeps`
- **Question:** Both supplies are healthy. Which wastes less at a light load? A: both sharing. B: one doing it all. C: the same. Answer: B.

## Tests that only this twin has

- Wall power equals use plus both losses on every step.
- Loss with one awake is below loss with two at the light load and not at the heavy one.
- The server's own watts never fall to zero during the failure.

## Open questions

- Dell's documentation of the hot spare: thresholds, defaults and hold-up time.
- A measured efficiency curve for one real supply. Use it rather than the class minimum.
