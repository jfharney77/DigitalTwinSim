# DellDataDomainEncryption

A twin of Data Domain encryption. Its one idea: **A backup store that encrypts what arrives from now on: the old backups stay readable on the disks until somebody orders a cleaning run that writes them all again.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDomainEncryption.md`](../product_specs/DellDataDomainEncryption.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDomainEncryption        # backend :8409, frontend :5582
```

Trace endpoint: `GET /api/from-now-on` (7 steps, the last 5 of them the act, `from-now-on`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `on-means-from-now-on` (`#tour/on-means-from-now-on`); the beat before it, `all-open`, carries the question.

## The act

The 100 TB on the disks, in TB. The rows add to the last column on every step.

| Step | Label | Lies open | Locked with the first key | Locked with the second key | The whole store |
|---|---|---|---|---|---|
| 2 | Nothing is locked | 100 | 0 | 0 | 100 |
| 3 | The screen says on | 90 | 10 | 0 | 100 |
| 4 | A second command, and one long cleaning | 0 | 100 | 0 | 100 |
| 5 | A new key for what is new | 0 | 90 | 10 | 100 |
| 6 | Locked for the move, and the word is lost | 0 | 90 | 10 | 100 |

Under the map the reader sets "Turned on" (6 choices) and "Replaced each month" (3 choices) and "And then" (4 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Turning encryption on works for data that come in from then on, and it needs a restart of the file system. What is there already is encrypted only after a second command, "filesys encryption apply-changes". [Dell, Data Domain: Encryption Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-us/000019875?lang=en), read 2027-01-01.
- The next cleaning then does it: "all data must be read, uncompressed, compressed, encrypted, and written out to disk". That makes it "considerably longer and more resource-intensive than normal", and there has to be enough free space. [Dell, Data Domain: Encryption Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-us/000019875?lang=en), read 2027-01-01.
- Duplicates are taken out first, and only then are the data encrypted. It costs roughly 1% of space. New backups are 5 to 20% slower, depending on the kind, and restores 5 to 20%. [Dell, Data Domain: Encryption Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-us/000019875?lang=en), read 2027-01-01.
- Keys can be changed on a schedule, and Dell recommends one to three months. Old keys stay and can only read. A key that has data can be deleted only after the data have been encrypted with another key, and the cleaning does that for a key that is marked as no longer safe. [Dell, Data Domain: Encryption Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-us/000019875?lang=en), read 2027-01-01.
- After a new key has been added, the old one goes on being used until the file system is restarted. [Dell, Data Domain: Using a New Encryption Key](https://www.dell.com/support/kbdoc/en-eg/000011057/94644-using-a-new-encryption-key), read 2027-01-01.
- The system can be locked for transport, and then the passphrase is no longer on it. "If the customer loses the passphrase while the box is locked, they lose their data." "There is no back-door or alternative way of getting access to it." [Dell, Data Domain: Encryption Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-us/000019875?lang=en), read 2027-01-01.
- In Dell's example a system with 668 TB encrypts about 152 TB a day, so four to five days for all of it. Encrypting again with another key takes about seven to eight. [Dell, Data Domain: Calculating how long encryption at rest takes to apply](https://www.dell.com/support/kbdoc/en-th/000222238/data-domain-calculating-how-long-encryption-at-rest-takes-to-apply), read 2027-01-01.

**Worked out from those**

- With a tenth replaced each month, 10 of 100 TB are encrypted a month after the switch was turned, and all of it after ten months. At the speed of Dell's example the cleaning would do 100 TB in about 16 hours. A smaller system needs longer.

**Chosen for this example**

- A store with 100 TB on its disks, of which the oldest 10 TB are replaced by new backups each month. "Stolen disks" means the disks of the whole store, since a backup is spread over many of them. The two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec gave 10% and 5% for slower backups. The article read today gives 5 to 10% for the daily ones and 10 to 20% for a first full one, depending on the kind of encryption. The twin uses that.
- The spec left open whether old data can be brought over to a new key. They can: a key marked as no longer safe is replaced during the cleaning. This is a choice in the panel.
- How long the cleaning takes was open. Dell's article with an example was found, and the twin names it as an example.
- Whether a single stolen disk can be read wasn't found out. The twin speaks of the disks of the whole store and says so.
- The spec's map has a shelf with people and a trolley. The twin draws the shelf as a hundred squares and the cleaning as a block below it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the store holds 100 terabytes on every step
- the screen says on while nine tenths lie open
- without the command the open part shrinks only by what is replaced
- it takes ten months to wait
- the first key stays as long as data hang on it
- the lost word shuts out the owner and moves no data
- the 16 hours follow from dells example
- only a second cleaning frees the first key

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
