// The camera rig and the reduced-motion hook, on a fake animation clock.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, renderHook } from "@testing-library/react";
import { useCameraTween, useReducedMotion } from "../../src/components/tour/motion";
import type { CameraBox } from "../../src/components/tour/types";
import { advance, useFakeClock } from "./clock";

const A: CameraBox = { x: 0, y: 0, w: 100, h: 60 };
const B: CameraBox = { x: 40, y: 20, w: 20, h: 12 };
const C: CameraBox = { x: 80, y: 40, w: 10, h: 6 };

/** 0 at `from`, 1 at `to`, read off the x coordinate. */
const progress = (box: CameraBox, from = A, to = B) => (box.x - from.x) / (to.x - from.x);
const expectBox = (box: CameraBox, want: CameraBox) => {
  for (const k of ["x", "y", "w", "h"] as const) expect(box[k]).toBeCloseTo(want[k], 9);
};

describe("useCameraTween", () => {
  beforeEach(useFakeClock);
  afterEach(() => vi.useRealTimers());

  const mount = (target: CameraBox, ms: number, reduced = false) =>
    renderHook(({ t, d, r }) => useCameraTween(t, d, r), { initialProps: { t: target, d: ms, r: reduced } });

  it("starts on the target and stays there", () => {
    const { result } = mount(A, 800);
    expectBox(result.current, A);
    advance(1000);
    expectBox(result.current, A);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("moves from where it is to a new target and arrives exactly, then stops asking for frames", () => {
    const { result, rerender } = mount(A, 800);
    advance(1000);
    rerender({ t: B, d: 800, r: false });
    expectBox(result.current, A); // no jump on retarget
    let last = 0;
    for (let t = 0; t < 800; t += 80) {
      advance(80);
      const p = progress(result.current);
      expect(p).toBeGreaterThanOrEqual(last);
      last = p;
    }
    advance(40);
    expectBox(result.current, B);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("moves all four numbers together", () => {
    const { result, rerender } = mount(A, 800);
    rerender({ t: B, d: 800, r: false });
    advance(400);
    const p = progress(result.current);
    expect(p).toBeGreaterThan(0.3);
    expect(p).toBeLessThan(0.7);
    expect(result.current.y).toBeCloseTo(A.y + (B.y - A.y) * p, 9);
    expect(result.current.w).toBeCloseTo(A.w + (B.w - A.w) * p, 9);
    expect(result.current.h).toBeCloseTo(A.h + (B.h - A.h) * p, 9);
  });

  it("eases in and out: slow at both ends, fastest in the middle", () => {
    const { result, rerender } = mount(A, 1600);
    rerender({ t: B, d: 1600, r: false });
    advance(400);
    const quarter = progress(result.current);
    advance(400);
    const half = progress(result.current);
    advance(400);
    const threeQuarters = progress(result.current);
    expect(quarter).toBeLessThan(0.15);
    expect(half).toBeGreaterThan(0.4);
    expect(half).toBeLessThan(0.6);
    expect(threeQuarters).toBeGreaterThan(0.85);
    expect(threeQuarters).toBeLessThan(1);
  });

  it("a shorter duration arrives sooner", () => {
    const slow = mount(A, 1600);
    const fast = mount(A, 400);
    slow.rerender({ t: B, d: 1600, r: false });
    fast.rerender({ t: B, d: 400, r: false });
    advance(432);
    expectBox(fast.result.current, B);
    expect(progress(slow.result.current)).toBeLessThan(0.2);
  });

  it("retargeting mid-flight continues from where the camera is", () => {
    const { result, rerender } = mount(A, 800);
    rerender({ t: B, d: 800, r: false });
    advance(400);
    const mid = { ...result.current };
    rerender({ t: C, d: 800, r: false });
    expectBox(result.current, mid);
    advance(32);
    // One or two frames into an ease-in: still next to where it was.
    expect(Math.abs(result.current.x - mid.x)).toBeLessThan(1);
    advance(900);
    expectBox(result.current, C);
  });

  it("an equal target in a new object does not restart the tween", () => {
    const { result, rerender } = mount(A, 800);
    rerender({ t: B, d: 800, r: false });
    advance(900);
    rerender({ t: { ...B }, d: 800, r: false });
    expect(vi.getTimerCount()).toBe(0);
    expectBox(result.current, B);
  });

  it("under reduced motion the camera cuts", () => {
    const { result, rerender } = mount(A, 800, true);
    rerender({ t: B, d: 800, r: true });
    expectBox(result.current, B);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("turning reduced motion on mid-flight cuts to the target", () => {
    const { result, rerender } = mount(A, 800);
    rerender({ t: B, d: 800, r: false });
    advance(200);
    expect(progress(result.current)).toBeLessThan(1);
    rerender({ t: B, d: 800, r: true });
    expectBox(result.current, B);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("a zero or negative duration cuts", () => {
    for (const d of [0, -5]) {
      const { result, rerender } = mount(A, d);
      rerender({ t: B, d, r: false });
      expectBox(result.current, B);
      expect(vi.getTimerCount()).toBe(0);
    }
  });

  it("unmounting mid-flight cancels the pending frame", () => {
    const { rerender, unmount } = mount(A, 800);
    rerender({ t: B, d: 800, r: false });
    advance(200);
    expect(vi.getTimerCount()).toBe(1);
    unmount();
    expect(vi.getTimerCount()).toBe(0);
  });
});

describe("useReducedMotion", () => {
  type Listener = () => void;
  function fakeMedia(matches: boolean) {
    const listeners = new Set<Listener>();
    const mq = {
      matches,
      addEventListener: (_: string, fn: Listener) => void listeners.add(fn),
      removeEventListener: (_: string, fn: Listener) => void listeners.delete(fn),
    };
    const asked: string[] = [];
    vi.stubGlobal("matchMedia", (q: string) => {
      asked.push(q);
      return mq;
    });
    return { mq, listeners, asked };
  }

  it("is false where the browser has no matchMedia", () => {
    vi.stubGlobal("matchMedia", undefined);
    expect(typeof window.matchMedia).toBe("undefined");
    expect(renderHook(() => useReducedMotion()).result.current).toBe(false);
  });

  it("reads the reader's setting on first render", () => {
    const on = fakeMedia(true);
    expect(renderHook(() => useReducedMotion()).result.current).toBe(true);
    expect(on.asked[0]).toBe("(prefers-reduced-motion: reduce)");
    fakeMedia(false);
    expect(renderHook(() => useReducedMotion()).result.current).toBe(false);
  });

  it("follows a change while mounted and stops listening on unmount", () => {
    const { mq, listeners } = fakeMedia(false);
    const { result, unmount } = renderHook(() => useReducedMotion());
    expect(listeners.size).toBe(1);
    act(() => {
      mq.matches = true;
      listeners.forEach((fn) => fn());
    });
    expect(result.current).toBe(true);
    act(() => {
      mq.matches = false;
      listeners.forEach((fn) => fn());
    });
    expect(result.current).toBe(false);
    unmount();
    expect(listeners.size).toBe(0);
  });
});
