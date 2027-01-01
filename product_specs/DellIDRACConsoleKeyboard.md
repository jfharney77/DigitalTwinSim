# iDRAC console keyboard: passes on which key was pressed and not which letter was meant, so a right password arrives wrong behind a row of stars

- **Twin:** `DellIDRACConsoleKeyboard` · **Family:** management · **Status:** proposed
- **Nearest twin:** `DellIDRACVirtualMedia` lends the server a disc from far away. The spec for `DellIDRACNameCheck` turns people away at the iDRAC's own door. `DellDisplayPeripheralManager` passes one keyboard to a second computer. This one is about two keyboards with the same keys and other letters on them.

## The idea

Somebody sits in Munich and types into a server in another city, through a window in the browser. The picture of the server's screen is there, and the keys work. They enter the password, and it is wrong. They enter it again, slowly, and it is wrong. At the server itself, with the keyboard that stands in the rack, it is right. The reason is a small one. A keyboard doesn't know any letters. It reports that the sixth key in the second row was pressed, and the computer looks up in a table what is printed there. On a German keyboard that is a Z, and on an American one a Y. Both ends have such a table, and if they aren't the same, every key arrives and some of the letters don't. In a text one would see it at once. A password shows stars, and a star looks right whatever is under it. So people look for the fault in the password, set a new one with even more special signs in it, and it gets worse, for the special signs are just what moves from country to country.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A Turkish keyboard gave wrong signs in the iDRAC9 console, and with an American setting it worked. The thread stayed unsolved | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/systems-management-general/different-keyboard-layout-works-wrong-on-idrac9-launch-window/67f630a602f4c965a991b624)) |
| Others report the same with Swedish and Swiss German keyboards. A moderator says that the console usually assumes an American one | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/systems-management-general/idrac-problem-with-virtual-console-and-keyboard/647f784ff4ccf8a8de6651e1)) |
| The advice there: set the server's own layout to match one's keyboard, or click the signs on the console's keyboard on the screen | read in the same thread |
| On an R720 the layout in the console followed the system that was running on the server | read in Dell's forum, summarised ([thread](https://www.dell.com/community/PowerEdge-Hardware-General/iDRAC7-in-R720-German-keyboard-layout-in-virtual-console-but/td-p/4786536)) |
| A second trap with the same look: the console may open with Caps Lock on, unseen. Pressing it twice helps | read from Broadcom about its ESXi system, summarised ([article 432145](https://knowledge.broadcom.com/external/article/432145)) |
| That a keyboard reports keys and not letters | from memory. It is how USB keyboards work |
| What four German signs turn into on an American layout: Z and Y change places, the hyphen becomes a slash, the question mark an underscore | from memory |
| The password "Zylinder-77?" | made up for this page |

**Added up:** the password has 12 signs. Four of them lie on another key: Z, y, the hyphen and the question mark. Eight arrive right. What the server gets is "Yzlinder/77_", and it shows 12 stars for it.

## The picture

No address of a picture was seen. Use a drawing of two typewriters joined by a wire. Do not copy anything.

## The map

Two typewriters stand far apart, and one wire joins them. **On both the keys lie in the same places, and on four of them there is a different letter on the left than on the right.** A hand presses a key on the left. **Along the wire runs a small slip with a number, and no letter on it.** On the right the key with this number goes down by itself and prints what it has. **Above the right machine hangs a board with twelve stars, and behind it, where only the viewer can see, stand the twelve signs, four of them in red.** On a table between the two lies an open book with two columns, one for each country. A little apart there is a field for a name, which has no stars. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `same-key-other-letter`. **Ledger:** the 12 signs of the password: right, wrong behind stars, wrong and visible. The total is 12 on every step.

| Step | What happens | Right / wrong behind stars / wrong and visible | The server says |
|---|---|---|---|
| 1 | At the rack, with the keyboard the server was set up with | 12 / 0 / 0 | come in |
| 2 | From far away, with a German keyboard and a server that expects an American one | 8 / 4 / 0 | wrong password |
| 3 | The same typed into the field for the name | 8 / 0 / 4 | nothing, but one can read it |
| 4 | The server is set to the German layout | 12 / 0 / 0 | come in |
| 5 | That night a colleague with an American keyboard types it | 8 / 4 / 0 | wrong password |

Step 2 makes the claim: twelve keys were pressed, twelve arrived, and the password is wrong. Step 3 costs nothing and shows it within seconds, as long as one wipes the field afterwards and nobody is looking on. Step 4 helps, and step 5 is its price. A server has one table, and the people who come to it in the night may have several keyboards. A long password of letters and digits that lie the same everywhere avoids all of it.

## Components, builds and tour

- **Categories:** two typewriters, wire, number, book with two columns, stars, field for the name, keyboard on the screen.
- **Builds:** Both ends alike. German typed and American expected. American typed and German expected. Signs clicked on the screen.
- **Signature step:** `twelve-stars-four-of-them-wrong`
- **Question:** A password works at the server itself and not through the iDRAC's console. What does one try first? A: set a new password with more special signs. B: type it where it can be read. C: restart the server. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- The number of keys that arrive is always the number that were pressed.
- With the same layout at both ends no sign is wrong.
- A password made only of signs that lie the same in both columns is right on every step.

## Open questions

- Who decides in iDRAC9 and iDRAC10, the browser, the iDRAC or the system on the server? The threads give three answers. Somebody should try it with one server and two keyboards.
- What holds before a system runs, in the setup menus? Probably the American layout, but nothing was read.
- Do the letters with dots, such as ä, arrive as another sign or not at all? The reports differ, and the example avoids them for this reason.
- The example must stay a made-up password. No real one may be typed into the twin.
