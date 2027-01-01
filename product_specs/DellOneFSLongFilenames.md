# PowerScale long file names: count a name in bytes and not in letters, so a limit that English never meets stops a Japanese name at 85

- **Twin:** `DellOneFSLongFilenames` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellOneFSFilenameCase` has two names that one system takes for the same. `DellPowerScaleSyncIQ` copies a folder to another town. `DellOneFSSmallFiles` changes how much room a file takes. This one is about the length of a name, and about who is hit by a rule that looks the same for everybody.

## The idea

A file's name on a PowerScale may be 255 long. Most people have never met that limit and never will, for who gives a file a name of four lines? But 255 of what? Not letters. Bytes. An English letter takes one, so for English the two are the same, and nobody needs to know the difference. A Hebrew letter takes two. A Japanese or Chinese sign takes three, and some rarer ones take four. So the same rule gives an office in Chicago 255 letters and one in Osaka 85, and a name with date, customer and subject may well reach that. Since version 9.3 the limit can be raised to 1,024 bytes. It is an open gate and not a swinging one. The feature can't be turned off again. And the copy in the other town has to open its own gate too, or the nightly copy stops before it has moved a single file.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| By default a name may have 255 bytes and 255 characters | read from Dell, summarised ([article 000343370](https://www.dell.com/support/kbdoc/en-us/000343370/synciq-fails-with-error-maximum-file-name-length-support-differs?lang=en)) |
| "some international languages use up to 4 bytes per character", so 255 bytes can be as few as 63 characters. Dell names Chinese, Hebrew, Japanese, Korean and Thai | read in Dell's paper, summarised ([paper](https://www.dell.com/en-us/infohub/articles/powerscale-onefs-long-filename-support-1)) |
| With the feature on, a name may have up to 1,024 bytes and 255 characters. It is set for a folder and came with OneFS 9.3 | read in the same paper |
| "the long filename feature cannot be disabled" | quoted from the same paper |
| If one of two clusters has it on and the other not, the copying between them fails with "Maximum file name length support differs between the source and target" | quoted from the article |
| The copying stops before any file is transferred | read in the paper |
| Older ways of reaching the files keep the old limit. A name that is too long for them is cut, gets a code at its end and loses its ending, such as .pdf | read in the same paper |
| A Japanese sign usually takes three bytes, a Hebrew letter two | from memory, from the way the common code for letters works |
| A thousand files, of which 100 have names between 86 and 200 Japanese signs | illustrative |

**Added up:** 255 bytes at one byte a letter are 255 letters, at two 127, at three 85, and at four 63. The new limit fits the worst case: 255 signs of four bytes are 1,020 bytes, and 1,024 is just enough.

## The picture

No address of a picture was seen. Use a drawing of a ruler over name plates. Do not copy anything.

## The map

A hall with a gate, and over the gate a bar. Files come as people who carry their names before them as a row of blocks. **For an English name each block is one unit wide, and for a Japanese one each block is three.** **Beside the gate stands a ruler with 255 marks, and it measures the width of the row and not the number of blocks.** An English name with 200 blocks passes under it. A Japanese one with 90 doesn't. Behind the hall a road leads to a second hall in another town, and that has a gate and a ruler of its own. A van waits between them. **The driver compares the two rulers before loading, and if they differ the van stays empty.** On the lever that lengthens the ruler is a tooth, as on a ratchet: it goes one way. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `what-the-ruler-measures`. **Ledger:** the 1,000 files of an office that is moving in: in both towns, only in the first, not let in. The total is 1,000 on every step.

| Step | What happens | Both / first only / outside | Longest Japanese name |
|---|---|---|---|
| 1 | 600 files with English names come in, and the van copies them | 600 / 0 / 400 | 85 signs |
| 2 | 400 with Japanese names follow. 300 are short enough, and 100 are refused | 900 / 0 / 100 | 85 signs |
| 3 | Long names are allowed in the first town. The 100 come in | 900 / 100 / 0 | 255 signs |
| 4 | The nightly van sees two different rulers and doesn't leave | 900 / 100 / 0 | 255 signs |
| 5 | The second town allows them too, and the van runs again | 1000 / 0 / 0 | 255 signs |

Step 2 makes the claim: the rule is the same for all, and it stops only one language. Nobody decided that. It follows from measuring in a unit that was made for English. Step 4 is the bill for having repaired one end only. Since the van leaves with nothing at all, that night's short names stay uncopied too. The cost of step 5 is that there is no way back. And some programs still measure with the old ruler, so a name that is now allowed can reach them cut off and without its ending.

## Components, builds and tour

- **Categories:** hall, gate, ruler, row of blocks, van, second hall, lever.
- **Builds:** English names only. Japanese names and the old limit. Long names in one town. Long names in both.
- **Signature step:** `counted-in-bytes-not-letters`
- **Question:** A limit of 255 bytes applies to every file name. A Japanese sign takes three bytes. How many signs may a Japanese name have? A: 255. B: 85. C: 765. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- A name is let in exactly when its bytes and its signs are both within the limits.
- If the two towns differ, the van carries nothing, short names included.
- Once long names are allowed in a town, no later step takes that back.

## Open questions

- Dell's own pages don't quite agree on the far side: one place says its limits must be the same, another that the feature only has to be on. Step 5 works with either.
- What does a person see when a name is refused? The paper names an error only for restoring a backup to an older version.
- How common are names of more than 85 signs? The 100 of 1,000 is made up, and a real office would have fewer.
- Three towns in a chain are worse, by the paper: only the first step is checked, and the third town can fail without a word. That could be a build of its own.
