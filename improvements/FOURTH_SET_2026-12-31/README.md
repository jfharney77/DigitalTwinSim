# Improvements, fourth set: IMP-301 to IMP-1300 (2026-12-31)

1,000 proposals. The 18 P1 items are built (2027-01-01, see [the batch record](../BATCH_2027-01-01.md)); the rest are not. They continue the numbering in [`../README.md`](../README.md). Every one of the 240 runnable twins has at least one item, and 240 items are about the repository as a whole.

P1 18, P2 733, P3 249. 240 are visual and 760 are not. Effort for a person is S (under 2 hours) 265, M (2 to 6 hours) 730, or L (more than 6 hours) 5. P1 means that something is wrong or misleading today, or that the item protects other work.

| File | Items | IDs | P1 | P2 | P3 | Visual |
|---|---|---|---|---|---|---|
| [Servers, racks and accelerators](servers.md) | 183 | 301–483 | 1 | 120 | 62 | 59 |
| [Network, edge and facility](network-edge-facility.md) | 111 | 484–594 | 0 | 74 | 37 | 37 |
| [Storage, protection, management and platforms](storage-protection-platforms.md) | 186 | 595–780 | 0 | 124 | 62 | 62 |
| [Laptops, desktops, monitors and accessories](client-devices.md) | 186 | 781–966 | 0 | 124 | 62 | 62 |
| [Physics apps, GPU and `compose`](physics-gpu-compose.md) | 94 | 967–1060 | 9 | 66 | 19 | 18 |
| [The whole repository](whole-repo.md) | 240 | 1061–1300 | 8 | 225 | 7 | 2 |

## How these were chosen, and what was not checked

- They were written against `main` at `e04e2b1a`, from what each twin serves (steps, readings, scenarios), the limits that its README admits, the tests marked as expected failures, and counts taken over the whole repository.
- The twins were not opened one by one in a browser for this set. Before building a visual item, look at the page first.
- "The twin has no …" comes from that reading. Check it before building, because a panel may already cover part of the idea.
- Where a change needs a published figure, nobody has looked for it yet. If no source is found, the item should say so in the twin, or be dropped.
- Titles were compared by script with IMP-001 to IMP-300 and the DCI, TI and `future_enhancements/` titles. Close matches were read, and the repeats found were replaced. Only titles were compared, so check the nearest older item.

## Build first

The P1 items, all built on 2027-01-01:

- [IMP-403](servers.md): `DellPowerEdgeR7725`: Decide how local the DIMM tier is on two sockets (M)
- [IMP-967](physics-gpu-compose.md): `PhysicsAIFactory`: Stop a GPU peak of 0 W from crashing the power cap (S)
- [IMP-977](physics-gpu-compose.md): `PhysicsClient`: Make the component watts add up on the tick it turns off (S)
- [IMP-978](physics-gpu-compose.md): `PhysicsClient`: Refuse a laptop battery of 0 Wh (S)
- [IMP-982](physics-gpu-compose.md): `PhysicsCompute`: Give the coolant loop one consistent water density (S)
- [IMP-987](physics-gpu-compose.md): `PhysicsData`: Carry the backlog in terabytes (S)
- [IMP-1007](physics-gpu-compose.md): `PhysicsFleet`: Keep availability above zero for a one-site fleet (S)
- [IMP-1008](physics-gpu-compose.md): `PhysicsFleet`: Count one truck roll for one fault (S)
- [IMP-1012](physics-gpu-compose.md): `PhysicsLifecycle`: Do not send more sites dark than are up (M)
- [IMP-1013](physics-gpu-compose.md): `PhysicsLifecycle`: Charge a heatwave's outage day by day (M)
- [IMP-1188](whole-repo.md): Refuse a power supply of 0 W in `DellPowerEdgeR760Thermal` (S)
- [IMP-1189](whole-repo.md): Correct the sentence about the second processor in `DellPowerEdgeR760Thermal` (S)
- [IMP-1208](whole-repo.md): Point the front-page check at `components.json` (S)
- [IMP-1209](whole-repo.md): Open a few apps in a browser on every pull request (M)
- [IMP-1211](whole-repo.md): Open the other 179 apps on Vite 6 once (M)
- [IMP-1267](whole-repo.md): Raise the smallest text on the pages (M)
- [IMP-1290](whole-repo.md): Open the pages behind the 28 newest twins (M)
- [IMP-1291](whole-repo.md): Open the sources marked "not opened" in the physics apps (M)

## Build together

- The shared models (from IMP-1191) come before the twin items that need the same arithmetic. Otherwise it is written several times.
- IMP-1235, IMP-1236 and IMP-1237 move the same pages into `packages/twin-ui`. Do them before visual work on those pages.
- IMP-1239 and IMP-1267 touch most drawings. Do them before the visual items of single twins.
- The labs follow [`docs/LAB_PATTERN.md`](../../docs/LAB_PATTERN.md) and can be built in any order, five or so to a batch.
- Course modules use twins as they are. Build a module after the changes to its twins, because the course tests read their numbers.

## Needs the owner's decision

- IMP-1241 and IMP-1248: removing or moving files.
- IMP-1288: whether to count visits at all.
- IMP-1294: whether to send questions to anyone.
- IMP-1225: US or UK spelling.
- IMP-1300: which proposed products to build.
- The hosting items (IMP-1280 to IMP-1289) matter most once the site is public, which is still open under IMP-278.

## Rules for every item

- Drawn values come from the trace or the anatomy, never from the frontend.
- The normal trace stays byte-identical unless the item says otherwise. A new served field is optional, and its golden digest is accepted with a reason.
- A number is sourced, worked out, or marked as the twin's assumption. None is given from memory.
- Visual work is checked with `scripts/smoke.sh` in light, dark, phone and keyboard runs.
- An item that is built gets a **Status** line under its title.
