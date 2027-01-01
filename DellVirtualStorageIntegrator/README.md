# DellVirtualStorageIntegrator

A twin of Virtual Storage Integrator. Its one idea: **A plug-in that lets VMware's administrator hand deleted space back to the array at once: 4 TB are free in one book and in use in the other until somebody reads it out, and what Windows deletes on a thick disk stays unseen.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellVirtualStorageIntegrator.md`](../product_specs/DellVirtualStorageIntegrator.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellVirtualStorageIntegrator        # backend :8298, frontend :5471
```

Trace endpoint: `GET /api/return` (7 steps, the last 5 of them the act, `return`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `two-books-one-shelf` (`#tour/two-books-one-shelf`); the beat before it, `they-agree`, carries the question.

## The act

The array's 20 TB, in TB. The rows add to the last column on every step.

| Step | Label | In use | Deleted, still held | Free to give away | The whole shelf |
|---|---|---|---|---|---|
| 2 | An ordinary Friday | 12 | 0 | 8 | 20 |
| 3 | Four terabytes are deleted | 8 | 4 | 8 | 20 |
| 4 | A day later, left alone | 8 | 1.84 | 10.16 | 20 |
| 5 | The same Friday, with the plug-in | 8 | 0 | 12 | 20 |
| 6 | Monday: Windows deletes something | 7 | 1 | 12 | 20 |

Under the map the reader sets "Deleted in VMware" (4 choices) and "Who tells the array" (3 choices) and "You look again after" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A plug-in for VMware's own management screen. The newest version Dell lists is 10.11.1.0. Security updates for it are dated August and November 2026. [Dell support, VSI for VMware vSphere Web Client](https://www.dell.com/support/product-details/en-mg/product/vsi-for-vmware-vsphere-web-client/resources/articles), read 2026-12-30.
- Version 10.6 has chapters for PowerFlex, PowerMax, PowerStore, Unity and XtremIO, one called Space Reclamation on Datastores and one on managing storage access. [Dell VSI for VMware vSphere Client 10.6, Product Guide, contents](https://www.dell.com/support/manuals/en-us/vsi-for-vmware-vsphere-web-client/vsi_pub_product_guide_10_6/introduction), read 2026-12-30.
- Version 10.0 runs "space reclamation tasks" on PowerStore from inside VMware. The plug-in is a small virtual machine of its own. [Dell developer blog, VSI 10.0 and PowerStore](https://dell.com/community/en/conversations/developer-blog/powerstore-dell-virtual-storage-integrator-100-vsi/647fa042f4ccf8a8de53ffd8), read 2026-12-30.
- A task can run now, daily, weekly or monthly, one for each volume. Several at once are "not recommended because it causes heavy I/O operations". Read in the guide for version 7.4, from 2018; the text of the same chapter for version 10 could not be read. [Dell EMC VSI for VMware vSphere Web Client 7.4, Product Guide](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu90063.pdf), read 2026-12-30.
- In the same old guide the storage administrator can set how much space one user may take, on one family of arrays. [Dell EMC VSI for VMware vSphere Web Client 7.4, Product Guide](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu90063.pdf), read 2026-12-30.
- "Windows automatically issues UNMAP", but for thick virtual disks it is "not supported". On PowerMax VMware's standard speed is 26 MB a second. [Dell PowerMax and VMware VAAI white paper](https://delltechnologies.com/asset/en-us/solutions/infrastructure-solutions/technical-support/h8115-powermax-vmware-vaai-wp.pdf), read 2026-12-30.
- In the same old guide the person who looks after an array keeps the credentials for it, and gives other users the right to read or to change, or refuses it. [Dell EMC VSI for VMware vSphere Web Client 7.4, Product Guide](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu90063.pdf), read 2026-12-31.

**Read elsewhere**

- VMware gives space back by itself on its newer volumes (VMFS 6). The standard setting, called low, does 25 to 50 MB a second. [VMware vSphere 8, Space Reclamation Requests from VMFS Datastores](https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-storage/GUID-BC1A172C-E649-4812-B8B2-A9E45AC97051.html), read 2026-12-30.
- Many systems inside a virtual machine can pass their own deletions on, if the machine's disk is a thin one, which takes space only as it is filled. [VMware vSphere 8, Space Reclamation Requests from Guest Operating Systems](https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-storage/GUID-5E1396BE-6EA8-4A6B-A458-FC9718E2C55B.html), read 2026-12-30.

**Worked out from those**

- 4 TB at 25 MB a second take 160,000 seconds, which is 44 hours. After 24 hours 2.16 TB have come back and 1.84 have not. 8 + 1.84 + 10.16 = 20.

**Chosen for this example**

- The shelf of 20 TB, what is written and deleted on it, and that the plug-in is done the same evening. No speed for it was found.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that VMware never hears what Windows deletes. VMware's and Dell's pages say that it does when the virtual disk is thin. Step 5 therefore happens on a thick disk, where they say it does not, and a thin disk is named as the cure.
- The schedule by day, week and month was read only in the guide for version 7.4. Version 10 has the chapter, but its text could not be read, and the twin says so.
- No page gives a speed for the plug-in, so "the same evening" is an example and marked as one.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the shelf is twenty on every step
- the five steps of the story
- deleting never changes what the array can give away in the same step
- nothing comes back that vmware still counts as used
- the background way is never faster than its setting
- what windows deleted reaches neither vmware nor the plug in
- the schools small deletions come back in two hours
- the panel opens on the story

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
