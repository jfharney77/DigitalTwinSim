# Container Storage Modules: moves an application off a dead server only after asking the storage whether the server is really dead

- **Twin:** [`DellContainerStorageModules/`](../DellContainerStorageModules/README.md) · **Family:** platform · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerFlex` rebuilds data when a server is lost, and here no data is lost. The spec for `DellPowerEdgeXR4000` settles a tie between two servers with a third vote. This one asks a witness that already knows, the storage array.

## The idea

Kubernetes runs applications in small units called pods, and when a server goes silent it starts them elsewhere. It makes one exception. A pod with a numbered place and a disk of its own, such as a database, is left where it was, because the silent server might be alive and still writing. Two copies writing to one disk would ruin it. So the database waits for a person to say that the server is dead. The array can answer that. It sees every server's connection and every write. Dell's module asks it, cuts the silent server off from the disk, and only then lets the pod start somewhere else. If the array says that the server is still writing, it does nothing.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Kubernetes "does not clean up StatefulSet Pods if the node executing them fails", since it never runs two of the same | read from Dell's documentation, summarised ([resiliency](https://dell.github.io/csm-docs/docs/concepts/resiliency/)) |
| The module finds pods on a failed server, takes away the server's access to the disks, deletes the pods by force and marks the server so that nothing new lands on it | read from the same page |
| Before that it can ask the array whether the disks are "still doing I/O". If they are, it stops | read from Dell, summarised ([design, version 1 of the documentation](https://dell.github.io/csm-docs/v1/concepts/resiliency/design/)) |
| It works with PowerStore, PowerScale, PowerFlex, PowerMax and Unity XT, and only for pods that carry a label | read from Dell's documentation, summarised (first page) |
| Switch it off while the array is being upgraded. Do not take the mark off a server by hand, because that can damage data | read from the same page |
| Kubernetes calls a server lost after "typically 40 seconds" | read from Dell, summarised ([paper on OpenShift and PowerStore](https://www.dell.com/en-us/infohub/articles/protect-red-hat-openshift-stateful-applications-with-dell-container-storage-module-on-dell-powerstore)) |
| Three servers with four databases each | illustrative |

**Added up:** 3 x 4 = 12 pods. One server lost leaves 8. The other two take 2 each and then carry 6.

## The picture

- **What happens to a database when its server fails:** [Dell's page](https://www.dell.com/en-us/infohub/articles/protect-red-hat-openshift-stateful-applications-with-dell-container-storage-module-on-dell-powerstore), [the drawing](https://i.dell.com/assetlink/img/global/7468-016-v1-dl12ukob-original.png), titled as the recovery workflow.

The address comes from Dell's page; the drawing was not looked at. It shows a sequence and not a machine. Pair the servers, the pod, the disk and the array. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Three servers in a row with four pods in each. Below them **the array with twelve disks**, and a line from each pod to its own disk. Above, Kubernetes, whose lines to the servers are thin and can go quiet. **The module sits between the two and has one question mark, which it sends down and not across.** A cut line is drawn with a gap. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `silent`. **Ledger:** pods: working and known to work, in doubt, on the move. The total is 12 on every step.

| Step | What happens | Working / in doubt / on the move |
|---|---|---|
| 1 | Three servers, four databases each | 12 / 0 / 0 |
| 2 | One server goes silent. Plain Kubernetes leaves its four databases where they are and waits for a person | 8 / 4 / 0 |
| 3 | With the module. The array reports no connection and no writes. The server is cut off from the four disks, and the pods are deleted | 8 / 0 / 4 |
| 4 | They start on the other two servers, with the same disks and the same data | 12 / 0 / 0 |
| 5 | Another day. A server loses its office network and goes on writing. The array says so, and the module leaves the four alone | 8 / 4 / 0 |

Step 3 makes the claim. Step 5 is its other half: the ledger looks like step 2, and doing nothing is right this time. The cost is that a person is still needed on that day, and that every application depends on the array giving a straight answer.

## Components, builds and tour

- **Categories:** pods with and without a place of their own, disks and who may use them, how a server is judged, cutting off, marks and labels, the arrays, the other modules of the family, upgrades.
- **Builds:** A shop with databases in OpenShift on a PowerStore and nobody at night. A team whose applications keep nothing on disk, which Kubernetes moves by itself and which needs none of this.
- **Signature step:** `the-array-knows`
- **Question:** A server has gone silent. The array reports that it is still writing. Should its database be started elsewhere? A: yes, at once. B: no. C: yes, with a new disk. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- No disk ever has two writers. The test goes through every moment of every step.
- A server is always cut off before its pods start elsewhere, never after.
- Pods without the label stay in doubt in every run.

## Open questions

- How long steps 3 and 4 take. Dell's pages give no measured time, so the twin shows no clock.
- Whether asking about writes is on by default and works on all five arrays. The page that describes it is from the first version of the documentation.
- Step 5 needs the server's line to the array to be alive while its line to Kubernetes is dead. With storage over the same network cards both would go, and then step 3 applies.
- Newer versions of Kubernetes have a way to declare a server dead by hand. The page should say what the module adds to that.
