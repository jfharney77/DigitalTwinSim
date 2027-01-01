# DellNVMePrepareToRemove

A twin of PowerEdge Prepare to Remove. Its one idea: **A button that asks the operating system to let go of a fast drive before you pull it: a lamp blinks when it is safe, if the drive is idle and a small helper program was ever installed.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellNVMePrepareToRemove.md`](../product_specs/DellNVMePrepareToRemove.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellNVMePrepareToRemove        # backend :8387, frontend :5560
```

Trace endpoint: `GET /api/ask-first` (7 steps, the last 5 of them the act, `ask-first`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `blink-means-now` (`#tour/blink-means-now`); the beat before it, `too-quick`, carries the question.

## The act

The 1,000 writes, in writes. The rows add to the last column on every step.

| Step | Label | On the drive | Still on their way | Lost | Everything the program has written |
|---|---|---|---|---|---|
| 2 | The server is writing | 900 | 100 | 0 | 1,000 |
| 3 | Somebody pulls the drive | 900 | 0 | 100 | 1,000 |
| 4 | Asked first, and the lamp blinks | 1,000 | 0 | 0 | 1,000 |
| 5 | Pulled, and the server runs on | 1,000 | 0 | 0 | 1,000 |
| 6 | The helper was never installed | 900 | 100 | 0 | 1,000 |

Under the map the reader sets "What you do" (3 choices) and "Who uses the drive" (3 choices) and "Writes on their way" (4 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The current helper, version 6, still has the function on the 17th generation of PowerEdge servers, with Windows, Linux and VMware ESXi. [Dell, iDRAC Service Module Unified Support Matrix, iSM 6.x](https://www.dell.com/support/kbdoc/en-us/000358329/idrac-service-module-unified-support-matrix-ism-6-x-x-x), read 2026-12-30.
- All activity on the drive must be stopped to prevent data loss. The operation itself stops the background activity. [Dell, iDRAC Service Module 3.4 User's Guide](https://dl.dell.com/topicspdf/idrac-service-module-v34_Users-Guide_en-us.pdf), read 2026-12-30.
- The operation checks whether the drive is idle. It fails if the drive is busy, and a drive that holds the operating system is refused. The answer is written in the server's log. [Dell, Prepare to remove an NVMe device using iDRAC Service Module 3.6](https://www.dell.com/support/contents/en-in/videos/videoplayer/prepare-to-remove-an-nvme-device-using-idrac-service-module-36/1704728785576715276), read 2026-12-30.
- Behind a SAS or SATA disk is a controller that stays in the server when the disk is pulled. A fast drive, called NVMe, has its controller on board, so it goes along with the drive. Pulling a drive that the system runs from is likely to bring the system down. [Dell, NVMe Hot-Plug Challenges and Industry Adoption](https://dl.dell.com/manuals/common/DfD_-_NVMe_Hot-Plug_Challenges_and_Industry_Adoption.pdf), read 2026-12-30.
- Pulling a drive that is in use, without telling Linux first, may lose data. The paper is from the time of Red Hat Enterprise Linux 8.2. [Dell, NVMe surprise removal on PowerEdge servers running Linux](https://dl.dell.com/manuals/common/NVMe_surprise_removal_on_Dell_EMC_PowerEdge_servers_running_Linux_operating_systems_whitepaper_en-us.pdf), read 2026-12-30.
- On the XE9780 and XE9785 an entry may appear in the log when a drive is removed. Dell says that it can be ignored. [Dell, PowerEdge XE9780, XE9785: event on hot removal of NVMe drives](https://www.dell.com/support/kbdoc/en-au/000375913/poweredge--xe9780---&), read 2026-12-30.
- A drive has two lamps. The left one shows traffic. The right one shows the drive's state, and blinks green twice a second when the drive is made ready for removal. [Dell, PowerEdge: The meaning of LEDs on HDDs](https://www.dell.com/support/kbdoc/en-us/000413096/poweredge-what-is-the-meaning-of-leds-on-physical-drives-pd?lang=en), read 2026-12-31.

**Read elsewhere**

- Dell's guide to the iDRAC8: "To prevent data loss, you must use the Prepare to Remove operation before physically removing a device." It stops what is going on with the drive and makes its lamps blink. Then the drive may be pulled while the server runs. [Dell iDRAC8 user's guide, page 213, at a manuals site](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=213), read 2026-12-30.
- The iDRAC Service Module, a helper program, has to be installed and running. The operation runs at once, and it can't be chosen while other jobs are waiting. Drives that are cards in a slot are left out. [Dell iDRAC8 user's guide, page 213, at a manuals site](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=213), read 2026-12-30.
- With VMware ESXi the machines on the drive are turned off, its store is unmounted and the drive is detached before it is pulled. Pulling without this is supported only as a precaution against a mistake, and only with nothing being read or written. [Broadcom Knowledge Base, article 78297](https://knowledge.broadcom.com/external/article?legacyId=78297), read 2026-12-30.
- On Linux, a write that is reported as done "does not make any guarantee that data has been committed to disk". Those are the writes counted here. To be sure, a program has to ask for it with a second call, and that call reports an error if the data didn't arrive. [Linux manual page, write(2)](https://man7.org/linux/man-pages/man2/write.2.html), read 2026-12-31.

**Worked out from those**

- Of 1,000 writes 900 are on the drive and 100 are still in the server's memory. Pull the drive now, and one in ten is lost.

**Chosen for this example**

- The 1,000 writes, the 100 on their way and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has the helper wait for the last writes. Dell's video and guide say more: the programs that use the drive have to be stopped first, and the request fails if the drive is busy or holds the operating system. So in the twin the program is stopped, the last writes land, and only then the button is pressed.
- The spec asked whether the helper is still needed with the iDRAC10. Dell's table for helper version 6 lists the function for the 17th generation of servers, which has the iDRAC10. The chapter in the iDRAC10's own guide couldn't be read.
- The spec asked what a sudden removal does under Linux today. Dell's paper on it opened this time and says that data may be lost if the drive is in use, but it covers systems of 2020.
- The lost writes are those that the system had already called done while they were in memory, and the text says so.
- The map draws an older disk behind a controller card as a comparison. No figure is attached to it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story has the numbers of the spec
- the figures add to 1000 on every step
- after a request that was answered no write is ever lost
- without the helper the request is never answered
- the drive with the operating system is refused
- the lamp never blinks while a write is on its way
- the squares on the drive are the writes

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
