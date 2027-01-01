# PowerScale Small File Storage Efficiency: packs small files into one box, because alone each of them has to be stored three times

- **Twin:** [`DellOneFSSmallFiles/`](../DellOneFSSmallFiles/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScale` shows that small files are kept as whole copies and says that packing is left out. The spec for [`DellPowerMaxDataReduction`](DellPowerMaxDataReduction.md) makes data smaller. Here nothing gets smaller. It is only put next to something else.

## The idea

A file server protects large files cleverly. It cuts them into pieces, spreads these over several boxes, and adds a few pieces that are reckoned from the others. If a box fails, what is missing can be worked out, and that costs only a fifth or so. With a tiny file this doesn't work. There is nothing to cut. So it is simply stored three times. For one file nobody minds. A hospital with ten million small pictures pays for three disks where it has data for one. This function goes through the store at night, takes files that nobody has touched for a day, and packs them into large boxes. A box can be cut. In the folders everything looks as before. One pays when one reads, a little, and when one tidies up. Whoever deletes a file out of a packed box doesn't get the space back. A hole stays.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Files under 128 KB aren't cut but copied. A file of 24 KB takes 72 KB with two extra copies | read from Dell, summarised ([paper on small files](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-small-file-storage-efficiency-for-archive-1)), in a copy from 2026-11-04 |
| Packed files lie in containers with calculated protection. As a rule 80 percent or more of the space is then data | read in the same paper |
| Files changed within the last 24 hours are left alone by default | read in the same paper. An example in it shows zero seconds |
| Deleting and overwriting leave holes. A tidying job exists and is off by default | read in the same paper |
| Reading takes a little longer. "This is a storage efficiency product, not a performance product" | read in the same paper |
| When SyncIQ copies to another cluster, the files are unpacked | read in the same paper |
| Up to which size files are packed | not certain. The paper names 1 MB in one place and 512 KB in another |
| Ten million files of 24 KB each, a quarter of them deleted later | illustrative |

**Added up:** Ten million times 24 KB are 240 GB. Three times that are 720. Packed at 80 percent they take 300, of which 60 are protection. If a quarter is deleted, 180 GB are left in boxes that still take 300. After tidying up it is 225.

## The picture

No address of a picture was seen. Use a drawing with letters and parcels. Do not copy anything.

## The map

On the left is a shelf with many small letters. **Behind each letter lie two more just like it.** In the middle stands a packing table with a clock that shows a day. **On the right the same letters lie close together in a few large boxes, and each box is cut into slices, with one slice in another colour.** The shelf behind the boxes is mostly empty. **In one box there are white gaps where letters were taken out, and the box is no smaller for it.** Above both shelves hangs the same list of names, and it doesn't change. To the far right stands a second shelf in another building, and there everything lies in threes again. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `pack`. **Ledger:** 720 GB of disk space: data, protection and holes, free. The total is 720 on every step.

| Step | What happens | Data / protection and holes / free | Space for each GB of data |
|---|---|---|---|
| 1 | Ten million small files have arrived | 240 / 480 / 0 | 3 GB |
| 2 | A day later they are packed | 240 / 60 / 420 | 1.25 GB |
| 3 | A quarter of them is deleted | 180 / 120 / 420 | 1.67 GB |
| 4 | The tidying job is turned on and has run | 180 / 45 / 495 | 1.25 GB |
| 5 | The copy on the other cluster, which isn't packed | 180 / 360 / 180 | 3 GB |

Step 2 makes the claim: not one byte fewer, and 420 GB free. Step 3 is the cost. A quarter is gone, and the last figure hasn't moved.

## Components, builds and tour

- **Categories:** small files, copies, containers, slices, waiting time, holes, tidying job, second cluster, folders.
- **Builds:** An archive of small medical pictures. A home directory in which everything is changed all the time. A store of films, for which this does nothing.
- **Signature step:** `nothing-smaller-more-room`
- **Question:** Ten million small files are packed into containers, and more than half of the space becomes free. Why? A: the files were compressed. B: they no longer need two whole copies each. C: duplicates were removed. Answer: B.

## Tests that only this twin has

- The three figures add to 720 on every step.
- Packing never changes the first figure.
- Deleting out of a container never raises the last figure before the tidying job has run.
- A file touched within the last day is never packed.

## Open questions

- Newer versions can put very small files right into their own entry in the directory. For which files is packing then still worth it?
- How much longer does reading take? The paper says a little and names no number.
- Does it work on the all-flash boxes with compression as well, and do the gains add up? The twin should not say so before that is read.
