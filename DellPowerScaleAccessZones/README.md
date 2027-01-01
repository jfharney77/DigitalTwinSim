# DellPowerScaleAccessZones

A twin of PowerScale access zones. Its one idea: **A wall through one storage cluster so that number 1001 is one person again: two firms with their own lists of people share the disks and never each other's files.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleAccessZones.md`](../product_specs/DellPowerScaleAccessZones.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleAccessZones        # backend :8386, frontend :5559
```

Trace endpoint: `GET /api/two-doors` (7 steps, the last 5 of them the act, `two-doors`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-number-two-people` (`#tour/one-number-two-people`); the beat before it, `same-door`, carries the question.

## The act

The 1,000 people of both firms, in people. The rows add to the last column on every step.

| Step | Label | Reach their own files and no others | Can't get in | Can open somebody else's | Everybody |
|---|---|---|---|---|---|
| 2 | Only the first firm is in | 600 | 400 | 0 | 1,000 |
| 3 | The second firm comes in by the same door | 900 | 0 | 100 | 1,000 |
| 4 | Each firm gets a zone of its own | 1,000 | 0 | 0 | 1,000 |
| 5 | One folder is laid across the wall | 900 | 0 | 100 | 1,000 |
| 6 | Each side gets its own copy | 1,000 | 0 | 0 | 1,000 |

Under the map the reader sets "How they share the cluster" (4 choices) and "Numbers on both lists" (6 choices) and "The disk writes down" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Each zone has its own part of the folder tree and its own services that say who somebody is. Dell's newer papers call it a multi-tenant access zone. [Dell, PowerScale OneFS: Authentication, Identity Management, and Authorization](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization), read 2026-12-30.
- If the numbers of users and groups overlap, some users could reach files that weren't meant for them. Dell's advice is to keep the ranges apart. [Dell, PowerScale OneFS: Authentication, Identity Management, and Authorization](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization), read 2026-12-30.
- What is written on the disk depends on the user. As delivered, OneFS writes the number for somebody who has a real one, for example from a UNIX list. For somebody known only to a Windows directory it writes a Windows identity. [Dell, PowerScale OneFS: Authentication, Identity Management, and Authorization](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization), read 2026-12-30.
- Up to 50 zones on a cluster, and up to 500 from OneFS 9.16 if only NFS is used. [Dell, PowerScale OneFS: Authentication, Identity Management, and Authorization](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization), read 2026-12-30.
- A zone can ask only one Active Directory domain, and Dell recommends at most one of each kind of directory service for a zone. [Dell PowerScale: Design and Considerations for SMB Environments](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h17463-powerscale-design-and-considerations-for-smb.pdf), read 2026-12-30.
- Two zones may overlap, and should only where data must be shared. If they ask different directories, Windows identities should be written on the disk and not numbers. [Dell PowerScale: Design and Considerations for SMB Environments](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h17463-powerscale-design-and-considerations-for-smb.pdf), read 2026-12-30.
- The zone called System should be kept for running the cluster and not for files. [Dell PowerScale: Design and Considerations for SMB Environments](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h17463-powerscale-design-and-considerations-for-smb.pdf), read 2026-12-30.
- In Dell's forum a guide is quoted in 2015: a zone's folder must not be the same as another zone's or lie inside it, apart from System. An answer there says that the rule had changed before and would change again. [Dell Community, Impact of having same path for two Access zones](https://www.dell.com/community/Isilon/Impact-of-having-same-path-for-two-Access-zones/td-p/7125809), read 2026-12-30.
- Over NFS in its plain form, called AUTH_SYS, "the UID will be included in every NFS operation and checked by the server". Whoever makes an account with the same number on another computer reaches the same files. [Dell PowerScale OneFS: NFS Design Considerations and Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-nfs-design-considerations-and-best-practices), read 2026-12-31.

**Worked out from those**

- 600 and 400 make 1,000 people. 50 numbers used twice are 100 people, one in ten. A folder of 10 TB kept twice costs 10 TB more.

**Chosen for this example**

- The two firms, their people, the 50 numbers, the folder of 10 TB and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked what is usual on the disk. Dell's paper says it: a real number is written for users who have one, and a Windows identity for users known only to a Windows directory. So the story's two firms use UNIX lists, and the panel lets the reader change to Windows identities, which puts nobody at risk.
- The spec has the overlap as a broken rule. Dell's newer paper on Windows shares says that overlapping zones are supported and should be used only to share data. The twin shows the overlap as allowed and risky.
- Whether OneFS gives a warning when zones overlap wasn't found. The chapter exists in the 9.7 guide, and its text couldn't be read.
- In the step with the shared folder the twin counts all 100 people as at risk. That is the most it can be, since only owners of files in that folder are touched, and the text says so.
- Each square of people stands for ten.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story has the numbers of the spec
- the figures add to 1000 on every step
- apart nobody opens a strangers file however many numbers are used twice
- in an overlap never more than two people for each number
- the same list on both sides or a windows identity puts nobody at risk
- the disk writes the same number before and after the wall
- the squares are the people
- the panel never puts more people at risk than there are

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
