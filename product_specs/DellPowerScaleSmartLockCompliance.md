# PowerScale SmartLock compliance mode: throws the cluster's master key away on the first day, and nobody can ever ask for it back

- **Twin:** [`DellPowerScaleSmartLockCompliance/`](../DellPowerScaleSmartLockCompliance/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellDataDomainRetentionLock`](DellDataDomainRetentionLock.md) is about a date that can't be brought forward. [`DellIDRACLockdown`](DellIDRACLockdown.md) is a lock whose key hangs beside it. Here it isn't a file that is locked first but the administrator.

## The idea

A lock on a file is only as good as the person who can take it off. On nearly every computer there is an account that may do everything, and it is called root. Whoever has it can put back the clock, take the lock program apart or reach past it. American rules for stockbrokers therefore ask for storage in which that is impossible even for its owner. SmartLock has a mode for this. It is chosen while the cluster is being set up, before the first file is on it, and in that moment root is switched off for good. In its place comes an account with a list of what it may do. Files can then be locked so that no one at all can delete them. It can't be tried out on a Friday. There is no way back to an ordinary cluster, not even by removing the licence.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The mode is chosen at the first set-up, and the licence has to be there then | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000016960/emc14003804-new-feature-in-7-0-smartlock-compliance-mode)), written for OneFS 7.0 and later |
| Root can't sign in any more. An account named `compadmin` may carry out a fixed list of commands | read in the same article |
| A cluster in this mode can't go back to the ordinary one. Taking away the licence doesn't bring root back | read in the same article |
| A locked file can't be deleted before its time by anybody, `compadmin` included | read in the same article |
| It has a clock of its own that neither root nor `compadmin` can change | read from Dell, summarised ([best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-smartlock-best-practices)), in a copy from 2026-12-17 |
| In the ordinary mode, "enterprise", root stays, and there is a way to delete locked files early. It is off by default | read in the same paper |
| Dell advises the strict mode only if a law asks for it, and a trial on a test cluster first | read in the same paper |
| The paper also speaks of converting to the strict mode later. The article knows only the first set-up | read in both. They seem to belong to different versions |
| 300 TB, 120 of them records for six years | illustrative |

**Added up:** 120 TB of locked records, 60 TB of ordinary files and 120 TB free are 300. A thief with the only administrator's password gets the 60 and not the 120. An owner who wants an ordinary cluster needs a second one, and has to keep the first for six years.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerScale` twin for the nodes, if it is suitable, and a drawing of the key. Do not copy anything.

## The map

In the middle is a building with many rooms, and all their doors have a lock. **Beside the entrance is an empty hook, with the outline of a large key on the wall behind it.** Next to it hangs a small bunch with a list. **It opens the kitchen, the lift and the cellar. The archive is not on the list.** On the archive door is a clock without hands for setting it. **In front of it stand two figures, the thief and the owner, and neither gets in.** Outside runs a deep ditch with the key at the bottom. A second building, drawn faintly, stands across the road. It is the only way out for anyone who changes their mind. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `keyless`. **Ledger:** 300 TB: locked, can be deleted, free. The total is 300 on every step.

| Step | What happens | Locked / can be deleted / free | Who could delete a locked file |
|---|---|---|---|
| 1 | The mode is chosen at set-up. Root is gone | 0 / 0 / 300 | there is none yet |
| 2 | Records and ordinary files come in, and the records are locked for six years | 120 / 60 / 120 | nobody |
| 3 | A thief has the administrator's password and deletes whatever can be deleted | 120 / 0 / 180 | nobody |
| 4 | The ordinary files come back from the backup. A tool that needs root is to clean up, and is refused | 120 / 60 / 120 | nobody |
| 5 | The company no longer needs the strict mode and asks to have it switched off | 120 / 60 / 120 | nobody |

Step 3 makes the claim, and the first figure hasn't moved. Steps 4 and 5 are the cost. They look alike and are not. In step 4 a tool is missing, and that can be lived with. In step 5 it is the owner who stands outside, on a day when nobody is attacking.

## Components, builds and tour

- **Categories:** set-up, licence, root, compadmin, list of commands, clock, locked folders, copy to a second cluster, ordinary mode.
- **Builds:** A stockbroker who needs it by law. A hospital in the ordinary mode with locked folders. A firm that chose the strict mode because it sounded safer.
- **Signature step:** `the-key-is-in-the-ditch`
- **Question:** The strict mode is no longer needed. How does one get rid of it? A: remove the licence. B: ask Dell for root. C: build a new cluster and copy. Answer: C.

## Tests that only this twin has

- The three figures add to 300 on every step.
- No step before the end of the period lowers the first figure.
- There is no setting that brings root back.
- With the ordinary mode and early deletion switched on, step 3 can also hit the locked files.

## Open questions

- Can an ordinary cluster be turned into a strict one today? One source says only at set-up, the other speaks of an upgrade. The version has to be settled.
- What can Dell's own support still do in such a cluster? For a serious fault this is the first question an owner will ask.
- Can the whole cluster be wiped and set up anew, with the locked files gone? A lock against deletion may not be one against starting over.
