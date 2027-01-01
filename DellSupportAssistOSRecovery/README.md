# DellSupportAssistOSRecovery

A twin of SupportAssist OS Recovery with BIOSConnect. Its one idea: **A repair system in a room of its own on a PC's drive: when the drive itself is dying the firmware fetches the same helper from Dell over the network, and your files are not in it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSupportAssistOSRecovery.md`](../product_specs/DellSupportAssistOSRecovery.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSupportAssistOSRecovery        # backend :8305, frontend :5478
```

Trace endpoint: `GET /api/recover` (7 steps, the last 5 of them the act, `recover`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-toolbox-was-in-the-same-house` (`#tour/the-toolbox-was-in-the-same-house`); the beat before it, `the-easy-ones`, carries the question.

## The act

What becomes of the hundred PCs, in PCs. The rows add to the last column on every step.

| Step | Label | Running, with all their files | Running, files gone | Not running | PCs that didn't start |
|---|---|---|---|---|---|
| 2 | The helper from the room next door | 55 | 0 | 45 | 100 |
| 3 | The helper's room is damaged too | 65 | 15 | 20 | 100 |
| 4 | A new drive with nothing on it | 65 | 27 | 8 | 100 |
| 5 | The same hundred without internet | 55 | 0 | 45 | 100 |
| 6 | Running again, but where is the key? | 45 | 47 | 8 | 100 |

Under the map the reader sets "What is wrong" (3 choices) and "The way to Dell" (3 choices) and "Keys to encrypted drives" (3 choices). The page looks up one of 27 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The helper starts by itself when the PC "fails to boot into Windows several times in a row", or by hand through the F12 menu. [Dell support, Using BIOSConnect to Boot to SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition), read 2026-12-30.
- It is first looked for on the drive. If that copy doesn't start, "BIOSConnect automatically connects to Dell's servers". Dell also names a drive that was replaced with a new one. [Dell support, Using BIOSConnect to Boot to SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition), read 2026-12-30.
- The download is "about 1-2 GB in size". The article says 5 to 10 minutes, and 20 to 30 on a slow line. [Dell support, Using BIOSConnect to Boot to SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition), read 2026-12-30.
- It takes Wi-Fi with a password, or a cable, which it finds by itself. BIOSConnect and SupportAssist OS Recovery both have to be switched on in the firmware's settings. [Dell support, Using BIOSConnect to Boot to SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition), read 2026-12-30.
- Most models since 2018 have it. It is for Windows only, not for Linux. [Dell support, Using BIOSConnect to Boot to SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition), read 2026-12-30.
- The helper checks and mends the start files and the health of Windows. A reset "permanently deletes all data on the hard drive". Files can be copied away before. An encrypted drive asks for its BitLocker key. [Dell support, SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177401), read 2026-12-30.
- The way through the cloud installs the latest version of Windows. For a rescue stick made in this way Dell asks for a USB drive with at least 24 GB free. [Dell support, SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177401), read 2026-12-30.
- Dell computers with Qualcomm processors aren't supported. [Dell support, SupportAssist OS Recovery](https://www.dell.com/support/kbdoc/en-us/000177401), read 2026-12-30.
- Until June 2021 BIOSConnect didn't check properly whether the server it had reached was Dell's. Dell mended that with a firmware update for each model. [Dell security advisory DSA-2021-106](https://www.dell.com/support/kbdoc/en-us/000188682), read 2026-12-30.

**Read elsewhere**

- The BitLocker recovery key is a number of 48 digits. It may be kept in the owner's Microsoft account, in a work or school account, or by the company's own IT. [Microsoft, Find your BitLocker recovery key](https://support.microsoft.com/en-us/windows/6b71ad27-0b89-ea08-f143-056f5ab347d6), read 2026-12-31.

**Worked out from those**

- 55 + 25 + 12 + 8 = 100 PCs. Of the 25 with both rooms damaged 10 can be repaired and 15 have to be reset.

**Chosen for this example**

- Who among the hundred has which fault, how many of them can be repaired, and the 20 whose key is lost.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked how the firmware knows that the download comes from Dell. A security advisory of Dell's says that this check was faulty and was mended in June 2021, so a fact and an option about keeping the firmware up to date were added.
- The question is about a drive that is dying and not about a new, empty one, because the empty drive is the step after the signature step.
- Whether it can cope with a hotel's sign-in page wasn't found. The page about the hotel says that this has to be tried.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the whole hundred
- without a network no pc gets more than its own drive can give
- a reset pc never counts as one with its files
- no download mends dead hardware
- the helper comes from dell only when the room is no use and the line works

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
