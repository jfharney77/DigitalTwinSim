# DellTPMModule

A twin of PowerEdge TPM 2.0 module. Its one idea: **A small card that ties a server's secrets to one board: a thief gets nothing, and after an honest repair the server asks for a number that somebody had to write down.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellTPMModule.md`](../product_specs/DellTPMModule.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellTPMModule        # backend :8361, frontend :5534
```

Trace endpoint: `GET /api/bound` (8 steps, the last 5 of them the act, `bound`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-repair-looks-like-a-theft` (`#tour/a-repair-looks-like-a-theft`); the beat before it, `eight-of-twelve`, carries the question.

## The act

What the twelve servers do at their next start, in servers. The rows add to the last column on every step.

| Step | Label | Start by themselves | Ask for the key | Must be installed anew | Servers |
|---|---|---|---|---|---|
| 3 | Twelve servers, and all of them start | 12 | 0 | 0 | 12 |
| 4 | Eight keys go into the safe | 12 | 0 | 0 | 12 |
| 5 | A board breaks, and a new one goes in | 11 | 1 | 0 | 12 |
| 6 | Somebody types in the key | 12 | 0 | 0 | 12 |
| 7 | A board breaks in one of the other four | 11 | 0 | 1 | 12 |

Under the map the reader sets "What happens" (3 choices) and "Servers it happens to" (5 choices) and "Keys in the safe" (5 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "The TPM plug-in module is cryptographically bound to that particular system board after it is installed." The manual of the R760 says so, and the film on the R750 as well. [Dell PowerEdge R760 Installation and Service Manual, Upgrading the Trusted Platform Module](https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/upgrading-the-trusted-platform-module?guid=guid-c90730a8-c19e-4e99-9042-bf7aec12490f&lang=en-us), read 2026-12-30.
- "Any attempt to remove an installed TPM plug-in module breaks the cryptographic binding, and the removed TPM cannot be installed on another system board." [Dell support film, How to install TPM on PowerEdge R750](https://www.dell.com/support/contents/en-vc/videos/videoplayer/how-to-install-tpm-on-poweredge-r750/1700839778818070032), read 2026-12-30.
- The card is held by a plastic rivet and by a screw, for which a security Torx bit comes with it. [Dell support film, How to install TPM on PowerEdge R750](https://www.dell.com/support/contents/en-vc/videos/videoplayer/how-to-install-tpm-on-poweredge-r750/1700839778818070032), read 2026-12-30.
- Dell still lists the card, as Trusted Platform Module 2.0 V6, for the R660, R760, R7625, T560, XE9685L and many others. No price stands there. [Dell Trusted Platform Module 2.0 V6](https://www.dell.com/en-in/shop/dell-trusted-platform-module-20-v3/apd/461-aaiv/networking), read 2026-12-30.
- A security notice, last changed in April 2026, names a TPM 2.0 in the newer R670 and R770 as well. Whether it is a card with a screw there wasn't found. [Dell security advisory DSA-2025-232, TPM 2.0 firmware](https://www.dell.com/support/kbdoc/000331010/dsa-2025-232-security-update-for-dell-poweredge-server-for-a-trusted-platform-module-tpm-2-0-firmware-vulnerability), read 2026-12-30.
- From version 7.0 U2 on, VMware's ESXi seals its settings with the TPM. "The configuration can only be accessed with the same TPM chip used initially." After a change of parts the server can stop with a purple screen. Dell names the processor and the clock battery as examples. [Dell support, Prepare TPM enabled VMware ESXi host for hardware change to avoid purple screen](https://www.dell.com/support/kbdoc/en-au/000318876/poweredge-vsphere-esxi-&), read 2026-12-30.
- The recovery key has 16 groups of six digits and can be read out beforehand with one command. "If the recovery key is not available, the only option is to reinstall ESXi." [Dell support, Prepare TPM enabled VMware ESXi host for hardware change to avoid purple screen](https://www.dell.com/support/kbdoc/en-au/000318876/poweredge-vsphere-esxi-&), read 2026-12-30.
- After a new board or a new card the key is typed in at the start. Then one command saves the settings again. [Dell support, How to recover the secure ESXi configuration](https://www.dell.com/support/kbdoc/000220179), read 2026-12-30.
- Windows does the same with BitLocker: after a new board it asks for the recovery key. Dell advises suspending BitLocker before the change. [Dell support, BitLocker prompting for recovery key after motherboard replacement](https://www.dell.com/support/kbdoc/en-au/000131541/bitlocker-prompting-for-recovery-key-after-motherboard-replacement), read 2026-12-30.

**Read elsewhere**

- It can't go back on the old board either: "the removed TPM cannot be reinstalled or installed on another system board". [Dell EMC PowerEdge R640 manual, page 162, on ManualsLib](https://www.manualslib.com/manual/3325648/Dell-0g8dw.html?page=162), read 2026-12-30.
- "The TPM Module must be replaced only while installing new system board." So a new board brings a new card with it. [Dell PowerEdge R760 Installation and Service Manual, page 297, on ManualOwl](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=297), read 2026-12-30.
- VMware names the same case: "you replaced the motherboard or the TPM device, or both". "You must have the recovery key to recover the configuration." [VMware vSphere 8.0 Security, recover the secure ESXi configuration](https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-security/GUID-30DA8CC1-5D9F-4025-B5DB-6D592B6BD9B4.html), read 2026-12-30.

**Worked out from those**

- 16 groups of six digits are 96 digits. For twelve servers, at a minute each, reading the keys out takes twelve minutes. Virtual machines on shared storage aren't touched, since only the server's own settings are sealed. That the new card holds the seal once the settings are saved again is concluded from the two articles.

**Chosen for this example**

- The twelve servers, the eight keys in the safe, one broken board a year, a minute for a key, ten minutes to type one in, four hours for a new installation, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The main sentence about the bond now comes from Dell's own manual of the R760, and not only from a copy of an older one.
- The spec drew disks with locks. With ESXi it is the server's settings that are sealed, so the map shows those, and the disks beside them are simply whole.
- A step about a thief was added before the story, so that the reader has seen what the card is good for.
- Dell's advice to look up the key before the change is in the articles. Whether a technician asks for it wasn't found, so the twin tells the owner to have it ready.
- Open: whether the servers of the newest generation still have a card with a screw. A security notice names a TPM in them, but no manual for them could be read.
- VMware's page, Dell's page on BitLocker and the manual page on ManualOwl came from stored copies without a date.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- there are twelve servers on every step
- the steps say what the spec says
- a card that was taken out works on no board
- after a change of board no sealed server starts by itself
- only the note decides whether a server can be saved
- the server of the story stands where its key does
- the key has 96 digits and twelve keys take twelve minutes
- the disks are whole on every step

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
