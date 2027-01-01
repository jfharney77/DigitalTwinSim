# Data Domain encryption: locks what comes in from now on, and leaves the old backups open until somebody sends the cleaners round

- **Twin:** [`DellDataDomainEncryption/`](../DellDataDomainEncryption/README.md) · **Family:** resilience · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsDataDomain` and `DellPowerProtect` show that data which was encrypted before it came in can't be reduced any more. Here the locking comes afterwards, inside. The spec for `DellSecureEnterpriseKeyManager` is about where keys are kept. This one is about what a new key does to data that are already there.

## The idea

Somebody turns a switch, and the display says that encryption is on. Most people then believe that everything is encrypted. What it means is: from now on. What came in yesterday lies on the disks as it lay there yesterday, and since backups are kept for months, that is nearly everything. If somebody pulled out a disk that evening, they could read it. For the old data one has to say so expressly, and then nothing happens either, at first. They are locked by the cleaners, who go through the house once a week anyway to carry out what nobody needs. This time they have to pick up every single piece, unpack it, pack it again, lock it and put it back. That takes much longer than usual, and they need free space for it. The same holds for a new key. It is used for the new things, and the old ones keep the old one, which therefore must never be thrown away. In the end a system like this has a whole bunch of keys, and one word that opens the box they are in.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Turning it on works for data that come in afterwards, and it needs a restart of the file system. For what is there already one has to give a second command | read from Dell, summarised ([article 000019875](https://www.dell.com/support/kbdoc/en-us/000019875?lang=en)) |
| The next cleaning then reads, unpacks, packs, encrypts and rewrites everything. It takes much longer and needs enough free space, or backups may fail | read in the same article |
| Duplicates are looked for first, and only then is it encrypted | read in the same article |
| It costs about 1% of space. The first full backup is about 10% slower, later ones about 5%, and restoring 5 to 20% | read in the same article, for the usual kind of encryption |
| Keys can be changed every week or month. New data use the newest key, and the old ones are kept for reading | read in the same article |
| If the system is locked and the passphrase is lost, the data can't be recovered. There is no back door | read in the same article |
| 100 TB on the disks, of which 10 are replaced by new ones each month | illustrative |

**Added up:** A month after the switch was turned 10 of 100 TB are encrypted. Left alone, it would take ten months until all is. The command and one long cleaning do it at once. After a new key and another month 10 TB have the new key and 90 the old one.

## The picture

No address of a picture was seen. Use a drawing of a cellar full of boxes, a few of them with a padlock. Do not copy anything.

## The map

A long shelf with a hundred boxes runs through the picture. On the left new ones arrive, and on the right old ones go. **At the entrance stands a person with padlocks. Since this morning each box that comes in gets one.** All the others stand open. **A second person comes round with a trolley once a week and usually takes only what is no longer needed. Now they open every box, pack it anew and lock it, and the trolley hardly moves.** On a hook hangs a bunch of keys in different colours. **The locks on the shelf have the same colours, and as long as one box has a red lock, the red key must hang there.** The hook is in a small safe with a word on it. **A thief carries one box out of the window, and the visitor sees whether it has a lock.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `from-now-on`. **Ledger:** 100 TB on the disks: open, locked with the first key, locked with the second. The total is 100 on every step.

| Step | What happens | Open / first key / second key (TB) | What can be read from stolen disks |
|---|---|---|---|
| 1 | Encryption is off | 100 / 0 / 0 | 100 TB |
| 2 | It was turned on a month ago | 90 / 10 / 0 | 90 TB |
| 3 | The command was given, and a long cleaning is over | 0 / 100 / 0 | nothing |
| 4 | The key was changed a month ago | 0 / 90 / 10 | nothing |
| 5 | The system is locked, and nobody knows the passphrase | 0 / 90 / 10 | nothing, and the owner can't either |

Step 2 makes the claim: the display says "on", and nine tenths lie open. Step 5 is the cost. A lock that is any good makes no exceptions.

## Components, builds and tour

- **Categories:** new data, old data, command for the old, cleaning, free space, keys, passphrase, order of the steps.
- **Builds:** A new system on which it was on from the first day. An old one with 100 TB. One whose keys are kept by a server outside.
- **Signature step:** `on-means-from-now-on`
- **Question:** Encryption was turned on yesterday. Today a disk is stolen from the system. What can the thief read? A: nothing. B: almost everything, since the old data are still open. C: only the file names. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Without the second command the open part gets smaller only by what is replaced.
- As long as one box has the first key, that key is never deleted.
- The same data take up the same space with and without it, apart from about 1%.

## Open questions

- Can a single stolen disk be read at all? Data are spread over many, and a thief would need several. The twin says "stolen disks", and should say so in its text too.
- After a change of keys, can the old data be brought over to the new one by the same command? The article says it for turning encryption on and off. For a change of keys it wasn't clear.
- How long does the long cleaning take? The article refers to another for this, which wasn't opened.
