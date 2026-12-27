# PowerEdge XR12: can be ordered with its air going either way, and the heat is the same while the ports swap sides of it

- **Twin:** `DellPowerEdgeXR12` · **Family:** edge · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeXR9700`, which is sealed, and `PhysicsXR` for hot rooms. This one is about direction.

## The idea

Telephone exchanges and vehicle racks do not agree on where the cold air is. The XR12 is a short, tough 2U server that can be built with air entering at the ports or leaving there. Either way the same watts leave the box and the air warms by the same amount. What changes is who breathes first: the network ports and their optics, or the drives.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 2U, one 3rd-generation Xeon Scalable | from memory |
| About 400 mm deep | from memory |
| Works from -5 to 55 degrees C | from memory |
| Airflow in either direction, chosen when ordered | to check with Dell before building |
| NEBS and MIL-STD tested | from memory |

## The picture

Service manual, "Inside the system", for both airflow builds if Dell drew both. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **port side: network, management, power**, processor, memory, risers, **fans**, **drive side**. The parts in bold carry the idea.

## The trace

After the shared PowerEdge start-up, a phase named `direction`. **Ledger:** Air temperature through the box: at the inlet, added by the first half, added by the second half. The outlet is the same both ways.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Cold air at the drives | drives cool, ports warm |
| 2 | The same load, air reversed | same total rise |
| 3 | Who breathes first | optics' temperature in each build |
| 4 | A 55 degree room | margins shrink in both; one is smaller |
| 5 | Two servers in one cabinet, opposite ways | one drinks the other's exhaust |

## Components, builds and tour

- **Categories:** airflow direction, processors, memory, drives, accelerators, network, power, filter, management.
- **Builds:** A telecom hut with cold air at the port side. A command vehicle with it at the other.
- **Signature step:** `air-goes-either-way`
- **Question:** The air is reversed. What happens to the outlet temperature? A: hotter. B: cooler. C: the same. Answer: C.

## Tests that only this twin has

- Inlet plus the two rises equals the outlet, both ways.
- The outlets are equal at equal power and flow.
- The ports' temperature differs by exactly the rise across the box between the two builds.

## Open questions

- Dell's names for the two airflow builds and whether one can be changed in the field.
- Component limits for optics.
