# PowerVault tape encryption: can lock the only copy of its own keys on a tape that needs those keys

- **Twin:** `DellTapeEncryption` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** The spec for `DellSecureEnterpriseKeyManager` keeps the keys of a server's drives in another building. The spec for `DellDataDomainEncryption` gives old backups a new key. The spec for `DellPowerVaultML3` is about the robot that fetches the tapes. This one is about where the spare keys lie.

## The idea

A tape is easy to carry off, and that is half the point of it. So that a lost box does no harm, the drive locks what it writes. It doesn't write the key on the tape. It writes a name, such as "key 17", and the key itself lies on a separate machine, which hands it over when the robot asks. That is good against thieves. But that machine is a machine like any other. It can burn or break, and then there are fifty sound tapes with a name on each and nobody who knows what belongs to the name. So the machine with the keys is backed up as well. By whom? By the same system that backs up everything, each night, onto a tape. And the robot locks every tape. From then on the spare keys lie in a locked box, and the keys to that box are the ones inside it. Nobody notices for years, because each morning the report says that the backup went well, which is true.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In library-managed encryption a key server supplies the keys, and the library passes them to the drive | read from Dell, summarised ([paper on library-managed encryption](https://i.dell.com/sites/csdocuments/Business_solutions_whitepapers_Documents/en/library-managed-encryption-for-tape.pdf)). The paper is from the time of LTO-4 |
| The key is never stored on the tape. What lies there in clear is a name that leads to the key | read in the same paper |
| "If the keys are lost, the data encrypted with the keys is lost forever" | quoted from the same paper |
| Drives from LTO-4 on can encrypt, and they need software that manages the keys | read from Dell, summarised ([article 000015870](https://www.dell.com/support/kbdoc/en-us/000015870/esg108549-lto-4-hardware-encryption-and-networker)) |
| For the PowerVault ML3, Dell describes how to set up encryption with IBM's key server | read from Dell, summarised ([article 000143520](https://www.dell.com/support/kbdoc/en-pr/000143520/powervault-ml3-sklm-encryption-software)) |
| IBM advises backing up the key store, and says that two key servers can stand in for each other | read from IBM, summarised ([page on recovering from an encrypted tape](https://www.ibm.com/support/knowledgecenter/ssw_ibm_i_73/rzarm/rzarmencryptrecovertape.htm)). It doesn't say on the page that this copy must not be on an encrypted tape |
| That a copy of the keys on a tape locked with the same keys can't be opened | inferred from the rows above |
| 50 tapes, and the key server's backup on the fiftieth | illustrative |

**Added up:** 50 tapes, all whole. Without the key server 0 of them can be read. With one copy of the keys outside the library, 50 of them can.

## The picture

No address of a picture was seen. Use a drawing of a shelf with locked boxes and a key cabinet. Do not copy anything.

## The map

A long shelf holds fifty boxes, each with a padlock and a small label with a number. **On the other side of the room a key cabinet stands on a desk, with a row of hooks, and each hook has a number as well.** A robot arm runs along the shelf. **When it takes a box, it reads the label aloud, and somebody at the cabinet holds out the key.** At night the arm packs a new box. **Into the fiftieth it lays a copy of every key in the cabinet, closes the lid and snaps the padlock shut.** Beside the door a grey envelope lies in a wall safe. In one picture it is empty. **In the other one it holds the same bunch of keys, and it has never been near the robot.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-fiftieth-box`. **Ledger:** the 50 tapes: can be read now, can be read once the keys are back, can't be read by anybody. The total is 50 on every step.

| Step | What happens | Now / once the keys are back / never | Where a second copy of the keys lies |
|---|---|---|---|
| 1 | The library encrypts, and the key server hands out the keys | 50 / 0 / 0 | nowhere |
| 2 | The key server is backed up each night, like everything else | 50 / 0 / 0 | on tape 50, which is locked |
| 3 | The key server is lost in a fire | 0 / 0 / 50 | on tape 50, which is locked |
| 4 | The same day again, with a copy in a safe | 0 / 50 / 0 | in the safe |
| 5 | A new key server is set up and takes the copy in | 50 / 0 / 0 | in the safe |

Step 3 makes the claim: not one tape is damaged, and none can be read, the one with the keys least of all. Step 2 is the dangerous one, because it looks like progress and its ledger is the same as in step 1. The cost of the cure is a copy of all the keys that lies around somewhere. Whoever finds it, and a tape with it, can read everything. It has to be as well guarded as the tapes were supposed to make unnecessary.

## Components, builds and tour

- **Categories:** tape, label, robot, key cabinet, hook, spare key, wall safe.
- **Builds:** One key server, its backup in the library. One key server and a copy outside. Two key servers in two places.
- **Signature step:** `the-key-is-in-the-locked-box`
- **Question:** A library encrypts every tape. The key server is backed up every night onto one of these tapes, and then it breaks. How many tapes can be restored? A: all of them, from that backup. B: all but the last. C: none. Answer: C.

## Tests that only this twin has

- The three figures add to 50 on every step.
- No tape in the model carries a key, only a name.
- Step 2 changes nothing in the ledger compared with step 1.
- In a build with two key servers, step 3 leaves the ledger at 50 / 0 / 0.

## Open questions

- Which key servers does Dell support and sell for its tape libraries today? The article names an IBM product of an older version.
- Does the key server itself refuse, or at least warn, when its backup goes to a tape that it has locked? It wasn't found.
- Keys managed by the backup program instead of the library raise the same question in another place. The twin shows only the library.
- Old tapes outlive key servers. A copy of the keys has to be readable after as many years as the tapes, and nothing was read about that.
