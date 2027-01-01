# Dell cable lock: holds the laptop and falls out of the monitor, because the two slots aren't the same

- **Twin:** [`DellCableLock/`](../DellCableLock/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock` is about what goes through a cable. The spec for `DellChassisIntrusion` notices that somebody has opened a lid. This one is about a cable through which nothing goes, and about a hole 3 mm wide.

## The idea

In the side of a laptop is a small slot for which nobody has a use until somebody has a use for it. A cable with a lock goes into it, the other end round the leg of the desk, and the laptop stays where it is. The slot in the monitor looks the same, and one buys a box of locks for both. Then they don't fit. The monitor has a longer slot, into which a T is pushed and turned. The laptop has a shorter one, cut at an angle, because laptops have become too thin for the T. The one kind won't go in, and the other goes in and comes out again. Whoever forces it has a scratched laptop and still no lock. The only thing on the desk that takes both is the dock, which has two slots side by side, as if somebody there had thought of the poor person who orders the locks. An office can own a lock for each thing on every desk, and a third of the things can be carried off.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The wedge slot is 3/16 by 1/8 inch, about 4.8 by 3.2 mm. The Kensington slot is 1/4 by 1/8 inch, about 6.4 by 3.2 mm | read from Dell, summarised ([article 000179489](https://www.dell.com/support/kbdoc/en-au/000179489/&)) |
| Most laptops of today have the wedge slot, and some older ones the Kensington | read in the same article |
| Monitors have a slot of the Kensington kind. So do most desktops, at the back | read in the same article |
| Many docks have both, for example the WD19 series, WD22TB4, WD25 and SD25 | read in the same article |
| A lock with a T fits only its own slot, and a wedge lock only the wedge. Some locks have heads to change | read in the same article |
| Forcing the wrong one can harm the case and holds nothing | read in the same article |
| Some very thin devices and tablets have no slot, and none can be added | read in the same article |
| An owner of a Latitude 7340 scratched it with the right lock, and it wobbled even with the pieces of packing that came with it | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/latitude/dell-latitude-wedge-shape-security-lock/6655cf76ad28f65cc4f9d56d)) |
| 100 desks, each with a laptop, a monitor and a dock | illustrative |

**Added up:** 100 desks are 300 things. A wedge lock for each holds 200, the laptops and the docks. To hold all 300, 200 wedge locks and 100 of the other kind are needed, so the total is right in both cases and only the mixture is wrong.

## The picture

No address of a picture was seen. Use a drawing of two keyholes and one key. Do not copy anything.

## The map

A desk is seen from the front with a laptop, a dock and a monitor. **At each a slot is shown ten times as large as it is: a short slanting one, a long straight one, and at the dock both side by side.** On the right lie two kinds of lock in a box. **The visitor takes one and pulls it to a slot. If it fits, there is a click, and the cable goes tight round the leg of the desk. If it doesn't, it hangs there for a moment and drops.** With force it leaves a scratch. **At the edge of the picture somebody in a cap waits, and takes whatever isn't held.** Below, a small table counts how many locks have been bought and how many hold something. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-lock-for-all`. **Ledger:** 300 things on 100 desks: held, loose with a lock lying beside it, loose with none. The total is 300 on every step.

| Step | What happens | Held / lock doesn't fit / no lock | Locks bought |
|---|---|---|---|
| 1 | The office is new | 0 / 0 / 300 | 0 |
| 2 | 100 wedge locks for the laptops | 100 / 0 / 200 | 100 |
| 3 | They were good, so 200 more of the same | 200 / 100 / 0 | 300 |
| 4 | 100 of the other kind for the monitors | 300 / 0 / 0 | 400 |
| 5 | 20 laptops are changed for tablets without a slot | 280 / 20 / 0 | 400 |

Step 3 makes the claim: as many locks as things, and a third of them hold nothing. Step 4 is the cost, 400 locks for 300 things and a box of 100 that is of no use to anyone here. Step 5 shows that it doesn't stay settled, for the slot comes with the next device, or doesn't.

## Components, builds and tour

- **Categories:** laptop, monitor, dock, slanting slot, straight slot, lock, cable, desk leg.
- **Builds:** One kind for all. Two kinds, counted properly. Locks with heads to change.
- **Signature step:** `as-many-locks-as-things`
- **Question:** You may put one lock on the desk, and you don't know which kind it is. Which thing do you put it on? A: the laptop. B: the monitor. C: the dock. Answer: C, it is the only one that takes both.

## Tests that only this twin has

- The three figures add to 300 on every step.
- A wedge lock never holds a monitor, whatever the visitor does.
- The dock takes either kind.
- With force, "held" never goes up, and the count of scratches does.

## Open questions

- Does Dell sell a lock with several heads today, and at what price? The shop's page led to a general list, so neither was read.
- Is the dock held to the desk if only the laptop is locked? With some docks a cable can go through both. That wasn't read.
- A cable can be cut. The twin should say so, for the lock is against someone who walks past and not against someone with a tool.
