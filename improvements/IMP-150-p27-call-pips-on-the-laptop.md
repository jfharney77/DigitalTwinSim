# IMP-150 DellProP27Conferencing: three pips on the laptop for the call's camera, microphones and speakers

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellProP27Conferencing/frontend`

## Problem
At the switch, the call on the laptop loses all three devices. In `e2e/artifacts/DellProP27Conferencing/phase-kvm.png` the laptop block still reads "IN CALL", the same tag it carried before, and nothing on it has changed. `App.tsx` builds that tag from `hosts[].inCall`, which is correct, since the call continues, but it hides the loss. The next step is harder to read still: the devices are back on the laptop and the call is not using them (`reselectPending` is 3). On the map this looks identical to a working call. `callCamera`, `callMicrophones`, `callSpeakers` and `reselectPending` are used only in the telemetry.

## Proposed change
Under the laptop's name, draw three small glyphs: a camera, a microphone and a speaker. Each has three states, told apart by shape. Solid means the call is using it. An outline with a dot beside it means the laptop can see it and the call has not chosen it again. A glyph struck through means it is gone from this computer.

During the join all three are solid. At the switch all three are struck through together, which is the twin's signature. On return they are outlines, and the following step fills them. With the shutter closed the camera stays solid with a lid line across the lens, because the camera is still connected and only its image has gone.

The tag becomes "IN CALL" plus the count, for example "IN CALL, 0 of 3", from `callDevices`.

## Implementation steps
1. Write a pure helper returning a state for each device from the three `call*` booleans, `devicesOn`, `callActive`, `cameraInUse` and `shutterClosed`.
2. Draw the glyphs in `DeskView.tsx` in the free middle of the 14 by 12 host block, behind an optional prop.
3. Add the count to the tag.
4. Add the states to the map key and to the laptop region's accessible description.

## Acceptance criteria
- Solid glyphs equal `callDevices` on every step of the default trace.
- Outline glyphs equal `reselectPending`.
- The switch, the return and the reselected step give three different pictures in greyscale.
- No glyphs are drawn when no call is active.
- Smoke and keyboard runs pass.

## Risks
How an application reacts when its devices vanish is not predicted by the twin, so the glyph must say "not in use by the call", not "call broken". The block also carries a network caption below it in one scenario; check the two do not collide. The wired-only scenario was not viewed.
