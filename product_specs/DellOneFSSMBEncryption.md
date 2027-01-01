# OneFS SMB encryption: seals the line for every computer that can, and then has to say what becomes of the ones that can't

- **Twin:** [`DellOneFSSMBEncryption/`](../DellOneFSSMBEncryption/README.md) · **Family:** resilience · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for `DellDataDomainEncryption` locks what lies on the disks. `DellFortZero` decides who may come in. The spec for `DellPowerScaleAccessZones` keeps two companies apart on one box. This one locks the way between the desk and the box, and the subject is the old scanner in the hall.

## The idea

When a file is opened from a share, it travels over the network, and as a rule anybody who listens on the way can read it. That can be stopped with one setting. From then on the box and the computer agree on a secret first, and what travels looks like noise. It is a good setting, and it looks like a finished matter as soon as the tick is there. But there have to be two for a secret. An old server, a scanner or a machine in the workshop speaks a dialect in which the word doesn't exist. What about those? If they may go on as before, the tick is there and their files still travel in the open, and nobody sees it. If they are turned away, everything on the line is sealed, and on Monday morning the scanner in the hall doesn't work. A second setting decides that, and it is the one that matters.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Encryption is off if nothing is set. SMB3, which it needs, is on | read from Dell, summarised ([article 000206558](https://www.dell.com/support/kbdoc/000206558/how-to-disable-enable-smb-encryption-in-isilon-along-with-additional-information-on-smb2-smb3-verisons)) |
| Windows 8 and Windows Server 2012 and later can do SMB3. Windows 7 and before can't | read in the same article |
| A second setting, "Reject Unencrypted Access", turns away everything that isn't encrypted. It takes effect only if encryption is on | read in the same article |
| There is no setting that admits SMB3 alone. Turning away what isn't encrypted is the nearest thing | read in the same article |
| The article says that the second setting is on by default. A user of OneFS 8.2 found it off in the access zone, and the zone outranks the whole box | the two disagree. The second was read in Dell's forum, summarised ([thread](https://dell.com/community/en/conversations/isilon/smb3-encryption/647f863df4ccf8a8de538aec)) |
| The same user: if a zone turns them away, an old server can't get in even to a share without encryption, and there is no such setting for one share alone | read in the same thread. The article says it can be set for a share |
| One user gained about 15% in speed by switching it off, and some computers kept their old session for more than 20 minutes afterwards | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/isilon/disable-smb3-potential-impact/6914b48cab6981352678018f)) |
| `isi smb sessions list` shows which dialect each computer speaks | read in the article |
| 100 computers, eight of them old | illustrative |

**Added up:** 92 of the 100 can be sealed and eight can't. If each moves the same amount, 8% of the traffic stays readable for as long as the eight may come in, and nothing on the settings page says so.

## The picture

No address of a picture was seen. Use a drawing of a postbox for sealed letters and a postcard beside it. Do not copy anything.

## The map

On the left are 100 small computers in rows, and on the right stands the box with its shares. **Between them run lines. A sealed one is grey and says nothing. An open one can be read by anyone who passes, and the words stand on it.** At the entrance of the box are two switches. The first says "seal", and the second says "turn away what isn't sealed". **If only the first is on, 92 lines go grey and eight go on chattering, and the lamp above the entrance is green all the same.** If the second is on too, eight lines end at the wall. **One of the eight is a scanner, and a queue of people stands in front of it.** Beside the main entrance there is a small side door to one single room. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `seal`. **Ledger:** 100 computers: sealed, open, turned away. The total is 100 on every step.

| Step | What happens | Sealed / open / turned away | Shares that an open line can reach |
|---|---|---|---|
| 1 | Nothing is set | 0 / 100 / 0 | all |
| 2 | "Seal" is switched on, and a third have made a new connection | 33 / 67 / 0 | all |
| 3 | All have connected anew, and the old ones may come in | 92 / 8 / 0 | all |
| 4 | "Turn away" is switched on | 92 / 0 / 8 | none |
| 5 | The eight get a zone of their own with one folder | 92 / 8 / 0 | one |

Step 3 makes the claim: the setting is on, the lamp is green, and eight computers go on in the open to every share. Step 4 is the cost. Step 5 has the same three figures as step 3, and only the last column shows the difference.

## Components, builds and tour

- **Categories:** computer, dialect, line, first switch, second switch, zone, share, scanner.
- **Builds:** Seal only. Seal and turn away. A side door for the old ones.
- **Signature step:** `the-lamp-is-green-and-eight-are-open`
- **Question:** Encryption is on. How do you find out whether everything really is encrypted? A: the setting says so. B: by looking which dialect each connected computer speaks. C: by measuring the speed. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- An old computer is never sealed, whatever is set.
- The second switch alone changes nothing as long as the first is off.
- With both on, no line in the whole picture can be read.

## Open questions

- Which way does the second setting stand on a new box today? Dell's article and the user disagree, and so do they about single shares. It must be read in the guide for the current OneFS before the twin says anything.
- That old sessions stay open after switching on, as in step 2, is inferred from the user who switched it off.
- 15% is one person's figure from one site. Dell's own wasn't found.
