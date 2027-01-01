# Virtual Storage Integrator: tells the storage array what VMware has thrown away, and can't know what Windows has

- **Twin:** [`DellVirtualStorageIntegrator/`](../DellVirtualStorageIntegrator/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellStorageResourceManager` finds storage that was given away and forgotten. The spec for `DellOpenManageVMware` updates servers from inside VMware. This plug-in sits between VMware and the array, where the same terabyte is empty on one side and full on the other.

## The idea

You delete an old virtual machine, and VMware says that four terabytes are free. The array underneath says that nothing has changed. Both are right. To the array, a block is in use from the day something was written there, and deleting is only a note in VMware's own book. Somebody has to read that book out to the array. VMware does it by itself today, slowly and in the background, over a day or two. This plug-in lets the person in front of VMware do it now, or every Sunday, without an account on the array. It stops at one door. When somebody inside a virtual machine deletes a folder, the note is in Windows's book, and VMware hasn't read that one either.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A plug-in for VMware's own screen, for making, looking after and protecting storage. Newest version listed: 10.11, with a security update in November 2026 | read from Dell, summarised ([support page](https://www.dell.com/support/product-details/en-mg/product/vsi-for-vmware-vsphere-web-client/resources/articles)) |
| It works with PowerStore, PowerMax, Unity, PowerFlex, XtremIO and RecoverPoint, and has a part on space reclamation | read from Dell, summarised ([guide 10.6, contents](https://www.dell.com/support/manuals/en-us/vsi-for-vmware-vsphere-web-client/vsi_pub_product_guide_10_6/introduction)) |
| Reclaiming can be started at once, daily, weekly or monthly, one task for each volume. Running many side by side isn't advised, because it causes heavy traffic | read in an older Dell guide, summarised ([guide](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu90063.pdf)). To check for version 10 |
| VMware returns space by itself on its newer volumes. The slow setting, which is the standard, does 25 to 50 MB a second | read from VMware, summarised ([documentation](https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-storage/GUID-BC1A172C-E649-4812-B8B2-A9E45AC97051.html)) |
| Files deleted inside a virtual machine need a step of their own before VMware hears of it | from memory. The page doesn't mention it |
| Administrators of the array can give each user a limit | read in the same older guide, for one family of arrays |
| 20 TB, of which 12 are written, 4 deleted | illustrative |

**Added up:** 4 TB at 25 MB a second take 160,000 seconds, or 44 hours. After 24 hours 2.16 TB have come back and 1.84 have not. 8 + 1.84 + 10.16 = 20.

## The picture

Software inside another maker's screen. No picture address was seen on a page by Dell. Use a drawing of the two books, and say that it is drawn. Do not copy a picture of VMware's screen.

## The map

One shelf with twenty places, seen from two sides through two windows. Above, at VMware's window, sits a clerk with a book. **Below, at the array's window, sits another with a different book, and four places are crossed out in the first and not in the second.** A slip goes slowly from one to the other on a string. **The plug-in is a hand that gives it to the lower clerk at once.** Inside one of the boxes on the shelf sits a third clerk, for Windows, with a book of their own that nobody has asked for. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `return`. **Ledger:** 20 TB as the array sees them: in use, deleted and still held, free. The total is 20 on every step.

| Step | What happens | In use / still held / free |
|---|---|---|
| 1 | An ordinary Friday | 12 / 0 / 8 |
| 2 | Old machines with 4 TB are deleted. VMware shows 12 TB free and the array 8 | 8 / 4 / 8 |
| 3 | A day later, left alone. VMware has read out about half of its notes | 8 / 1.84 / 10.16 |
| 4 | The same Friday with the plug-in. "Run now", and both books agree on the same evening | 8 / 0 / 12 |
| 5 | On Monday somebody empties 1 TB inside a Windows machine. Neither VMware nor the plug-in hears of it | 7 / 1 / 12 |

Step 2 makes the claim, with two true answers to one question. Step 5 is the limit. The plug-in passes on what VMware knows, and here VMware knows nothing.

## Components, builds and tour

- **Categories:** VMware's volume, its book, array, its book, plug-in, schedule, limit for each user, Windows inside a machine.
- **Builds:** A hospital where storage and VMware are looked after by two teams. A school with one person for everything, who has the array's own screen open anyway.
- **Signature step:** `two-books-one-shelf`
- **Question:** VMware shows 12 TB free, the array shows 8. Which one is broken? A: VMware. B: the array. C: neither. Answer: C.

## Tests that only this twin has

- The three figures add to 20 on every step.
- Deleting a machine never changes "free" on the array in the same step.
- Nothing is returned that VMware still counts as used.
- The background way is never faster than its setting.

## Open questions

- Does version 10 still have the schedule by day, week and month? It is described in the older guide.
- How fast does "Run now" go on a PowerStore, and what do other machines notice of it?
- Under which settings does a current Windows pass its own notes on to VMware?
