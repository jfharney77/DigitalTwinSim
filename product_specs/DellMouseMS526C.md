# Dell Pro 5 Wired Fingerprint ESS Mouse (MS526C): is let in where other plug-in fingerprint readers are turned away

- **Twin:** [`DellMouseMS526C/`](../DellMouseMS526C/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeID` shows a fingerprint kept in a chip inside the laptop, out of reach of everything else. The question here is what happens when the reader is not inside, and hangs on a cable that anybody can pull.

## The idea

Windows has a strict way of signing in with a finger, called Enhanced Sign-in Security. It trusts only a reader that compares the finger by itself and can prove who it is. For years that meant readers built into laptops. If you had a desktop, you had the choice: a reader on a cable, and the strict way switched off, or the strict way and a PIN. In 2026 Microsoft opened a door for readers on a cable, if they carry a certificate that is burnt in at the factory. This mouse has one. It compares the finger in its own chip and tells the PC only yes or no, over a sealed line. What follows from that is easy to forget. Your finger is known to this mouse and to no other. If you sit down at the next desk, you type your PIN.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 45 dollars, with a cable, up to 6,000 dpi, for either hand | read in the press, summarised ([Thurrott](https://www.thurrott.com/windows/windows-11/337041/dell-sells-a-windows-hello-ess-compatible-mouse)) |
| Only sensors that match on the sensor are allowed. They carry a certificate from Microsoft, "burned into the device during manufacturing", and talk to Windows in a protected session | read from Microsoft, summarised ([ESS](https://learn.microsoft.com/en-my/windows-hardware/design/device-experiences/windows-hello-enhanced-sign-in-security)) |
| Setting it up removes older fingerprints and passkeys that were made without this protection. The setting counts for the whole PC | read from the same page |
| With the protection on, other readers and all cameras on a cable may not work. You can switch it off for their sake | read from Microsoft, summarised ([help page](https://support.microsoft.com/en-au/windows/security/using-third-party-fingerprint-readers-cameras-with-windows-hello)) |
| When the door was opened: February 2026 by one report, an update of 28 July 2026 by another | read in the press, summarised ([Thurrott](https://www.thurrott.com/windows/windows-11/337041/dell-sells-a-windows-hello-ess-compatible-mouse), [Petri](https://petri.com/?p=778757)) |
| The fingerprint is stored in the mouse and does not travel | inferred from matching on the sensor |
| 100 desktops | illustrative |

**Added up:** 100 mice at 45 dollars are 4,500 dollars.

## The picture

Dell's product page returned a list of other mice, and no address of a picture was seen. Pair the two buttons, the wheel, the sensor for the finger behind it and the cable. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A mouse, large, from above, with **a small vault under the sensor**. A cable leads to a PC, and in the PC there is **a walled room with one door and a guard who asks for a certificate**. Next to it lies an old reader, whose line ends at the guard. Along the line from the mouse runs **a single word, yes or no, and never a picture of a finger**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `certificate`. **Ledger:** 100 people at their desks: sign in by finger with the protection, by finger without it, by PIN. The total is 100 on every step.

| Step | What happens | Protected / not / PIN |
|---|---|---|
| 1 | Desktops with the protection on and no reader | 0 / 0 / 100 |
| 2 | Forty people plug in a reader they have bought. It works after the protection has been switched off | 0 / 40 / 60 |
| 3 | Everybody gets the mouse and puts a finger on it once. The forty have to make their passkeys again | 100 / 0 / 0 |
| 4 | Ten people move to other desks for a week. The mice there do not know them | 90 / 0 / 10 |
| 5 | The ten bring their old readers along and switch the protection off, for everybody who uses those PCs | 90 / 10 / 0 |

Step 3 makes the claim. Step 4 is the cost. Step 5 shows how a small nuisance undoes a safeguard.

## Components, builds and tour

- **Categories:** sensor, matching chip, certificate, protected session, Windows version, PIN as the way back, passkeys, the mouse as a mouse, cable, several people at one PC.
- **Builds:** A clinic with fixed desks and forty sign-ins a day for each person. An office where nobody has a desk of their own, for which a card or a key on the ring is better.
- **Signature step:** `the-reader-shows-its-papers`
- **Question:** You set up your finger at your desk. A colleague borrows your mouse for another PC. Whose finger opens it there? A: yours. B: theirs, as before. C: nobody's until somebody sets it up. Answer: C.

## Tests that only this twin has

- People add to 100 on every step.
- No fingerprint appears in any message on the cable.
- A reader without a certificate never signs anyone in while the protection is on.
- Switching the protection off changes it for all users of that PC.

## Open questions

- How many fingers the mouse can hold, and whether it can be wiped before it is passed on. Nothing was found.
- How often it refuses the right finger or accepts a wrong one. Dell gives no figure on the pages read.
- Whether a mouse already used at one PC works at a second one without being set up again. The answer to the question above rests on it.
