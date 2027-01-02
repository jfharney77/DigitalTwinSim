# PowerStore restore: takes a picture of the broken state before it goes back, so that going back can be undone as well

- **Twin:** `DellPowerStoreRestore` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerScaleSnapshotIQ` holds on to what somebody deleted. `DellRecoverPointForVMs` winds a machine back to a chosen minute. The spec for `DellPowerStoreVolumeGroup` freezes several volumes in one instant. They are all about how to come back. This one is about the moment when coming back was the mistake.

## The idea

At noon the storage takes a picture of the order book, as it does each day. At two a program writes nonsense into it. At three somebody notices, is startled, and does what one has practiced: back to noon. The whole volume jumps back, in an instant, and the nonsense is gone. So is everything else since noon. A hundred orders that were quite all right have gone too, and nobody had thought of them in the hurry. Now it depends on a small tick in the window. "Take a picture first," it says there, and it is set unless one takes it away. If it was set, then just before the jump the storage has kept the state of three o'clock, with all its nonsense and all hundred orders. One can go back to it or fetch the orders out of it. Without it noon is now the truth, and the afternoon never took place. A person in a hurry takes ticks away, because they look like something that takes time. This one takes none.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A restore operation reverts a parent resource dataset to a previous point-in-time when a snapshot was taken." | quoted from Dell, summarised ([InfoHub](https://www.dell.com/en-us/infohub/articles/dell-powerstore-snapshots-and-thin-clones)) |
| Before that, a picture of the present state can be taken. The choice is "selected by default" | read on the same page, and in the guide ([restore](https://www.dell.com/support/manuals/en-us/powerstore-9000t/pwrstr-protect-data/restore-a-volume-or-volume-group-from-a-snapshot?guid=guid-dac68f4f-e181-46e4-925f-e55e60eeefd8&lang=en-us)) |
| "To prevent data integrity issues, before you restore a volume, you must shut down applications that are using the volume." | quoted from the same guide |
| "Refresh" is something else. It replaces the contents with those of a relative, for instance of a clone | read on the same page of the InfoHub |
| 900 orders by noon, 100 more by three, and the jump takes no time worth mentioning | illustrative |

**Added up:** 900 and 100 are 1,000. After the jump 900 are in the volume. The other 100 are in the picture of three o'clock, or nowhere.

## The picture

No address of a picture was seen. Use a drawing of somebody who photographs a mess before tidying it up. Do not copy anything.

## The map

An office with a large open order book on a stand. On the wall behind it hang photographs of the book, one for each day, and under each is an hour. **On the right page of the book is a big blot of ink, and round it, untouched, stand some neat new lines.** A person has a photograph in their hand that says "noon", and from it a new right page is growing, as white as it was. **Before the stand a camera is standing on three legs, and it has just flashed. On the picture that is coming out of it one sees the blot and the neat lines.** **Beside it is the same office without a camera, and there the neat lines are falling to the floor as loose letters.** **On the desk lies a form with a single box, and there is a tick in it. A hand with an eraser is hovering over it.** At the door the clerks are waiting with their pens put away, and over the door hangs a sign: book closed. In the corner somebody is copying a line from a photograph back into the book. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `first-the-photo`. **Ledger:** 1,000 orders: in the volume, only in the picture of three o'clock, lost. The total is 1,000 on every step.

| Step | What happens | In the volume / only in the picture / lost | Lost if the tick was taken away |
|---|---|---|---|
| 1 | Three o'clock. Some prices are nonsense, and all orders are there | 1000 / 0 / 0 | 0 |
| 2 | The programs are stopped, and a picture of the present is taken | 1000 / 0 / 0 | 0 |
| 3 | Back to noon. The prices are right again | 900 / 100 / 0 | 100 |
| 4 | Somebody asks about an order from one o'clock | 900 / 100 / 0 | 100 |
| 5 | Back to the picture of three o'clock, and the prices are mended by hand | 1000 / 0 / 0 | 100 |

Step 4 makes the claim: only now, an hour after the rescue, does it turn out what it cost. In the last column nothing can be done any more at this point. The two offices differ in one tick that nobody had looked at. Step 5 isn't a good ending but a return to the trouble, this time with a cool head. It would have been better to lay a clone of noon beside the volume and take only the prices out of it. Then not a single order would have moved. But that takes ten minutes of thinking, and at three o'clock nobody had those. The picture costs a little room, and somebody has to delete it one day. And if the programs aren't stopped first, they go on writing into a book that has been exchanged under their pen.

## Components, builds and tour

- **Categories:** order book, blot, photographs with hours, camera, form with a tick, eraser, clerks, sign.
- **Builds:** With the tick. Without it. The programs not stopped. A clone beside the volume, and only the prices taken out of it.
- **Signature step:** `somebody-asks-about-one-o-clock`
- **Question:** You take a volume back to its noon picture, since something was spoiled at two. What should you have before you do so? A: a second monitor. B: a picture of how it is now, with the fault in it. C: an empty disk. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- Without the tick nothing that was lost ever comes back.
- With the tick a second restore leads exactly to the state before the first.
- In the build with the clone no order ever leaves the volume.

## Open questions

- How long does the picture that is taken first stay? If it runs out by itself after a while, the page must say so, for then the way back has a deadline.
- Does the same tick exist on the command line and in Dell's other tools? If it isn't set there, the trap is larger than it looks here.
- Is the jump as quick as it is told here? It is presumably a matter of pointers and not of copying. The pages read give no time.
- For a volume that is being copied to a second site the steps are different. That has been left out.
