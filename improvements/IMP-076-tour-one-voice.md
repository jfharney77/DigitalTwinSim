# IMP-076 Narrated tours talk over screen readers and leave the voice to chance

- **Category:** Accessibility
- **Visual:** no
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** `packages/twin-ui/src/components/tour`, `packages/twin-ui/src/components/a11y`

## Problem
During a tour three channels report each beat. The caption is `aria-live="polite"` (`TourPlayer.tsx`, `caption`). `MapFrame` still renders its own `role="status"` line naming the lit regions while the tour owns the camera (`a11y/MapFrame.tsx`, the `tourOwned` branch returns `{text}`). With narration on, `speak()` reads the script aloud as well. A screen reader user who turns narration on hears the script twice, out of step, followed by a list of region names.

`narration.ts` also creates each `SpeechSynthesisUtterance` without `lang` or `voice`. The script is English, but the browser picks a default voice that may follow the system language. The file's header says "No audio files, no network"; some browsers offer voices with `localService === false`, and nothing here avoids them.

## Proposed change
While narration is on and playing, set the caption's `aria-live` to `off`. While a tour owns the camera and is playing, the map's live line stays silent; it resumes when the tour is paused or the reader takes over. Captions remain visible and readable at all times.

Set `u.lang = "en-US"` and choose a voice whose `lang` starts with `en` and whose `localService` is true. When none exists, speak with `lang` only and say under the narration button "This browser has no local English voice." Handle `voiceschanged`, since the list can arrive late.

## Implementation steps
1. Add a pure `pickVoice(voices)` to `narration.ts` with a unit test.
2. Pass a `quiet` flag from `TourPlayer` through `renderStage`'s stage object, or through a small context, to `MapFrame`.
3. Toggle the caption attribute in `TourPlayer`.
4. Rebuild the frontends; `npm run gallery` in `packages/twin-ui` shows the player on the toy map.

## Acceptance criteria
- With narration on and playing, the tour page has no polite live region that changes on a beat.
- With narration off, the caption is announced once per beat and the map line is silent during playback.
- `pickVoice` never returns a non-English or remote voice when a local English one is listed.
- Tour duration and step order are unchanged.

## Risks
Screen reader behaviour could not be tested here; the double-speech conclusion comes from the markup. Confirm with NVDA or VoiceOver. A reader who uses narration as their only audio is unaffected.
