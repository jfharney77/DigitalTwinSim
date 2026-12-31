# PowerStore file extension filtering: turns away films and known ransomware by the last letters of their names, and never looks inside

- **Twin:** `DellPowerStoreFileFilter` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerScaleCybersecurity` watches what an account does and locks it out. `DellCyberDetect` reads the bytes themselves. The spec for `DellPowerScaleSmartQuotas` limits how much, and not what. This one decides by the name alone.

## The idea

The shared drive for the projects is full of films. So the administrator lays a small empty file in a hidden folder, with the name "mp4@projects". From now on nobody can store a file there whose name ends in mp4. That is quickly done, it costs no speed worth speaking of, and it helps at once. It helps against blackmailers too. Many of their programs give every file that they have scrambled an ending of their own, and if that ending is on the list, the writing fails and the files stay whole. But the storage has only read the name. Whoever writes "holiday.txt" on a film gets it in, and nobody notices. A blackmailer who makes up a new ending every time gets in as well. It is a doorman who goes by the label on the coat. He is cheap, he is awake day and night, and he can be fooled by anybody with a pen.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Files with certain endings can be kept from being created or changed on an SMB share. The one who tries gets "access denied" | read from Dell, summarised ([article 000273638](https://www.dell.com/support/kbdoc/en-us/000273638/powerstore-how-to-configure-file-filtering)) |
| For each ending there is a file in a hidden folder, with a name such as "mp4@screensmb". Without a share in its name it counts for all shares of that server | read in the same article |
| Exceptions are made by giving somebody rights to that file. Administrators aren't held back unless one arranges it | read in the same article |
| It works for SMB only. Whoever writes over NFS isn't filtered | read in Dell's paper on PowerStore file, summarised ([paper](https://www.dell.com/en-us/infohub/articles/dell-powerstore-file-capabilities-1)) |
| The list is looked at each time a file is written | read in the same paper |
| Dell recommends it as a deterrent against known ransomware, and says that users can get round it by renaming | read in the same paper |
| Unity has the same feature | read from Dell, summarised ([article 000022468](https://www.dell.com/support/kbdoc/en-us/000022468/dell-emc-unity-how-to-configure-file-filtering)) |
| What is already on the share stays there | read in Dell's forum about the older VNX, summarised, a customer's answer ([thread](https://www.dell.com/community/en/conversations/vnx/demonstrating-file-extension-filtering-on-vnx/647f3abff4ccf8a8de1ccf69)) |
| That the old files stay whole when the scrambled ones can't be written | inferred. It fails if a program scrambles a file in its place and renames it only afterwards |
| 100 files a day, ten of them films | illustrative |

**Added up:** Of 100 files 90 are work and 10 are films, 8 with the ending mp4 and 2 with mkv. A filter for mp4 stops 8. The other 2 get in.

## The picture

No address of a picture was seen. Use a drawing of a cloakroom with labels on coats. Do not copy anything.

## The map

A storeroom has a window at which parcels are handed in. **Each parcel bears a label, and the last word on it is underlined.** Behind the window sits a doorkeeper, and beside him hangs a board with a few words. **He compares the last word with the board, and nothing else. The parcel stays closed.** If the word is there, the parcel goes back over the counter. **On the counter lies a pen on a string.** Some take it, change the last word and hand the same parcel in again. **Round the corner is a second window, with NFS above it, and there nobody sits.** In the evening a figure comes with a hundred parcels that all bear the same strange word. If it is on the board, all hundred go back. **If the figure makes up a new word for each, all hundred go in.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-label-and-the-pen`. **Ledger:** 100 files that somebody wants to store: wanted and stored, turned away, unwanted and stored. The total is 100 on every step.

| Step | What happens | Wanted / turned away / unwanted | What was read of each file |
|---|---|---|---|
| 1 | An ordinary day without a filter | 90 / 0 / 10 | nothing |
| 2 | A filter for mp4 | 90 / 8 / 2 | the last letters of its name |
| 3 | A week later the eight films are called txt | 90 / 0 / 10 | the last letters of its name |
| 4 | A ransomware program writes 100 scrambled files with an ending that is on the board | 0 / 100 / 0 | the last letters of its name |
| 5 | The same program with endings that it makes up | 0 / 0 / 100 | the last letters of its name |

Steps 2 and 3 make the claim together. The board is the same, the films are the same, and the result is that of step 1. Step 4 shows why it is still worth having. A hundred files were saved by one empty file in a folder. Step 5 is the cost of relying on it, and here only a snapshot helps, or something that looks inside.

## Components, builds and tour

- **Categories:** window, label, last word, board, pen, second window, parcel, storeroom.
- **Builds:** A share without films. A share with a list of known ransomware endings. A share that Linux servers also write to.
- **Signature step:** `a-pen-on-a-string`
- **Question:** The filter stops mp4. Somebody stores a film under the name "minutes.docx". What happens? A: it is recognised and stopped. B: it is stored. C: it is renamed back. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The content of a file never changes what the doorkeeper does.
- Through the NFS window nothing is ever turned away.
- What was in the storeroom before the board was hung up is still there afterwards.

## Open questions

- Is renaming on the share itself checked, or only writing? If somebody stores "film.txt" and renames it to "film.mp4" there, it matters. No page read says it plainly for PowerStore.
- How do ransomware programs of today name their files? If most of them make up endings, step 4 is the exception, and the twin shouldn't make too much of it.
- That existing files stay was read only for the older VNX.
