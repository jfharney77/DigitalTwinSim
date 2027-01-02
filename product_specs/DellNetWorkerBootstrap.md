# NetWorker bootstrap: saves its own catalog among the backups it lists, and mails you the number, because without the catalog nobody could find it

- **Twin:** `DellNetWorkerBootstrap` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellNetWorker` shows that the machine in the middle carries no data and still can't be missed. `DellDataProtectionAdvisor` finds a machine that no one ever saved. Here the machine in the middle has been lost, every backup is safe, and the question is how it gets its memory back.

## The idea

A company has saved everything, every night, for a month. Three thousand backups lie in the vault. Then the server that did it dies. Nothing of the company is gone, neither a file nor a backup. Only it was this server that knew what is where. Three thousand packages with numbers on them lie on the shelves, and the book that says what is in number 2,417 was in the server. Of course the book was saved as well, each night, with everything else. So it is in one of the packages. In which one? That stood in the book. NetWorker knows this knot and has two ways to undo it. After each of its own backups it can send a mail with the number of the package. And it has a tool that goes along the shelves and opens one after the other until it finds itself. The first takes a minute if somebody has kept the mails. The mails are on the mail server, and the mail server was perhaps in the same fire.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The bootstrap holds the media database, which knows on which volume each backup lies, the settings with all clients and groups, the sign-in database and the lockboxes | read in Dell's recovery guide, summarised ([NetWorker 19.7](https://www.dell.com/support/manuals/en-us/networker/nw_p_server_disasterrecovery/recovering-critical-networker-server-databases?guid=guid-0d3fa797-ece7-451a-be9e-3f32b149cd30&lang=en-us)) |
| A separate index for each client knows the single files | read on the same page |
| To bring it back one needs the bootstrap's number and its device. Without a bootstrap it isn't possible | read from Dell, summarised ([article 000172663](https://www.dell.com/support/kbdoc/en-us/000172663/how-to-perform-nsrdr)) |
| If the server is down, the number can be looked up in the notification mails, if somebody has set them up | read in the same article |
| If not, a tool can search a device for bootstraps and read them in | read in the same article |
| The new server needs the same name as the old one. If its device is labelled anew, everything on it is lost | read in the same article |
| The memory goes back to the day of the bootstrap. Backups made after it may be lost to the server | read in the same article |
| 100 backups a night for 30 nights, and a last bootstrap from night 28 | illustrative |

**Added up:** 30 nights of 100 are 3,000 backups. A bootstrap from night 28 knows 2,800. The 200 of the last two nights are in the vault, and the server has never heard of them.

## The picture

No address of a picture was seen. Use a drawing of a storehouse with numbered parcels and a librarian's catalog. Do not copy anything.

## The map

A large storehouse with thirty shelves, a hundred parcels on each. All have a number and no other word. At the entrance is a desk. **On it there was a thick catalog, and now one sees only the clean square in the dust where it lay.** On the chair sits somebody new with the same name badge as the one before. **On shelf 28, in the middle of all the others, one parcel has a faint glow. In it lies a copy of the catalog.** Nothing on its outside tells of it. **On the wall is a pigeonhole for letters, and in it a slip: "the catalog of night 28 is in parcel 2,800".** Beside the shelves stands a ladder with a lamp, for somebody who would have to open parcel after parcel. Near the door are a pot of white paint and a brush, and over them a sign warns against making the shelves nice and clean first. **Behind shelf 28 stand two more, full, with no line in the copy for them.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `where-is-the-book`. **Ledger:** the 3,000 backups in the vault: known to the server, there and unknown. The total is 3,000 on every step.

| Step | What happens | Known / unknown | What the server has to go by |
|---|---|---|---|
| 1 | Thirty good nights | 3000 / 0 | its catalog |
| 2 | The server dies. The vault isn't touched | 0 / 3000 | nothing |
| 3 | A new one with the same name. Somebody has the mail with the number | 0 / 3000 | one number |
| 4 | That one package is opened, and the catalog of night 28 is back | 2800 / 200 | a catalog two days old |
| 5 | The last two shelves are gone through by hand | 3000 / 0 | its catalog |

Step 2 makes the claim: not a byte has been lost, and nothing can be given back. What one has in a vault is worth as much as the list. Step 3 doesn't change a figure, and it is the step on which all depends. One number on a slip of paper stands between four hours and a week. It costs nothing but the thought of sending that mail to a place that doesn't burn down together with the server. Step 4 has a trap in it. The server is content with its old catalog and doesn't say that 200 are missing. Somebody has to know which night it was.

## Components, builds and tour

- **Categories:** storehouse, shelf, parcel, catalog, slip, pigeonhole, ladder, paint pot.
- **Builds:** The number at hand. The number lost and the shelves searched. A last bootstrap a week old. The device labelled anew by mistake.
- **Signature step:** `all-there-and-nothing-to-be-found`
- **Question:** The backup server has died, and the vault with all backups is whole. What is needed first? A: the largest backup. B: the number and place of the server's own last bootstrap. C: a new vault. Answer: B.

## Tests that only this twin has

- The two figures add to 3,000 on every step.
- The vault isn't changed by any step but the wrong one, the new label.
- The catalog that comes back never knows more than it did on its own night.
- Without the number, the search ends with the same result and takes longer.

## Open questions

- How long does the search along the shelves take on a Data Domain system, where a shelf is a folder? Perhaps only minutes, and then the mail is a smaller matter than it is told here.
- A bootstrap is made each night as a rule. Two lost nights are a made-up misfortune, and a build with none should stand beside it.
- The single files of a client are in indexes of their own. They come back in a second round, and the article asks whether one wants them. The page may leave that out or make it a sixth fact.
- The guide that was read is for 19.7. Newer ones exist and should be looked at.
