# DellContainerStorageModules

A twin of Container Storage Modules. Its one idea: **A Kubernetes add-on that moves databases off a silent server only after asking the storage array whether that server still writes: if not, it is cut off first; if so, nothing moves and a person must look.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellContainerStorageModules.md`](../product_specs/DellContainerStorageModules.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellContainerStorageModules        # backend :8216, frontend :5389
```

Trace endpoint: `GET /api/silent` (8 steps, the last 6 of them the act, `silent`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-array-knows` (`#tour/the-array-knows`); the beat before it, `silence`, carries the question.

## The act

Where the databases stand, in databases. The rows add to the last column on every step.

| Step | Label | Known to be working | In doubt | On the move | All of them |
|---|---|---|---|---|---|
| 2 | All is well | 12 | 0 | 0 | 12 |
| 3 | One server falls silent | 8 | 4 | 0 | 12 |
| 4 | The module asks the array | 8 | 4 | 0 | 12 |
| 5 | Cut off first, then deleted | 8 | 0 | 4 | 12 |
| 6 | Started on the other two | 12 | 0 | 0 | 12 |
| 7 | Another day, and this server is alive | 8 | 4 | 0 | 12 |

Under the map the reader sets "Dell's module" (2 choices) and "What runs there" (3 choices) and "The silent server" (3 choices). The page looks up one of 18 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Kubernetes calls a server lost after "typically 40 seconds". Dell's test shuts a server down, and the database stays down until an administrator steps in, or until the module moves it. The paper gives no time for the move. [Dell Info Hub, Protect Red Hat OpenShift stateful applications with Dell Container Storage Module on Dell PowerStore](https://www.dell.com/en-us/infohub/articles/protect-red-hat-openshift-stateful-applications-with-dell-container-storage-module-on-dell-powerstore), read 2026-12-29.

**Read elsewhere**

- From Dell's documentation: Kubernetes guarantees "that there will never be two copies of the same StatefulSet Pod running at the same time", so it does not clean up such pods when their server fails. [Dell Container Storage Modules documentation, Resiliency](https://dell.github.io/csm-docs/docs/concepts/resiliency/), read 2026-12-29.
- From Dell's documentation: the module acts only on pods with a label. It works with PowerStore, PowerScale, PowerFlex, PowerMax and Unity XT. It must be switched off while the array is upgraded, and nobody should take its mark off a server by hand. [Dell Container Storage Modules documentation, Resiliency](https://dell.github.io/csm-docs/docs/concepts/resiliency/), read 2026-12-29.
- From Dell's documentation: use either this module or the way Kubernetes has for declaring a server dead, and not both. [Dell Container Storage Modules documentation, Resiliency](https://dell.github.io/csm-docs/docs/concepts/resiliency/), read 2026-12-29.
- From the design page: if this is switched on, the array is asked whether the disks "are still doing I/O. If so, cleanup is aborted". Otherwise the server is cut off from the disks first, and the pods are deleted after that. [Dell Container Storage Modules documentation, version 1, Resiliency design](https://dell.github.io/csm-docs/v1/concepts/resiliency/design/), read 2026-12-29.
- For PowerFlex that question is asked by default. The array notices a lost connection in about two seconds and watches for writes over five. [Dell Container Storage Modules documentation, PowerFlex recommendations](https://dell.github.io/csm-docs/docs/getting-started/installation/helm/modules/resiliency/powerflex), read 2026-12-29.
- In OpenShift an administrator can mark a server as out of service, and its databases then start elsewhere. The page warns against it while the server is still running, because the files can be damaged. [Red Hat, OpenShift 4.21, Detach volumes after non-graceful node shutdown](https://docs.redhat.com/en/documentation/openshift_container_platform/4.21/html/storage/ephemeral-storage-csi-vol-detach-non-graceful-shutdown), read 2026-12-29.
- Kubernetes itself replaces ordinary copies of a program when their server fails. [Kubernetes, ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/), read 2026-12-30.

**Worked out from those**

- 3 times 4 is 12 databases. With one server gone 8 are left, the other two servers take 2 each, and then they carry 6.

**Chosen for this example**

- The three servers with four databases each, and the two bad days.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec does the asking and the cutting off in one step. Here they are two, so that the reader sees the server cut off before anything is started elsewhere.
- The spec asked whether the question about writes is asked by default. For PowerFlex it is. For the other arrays the pages read today say "if enabled", and the twin tells the reader to check.
- The spec asked what the module adds to the way Kubernetes has of declaring a server dead. That way needs a person who has checked, and Dell says to use only one of the two. A category and a use case say so.
- Dell's documentation is on github.io, so those facts are listed under other pages and say that the text is Dell's.
- The person on call is a block on the map, because the difference between the days is whether they are needed.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the twelve databases are all accounted for
- no disk ever has two writers
- a server is cut off before its databases start elsewhere
- without the label or with writes going on nothing moves
- the other two servers end up with six each
- the panel never moves a database that is still being written

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
