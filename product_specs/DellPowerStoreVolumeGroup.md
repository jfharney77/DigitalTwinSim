# PowerStore volume group: takes the picture of five volumes in the same instant, because five good pictures don't make a good one

- **Twin:** [`DellPowerStoreVolumeGroup/`](../DellPowerStoreVolumeGroup/README.md) · **Family:** resilience · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerStore` can freeze one volume in a moment. The spec for `DellAppSync` asks the database to hold still. `DellSRDFAsynchronous` sends writes to another town in whole sets. Here nobody holds still and nothing is sent. The question is only when the shutter goes.

## The idea

A database doesn't keep everything in one place. It writes first into a journal what it is about to do, and then does it, and journal and data are on different volumes. That order is its life insurance. If the power goes, it reads the journal and knows what was half done. Now somebody makes a copy of all five volumes, one after the other, and it takes a second. Each copy is perfect. But the journal was photographed first, and the data last, and in between two hundred bookings were made. In the copy there is money that nobody transferred. The database looks at it and doesn't understand its own past, for the data are ahead of the journal, and this can never happen in real life. So volumes that belong together are put into a group, and then there is one shutter for all. The copy is then like the moment after a power cut. That isn't pretty, but it is a state for which every database has been built. The price is paid on the way back: one shutter for all also means that all go back together.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In a volume group the copies of all members are taken at the same time. This is on if nothing is changed | read from Dell, summarised ([paper H18156](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf)) |
| If it is turned off, "the snapshots on individual volumes within volume group are taken at slightly different times" | read in the same paper |
| A copy that was taken in one instant can only be put back for the whole group. One that wasn't can be put back for single volumes | read in the same paper |
| To put it back, the group must have as many volumes as when the copy was taken. If not, one makes a separate copy from it that can be written to | read in the same paper |
| If the group alone is deleted, all its copies are deleted with it | read in the same paper |
| That a database writes its journal first, and can recover from a power cut | from memory, common to all large databases |
| 1,000 bookings in the second of the copy. 10 are under way at any one moment | illustrative |

**Added up:** Taken one after the other, 600 bookings are in all five copies, 200 in none and 200 in some. Taken in one instant, 990 are complete, and 10 are either whole or can be undone, so none is half.

## The picture

No address of a picture was seen. Use a drawing of five clocks, photographed one by one and all together. Do not copy anything.

## The map

Five volumes stand side by side, and on each hangs a clock with a second hand. **On the first is a journal, and on the others are data. A thread runs from each line of the journal to its place in the data.** In front of them stands a camera on rails. **In the first way it travels along and takes five pictures, and on the pictures the clocks show different times. Some threads end in nothing.** In the second way it stands back and takes all five at once. **All clocks show the same second, and every thread has two ends.** Below lies the group's album. **One can take out only a whole page, never a single picture.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-shutter`. **Ledger:** 1,000 bookings: whole in the copy, not in it, half in it. The total is 1,000 on every step.

| Step | What happens | Whole / not in it / half | Volumes that go back together |
|---|---|---|---|
| 1 | There is no copy yet | 0 / 1000 / 0 | none |
| 2 | Five copies, one after the other | 600 / 200 / 200 | each by itself |
| 3 | One copy of the whole group | 990 / 10 / 0 | all five |
| 4 | The data are damaged, and the group is put back | 990 / 10 / 0 | all five |
| 5 | The same, but a sixth volume was added since. It isn't allowed, and a separate copy is made from the old one | 990 / 10 / 0 | none, one works on the separate copy |

Step 3 makes the claim: not one booking is half in it, though nobody asked the database to wait. Step 4 is the cost. Four of the five volumes were in order, and they are set back as well.

## Components, builds and tour

- **Categories:** volume, group, journal, data, instant, putting back, separate copy, number of members.
- **Builds:** A group with one shutter. The same with the setting turned off. A database on a single volume, for which there is no difference.
- **Signature step:** `one-shutter-for-five`
- **Question:** Five volumes of a database were copied one after the other, each without an error. Is the copy good? A: yes, five times. B: perhaps not, because they show different moments. C: only if it was done at night. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- With one shutter, no booking is ever half in the copy.
- With one shutter, a single volume can never be put back alone.
- Adding a volume after the copy always blocks putting it back in place.

## Open questions

- How far apart are the copies really if the setting is off? The paper says "slightly". With a quarter of a second the 200 become 50, and the idea is the same.
- How many volumes may be in a group? The paper refers to another document that wasn't opened.
- Does it hold if the volumes of a group lie on different appliances of a cluster? That wasn't read.
