# Dell Pro 5 Webcam 2K (WB526): bows to show the paper on your desk, and can't see you while it does

- **Twin:** [`DellWebcamWB526/`](../DellWebcamWB526/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro7Webcam` is about light, and the spec for [`DellProWebcamWB5023`](DellProWebcamWB5023.md) about cutting a picture smaller. This one is about where the camera looks, and it can only look in one place.

## The idea

In a call somebody wants to show a drawing. They hold it up to the camera, it trembles, it is too near, and it is the wrong way round for the one holding it. This webcam has another way. One tips it forward on the monitor by more than 60 degrees, and it looks down on the desk. The paper lies there quite still. But the camera sees it at a slant, wide in front and narrow at the back, like a road that runs into the distance. So one marks the four corners once, and the software pulls the sheet straight. For the others it now looks as if it lay in front of them. While that goes on, the person is gone. There is one eye, and it is on the paper. And pulling straight adds nothing. What was small at the back edge is now as large as the rest and just as blurred as it was.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Document View works when the camera is tilted down by about 60 degrees or more. It needs Dell's software | read in Dell's user's guide at a dealer, summarised ([guide, March 2026](https://cdn.iceshop.nl/objects/mmo_148400043_1783011703_1193_3731819.pdf)) |
| One takes a picture, sets four dots on the corners of the sheet, and the distortion is corrected. If the paper is moved, one does it again | read in the same guide |
| 2560 x 1440 at 30 pictures a second, 78 or 65 degrees of view | read in the same guide. [One review](https://www.pcgamer.com/hardware/webcams/dell-pro-5-webcam-review/) says 60 pictures a second, and [another](https://www.tomshardware.com/peripherals/webcams/dell-pro-5-webcam-2k-review) 30 |
| $119.99, and it can sign one in to Windows by the face | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/dell-pro-webcams-ai-imaging-secure-login-smarter-collaboration/)), in a copy from 2026-12-29 |
| The Pro 7 with 4K can do Document View too | read in the same blog |
| A bump against the stiff cable can move the picture | read in both reviews |
| The sheet fills 35 percent of the picture before it is pulled straight | illustrative. No distance is named |
| What the software sends if the resolution of the sheet isn't enough | not known |

**Added up:** 2560 x 1440 are 3,686,400 points. 35 percent of them are 1,290,240. An A4 sheet has 96.7 square inches, so there are about 116 points to the inch on average, and fewer at the back edge. Print of a normal size can be read with that. A footnote is another matter.

## The picture

A dealer's page shows a picture at `https://service.pcconnection.com/images/inhouse/02223CBA-5E3B-408B-AE9A-B97859F735D1.jpg`. The picture was not looked at, and it isn't Dell's. Better use a drawing of the camera in its two positions. Do not copy anything.

## The map

A monitor is seen from the side, with the camera on its upper edge. **From the camera a cone of light falls on the person in front of it.** A second cone, dashed, falls on the desk. **Only one of the two is ever lit.** On the desk lies a sheet of paper with four dots on its corners. Next to it the picture is shown twice. **On the left is what the camera sees, a sheet like a road into the distance, and on the right what the others see, a straight sheet.** Fine squares lie on both, and on the right the ones at the top have been stretched. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `bow`. **Ledger:** 100 parts of the picture that is sent: person, paper, everything else. The total is 100 on every step.

| Step | What happens | Person / paper / rest | Points of its own under the paper |
|---|---|---|---|
| 1 | The call begins | 40 / 0 / 60 | none |
| 2 | The camera is tipped forward | 0 / 35 / 65 | 1.29 million |
| 3 | The four corners are set, and the sheet is pulled straight | 0 / 100 / 0 | still 1.29 million |
| 4 | A hand points at a line | 0 / 85 / 15 | 1.10 million |
| 5 | The camera is tipped back | 40 / 0 / 60 | none |

Step 3 makes the claim: the whole picture is paper, and it lies straight. The last column says that nothing has been added. The first column says what it cost.

## Components, builds and tour

- **Categories:** camera, hinge, sensor, two directions, corners, straightening, software, call, second camera.
- **Builds:** A teacher with a sheet of sums. An architect with a drawing full of fine lines. A caller with the laptop's camera for the face and this one for the desk.
- **Signature step:** `straight-but-not-sharper`
- **Question:** A sheet lies at a slant and is pulled straight by software. What happens to the small print at the far edge? A: it gets larger but not clearer. B: it gets as clear as the near edge. C: it is left out. Answer: A.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Person and paper are never both above zero.
- Straightening changes the share in the picture and never the number of measured points.
- If the sheet is moved after the corners were set, the picture is no longer straight until they are set again.

## Open questions

- Does the sheet appear the right way up for the others without further ado? The guide's summary doesn't say.
- How high is the picture that is sent after straightening? If it is smaller than 2K, step 3 has to be put differently.
- Does the auto-framing pause by itself when the camera looks down?
