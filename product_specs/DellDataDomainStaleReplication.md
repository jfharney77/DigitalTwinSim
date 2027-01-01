# Data Domain replication: goes on keeping what the other site hasn't fetched yet, even when the other site has been sold

- **Twin:** `DellDataDomainStaleReplication` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellPowerScaleSnapshotIQ` keeps what somebody deletes, because a date hasn't come. `DellDataDomainCloudTier` frees little because pieces are shared. `DellPowerScaleSyncIQ` copies the deleting as well. This one keeps things for somebody who will never come.

## The idea

A backup store sends its copies to a second one in another town. For this it keeps a bookmark: so far the other has got everything. What lies behind the bookmark it mustn't throw away, even if its time is up, for the other still wants to fetch it. That is sensible, and as a rule it is a matter of hours. Then the second site is closed. The machine is switched off and taken away, and everybody is at the farewell party. Nobody tells the first one. It keeps the bookmark and waits. Every night new backups come, every week the cleaners go through, and at each old piece they see a label: still wanted. So they leave it. After some months the store is full. People look for what is taking up the room, and find nothing, because what takes up the room has long been deleted. They delete more, and that disappears behind the same bookmark. In the end they throw away backups that they still need, and not a byte is won by it. It takes one command, and that command sounds so final that nobody likes to type it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "If a replication context lags, it can cause old data to be held on disk on the source system." On the side that receives, it takes no extra room | read from Dell, and quoted in part ([article 000054303](https://www.dell.com/support/kbdoc/en-us/000054303/data-domain-how-to-resolve-issues-with-high-space-utilisation-or-a-lack-of-available-capacity-on-data-domain-restorers-ddrs)) |
| In one case the store that received had been switched off and deleted, and its entry was never removed. An expired snapshot of about 403,000 GiB, counted before squeezing, stayed locked | read from Dell, summarised ([article 000296945](https://www.dell.com/support/kbdoc/en-us/000296945/cannot-delete-snapshot-softlocked-by-replication-context)) |
| `replication status` shows up to what moment the other side is in step. An old date there is the sign | read in the first article, summarised |
| `replication break` ends the connection. Dell writes that it turns the replication off for good | read in both articles |
| Whoever connects again after that may have to send everything anew, unless a snapshot is left that saves them from it | read in the first article |
| Cleaning that wins no room has other causes too, such as snapshots that nobody needs and backup programs that keep more than one thinks | read from Dell, summarised ([article 000015007](https://www.dell.com/support/kbdoc/en-py/000015007/71716-cleaning-not-recovering-disk-space)) |
| The 200 TB and how fast they fill | illustrative |

**Added up:** 200 TB, of which 120 are needed and 80 are free. In three and a half months 70 TB expire and can't go, and 10 are left. Somebody throws 30 TB of needed backups after them: 90 needed, 100 held, and still 10 free.

## The picture

No address of a picture was seen. Use a drawing of a left-luggage office. Do not copy anything.

## The map

A left-luggage office with long shelves. **On many of the suitcases there is a label: "will be fetched".** Behind the counter stands a patient clerk, and every week a cleaner comes with a trolley, reads the labels and pushes the trolley out again empty. **In the window one sees the road to the next town, and at its end the house is gone, and only the foundations are left.** On the counter stands an old telephone that no longer gives a tone. **A customer with a red face brings their own good suitcase and puts it out to be thrown away, so that there is room at last, and the clerk kindly sticks the same label on it.** On the wall hangs a stamp under a glass cover with the words "for good", and the dust on the glass shows that nobody has dared. On the shelf there is room for just one more suitcase. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `will-be-fetched`. **Ledger:** the store's 200 TB: needed, expired and held, free. The total is 200 on every step.

| Step | What happens | Needed / held / free | In step with the other up to |
|---|---|---|---|
| 1 | Both stores run, and the copies arrive | 120 / 0 / 80 | last night |
| 2 | The other site is closed. A month later | 120 / 20 / 60 | a month ago |
| 3 | After three and a half months it is getting tight | 120 / 70 / 10 | three and a half months ago |
| 4 | In their need people delete 30 TB that they would still need | 90 / 100 / 10 | three and a half months ago |
| 5 | The connection is ended, and the cleaners come | 90 / 0 / 110 | nobody any more |

Step 4 makes the claim: 30 TB of good backups are gone, and there isn't one byte more room. Nobody can be blamed for caution with the command in step 5. If the other store is only switched off for a move, one throws away with it what has to be sent again over a thin line for weeks. So the question before it isn't about the store at all. It is: does the other one still exist?

## Components, builds and tour

- **Categories:** suitcase, label, clerk, cleaner, road, foundations, telephone, stamp under glass.
- **Builds:** The other runs and keeps up. The line is too thin, and it lags. The other is switched off for a move. The other has been sold.
- **Signature step:** `thirty-thrown-after-seventy`
- **Question:** A backup store is full, and deleting old backups brings no room. What is worth a look first? A: whether it is still waiting for another store to fetch them. B: whether the disks are too slow. C: whether the nightly backups should be stopped. Answer: A.

## Tests that only this twin has

- The three figures add to 200 on every step.
- While the connection stands, deleting never makes more room than there was.
- After it is ended and cleaned, nothing that has expired is held.
- Ending it deletes no backup that is still needed.

## Open questions

- Does the store report by itself that its partner hasn't been in step for weeks? One would expect an alert, and the articles mention none. If there is one, the story needs somebody who overlooks it.
- Does deleting really win nothing at all? What came in after the last common state may be free to go. The trace takes the simplest case, and a test would show the rest.
- There are several kinds of replication, and the articles describe them one by one. The page should be about one of them, for folder trees.
- How long does the cleaning take after step 5? It can be days, and the trace should say so once it is known.
