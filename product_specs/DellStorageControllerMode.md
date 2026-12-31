# Dell PC storage mode: makes Windows lose its own disk when one word in the BIOS is changed, though nothing on the disk has changed

- **Twin:** `DellStorageControllerMode` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellBIOSUpdateBitLocker` stops at a question after an update. The spec for `DellOneTimeBoot` is about where a server looks for a system. The spec for `DellSupportAssistOSRecovery` repairs a Windows that is damaged. Here nothing is damaged, and Windows still doesn't start.

## The idea

In a PC the drive hangs on a small go-between, and in the BIOS stands how it is to behave. There are two ways. In the one, which Dell calls RAID On and sets in the factory, a driver from Intel speaks to the drive. In the other, AHCI or NVMe, Windows does so with its own. Both work well. But when Windows is installed, it looks which way is set and packs only the key for that one. It takes that key along at every start, to open its own disk. Now somebody changes the word in the BIOS. There are good reasons: another drive, another system, advice from the net. The next time, Windows starts, gets out its key, and it doesn't fit. A blue screen appears and says that the boot device can't be reached. It sounds as if the drive were dead. It is whole, and every file is there. One word back, and everything is as before. Whoever doesn't know that installs afresh, and only then is something really gone.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If the mode is changed in the BIOS, Windows may stop with a blue screen and the words INACCESSIBLE BOOT DEVICE | read from Dell, summarised ([article 000216532](https://www.dell.com/support/kbdoc/en-us/000216532/)) |
| Dell names two ways out: install Windows afresh in the new mode, or set the old mode again | read in the same article |
| RAID On is the default | read in the same article |
| Some newer models no longer have the choice in the BIOS | read in the same article |
| In the one mode Windows' own driver is at work, and in the other Intel's, which has to be on the drive already | written in Dell's forum, summarised ([thread on the OptiPlex 9020](https://www.dell.com/community/en/conversations/optiplex-desktops/dell-9020-ahciraid-on-boot-failure/647f8cc8f4ccf8a8ded28d6e)) |
| There is a detour through Safe Mode without installing afresh. Several people say that it worked, and one got into an endless loop | written in Dell's forum, summarised ([thread on the XPS 15](https://www.dell.com/community/XPS/Switching-from-RAID-to-ACHI/td-p/8171593)) |
| Fifty PCs that get the new word overnight by script, and two in fifty for which the detour fails | illustrative |

**Added up:** Fifty PCs. After the change none starts, and all fifty drives are whole. After setting it back all fifty start. With the detour 48 start and 2 don't.

## The picture

No address of a picture was seen. Use a drawing of a drawer with a lock, and two keys. Do not copy anything.

## The map

A drive is drawn as a drawer full of papers, and before it hangs a lock. **The lock has two positions, and a small word above it says which one it is in: RAID On or AHCI.** **In front stands Windows with a bag in its hand, and in the bag is one key, the one that it needed on the day it moved in.** On a shelf behind it lies the other key, for it owns both. **Only, the shelf is inside the drawer.** **Somebody turns the word, and the lock changes its shape. Windows tries its key, and the whole room turns blue.** On the wall it says that the drawer can't be reached, and nobody has touched the papers. **On the left a hand turns the word back, and the drawer opens.** On the right a hand reaches for a big bin, tips out the drawer and puts in a new one with the right lock. A narrow path leads round the lock with a sign: Safe Mode. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-word`. **Ledger:** fifty PCs on one morning: start with their own Windows, blue screen, installed afresh. The total is 50 on every step.

| Step | What happens | Start / blue / afresh | Drives with the old files still on them |
|---|---|---|---|
| 1 | All run in RAID On, as they came | 50 / 0 / 0 | 50 |
| 2 | A script sets AHCI overnight | 0 / 50 / 0 | 50 |
| 3 | Somebody sets the word back | 50 / 0 / 0 | 50 |
| 4 | Or they are all installed afresh in the new mode | 0 / 0 / 50 | 0 |
| 5 | Or they are led through Safe Mode, and the word is changed on the way | 48 / 2 / 0 | 50 |

Step 2 makes the claim: fifty PCs are down, and fifty drives are in perfect order. Step 3 costs a minute at each PC, and yet somebody has to go there, since a PC that doesn't start can't be reached by the script that did it. Step 4 is the cost of not knowing. It works, and it is the only step that destroys anything.

## Components, builds and tour

- **Categories:** drawer, lock, word, bag, key, shelf, blue room, bin, narrow path.
- **Builds:** One PC, changed by hand. Fifty by script. A new PC without the choice.
- **Signature step:** `the-other-key-is-inside-the-drawer`
- **Question:** After a change to the storage mode in the BIOS a PC shows INACCESSIBLE BOOT DEVICE. What should be tried first? A: a new drive. B: setting the old mode again. C: installing Windows afresh. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- The change of the word never touches a file.
- Setting it back always leads to exactly the state before.
- Only installing afresh lowers the last column.

## Open questions

- How often does the detour through Safe Mode fail? Two in fifty is made up. One person in the forum had it happen, and nobody counts those for whom it went well.
- With BitLocker on, a change in the BIOS may ask for the long number as well. Both together would be the worst morning, and it should be read before building.
- Which PCs sold today still have the choice? Dell says that it is missing on some newer ones. The build should name one that has it.
