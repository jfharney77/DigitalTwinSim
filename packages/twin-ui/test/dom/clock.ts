import { act } from "@testing-library/react";
import { vi } from "vitest";

/** Fake clock that also owns requestAnimationFrame and performance.now. */
export function useFakeClock(): void {
  vi.useFakeTimers({
    toFake: [
      "setTimeout",
      "clearTimeout",
      "setInterval",
      "clearInterval",
      "Date",
      "performance",
      "requestAnimationFrame",
      "cancelAnimationFrame",
    ],
  });
}

/** Let `ms` of animation frames run, inside React's act. */
export function advance(ms: number): void {
  act(() => {
    vi.advanceTimersByTime(ms);
  });
}
