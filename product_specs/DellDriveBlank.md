# PowerEdge drive blank: closes an empty slot with a piece of plastic, because air takes the easy way and forgets the drives

- **Twin:** [`DellDriveBlank/`](../DellDriveBlank/README.md) · **Family:** server · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeC6600` says that an empty place for a whole sled must be closed. `DellPowerEdgeR760Thermal` works out how fast the fans must turn. The spec for `DellForeignCardCooling` is about fans that turn too fast for a card they don't know. This one is about a part that does nothing but be there.

## The idea

A server comes with 24 slots for drives, and eight are filled. In the other 16 are drives that aren't any. If one pulls one out, there is an empty plastic frame in one's hand, and one thinks that it is there for looks, or to keep out dust. Both are wrong. Behind the slots stand the fans, and they pull air through everything in front of them. A drive lets a little air pass at its sides. An open slot lets through a great deal. Air has no plan. It goes where it is easy, and so nearly all of it goes through the holes, and the eight drives beside them stand in a calm. The server notices that something is getting warm and lets the fans turn faster. Then still more air goes through the holes, and a little more past the drives. It gets loud, it costs power, and it is all because of a piece of plastic that somebody laid on the shelf when putting in a drive. It is the only part in the server that is there because something is missing.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "For proper system cooling, drive blanks must be installed in all empty drive slots" | read in Dell's R760xa manual at a manuals site, summarised ([page 80](https://www.manualowl.com/m/Dell/PowerEdge-R760XA/Manual/705342?page=80)) |
| The same is said for the T550, and blanks from older generations may not be mixed in | read in Dell's T550 manual at a manuals site, summarised ([page 55](https://www.manualslib.com/manual/3262237/Dell-E76s.html?page=55)) |
| When a second processor is put in, blanks have to come out and often a fan is added | read from Dell, summarised ([article 000227912](https://www.dell.com/support/kbdoc/en-aw/000227912/poweredge-how-to-identify-and-troubleshoot-some-common-causes-of-fan-noise?lang=en)) |
| Another maker says why: such panels keep the air on its way and hold back noise and radio waves, and with an open slot a server can overheat | read at [Oracle](https://docs.oracle.com/en/servers/x86/x8-8/service-manual/component-filler-panels-and-non-powered-components.html), summarised |
| How much more air goes through an open slot than past a drive | not known. Four times is assumed |
| 24 slots, and a grille above them that lets through as much as eight drives | illustrative |

**Added up:** Eight drives count as 8, sixteen open slots as 64, the grille as 8, which makes 80. So the drives get 10% of the air, or 1.25% each. With blanks it is 8 and 8, and each drive gets 6.25%, five times as much.

## The picture

No address of a picture was seen. Use a drawing of a fence with gaps and the wind going through it. Do not copy anything.

## The map

On the left is the front of a server with 24 slots, and on the right behind it a row of fans. **Fine lines show the air. In front they are evenly spread, and at the slots they sort themselves.** Past a drive go one or two lines. **Through an open slot goes a thick bundle, and it comes from the neighbours.** Each drive has a small thermometer. **On a shelf beside the server lie the blanks, light as a yoghurt pot. If the visitor pushes one into a slot, the bundle is gone, and its lines spread over the drives again.** At the fans stands a dial for speed and a second one for noise. **If nothing is done, both rise by themselves.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `easy-way`. **Ledger:** 100 parts of air: past the drives, through open slots, through the grille above. The total is 100 on every step.

| Step | What happens | Drives / open slots / grille | Air for each drive |
|---|---|---|---|
| 1 | All 24 slots have a drive | 75 / 0 / 25 | 3.1 |
| 2 | Eight drives and 16 blanks | 50 / 0 / 50 | 6.3 |
| 3 | The blanks are left on the shelf | 10 / 80 / 10 | 1.3 |
| 4 | The fans turn five times as hard to make up for it | 10 / 80 / 10 | 6.3 |
| 5 | The blanks are back, and one drive is out for a moment | 36.8 / 21.1 / 42.1 | 5.3 |

Step 3 makes the claim: with 16 pieces of plastic missing, the drives get a fifth of their air. Step 4 is the cost. The fans can put it right, and four fifths of what they do goes through the holes.

## Components, builds and tour

- **Categories:** drive, blank, open slot, grille, fan, air for each drive, noise, second processor.
- **Builds:** A full server. A server with eight drives and all its blanks. One that a careless person has filled up.
- **Signature step:** `a-part-for-what-is-missing`
- **Question:** You take a blank out and put nothing in. Which part gets warmer first? A: none, there is more air now. B: the drives next to the hole. C: the power supply. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Taking out a blank never gives a drive more air at the same fan speed.
- With every slot closed, no air goes through open slots.
- One open slot does less harm than two, and all of them together the most.

## Open questions

- All the shares follow from the assumed four times. A real figure would need a measurement, and the twin must say on its first page that it is a model.
- For how long may a slot stand open when a drive is swapped? No time was read for a Dell server.
- Does iDRAC notice that a blank is missing? Probably not, since nothing in it is electrical. That wasn't read, but it is the point at which visitors will ask.
