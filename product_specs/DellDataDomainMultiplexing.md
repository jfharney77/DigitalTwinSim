# Backup multiplexing into a Data Domain: shuffles four servers into one stream for the sake of a tape that isn't there, and the vault recognizes nothing

- **Twin:** `DellDataDomainMultiplexing` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellAvamar` asks about every piece before it sends it. `PhysicsDataDomain` works out how much a store saves. `DellPowerProtectDDReadyNode` has two boxes that don't know of each other's pieces. In those the pieces can be recognized. Here every one of them is an old acquaintance and comes in disguise.

## The idea

A tape drive must be fed without a pause, or it stops, winds back and starts again. One server alone is often too slow for it. So backup programs learned to mix: a little from the first server, a little from the second, a little from the third, and out comes one thick stream. That was clever for thirty years. Then the tape was replaced by a vault that works in another way. It cuts what comes in into pieces and looks whether it already has them. From one night to the next almost everything is the same, so it stores almost nothing. But nobody turned off the mixing. Each night the same pieces arrive, chopped up with those of other servers, and every night in another order, because one server is now quicker and now slower. The vault holds each scrap up to the light and has never seen it before. It stores everything again. All the backups are correct, and the vault is full in a month.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Backup programs mix several streams into one for each tape drive, because a tape can take only one and needs a steady flow | read from Dell, summarised ([article 000028900](https://www.dell.com/support/kbdoc/ro-ro/000028900/85680-multiplexing-in-backup-software)) |
| The mixing changes the order from backup to backup, "making it impossible for the system to recognize repeated segments." It can also make compression worse | quoted from the same article |
| It makes restores slower | read in the same article |
| Dell's advice: "Disable multiplexing. It is not supported on any Data Domain." For more speed one adds streams, within the limits of the model | quoted from the same article |
| "Multiplexed data from the backup application results in very poor global deduplication." | quoted from Dell's questions and answers ([article 000022100](https://www.dell.com/support/kbdoc/en-us/000022100/1470-compression-faq)) |
| The first night after the change brings nothing, because the unmixed pieces are new to the vault as well | inferred from the way it works |
| Four servers with 50 pieces each, 190 of the 200 unchanged since the night before | illustrative |

**Added up:** 4 times 50 is 200. If 190 are known, 10 are stored, a twentieth. With mixing it is 200 each night, twenty times as much. Over thirty nights that is 6,000 pieces against 200 and 29 times 10, which is 490.

## The picture

No address of a picture was seen. Use a drawing of a newspaper archive and a pair of scissors. Do not copy anything.

## The map

An archive with a long wall of drawers. Each evening four messengers come with the same four books as the day before, in which a few words have changed. **Before the door is a table, and there somebody cuts the books into strips and pastes them together by turns, one line from each.** What comes in at the door is a single broad ribbon. **At the desk an archivist holds a piece of the ribbon beside a piece from yesterday. Every word in it is known, and the two are still not the same.** So it goes into a new drawer. Behind the archive the wall is being extended. **Over the cutting table hangs an old sign: for the machine in the cellar. In the cellar stands a tape machine under a cloth.** To the left is a second door, and through it the four could go in side by side with their books whole. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `known-words-strange-ribbon`. **Ledger:** the 200 pieces of one night: recognized, stored as new, not yet arrived. The total is 200 on every step.

| Step | What happens | Recognized / new / to come | The vault has taken in since step 1 |
|---|---|---|---|
| 1 | The first evening begins, and the vault is empty | 0 / 0 / 200 | 0 |
| 2 | The four come in mixed. Everything is new, and that is right today | 0 / 200 / 0 | 200 |
| 3 | The second night, almost the same data, mixed in another order | 0 / 200 / 0 | 400 |
| 4 | The mixing is turned off. The first unmixed night is new as well | 0 / 200 / 0 | 600 |
| 5 | The second unmixed night | 190 / 10 / 0 | 610 |

Step 3 makes the claim: 190 of the 200 were already there, and the vault didn't know a single one. Nobody has made a mistake tonight. The habit was made for a machine that now stands under a cloth. Step 4 is the night on which one doubts, for the cure looks just like the illness. It costs a full night's room, and what was stored mixed stays so until it expires. Only the day after shows that it worked. And four streams side by side ask for more of the network and of the vault at once than one did.

## Components, builds and tour

- **Categories:** messenger, book, cutting table, ribbon, drawer, archivist, tape machine, second door.
- **Builds:** A real tape and mixing. A vault and mixing. A vault and four streams. The changeover night by night.
- **Signature step:** `every-word-known`
- **Question:** A vault that stores repeated data only once fills up as if nothing were repeated. The data hardly changes. What should one look for? A: a virus. B: a backup program that mixes several servers into one stream. C: a broken disk. Answer: B.

## Tests that only this twin has

- The three figures add to 200 on every step.
- With mixing, the recognized figure is nought on every night.
- Without mixing, the second night's new pieces are exactly those that changed.
- Every night can be restored whole, mixed or not.

## Open questions

- Is it really nothing at all? Dell says impossible in one article and very poor in the other. Small finds are likely, and the nought is a simplification that the page should admit.
- Does a mixed backup restore more slowly by much? The article says slower and gives no figure.
- Do backup programs of today still mix as delivered when the target is a disk? That should be looked up for Dell's own NetWorker at least.
- Data that is encrypted before it arrives has the same effect for another reason. It could be a build, and no source was read for it here.
