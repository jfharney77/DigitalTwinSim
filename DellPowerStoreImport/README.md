# DellPowerStoreImport

A twin of PowerStore import. Its one idea: **A volume that moves to a new storage array while programs go on using it: both arrays get every write until somebody says done, so until then you can still turn back.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerStoreImport.md`](../product_specs/DellPowerStoreImport.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerStoreImport        # backend :8398, frontend :5571
```

Trace endpoint: `GET /api/both-ways` (8 steps, the last 6 of them the act, `both-ways`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-old-one-still-counts` (`#tour/the-old-one-still-counts`); the beat before it, `button-lights-up`, carries the question.

## The act

Where the newest 10 TB are, in TB. The rows add to the last column on every step.

| Step | Label | Only on the old system | The same on both | Only on the new system | The whole volume |
|---|---|---|---|---|---|
| 2 | The servers move first | 10 | 0 | 0 | 10 |
| 3 | Half of it has been copied | 5 | 5 | 0 | 10 |
| 4 | Both are equal, and the button lights up | 0 | 10 | 0 | 10 |
| 5 | Three days of work later | 0 | 10 | 0 | 10 |
| 6 | One could turn back now | 10 | 0 | 0 | 10 |
| 7 | The button is pressed | 0 | 9 | 1 | 10 |

Under the map the reader sets "How far" (3 choices) and "Written since" (4 choices) and "New writes passed back" (2 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- At the start the servers' paths are turned to the PowerStore. "A background copy of the data from the source system to the PowerStore system starts." [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.
- "Any new writes from the clients are made to PowerStore and forwarded to the source system to ensure rollback." [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.
- The last step is called cutover. It is allowed only when both systems are equal. After it the copying and the forwarding stop. "Once the systems cut over, there is no rollback." [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.
- "Cancel allows you to cancel the import process with the click of a button and change the active path back to the source." What had been copied is removed. [Dell PowerStore, Importing External Storage to PowerStore Guide](https://dl.dell.com/topicspdf/pwrstr-import_en-us.pdf), read 2027-01-01.
- "Any I/O failures or network outages can cause import to fail during any of the states." [Dell PowerStore, Importing External Storage to PowerStore Guide](https://dl.dell.com/topicspdf/pwrstr-import_en-us.pdf), read 2027-01-01.
- Without an interruption it works only with a helper program on each server, called a host plug-in. "A reboot might be required as part of the installation of the host plug-in." Without the helper there is a short interruption when the paths are turned. [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.
- Old systems it takes volumes from: Dell's Unity, SC, PS, VNX2, XtremIO, VMAX3 and PowerMax, and NetApp AFF. Since PowerStoreOS 4.0 there is a general way for others, without the helper. [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.
- When file shares are imported and somebody reads what hasn't been copied yet, "PowerStore recalls the data from the source". [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.
- The paper's advice: "Anticipate performance impacts during import". [Dell PowerStore: Migration Technologies](https://www.dell.com/en-us/infohub/articles/dell-powerstore-migration-technologies), read 2027-01-01.

**Worked out from those**

- When both are equal, the 10 TB are there twice, so 20 TB are in use for 10. A day after the last step, with 1 TB written anew, 9 TB are still the same on both and 1 TB is only on the new one.

**Chosen for this example**

- The volume of 10 TB, half of it copied after a day, 1 TB written anew in three days and another 1 TB after the last step, and the two customers. That volumes are read from the old system like file shares as long as they haven't been copied is an assumption of the story.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step was added in which one really turns back, because the way back is the idea and the spec only speaks of it.
- The reads of what hasn't been copied yet were from memory in the spec. Dell's paper describes them for file shares and not for volumes, so the twin marks them as an assumption.
- Whether each write waits for both systems was not found. The paper only says to expect an effect on speed, and the twin says no more than that.
- No limit was found for how long one may wait before the last step. Dell's guide names none.
- If the old system fails in the middle, the import fails. What becomes of the half that was only there isn't said, and the twin names it as a risk.
- New writes are passed back without the helper program too, by Dell's paper. Whether that holds for the general way for other makers' systems was not found, so the buyer with such a system is told to ask.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story is the one told
- before the button nothing is ever only on the new system
- the button is lit only when nothing is only on the old one
- after the button what is the same on both only shrinks
- passing back is what keeps the old one whole

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
