# Dell Migrate: carries your files to the new PC and leaves every program behind, which matters most on the day the old PC is wiped

- **Twin:** [`DellMigrate/`](../DellMigrate/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellConnectedProvisioning`](DellConnectedProvisioning.md) loads a company's programs in the factory. [`DellPCaaS`](DellPCaaS.md) is about when a company laptop goes back. This one is about one person at a kitchen table with an old PC and a new one.

## The idea

A new PC is empty, and ten years of photographs are on the old one. Dell Migrate puts the two side by side on the home network and carries everything across: pictures, letters, settings. At the end there is a list of what did not work. It feels like moving house with a good firm. But the firm moves only what lies in the rooms. What is built in stays: the programs. They cannot simply be carried, for they are woven into Windows, and their licences belong to them. Dell says so quite clearly. Most people read it when it is too late. For the same tool also offers to wipe the old PC, so that it can be given away, and with that goes the last place where the key to some old program was written down.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Files, photographs, documents and certain settings are moved. One can have everything moved or choose | read from Dell, summarised ([service page](https://www.dell.com/en-us/shop/servicesforhome/cp/migrate)), in a copy from 2026-12-26 |
| "Installed applications, programs, and software licenses are not transferred" | read from Dell, summarised ([second page](https://www.dell.com/en-us/lp/dellmigrate)), in a copy from 2026-12-26 |
| At the end there is a list of what was not moved. One can try these again or go on without them | read on the same page |
| Both PCs have to be on the same home network, plugged in, with an administrator signed in | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-ee/000125902/dell-migration-process?lang=en)) |
| The old PC needs Windows 7 or later. For wiping it, 8.1 or later | read in the same article. The service page names both figures and does not explain them |
| The old PC can be wiped with the same tool, and Dell warns to do this only when everything is across | read in the same article |
| Dell recommends installing the programs on the new PC first | read in the same article |
| It is sold separately with home PCs. No price was found | read in the same article |
| 220 GB of files, 80 GB of programs, 20 programs | illustrative |

**Added up:** 220 GB of files and 80 GB of programs are 300 GB. The first run moves 210, the second the missing 10. Of the 20 programs 18 can be fetched again from their makers. For two of them the key was only on the old PC, and after step 5 it is nowhere.

## The picture

`https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/page/landing-page/dell-data-assistant/image.jpg?fmt=jpg&wid=1280&hei=720`

The address comes from Dell's page and seems to belong to a film about the tool; the picture was not looked at. Pair it with a drawing of the two PCs. Show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left stands the old PC and on the right the new one, on the same table. **Between them runs a belt, and on it lie photographs, letters and folders.** In the old PC there is a second layer below the first, with twenty small machines that are screwed to the floor. **The belt runs above them and never touches them.** On the new PC twenty places are marked on the floor, still empty. At the end of the belt hangs a slip with the things that fell off. **Next to the old PC is a large red button, and on the underside of two of the machines a key is taped.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `move`. **Ledger:** 300 GB on the old PC: moved, still only there, gone. The total is 300 on every step.

| Step | What happens | Moved / only there / gone | Programs that run on the new PC |
|---|---|---|---|
| 1 | Both PCs are on the network and have found each other | 0 / 300 / 0 | 0 of 20 |
| 2 | The files go across. The slip names 10 GB that failed | 210 / 90 / 0 | 0 of 20 |
| 3 | A second try for these. The tool reports that all is done | 220 / 80 / 0 | 0 of 20 |
| 4 | An afternoon of downloading and signing in | 220 / 80 / 0 | 18 of 20 |
| 5 | The old PC is wiped and given to a nephew | 220 / 0 / 80 | 18 of 20 |

Step 3 makes the claim, and both columns are true: everything that the tool moves has been moved, and nothing runs. Step 5 is the cost. Up to step 4 the two missing keys could still have been read off the old PC.

## Components, builds and tour

- **Categories:** files, settings, programs, licences, home network, list of failures, wiping, power, accounts.
- **Builds:** A family PC with many photographs and few programs. A small business with one old accounting program and a key from 2012. A person whose files are all in the cloud, for whom there is hardly anything to move.
- **Signature step:** `everything-moved-nothing-runs`
- **Question:** The tool reports that everything supported has been moved. How many of the twenty programs start on the new PC? A: all. B: those that were used last. C: none, until they are installed again. Answer: C.

## Tests that only this twin has

- The three figures add to 300 on every step.
- Moving never changes the number of programs that run. Only installing does.
- Until the old PC is wiped, nothing is gone.
- After wiping, what was not moved is gone in every build.

## Open questions

- Does the tool make a list of the programs on the old PC, even though it does not move them? That would be the natural help before step 5. None was read of.
- Which settings are "certain settings"? If mail accounts or browser passwords are among them, the last column has to become finer.
- What does it cost, and is it included with some PCs? The page asks the reader to call or to look at the checkout.
