# DellPERCReplaceMember

A twin of PERC Replace Member. Its one idea: **A RAID card that copies a failing disk while it still runs: one disk is read and not three, the array never stands without protection, and if the old disk dies halfway everything has to be worked out after all.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPERCReplaceMember.md`](../product_specs/DellPERCReplaceMember.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPERCReplaceMember        # backend :8396, frontend :5569
```

Trace endpoint: `GET /api/last-hours` (7 steps, the last 5 of them the act, `last-hours`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `copied-while-it-still-lives` (`#tour/copied-while-it-still-lives`); the beat before it, `no-spare`, carries the question.

## The act

The 48 hours after the warning, in hours. The rows add to the last column on every step.

| Step | Label | Protected | Protected, and copying | Without protection | Two days |
|---|---|---|---|---|---|
| 2 | Wait, and work it out later | 36 | 0 | 12 | 48 |
| 3 | The same, with no spare in the server | 12 | 0 | 36 | 48 |
| 4 | Copy it while it still runs | 43 | 5 | 0 | 48 |
| 5 | It dies before the copy is done | 33 | 3 | 12 | 48 |
| 6 | A new disk, and the spare is free again | 38 | 10 | 0 | 48 |

Under the map the reader sets "The card" (3 choices) and "The disk runs on for" (7 choices) and "A spare in the server" (2 choices). The page looks up one of 42 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The card starts to copy at the first SMART error, which is a disk's own warning that it will fail. The sick disk is marked as failed only after the copy has succeeded, so the array doesn't lose its protection. Written for the PERC H755, H750, H355 and H350. [Dell PERC 11 User's Guide, automatic Replace Member with predicted failure](https://www.dell.com/support/manuals/en-ca/perc-h755/perc11_ug/automatic-replace-member-with-predicted-failure?guid=guid-bed78800-38ff-4a4e-9fd2-ac066c04818b&lang=en-us), read 2027-01-01.
- "This prevents the array from reaching degraded state." The guide for the generation before says the same. [Dell PERC H740P User's Guide](https://dl.dell.com/topicspdf/poweredge-rc-h740p_Users-Guide_en-us.pdf), read 2027-01-01.
- The disk that receives the copy has to be a hot spare, a disk that stands ready and would also do for a rebuild. [Dell PERC 11 User's Guide, automatic Replace Member with predicted failure](https://www.dell.com/support/manuals/en-ca/perc-h755/perc11_ug/automatic-replace-member-with-predicted-failure?guid=guid-bed78800-38ff-4a4e-9fd2-ac066c04818b&lang=en-us), read 2027-01-01.
- It has to be switched on in Dell's storage management program: "Auto replace member on predictive failure". [Dell article 000128053, automatic Replace Member, changed 28 October 2024](https://dell.com/SUPPORT/KBDOC/en-in/000128053/dell-perc-controllerens-auto-erc-medlem-udskiftes-ved-forudsigelsesfejl?lang=en), read 2027-01-01.
- If a new disk is put into the old one's slot, the card copies the data back to it, and the spare is a spare again. "A Replace Member operation typically causes a temporary impact to disk performance." [Dell PERC H740P User's Guide](https://dl.dell.com/topicspdf/poweredge-rc-h740p_Users-Guide_en-us.pdf), read 2027-01-01.
- A helper of Dell's advised the opposite in the forum: take the sick disk out of the array first, so "that the bad blocks on the Predicted Failure drive don't get moved to the replacement drive". [Dell Community, replacing a failing disk with perccli, answer of 21 September 2022](https://www.dell.com/community/en/conversations/systems-management-general/perccli-commands-to-replace-a-failing-disk/647f8500f4ccf8a8de3e7732), read 2027-01-01.
- In RAID 5 the other disks hold enough to work out what one failed disk held, and in RAID 6 enough for two. [Dell article 000128635, the different RAID levels](https://www.dell.com/support/kbdoc/en-us/000128635), read 2026-12-31.

**Read elsewhere**

- The cards of the PERC 6 family did it already, in the same words. [Dell PERC 6 User's Guide, page 38 (copy at manualslib.com)](https://www.manualslib.com/manual/600037/Dell-6-Series.html?page=38), read 2027-01-01.

**Worked out from those**

- To rebuild disk 4, the three others are read in full: 12 TB. To copy it, one is read: 4 TB. If the disk dies after 3 of 5 hours, 2.4 TB have been read for nothing, and with the rebuild it is 14.4 TB.

**Chosen for this example**

- Four disks of 4 TB, 5 hours for a copy, 12 for a rebuild, 10 hours of life after the warning, a day until a new disk comes, and the two customers. Some disks last for months after a warning, and some for minutes.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether today's cards do it too. Dell's guide for the PERC 11 cards says so in the same words. A chapter of the same title is listed for PERC 12 and 13, but its page didn't open, so the twin doesn't promise it for those.
- The forum answer that advises the opposite was given in 2022 and not in 2019. Who is right is still open: no page read says what the card does with a place on the sick disk that can't be read. The twin names the objection in a step and among the options.
- In the step without a spare the new disk is ordered when the old one dies, and it comes a day later.
- The shield of the spec is a strip of 48 cells, one for each hour. It is green while the array can bear a dead disk and orange while it can't.
- The false alarm is left out of the facts, because its article was not read again. The options mention it as a question to ask.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story is the one told
- every course fills the two days
- a disk that outlives the copy costs no hour of protection
- without a spare a copy never begins
- the old disk is retired only when the spare has everything
- a copy reads one disk

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
