// TourPlayer on a fake animation clock. The tour here is a toy: three beats
// of 2 s, 3 s and 1 s over a five-region map. Timings are asserted with a
// frame or two of slack, never to the millisecond.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { TourPlayer } from "../../src/components/tour/TourPlayer";
import type { TourPlayerProps } from "../../src/components/tour/TourPlayer";
import type { Tour, TourQuestion, TourStage, TourStep } from "../../src/components/tour/types";
import { TOUR_ANSWERS_KEY } from "../../src/components/tour/tourAnswers";
import type { TourAnswerMap, TourAnswerStore } from "../../src/components/tour/tourAnswers";
import { advance, useFakeClock } from "./clock";

const BOUNDS = { width: 100, height: 60 };
const WHOLE = { x: 0, y: 0, w: 100, h: 60 };
const REGIONS = [
  { id: "lid", x: 0, y: 0, w: 100, h: 10 },
  { id: "psu", x: 0, y: 40, w: 20, h: 20 },
  { id: "node-a", x: 30, y: 20, w: 15, h: 20 },
  { id: "node-b", x: 55, y: 20, w: 15, h: 20 },
  { id: "nvram", x: 45, y: 45, w: 10, h: 8 },
];
const LAYERS = { lid: 0, psu: 1, "node-a": 1, "node-b": 1, nvram: 2 };

const step = (over: Partial<TourStep> & Pick<TourStep, "id" | "title" | "script" | "durationMs">): TourStep => ({
  camera: WHOLE,
  regionIds: [],
  layerReveal: 0,
  traceCursor: null,
  photoId: null,
  audioUrl: null,
  ...over,
});

const STEPS: TourStep[] = [
  step({ id: "outside", title: "The chassis", script: "Two nodes share one box. Power comes in at the back.", durationMs: 2000, traceCursor: 0, regionIds: ["lid", "psu"] }),
  step({ id: "nodes", title: "Two nodes", script: "Each node is a whole controller.", durationMs: 3000, regionIds: ["node-a", "node-b"], layerReveal: 1, camera: { x: 25, y: 15, w: 50, h: 30 }, photoId: "inside" }),
  step({ id: "mirrored-ack", title: "The mirrored write", script: "A write is acknowledged after both nodes hold it.", durationMs: 1000, traceCursor: 4, regionIds: ["nvram"], layerReveal: 2, camera: { x: 40, y: 40, w: 20, h: 12 } }),
];
const TOUR: Tour = {
  id: "toy",
  title: "Inside the toy appliance",
  intro: "Three beats, from the outside in.",
  steps: STEPS,
  photos: [{ id: "inside", url: "/inside.webp", caption: "The two nodes with the lid off", credit: "A. Photographer, CC BY 4.0" }],
  sources: [{ label: "Owner's manual", url: "https://example.test/manual" }],
};
const TOTAL = 6000;

let stage: TourStage;
const onTraceCursor = vi.fn<(i: number) => void>();
const onStepChange = vi.fn<(id: string) => void>();

function mount(over: Partial<TourPlayerProps> = {}) {
  return render(
    <TourPlayer
      tour={TOUR}
      layers={LAYERS}
      bounds={BOUNDS}
      regions={REGIONS}
      onTraceCursor={onTraceCursor}
      onStepChange={onStepChange}
      renderStage={(s) => {
        stage = s;
        return (
          <svg data-testid="map" viewBox={`${s.viewBox.x} ${s.viewBox.y} ${s.viewBox.w} ${s.viewBox.h}`}>
            {REGIONS.map((r) => (
              <rect key={r.id} data-testid={`region-${r.id}`} onClick={() => s.onRegionClick(r.id)} />
            ))}
          </svg>
        );
      }}
      {...over}
    />,
  );
}

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const transport = () => button(/^(Play|Pause|Replay)$/);
const click = (el: Element) => fireEvent.click(el);
const scrubber = () => screen.getByRole("slider", { name: "Tour position" }) as HTMLInputElement;
const caption = () => document.querySelector(".tour-caption") as HTMLElement;
const currentStep = () => {
  const current = screen.getAllByRole("button", { current: "step" });
  expect(current.length).toBe(1);
  return current[0].textContent;
};
const key = (k: string, init: KeyboardEventInit = {}, target: Element = document.body) =>
  fireEvent.keyDown(target, { key: k, ...init });

/** A stand-in for the browser's speech synthesis. */
function installSpeech() {
  class Utterance {
    rate = 1;
    onend: (() => void) | null = null;
    onerror: (() => void) | null = null;
    constructor(public text: string) {}
  }
  const speech = { spoken: [] as Utterance[], cancels: 0 };
  vi.stubGlobal("SpeechSynthesisUtterance", Utterance);
  vi.stubGlobal("speechSynthesis", {
    cancel: () => void (speech.cancels += 1),
    speak: (u: Utterance) => void speech.spoken.push(u),
  });
  return speech;
}

beforeEach(() => {
  useFakeClock();
  onTraceCursor.mockClear();
  onStepChange.mockClear();
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

describe("opening", () => {
  it("opens paused on the first beat, with its caption, and tells the host", () => {
    mount();
    expect(transport().textContent).toBe("Play");
    expect(currentStep()).toBe("The chassis");
    expect(caption().textContent).toBe("The chassis. Two nodes share one box. Power comes in at the back.");
    expect(caption().getAttribute("aria-live")).toBe("polite");
    expect((button("Previous") as HTMLButtonElement).disabled).toBe(true);
    expect((button("Next") as HTMLButtonElement).disabled).toBe(false);
    expect(scrubber().value).toBe("0");
    expect(scrubber().max).toBe(String(TOTAL));
    expect(onTraceCursor.mock.calls).toEqual([[0]]);
    expect(onStepChange.mock.calls).toEqual([["outside"]]);
    advance(5000);
    expect(currentStep()).toBe("The chassis"); // nothing moves until Play
    expect(scrubber().value).toBe("0");
  });

  it("opens on the step a deep link names, and on the first for an id it does not know", () => {
    mount({ initialStepId: "mirrored-ack" });
    expect(currentStep()).toBe("The mirrored write");
    expect(scrubber().value).toBe("5000");
    expect(onTraceCursor.mock.calls).toEqual([[4]]);
    expect(onStepChange.mock.calls).toEqual([["mirrored-ack"]]);
    cleanup();
    mount({ initialStepId: "no-such-step" });
    expect(currentStep()).toBe("The chassis");
    cleanup();
    mount({ initialStepId: null });
    expect(currentStep()).toBe("The chassis");
  });

  it("shows the tour's title, intro, sources, key hint and the host's aside", () => {
    mount({ aside: <p>Trace step: mirror write</p> });
    expect(screen.getByRole("heading", { name: "Inside the toy appliance" })).toBeTruthy();
    expect(screen.getByText("Three beats, from the outside in.")).toBeTruthy();
    expect(screen.getByText("Trace step: mirror write")).toBeTruthy();
    const source = screen.getByRole("link", { name: "Owner's manual" }) as HTMLAnchorElement;
    expect(source.href).toBe("https://example.test/manual");
    expect(source.rel).toBe("noreferrer");
    expect(screen.getByText(/Space plays and pauses/)).toBeTruthy();
    expect(within(document.querySelector(".tour-steps") as HTMLElement).getAllByRole("button").map((b) => b.textContent))
      .toEqual(["The chassis", "Two nodes", "The mirrored write"]);
  });

  it("a tour with no sources has no Sources heading", () => {
    mount({ tour: { ...TOUR, sources: [] } });
    expect(screen.queryByRole("heading", { name: "Sources" })).toBeNull();
  });
});

describe("the clock", () => {
  it("plays through every beat in order and stops at the end", () => {
    mount();
    click(transport());
    expect(transport().textContent).toBe("Pause");
    advance(1000);
    expect(currentStep()).toBe("The chassis");
    expect(Number(scrubber().value)).toBeGreaterThan(900);
    expect(Number(scrubber().value)).toBeLessThan(1100);
    advance(1100);
    expect(currentStep()).toBe("Two nodes");
    advance(3000);
    expect(currentStep()).toBe("The mirrored write");
    expect(transport().textContent).toBe("Pause");
    advance(1100);
    expect(transport().textContent).toBe("Replay");
    expect(scrubber().value).toBe(String(TOTAL));
    expect(onStepChange.mock.calls.map((c) => c[0])).toEqual(["outside", "nodes", "mirrored-ack"]);
    // The middle beat pins no trace index, so the host's cursor is left alone there.
    expect(onTraceCursor.mock.calls.map((c) => c[0])).toEqual([0, 4]);
    advance(5000); // long enough for the last camera move to land
    expect(transport().textContent).toBe("Replay");
    expect(vi.getTimerCount()).toBe(0); // nothing left asking for frames
  });

  it("the position never runs backwards while playing", () => {
    mount();
    click(transport());
    let last = -1;
    for (let t = 0; t < TOTAL + 400; t += 160) {
      advance(160);
      const now = Number(scrubber().value);
      expect(now).toBeGreaterThanOrEqual(last);
      expect(now).toBeLessThanOrEqual(TOTAL);
      last = now;
    }
    expect(last).toBe(TOTAL);
  });

  it("Replay starts again from the first beat", () => {
    mount({ initialStepId: "mirrored-ack" });
    click(transport());
    advance(1100);
    expect(transport().textContent).toBe("Replay");
    click(transport());
    expect(currentStep()).toBe("The chassis");
    expect(transport().textContent).toBe("Pause");
    advance(2100);
    expect(currentStep()).toBe("Two nodes");
  });

  it("Pause holds the position and Play picks it up from there", () => {
    mount();
    click(transport());
    advance(1500);
    click(transport());
    expect(transport().textContent).toBe("Play");
    const held = scrubber().value;
    advance(4000);
    expect(scrubber().value).toBe(held);
    expect(currentStep()).toBe("The chassis");
    click(transport());
    advance(400);
    expect(currentStep()).toBe("The chassis");
    advance(200);
    expect(currentStep()).toBe("Two nodes");
  });

  it("speed scales the clock: at 2x a 2 s beat takes 1 s, at 0.75x it takes longer than 2 s", () => {
    mount();
    fireEvent.change(screen.getByRole("combobox", { name: "Playback speed" }), { target: { value: "2" } });
    click(transport());
    advance(900);
    expect(currentStep()).toBe("The chassis");
    advance(200);
    expect(currentStep()).toBe("Two nodes");
    cleanup();
    mount();
    fireEvent.change(screen.getByRole("combobox", { name: "Playback speed" }), { target: { value: "0.75" } });
    click(transport());
    advance(2500);
    expect(currentStep()).toBe("The chassis");
    advance(300);
    expect(currentStep()).toBe("Two nodes");
  });

  it("offers five speeds with 1x chosen", () => {
    mount();
    const select = screen.getByRole("combobox", { name: "Playback speed" }) as HTMLSelectElement;
    expect([...select.options].map((o) => o.value)).toEqual(["0.75", "1", "1.25", "1.5", "2"]);
    expect(select.value).toBe("1");
  });

  it("unmounting while playing leaves no frame pending", () => {
    const { unmount } = mount();
    click(transport());
    advance(500);
    unmount();
    expect(vi.getTimerCount()).toBe(0);
  });
});

describe("moving by hand", () => {
  it("Next and Previous move one beat, restart it, and stop at the ends", () => {
    mount();
    click(button("Next"));
    expect(currentStep()).toBe("Two nodes");
    expect(scrubber().value).toBe("2000");
    click(button("Next"));
    expect(currentStep()).toBe("The mirrored write");
    expect((button("Next") as HTMLButtonElement).disabled).toBe(true);
    click(button("Previous"));
    click(button("Previous"));
    expect(currentStep()).toBe("The chassis");
    expect((button("Previous") as HTMLButtonElement).disabled).toBe(true);
    expect(transport().textContent).toBe("Play"); // stepping does not start playback
  });

  it("stepping while playing keeps playing from the start of that beat", () => {
    mount();
    click(transport());
    advance(1500);
    click(button("Next"));
    expect(scrubber().value).toBe("2000");
    expect(transport().textContent).toBe("Pause");
    advance(2900);
    expect(currentStep()).toBe("Two nodes");
    advance(200);
    expect(currentStep()).toBe("The mirrored write");
  });

  it("the step list jumps to any beat and marks exactly one as current", () => {
    mount();
    click(button("The mirrored write"));
    expect(currentStep()).toBe("The mirrored write");
    expect(caption().textContent).toContain("A write is acknowledged after both nodes hold it.");
    expect(onStepChange).toHaveBeenLastCalledWith("mirrored-ack");
    expect(onTraceCursor).toHaveBeenLastCalledWith(4);
    click(button("The chassis"));
    expect(currentStep()).toBe("The chassis");
    expect(onTraceCursor).toHaveBeenLastCalledWith(0);
  });

  it("the scrubber seeks into the beat that holds that time", () => {
    mount();
    const seek = (ms: number) => fireEvent.change(scrubber(), { target: { value: String(ms) } });
    seek(2500);
    expect(currentStep()).toBe("Two nodes");
    expect(scrubber().value).toBe("2500");
    seek(1900);
    expect(currentStep()).toBe("The chassis");
    seek(2000); // a boundary belongs to the beat that starts there
    expect(currentStep()).toBe("Two nodes");
    seek(5000);
    expect(currentStep()).toBe("The mirrored write");
    seek(0);
    expect(currentStep()).toBe("The chassis");
    expect(scrubber().getAttribute("aria-valuetext")).toBe("The chassis");
  });

  it("seeking to the very end shows Replay, and seeking back shows Play", () => {
    mount();
    fireEvent.change(scrubber(), { target: { value: String(TOTAL) } });
    expect(currentStep()).toBe("The mirrored write");
    expect(transport().textContent).toBe("Replay");
    fireEvent.change(scrubber(), { target: { value: "5500" } });
    expect(transport().textContent).toBe("Play");
  });

  it("seeking mid-beat then playing finishes that beat on time", () => {
    mount();
    fireEvent.change(scrubber(), { target: { value: "4500" } });
    click(transport());
    advance(400);
    expect(currentStep()).toBe("Two nodes");
    advance(200);
    expect(currentStep()).toBe("The mirrored write");
  });

  it("draws one tick per beat and marks the ones reached", () => {
    mount();
    click(button("Next"));
    const ticks = [...document.querySelectorAll(".tour-tick")] as HTMLElement[];
    // jsdom rounds a length the way a browser does, so compare the numbers.
    [0, 2000, 5000].forEach((ms, i) => expect(parseFloat(ticks[i].style.left)).toBeCloseTo((ms / TOTAL) * 100, 3));
    expect(ticks).toHaveLength(3);
    expect(ticks.map((t) => t.classList.contains("tour-tick-past"))).toEqual([true, true, false]);
  });
});

describe("keyboard", () => {
  it("Space plays and pauses; the arrows move between beats and stop at the ends", () => {
    mount();
    key(" ");
    expect(transport().textContent).toBe("Pause");
    key(" ");
    expect(transport().textContent).toBe("Play");
    key("ArrowRight");
    expect(currentStep()).toBe("Two nodes");
    key("ArrowRight");
    key("ArrowRight");
    expect(currentStep()).toBe("The mirrored write");
    key("ArrowLeft");
    expect(currentStep()).toBe("Two nodes");
    key("ArrowLeft");
    key("ArrowLeft");
    expect(currentStep()).toBe("The chassis");
  });

  it("leaves modified keys and other keys to the browser", () => {
    mount();
    for (const mod of [{ ctrlKey: true }, { altKey: true }, { metaKey: true }]) {
      expect(key("ArrowRight", mod)).toBe(true); // not prevented
      expect(key(" ", mod)).toBe(true);
    }
    expect(key("a")).toBe(true);
    expect(currentStep()).toBe("The chassis");
    expect(transport().textContent).toBe("Play");
    expect(key("ArrowRight")).toBe(false); // handled, so the page does not scroll
  });

  it("does not act on keys typed into a control, so Space on a focused button fires once", () => {
    mount();
    const select = screen.getByRole("combobox", { name: "Playback speed" });
    key("ArrowRight", {}, select);
    key(" ", {}, select);
    key("ArrowRight", {}, scrubber());
    key(" ", {}, transport());
    expect(currentStep()).toBe("The chassis");
    expect(transport().textContent).toBe("Play");
  });

  // A real gap in src/components/tour/TourPlayer.tsx: isTyping() counts a
  // BUTTON as a typing target for every key, not only Space. After a reader
  // clicks Play, Next or a beat in the list, that button has focus and the
  // arrow keys the page advertises ("the arrow keys move between beats") do
  // nothing until focus leaves it. Unskip when isTyping lets arrows through
  // on buttons.
  it("the arrow keys still move between beats while a transport button has focus", () => {
    mount();
    click(transport());
    key("ArrowRight", {}, transport());
    expect(currentStep()).toBe("Two nodes");
  });

  it("stops listening when it unmounts", () => {
    const { unmount } = mount();
    unmount();
    expect(key("ArrowRight")).toBe(true);
    expect(onStepChange.mock.calls).toEqual([["outside"]]);
  });
});

describe("the stage", () => {
  it("lights the step's regions and peels the layers above its reveal depth", () => {
    mount();
    expect([...stage.lit].sort()).toEqual(["lid", "psu"]);
    for (const r of REGIONS) expect(stage.regionLook(r.id).opacity).toBe(1);
    click(button("Two nodes"));
    expect([...stage.lit].sort()).toEqual(["node-a", "node-b"]);
    expect(stage.regionLook("lid").opacity).toBeLessThan(0.5); // layer 0, peeled at reveal 1
    expect(stage.regionLook("psu").opacity).toBe(1); // layer 1
    expect(stage.regionLook("nvram").opacity).toBe(1); // deeper
    click(button("The mirrored write"));
    expect(stage.regionLook("psu").opacity).toBeLessThan(0.5);
    expect(stage.regionLook("nvram")).toEqual({ opacity: 1, dx: 0, dy: 0 }); // lit
  });

  it("tweens the camera to the step's box and arrives", () => {
    mount();
    expect(stage.viewBox).toEqual(WHOLE);
    click(button("Two nodes"));
    advance(300);
    expect(stage.viewBox.w).toBeLessThan(100);
    expect(stage.viewBox.w).toBeGreaterThan(50);
    advance(1200);
    for (const k of ["x", "y", "w", "h"] as const) expect(stage.viewBox[k]).toBeCloseTo(STEPS[1].camera[k], 9);
    expect(screen.getByTestId("map").getAttribute("viewBox")).toBe("25 15 50 30");
    expect(stage.reducedMotion).toBe(false);
    expect(document.querySelector(".tour-stage")!.classList.contains("tour-reduced")).toBe(false);
  });

  it("under reduced motion the camera cuts, peeled regions stay put and the stage says so", () => {
    vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener() {}, removeEventListener() {} }));
    mount();
    click(button("Two nodes"));
    expect(stage.viewBox).toEqual(STEPS[1].camera);
    expect(stage.reducedMotion).toBe(true);
    expect(stage.regionLook("lid")).toMatchObject({ dx: 0, dy: 0 });
    expect(stage.regionLook("lid").opacity).toBeLessThan(0.5);
    expect(document.querySelector(".tour-stage")!.classList.contains("tour-reduced")).toBe(true);
  });

  it("fixes the stage's aspect to the map's, or to the one the host passes", () => {
    mount();
    const aspect = () => (document.querySelector(".tour-stage") as HTMLElement).style.getPropertyValue("--tour-aspect");
    expect(Number(aspect())).toBeCloseTo(100 / 60, 9);
    cleanup();
    mount({ stageAspect: 2 });
    expect(aspect()).toBe("2");
  });

  it("can put the caption on the diagram and back below it", () => {
    mount();
    const stageEl = () => document.querySelector(".tour-stage") as HTMLElement;
    expect(stageEl().contains(caption())).toBe(false);
    click(button("Captions on the diagram"));
    expect(stageEl().contains(caption())).toBe(true);
    expect(document.querySelectorAll(".tour-caption").length).toBe(1);
    expect(button("Captions below").getAttribute("aria-pressed")).toBe("true");
    click(button("Captions below"));
    expect(stageEl().contains(caption())).toBe(false);
  });

  it("offers the photo only on a beat that has one, with its caption and credit", () => {
    mount();
    expect(screen.queryByRole("button", { name: /photo/ })).toBeNull();
    click(button("Two nodes"));
    expect(screen.queryByRole("img")).toBeNull(); // hidden until asked for
    click(button("Show the photo"));
    const img = screen.getByRole("img") as HTMLImageElement;
    expect(img.getAttribute("src")).toBe("/inside.webp");
    expect(img.alt).toBe("The two nodes with the lid off");
    expect(screen.getByText("Photo: A. Photographer, CC BY 4.0")).toBeTruthy();
    click(button("Hide the photo"));
    expect(screen.queryByRole("img")).toBeNull();
  });

  it("a step naming a photo the tour does not carry shows no photo control", () => {
    mount({ tour: { ...TOUR, photos: [] } });
    click(button("Two nodes"));
    expect(screen.queryByRole("button", { name: /photo/ })).toBeNull();
  });
});

describe("take-over", () => {
  it("a click on the diagram pauses the tour and offers a way back", () => {
    mount();
    click(transport());
    advance(2500);
    fireEvent.click(screen.getByTestId("region-node-a"));
    expect(transport().textContent).toBe("Play");
    expect(stage.takenOver).toBe(true);
    expect(screen.getByRole("status").textContent).toContain("The tour is paused so you can look around.");
    const held = scrubber().value;
    advance(3000);
    expect(scrubber().value).toBe(held);
    click(button("Resume tour"));
    expect(stage.takenOver).toBe(false);
    expect(screen.queryByText(/paused so you can look around/)).toBeNull();
    expect(transport().textContent).toBe("Pause");
    advance(2600);
    expect(currentStep()).toBe("The mirrored write");
  });

  it("Show the whole map pulls the camera out and puts every layer back, until the tour resumes", () => {
    mount({ initialStepId: "mirrored-ack" });
    fireEvent.click(screen.getByTestId("region-lid"));
    expect(stage.regionLook("lid").opacity).toBeLessThan(0.5);
    click(button("Show the whole map"));
    expect(screen.queryByRole("button", { name: "Show the whole map" })).toBeNull();
    advance(1300);
    for (const k of ["x", "y", "w", "h"] as const) expect(stage.viewBox[k]).toBeCloseTo(WHOLE[k], 9);
    for (const r of REGIONS) expect(stage.regionLook(r.id)).toEqual({ opacity: 1, dx: 0, dy: 0 });
    expect([...stage.lit]).toEqual(["nvram"]); // still the same beat
    click(button("Resume tour"));
    expect(stage.regionLook("lid").opacity).toBeLessThan(0.5);
    advance(1300);
    expect(stage.viewBox.w).toBeCloseTo(STEPS[2].camera.w, 9);
  });

  it("Play after a take-over is the same as Resume", () => {
    mount();
    fireEvent.click(screen.getByTestId("region-psu"));
    click(transport());
    expect(stage.takenOver).toBe(false);
    expect(transport().textContent).toBe("Pause");
  });

  it("hiding the tab pauses a playing tour and leaves a paused one alone", () => {
    const hidden = vi.spyOn(document, "hidden", "get");
    mount();
    hidden.mockReturnValue(true);
    act(() => void document.dispatchEvent(new Event("visibilitychange")));
    expect(stage.takenOver).toBe(false); // it was not playing
    hidden.mockReturnValue(false);
    click(transport());
    advance(500);
    act(() => void document.dispatchEvent(new Event("visibilitychange")));
    expect(transport().textContent).toBe("Pause"); // becoming visible does nothing
    hidden.mockReturnValue(true);
    act(() => void document.dispatchEvent(new Event("visibilitychange")));
    expect(transport().textContent).toBe("Play");
    expect(stage.takenOver).toBe(true);
  });
});

describe("narration", () => {
  it("without speech synthesis the control is off and says why; captions still carry the beat", () => {
    mount();
    const toggle = button("Turn narration on") as HTMLButtonElement;
    expect(toggle.disabled).toBe(true);
    expect(toggle.title).toMatch(/captions carry the narration/);
    click(transport());
    advance(2100);
    expect(caption().textContent).toContain("Each node is a whole controller.");
  });

  it("starts muted and speaks nothing until the reader turns narration on", () => {
    const speech = installSpeech();
    mount();
    const toggle = button("Turn narration on") as HTMLButtonElement;
    expect(toggle.disabled).toBe(false);
    expect(toggle.getAttribute("aria-pressed")).toBe("false");
    click(transport());
    advance(500);
    expect(speech.spoken).toEqual([]);
    click(toggle);
    expect(button("Turn narration off").getAttribute("aria-pressed")).toBe("true");
    expect(speech.spoken.map((u) => u.text)).toEqual(["Two nodes share one box.", "Power comes in at the back."]);
  });

  it("speaks each beat's script as it arrives, at the playback speed, and not while paused", () => {
    const speech = installSpeech();
    mount();
    click(button("Turn narration on"));
    expect(speech.spoken).toEqual([]); // paused
    fireEvent.change(screen.getByRole("combobox", { name: "Playback speed" }), { target: { value: "1.5" } });
    click(transport());
    expect(speech.spoken.map((u) => u.rate)).toEqual([1.5, 1.5]);
    act(() => speech.spoken[1].onend!());
    advance(1500);
    expect(currentStep()).toBe("Two nodes");
    expect(speech.spoken.map((u) => u.text).slice(2)).toEqual(["Each node is a whole controller."]);
    const cancels = speech.cancels;
    click(transport()); // pause
    expect(speech.cancels).toBeGreaterThan(cancels);
  });

  it("holds the beat until the voice finishes, then moves on", () => {
    const speech = installSpeech();
    mount();
    click(button("Turn narration on"));
    click(transport());
    advance(3000); // a 2 s beat, the voice still talking
    expect(currentStep()).toBe("The chassis");
    expect(scrubber().value).toBe("2000");
    expect(transport().textContent).toBe("Pause");
    act(() => speech.spoken[1].onend!());
    advance(100);
    expect(currentStep()).toBe("Two nodes");
  });

  it("never waits more than one extra beat-length for a voice that does not report back", () => {
    installSpeech();
    mount();
    click(button("Turn narration on"));
    click(transport());
    advance(3900);
    expect(currentStep()).toBe("The chassis");
    advance(200); // 2 s of beat plus 2 s of grace
    expect(currentStep()).toBe("Two nodes");
  });

  it("silences the voice when the player unmounts", () => {
    const speech = installSpeech();
    const { unmount } = mount();
    click(button("Turn narration on"));
    click(transport());
    const before = speech.cancels;
    unmount();
    expect(speech.cancels).toBeGreaterThan(before);
  });
});

// Spec 29: a step may carry a question. A tour without one must behave as it
// always did, which is everything above; these cover the hold itself.
describe("a step that asks a question", () => {
  const QUESTION: TourQuestion = {
    prompt: "Which node must hold the write before it is acknowledged?",
    choices: [
      { text: "Only the node that received it", correct: false },
      { text: "Both nodes", correct: true },
    ],
    explanation: "The acknowledgement waits for the mirror.",
  };
  const ASKING: Tour = { ...TOUR, steps: [STEPS[0], { ...STEPS[1], question: QUESTION }, STEPS[2]] };
  const panel = () => screen.queryByRole("group", { name: QUESTION.prompt });

  it("stays out of sight while the beat is told, then stops the clock to ask", () => {
    mount({ tour: ASKING });
    click(transport());
    advance(4000);
    expect(currentStep()).toBe("Two nodes");
    expect(panel()).toBeNull();
    advance(1200);
    expect(panel()).not.toBeNull();
    expect(transport().textContent).toBe("Play");
    expect(scrubber().value).toBe("5000");
    advance(5000);
    expect(currentStep()).toBe("Two nodes"); // thinking time is not tour time
    expect(scrubber().value).toBe("5000");
    expect(scrubber().max).toBe(String(TOTAL)); // a question adds no length
    expect(screen.queryByText(QUESTION.explanation)).toBeNull();
  });

  it("shows the explanation only after a choice, then Continue picks playback up", () => {
    mount({ tour: ASKING });
    click(transport());
    advance(5200);
    click(button("Only the node that received it"));
    expect(screen.getByRole("status").textContent).toBe(`Not quite. ${QUESTION.explanation}`);
    expect(screen.getByText("Correct answer")).toBeTruthy();
    expect(screen.getByText("Your answer")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Both nodes" })).toBeNull(); // one commit only
    click(button("Continue the tour"));
    expect(currentStep()).toBe("The mirrored write");
    expect(transport().textContent).toBe("Pause");
    advance(1100);
    expect(transport().textContent).toBe("Replay");
  });

  it("skipping moves on, and the tour does not stop for that question again", () => {
    mount({ tour: ASKING });
    click(transport());
    advance(5200);
    click(button("Skip the question"));
    expect(currentStep()).toBe("The mirrored write");
    expect(transport().textContent).toBe("Pause");
    advance(1100);
    click(transport()); // Replay
    advance(5200);
    expect(currentStep()).toBe("The mirrored write");
  });

  // DCI-059: the first answer outlives the page; a skip is not an answer.
  const memoryStore = () => {
    const box = { all: {} as TourAnswerMap };
    const store: TourAnswerStore = { read: () => box.all, write: (all) => void (box.all = all) };
    return { box, store };
  };

  it("keeps the first answer to a question, and only the first", () => {
    const { box, store } = memoryStore();
    const first = mount({ tour: ASKING, answerStore: store, twin: "Toy" });
    click(transport());
    advance(5200);
    click(button("Only the node that received it"));
    first.unmount();
    mount({ tour: ASKING, answerStore: store, twin: "Toy" });
    click(transport());
    advance(5200);
    click(button("Both nodes"));
    const entries = Object.values(box.all);
    expect(entries.length).toBe(1);
    expect(entries[0]).toMatchObject({ twin: "Toy", tourId: "toy", stepId: "nodes", choice: 0, correct: false, key: 1 });
    expect(entries[0].at).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it("records nothing for a skip", () => {
    const { box, store } = memoryStore();
    mount({ tour: ASKING, answerStore: store });
    click(transport());
    advance(5200);
    click(button("Skip the question"));
    expect(box.all).toEqual({});
  });

  it("by default keeps answers in localStorage under the hosted directory's name", () => {
    window.localStorage.removeItem(TOUR_ANSWERS_KEY);
    mount({ tour: ASKING });
    click(transport());
    advance(5200);
    click(button("Both nodes"));
    const held = JSON.parse(window.localStorage.getItem(TOUR_ANSWERS_KEY) ?? "{}");
    expect(Object.keys(held)).toEqual([expect.stringMatching(/^DellPowerStore\/toy\/nodes@[0-9a-f]{8}$/)]);
    window.localStorage.removeItem(TOUR_ANSWERS_KEY);
  });

  it("a store that throws changes nothing the reader sees", () => {
    const broken: TourAnswerStore = {
      read: () => { throw new Error("blocked"); },
      write: () => { throw new Error("blocked"); },
    };
    mount({ tour: ASKING, answerStore: broken, offerSaveAnswers: true });
    click(transport());
    advance(5200);
    click(button("Only the node that received it"));
    expect(screen.getByRole("status").textContent).toBe(`Not quite. ${QUESTION.explanation}`);
    expect(screen.queryByRole("button", { name: "Save my answers" })).toBeNull();
  });

  it("offers Save my answers once something is kept, and not on the hosted site by default", () => {
    const { store } = memoryStore();
    mount({ tour: ASKING, answerStore: store, offerSaveAnswers: true });
    expect(screen.queryByRole("button", { name: "Save my answers" })).toBeNull();
    click(transport());
    advance(5200);
    click(button("Both nodes"));
    expect(screen.getByRole("button", { name: "Save my answers" })).toBeTruthy();
    cleanup();
    mount({ tour: ASKING, answerStore: store }); // this run is a static build
    expect(screen.queryByRole("button", { name: "Save my answers" })).toBeNull();
  });

  it("Play while the question waits skips it", () => {
    mount({ tour: ASKING });
    click(transport());
    advance(5200);
    click(transport());
    advance(200);
    expect(currentStep()).toBe("The mirrored write");
  });
});
