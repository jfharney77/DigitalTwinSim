# PowerScale opportunistic locks: lend a file to whoever is alone with it, and ring them up when somebody else is at the door

- **Twin:** `DellOneFSOplocks` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPERC13` and other twins confirm what isn't yet on the disk. The spec for `DellOneFSFilenameCase` has two people with one file. `DellPowerScaleSmartConnect` spreads callers over nodes. Here the newest version of a file is for a while not on the storage at all, and the storage knows that and is at ease.

## The idea

Somebody opens a large table on the company's file storage and works in it. Every change could travel over the network, be written there, and only then would the next one come. That is safe and slow. So Windows asks when it opens the file: am I the only one? If so, the storage gives it a kind of loan. The PC may keep the changes to itself and bring them back later, all at once. While nobody else wants the file, that harms no one. But then a colleague opens the same table. What lies on the storage is half an hour old. So before the storage opens the door it rings the first one up: please bring back what you have. It makes the colleague wait until it has an answer. That takes a moment, and then both see the same. And some programs, mostly old ones, can't stand such a call. For them one turns the lending off, and everybody pays with a little more traffic.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With such a lock the PC may keep a file's data to itself for a time, and that saves traffic to the storage | read from Dell, summarised ([article 000020354](https://www.dell.com/support/kbdoc/en-us/000020354)) |
| Some programs don't get on with it. Dell names older versions of Excel and Access. Signs are slow opening, files that open as read only, and sharing errors | read in the same article |
| If it is turned off, traffic may rise a little, and PCs must connect anew | read in the same article |
| If a second one comes with a conflicting wish, the storage sends the first a notice. The first has to answer "before the server can proceed" | read at Microsoft, summarised ([article](https://learn.microsoft.com/en-us/archive/blogs/openspecification/client-caching-features-oplock-vs-lease)) |
| There are gentler forms, in which several may keep a copy for reading and nobody one for writing | read in the same article |
| Under the old version of the protocol, changes can be lost if the network fails at the very moment when they are being brought back | read at NetApp, summarised ([page](https://docs.netapp.com/us-en/ontap/smb-admin/write-cache-data-loss-oplocks-concept.html)) |
| Sixty changes in a morning, and how they are spread | illustrative |

**Added up:** of 60 changes 20 are made alone, 30 while two are in the file, and 10 after that. The 20 travel in one trip, the 30 in thirty and the 10 in one. That is 32 trips, against 60 with the lending turned off.

## The picture

No address of a picture was seen. Use a drawing of a reading room with a lending desk and a telephone. Do not copy anything.

## The map

A library with a desk, and behind it a shelf with a gap in it. **In the gap stands a card with a name and a telephone number.** In a room at the end of the corridor somebody sits with the book and writes in it with a pencil. **On the shelf nobody can see what has been written, and the card says so.** At the desk a second person asks for the same book. **The librarian has the receiver at their ear and raises one finger: a moment, please.** In the room at the end of the corridor a telephone rings. On the second drawing both sit at one table in the hall with the book between them, and each line is read aloud as it is written. Over the desk hangs a switch marked lending. Beside it is a note with the names of two old programs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lent-while-nobody-asks`. **Ledger:** the 60 changes to one file in a morning: on the storage, only on the first person's PC, not made yet. The total is 60 on every step.

| Step | What happens | Storage / PC only / to come | Trips over the network |
|---|---|---|---|
| 1 | The first opens the file. Nobody else has it, so it is lent | 0 / 0 / 60 | 0 |
| 2 | Twenty changes, all kept on the PC | 0 / 20 / 40 | 0 |
| 3 | A colleague opens the same file. The storage rings, and the twenty come in | 20 / 0 / 40 | 1 |
| 4 | Both are in the file. Every change goes across at once | 50 / 0 / 10 | 31 |
| 5 | The colleague has gone. The last ten are made alone and brought in at the end | 60 / 0 / 0 | 32 |

Step 2 makes the claim: the storage has an old copy of its own file, and that is in order, because it knows who has the new one. What looks like a gap is an agreement. Step 3 is the moment that carries all the risk. The colleague waits, the PC has to be awake and the network whole. If one of them isn't, twenty changes hang in the air. The cost of turning it off is 60 trips in place of 32, and in a file that is never shared it would be 60 in place of one. So one turns it off for the one share with the old program in it, and not for the house.

## Components, builds and tour

- **Categories:** desk, shelf, gap, card, telephone, reading room, pencil, hall table, switch.
- **Builds:** One person alone. Two after each other. Two at once. The lending turned off.
- **Signature step:** `the-shelf-has-the-old-copy`
- **Question:** A file is open on one PC with unsaved traffic, and somebody else opens it from the storage. Why do they wait a moment? A: the storage is overloaded. B: the first PC is being asked to hand over its changes. C: the file is encrypted. Answer: B.

## Tests that only this twin has

- The three figures add to 60 on every step.
- The second figure is above nought only while one PC alone has the file.
- Nobody ever reads a file while changes to it are still only on another PC.
- With the lending off, the trips equal the changes.

## Open questions

- How long does the storage wait for an answer before it goes on without one? A figure exists, and it wasn't found in what was read.
- On OneFS several nodes serve the same file. How they tell each other who has borrowed it is a story of its own and was left out.
- Is the setting made for each share? The article's title speaks of shares, and the exact place should be checked.
- Dell wrote of older versions of Excel and Access. Whether any program of today still needs it turned off wasn't said.
