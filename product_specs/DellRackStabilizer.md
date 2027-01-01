# Dell rack stabilizer feet: keep a half-empty rack from falling on the person who pulls out the second server

- **Twin:** `DellRackStabilizer` · **Family:** facility · **Status:** proposed
- **Nearest twin:** `DellPowerRack` arrives finished and is never opened in the trace. The spec for `DellPowerEdge4820Rack` is about 24 centimetres at the door. `DellProMonitorArmMDA20` has the same physics on a desk, with a clamp. This one is about a cabinet that stands by its own weight until the weight comes out to the front.

## The idea

A rack stands. It weighs more than a person can move, and everything in it is heavy as well, so nobody thinks about whether it might fall. What keeps it up is that the weight is behind its front edge. But servers sit on rails, and one can pull them out like drawers. A server that is pulled out hangs in front of the edge and pulls the other way. With one server that doesn't matter, as long as there is enough behind it. With a second one, two things happen at once. There is more in front, and there is less behind, because it is the same server. That is why it goes so quickly from "nothing moves" to "it is coming". Somebody has the first one out to change a part, needs something from the one below, and pulls. So a rack comes with feet that are bolted on at the front and the sides. They look like a trifle that is left in the box. They move the edge over which the rack would fall, and they do nothing else.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The rack comes with feet for the front and the sides. A rack that stands alone needs all of them, before anything is put in | read from Dell, summarised ([rack guide](https://si.cdn.dell.com/sites/doccontent/shared-content/data-sheets/Documents/Rack_Guide_v20.pdf)), in a copy from 2026-12-11 |
| Racks that are joined to each other need only the front one | read in the same guide |
| The 42U rack weighs 135 kg empty and is 1,070 mm deep | read in the same guide |
| "Never pull more than one component out of the rack on its slide assemblies at one time" | quoted from Dell's rack instructions for the PowerEdge 2900, in a copy ([page 9](https://www.manualslib.de/manual/142200/Dell-Poweredge-2900.html?page=9)) |
| An XE9680 weighs up to 107 kg, and Dell says to start at the bottom of the rack, to keep the risk of tipping low | read from Dell, summarised ([article on rack integration](https://www.dell.com/en-us/infohub/articles/poweredge-xe9680-rack-integration)) |
| The middle of the rack and of a server that is in lies 0.5 m behind the front edge. A server that is out hangs 0.4 m in front of it. A front foot moves the edge 0.3 m forward | estimates, for the sum below |
| Two such servers in an otherwise empty rack | illustrative |

**Added up:** holding back: 135 kg x 0.5 m = 68, and 54 for each server that is in. Pulling forward: 43 for each that is out. One out: 68 + 54 - 43 = 78. Both out: 68 - 86 = -18, and it falls. With a foot 0.3 m further forward: 108 - 21 = 87, and it stands. All in kilograms times metres, without the person who leans on it.

## The picture

No address of a picture was seen. Use a drawing of a cabinet with drawers from the side. Do not copy anything.

## The map

A rack from the side, like a tall chest with drawers. **At the bottom in front there is a point, drawn as the tip of a wedge, and the whole rack balances over it.** On the left, behind the point, hangs a scale with the weight of the rack and of what is in it. **On the right, in front of it, hangs a scale with what has been pulled out.** One server slides out, and its weight moves from the left scale to the right one. **A second follows, and the beam tips.** In front of the rack there is a person, drawn as an outline. **On the floor lies a flat foot with four screws, and when it is put on, the wedge moves forward by a hand and a half.** In a box at the back lie the same feet, still wrapped, beside the rack in the next room. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `over-the-front-edge`. **Ledger:** the 214 kg of two servers: behind the front of the rack, hanging in front of it. The total is 214 on every step.

| Step | What happens | Behind / in front | Left over before it tips, in kg x m |
|---|---|---|---|
| 1 | Both servers are in | 214 / 0 | 175 |
| 2 | One is pulled out for a repair | 107 / 107 | 78 |
| 3 | The second is pulled out as well | 0 / 214 | -18 |
| 4 | The same again with the front foot bolted on | 0 / 214 | 87 |
| 5 | The foot is on, and only one is out | 107 / 107 | 183 |

Step 3 makes the claim: the second server takes away as much as the first and there is nothing left to take it from. With both out and no foot the rack comes forward, and somebody is standing there. Step 4 shows what the feet are worth, and it isn't an invitation. The rule of one at a time holds with them as well, because nobody works out the sum beforehand, and a person who leans on the server isn't in it. The cost of the feet is some floor in front of the rack that people trip over, and the half hour that nobody has when the servers arrive.

## Components, builds and tour

- **Categories:** rack, server in, server out, front edge, foot, scale, person, neighbouring rack.
- **Builds:** Empty below, two heavy servers, no feet. The same with feet. Joined to a neighbour. Full of light servers.
- **Signature step:** `the-second-one-tips-it`
- **Question:** In a rack without feet one heavy server is pulled out, and the rack stands. Why may it fall with the second, although that one weighs the same? A: the rails are weaker. B: there is more in front and at the same time less behind. C: it may not. Answer: B.

## Tests that only this twin has

- The two figures add to 214 on every step.
- Each server that is pulled out lowers the reserve by the same amount, about 96 without the foot.
- The foot never changes the ledger, only the reserve.
- The reserve is shown as an estimate, and no step says that a real rack is safe.

## Open questions

- The distances are estimates. Where the weight of an XE9680 lies and how far its rails come out should be looked up, because the sign in step 3 depends on it.
- How far forward does Dell's foot reach? The guide shows it and the summary gave no measure.
- Some racks and rails have a lock that lets only one drawer out at a time. Does Dell offer one? It wasn't found.
- Anyone who builds this twin must write that it explains a rule and doesn't replace the instructions of the rack.
