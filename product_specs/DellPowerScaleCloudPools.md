# PowerScale CloudPools: sends old files to the cloud and leaves a slip that still looks like the file when the cloud is gone

- **Twin:** [`DellPowerScaleCloudPools/`](../DellPowerScaleCloudPools/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleH710` moves files between disks of the same cluster, and `DellPowerScaleAzure` puts a whole cluster in the cloud. Here a file is in two places at once: its name at home and its content far away.

## The idea

On a cluster lie 100 terabytes of films, and four fifths of them nobody has opened for a year. CloudPools sends these to cheaper storage in the cloud. In the folder everything stays as it was: the same names, the same places. But behind 8,000 of the names there is now only a slip of 8 kilobytes that says where the pieces are. Whoever opens such a file waits a little and gets it. That is the good part, and it is so good that people forget about it. For the slip is the only way to the content, and the content is only in the cloud. If someone in another department ends the contract for an account that nobody seems to use, every slip stays where it is. The folder is as full as ever. It is noticed only when a file is opened.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| An archived file stays visible. On the cluster it shrinks to a stub of 8 KB, called a SmartLink file, which holds a small cache and a map of the pieces | read from Dell, summarised ([paper on CloudPools and Amazon](https://www.dell.com/en-us/infohub/articles/dell-powerscale-cloudpools-and-amazon-web-services)), in a copy from 2026-11-10 |
| The content goes up in pieces of 2 MB, each with a checksum | read in the same paper |
| The stubs are the only way to the archived data and have to be protected from being deleted | read in the same paper |
| If the cloud account is deleted while files still use it, opening them fails | read in the same paper |
| What is read is kept in a local cache for one day by default. Changes are sent up every 9 hours | read in the same paper |
| Fetching a file home for good is called recall and can be started only from the command line. The copy in the cloud stays for another week by default | read in the same paper |
| Files under 32 KB and files that change often should not be archived | read in the same paper |
| Archived files still count towards a user's quota with their full size | read in the same paper |
| A copy made with an ordinary command such as scp is no backup of an archived file | read in the same paper. What exactly is copied then was not read |
| Needs two licences on every node | read in the same paper: SmartPools and CloudPools |
| 10,000 films of 10 GB each, and how many are old | illustrative |

**Added up:** 10,000 files of 10 GB are 100 TB. 8,000 of them are 80 TB, and their stubs take 64 MB, which is less than one part in a million. A film of 10 GB is 5,000 pieces of 2 MB. If 1,000 films are fetched home, 10 TB come down and 7,000 stubs remain.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerScaleH710` twin for the cluster, if it is suitable, and a drawing of the slip and the pieces. Do not copy anything.

## The map

Below stands a shelf with 100 compartments, one for each terabyte, and each has a name plate. **In 20 of them stand film cans, and in 80 lies a slip of paper.** Above hangs a cloud with the same number of cans, taken apart into small tiles. **From every slip a thread goes up to its tiles.** At the side of the cloud is a door with the sign of the provider and a contract on a nail. **To the left stands someone who sees only the name plates, and for them all 100 are the same.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `archive`. **Ledger:** 100 TB of films: whole on the cluster, reachable in the cloud, out of reach. The total is 100 on every step.

| Step | What happens | Cluster / cloud / out of reach | Files shown in the folder |
|---|---|---|---|
| 1 | All films are on the cluster | 100 / 0 / 0 | 10,000 |
| 2 | Whatever was not opened for a year goes up | 20 / 80 / 0 | 10,000 |
| 3 | Someone watches an old film. 5,000 pieces come down and stay for a day | 20 / 80 / 0 | 10,000 |
| 4 | A project starts again, and 1,000 films are fetched home for good | 30 / 70 / 0 | 10,000 |
| 5 | A contract is ended that seemed to belong to nobody | 30 / 0 / 70 | 10,000 |

Step 2 makes the claim, and the last column is its proof: four fifths have left, and the folder has not changed. Step 5 is the cost, and it has the same proof. The number that calmed everyone in step 2 is the same number that warns nobody now.

## Components, builds and tour

- **Categories:** cluster, stub, cache, pieces, cloud account, contract, policy, recall, snapshot, licences, network line.
- **Builds:** A film archive that is seldom asked. A firm with many small documents, where archiving saves hardly anything. A cloud of its own in the next room on ObjectScale, where no one else ends the contract.
- **Signature step:** `gone-and-still-listed`
- **Question:** 8,000 films were sent to the cloud. How does the list in the folder change? A: 8,000 names disappear. B: it stays as it is. C: the names get a new ending. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The number of names in the folder is 10,000 on every step, whatever happens to the content.
- Reading a file never changes where it belongs. Only a recall does.
- No file under 32 KB is ever archived in the twin.

## Open questions

- What does the person see who opens a file when the account is gone? Dell says that it fails. The words of the message were not found.
- Does the cluster notice by itself that the account no longer answers, and whom does it tell? If it does, step 5 needs an alarm.
- How does the cost of fetching compare with the saving? The provider charges for what comes down, and the twin counts only terabytes.
