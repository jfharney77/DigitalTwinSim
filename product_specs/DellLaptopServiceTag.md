# A laptop's Service Tag: lives on the system board, so a repaired laptop has no name until somebody types the old one in, once

- **Twin:** `DellLaptopServiceTag` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellOwnershipTransfer` is about the owner's name on a contract. `DellTPMModule` ties secrets to a board. `DellLifecycleController` gives a replaced card its predecessor's settings. The spec for `DellLaptopESIM` has a phone plan that stays in the broken machine. Here the machine itself forgets who it is.

## The idea

Every Dell laptop has a Service Tag, a short row of letters and digits on its underside. By it Dell knows how the laptop was built, what cover it has and what has been repaired. The company knows it by the same row. But the label on the underside is only the printed form. The laptop itself reads its name from a memory on the system board. When the board breaks and a new one goes in, it comes from the factory nameless. So everything is the same, the case, the disk, the owner, and the laptop starts up like something from the assembly line that has never left it. It asks who it is. Now somebody has to read the label, if it is still legible, and type it in. People who have done it say that one can do so only once. Afterwards the field is shut. Whoever mistakes an eight for a B has christened it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A PC whose system board was replaced can start in Manufacturing Mode, a setting for the factory that leaves out tests. The errors it shows then are expected and don't mean a fault | read from Dell, summarised ([article 000150614](https://www.dell.com/support/kbdoc/en-uk/000150614/optiplex-manufacturing-mode)) |
| If the field for the Service Tag is empty, one enters it in the start-up settings and saves | read in the same article |
| The tag is on a label on the computer and also on the original packing | read in the same article |
| "it only allows one time modification" | quoted from a user in Dell's forum ([thread](https://www.dell.com/community/en/conversations/inspiron/service-tag-has-not-been-programmed-cannot-boot-system/647f8781f4ccf8a8de6bd691)). Dell's article doesn't say it |
| In another thread the label was gone. A user answered that the field takes any row of letters one likes, and that the old name is lost with the old board | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/inspiron/manufacturing-mode-after-motherboard-change/6939740572c11a30abfaf18c)) |
| After such a repair Windows may ask for the recovery key if the disk is encrypted | read from Dell, summarised ([article 000177564](https://www.dell.com/support/kbdoc/en-ie/000177564/motherboard-questions-replacements-and-issues-resolution?lang=en)) |
| A tag has seven characters | from memory |
| Six lists that know the laptop by its tag | illustrative |

**Added up:** six lists are Dell's page for drivers, the cover, the repair history, the company's inventory, its management program and the lending book. With a blank name none of them finds the laptop. With one wrong letter five find nothing, and one finds another machine.

## The picture

No address of a picture was seen. Use a drawing of a person with a name badge and an empty passport. Do not copy anything.

## The map

A laptop lies on its lid, opened from below. **On the inside of the lid is a worn label with a row of seven signs, and the third is half rubbed away.** In the middle sits a new, shining board. **On the board is a small window with seven empty places, and beside it a key that turns in one direction only.** The old board lies next to it, broken in the corner, and in its window the seven signs can still be read, but it is never switched on again. **From the small window six threads go out to six books on a shelf, and all of them hang loose.** On the table stands the cardboard box that the laptop came in, with the same row on its side, sharp and clean. Somebody was about to throw it away. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `seven-empty-places`. **Ledger:** the 6 lists that know the laptop by its tag: find it, find nothing, find another machine. The total is 6 on every step.

| Step | What happens | Find it / nothing / another | Chances to type it in |
|---|---|---|---|
| 1 | The laptop before the repair | 6 / 0 / 0 | not needed |
| 2 | It has a new board. It starts up, shows strange messages and asks for a name | 0 / 6 / 0 | 1 |
| 3 | One sign on the label can't be read. Somebody looks on the old box | 0 / 6 / 0 | 1 |
| 4 | The seven signs are typed in, checked and saved | 6 / 0 / 0 | 0 |
| 5 | The same repair without the box, and with one sign guessed wrong | 0 / 5 / 1 | 0 |

Step 2 makes the claim: nothing of the owner's has changed, and as far as any list goes this laptop has vanished. Its identity was a few bytes on the part that broke. Step 4 is a minute's work. Step 5 shows why it should be a careful minute. The laptop runs just as well under a wrong name. It is found out at the next repair, when Dell looks up the cover and sees another machine with another owner. A field that can be written once would keep thieves from renaming a stolen laptop. The same rule is hard on whoever makes a slip of the finger.

## Components, builds and tour

- **Categories:** laptop, label, new board, old board, window with seven places, key, list, box.
- **Builds:** A repair by Dell with the name put in. A repair at home with a good label. A worn label and a box. A wrong sign.
- **Signature step:** `asks-who-it-is`
- **Question:** After a new system board a laptop starts with odd messages and no Service Tag. What has happened? A: the new board is faulty. B: the name was on the old board and has to be entered again. C: the laptop was stolen. Answer: B.

## Tests that only this twin has

- The three figures add to 6 on every step.
- The tag on the label and the one in the window are two separate values.
- Once the window is written, no step changes it.
- A wrong sign never changes how the laptop itself runs.

## Open questions

- Is it really only once? That comes from users, and it may differ by model and year. Dell's technicians may have a way to correct it, and support should be asked.
- Does a board that Dell's own technician brings also come blank, and who types? Most owners will never see step 2, and the page should say so.
- Could the twin teach somebody to give a stolen laptop a clean name? It names no tool and no trick and should stay that way.
- The recovery key for the disk belongs to the same afternoon. `DellBIOSUpdateBitLocker` tells that part, and a link is enough.
