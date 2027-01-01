# DellAvamar

A twin of Dell Avamar. Its one idea: **A backup that asks headquarters about each piece before sending it: a branch's terabyte is saved in full every night over a thin line, and has to come back whole when you need it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAvamar.md`](../product_specs/DellAvamar.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAvamar        # backend :8296, frontend :5469
```

Trace endpoint: `GET /api/save` (7 steps, the last 5 of them the act, `save`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `do-you-know-this-one` (`#tour/do-you-know-this-one`); the beat before it, `the-long-first-night`, carries the question.

## The act

What happens to the server's data, in GB. The rows add to the last column on every step.

| Step | Label | Not opened | Read, and headquarters has it | Over the line | Everything on the server |
|---|---|---|---|---|---|
| 2 | The first night: most of it travels | 0 | 300 | 700 | 1,000 |
| 3 | The second night: do you know this one? | 980 | 18 | 2 | 1,000 |
| 4 | A film that headquarters already has | 979 | 19 | 2 | 1,000 |
| 5 | The server burns down, and all of it comes back | 0 | 0 | 1,000 | 1,000 |
| 6 | The night after: all read, nothing sent | 0 | 1,000 | 0 | 1,000 |

Under the map the reader sets "What happens" (2 choices) and "Files that change in a day" (5 choices) and "The line carries, each hour" (4 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Two lists lie on the machine itself. A file found on the first is unchanged and isn't opened. [Dell support article 000019552, Avamar backup performance](https://www.dell.com/support/kbdoc/en-bb/000019552/avamar-client-backup-performance-behavior-and-theory), read 2026-12-30.
- For a piece that isn't on the second list, the program asks the server with a number of 20 bytes. A new piece is "up to 64 KB in size". [Dell support article 000019552, Avamar backup performance](https://www.dell.com/support/kbdoc/en-bb/000019552/avamar-client-backup-performance-behavior-and-theory), read 2026-12-30.
- Typical speeds: about 1 million files an hour to look through, about 100 GB an hour to read and cut. From 0 to 3% of the files change in a day. [Dell support article 000019552, Avamar backup performance](https://www.dell.com/support/kbdoc/en-bb/000019552/avamar-client-backup-performance-behavior-and-theory), read 2026-12-30.
- Without the lists, every file is opened, read and cut again before the program learns that it was sent already. [Dell support article 000014505, Avamar's file cache and hash cache](https://www.dell.com/support/kbdoc/en-ae/000014505/esg94718-how-to-address-avtar-memory-utilization-by-controlling-hash-cache-and-f-cache), read 2026-12-30.
- "The restore process does not perform deduplication on the restored data." It is compressed, sent and unpacked. Dell names a small Avamar server in the branch as the way to a quick restore. [Avamar Operational Best Practices Guide, Backing up clients in remote offices](https://www.dell.com/support/manuals/en-us/avamar-server/av_p_op_best_practices/backing-up-clients-in-remote-offices?guid=guid-cc0f3ffe-8563-4e52-bf47-6be04830ef6c&lang=en-us), read 2026-12-30.
- For a thin line, Dell suggests carrying the first copy to headquarters on a portable disk. [Dell support article 000062988, Avamar over a wide area network](https://www.dell.com/support/kbdoc/el-gr/000062988/avamar-best-practices-when-backing-up-remote-clients-via-a-wide-area-network-wan), read 2026-12-30.
- "Always perform a daily full backup", with up to 99% less traffic. [Avamar data sheet, October 2017](https://www.delltechnologies.com/asset/en-za/products/data-protection/technical-support/h2568-emc-avamar-ds.pdf), read 2026-12-30.
- The newest guides are for version 19.12. [Dell Avamar Info Hub](https://www.dell.com/support/kbdoc/en-us/000287523/dell-avamar-info-hub), read 2026-12-30.
- Dell's own web address for Avamar now shows another product, PowerProtect Data Manager, and does not mention Avamar. No Dell page read here says that Avamar is no longer sold, so ask before you plan with it. [Dell's web address for Avamar](https://www.dell.com/en-nz/dt/data-protection/data-protection-suite/avamar-data-protection-software.htm), read 2026-12-30.

**Read elsewhere**

- The box that was sold with Avamar on it, the Data Store Gen5A, has not been sold since March 26, 2025. The software also runs as a virtual machine. [endoflife.ai, Avamar Data Store Gen5A](https://endoflife.ai/dell-storage/Avamar-Data-Store-Gen5A), read 2026-12-30.

**Worked out from those**

- At 40 GB an hour, 2 GB take 3 minutes, 700 GB take 17.5 hours and 1,000 GB take 25. Compression makes both directions shorter and is left out.

**Chosen for this example**

- The branch: a server with 1,000 GB in 500,000 files, 20 GB of changed files a day of which 2 are new to headquarters, and a line that carries 40 GB an hour. 300 GB of the first copy are known from other machines.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- That a restore sends everything was from memory in the spec. Dell's best practices guide says so in a sentence, read on 2026-12-30.
- The tour's question asks what the second night sends, because a question has to stand just before its answer and the signature step is that night. The spec's question about the restore is answered two steps later.
- In the step with the film the figures are 979, 19 and 2 GB and not 979, 20 and 1: an ordinary day, with one more changed gigabyte that headquarters already has.
- The time to look through the files is shown too. Three minutes is the line's part of the night; on Dell's typical speeds the server itself is busy for 42 minutes.
- Left open: whether Avamar is still offered to new customers. Its web address leads to PowerProtect Data Manager, version 19.12 is current, and no Dell page gave an end.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the whole server
- the nights in order
- an unchanged file is never read while the list exists
- the hours on the line
- a restore always moves the whole server
- the squares add up to the server

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
