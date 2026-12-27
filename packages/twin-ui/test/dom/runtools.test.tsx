// DCI-080 and DCI-075 in a DOM: which hashes the hook opens, what it does
// with a link the model refuses, when it clears the hash, and what the two
// buttons put on the clipboard and into the saved file.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { RunTools, useSharedRun } from "../../src/components/runtools";
import { decodeRun, encodeRun } from "../../src/shareLink";

type Scenario = { config: { fans: number }; durationS: number; events: { atS: number }[] };
const DEFAULT: Scenario = { config: { fans: 6 }, durationS: 600, events: [] };
const SHARED: Scenario = { config: { fans: 4 }, durationS: 900, events: [{ atS: 180 }, { atS: 300 }] };

function setHash(hash: string) {
  window.history.replaceState(null, "", window.location.pathname + hash);
}

function mount(validate = vi.fn(async (_b: Scenario) => ({ trace: new Array(901).fill(0) }))) {
  const apply = vi.fn();
  const hook = renderHook(
    (p: { scenario: Scenario; ready: boolean }) =>
      useSharedRun<Scenario>({ ...p, regionIds: ["fan-1", "psu-2"], validate, apply }),
    { initialProps: { scenario: DEFAULT, ready: true } },
  );
  return { hook, apply, validate };
}

beforeEach(() => setHash(""));
afterEach(() => cleanup());

describe("useSharedRun", () => {
  it("leaves every existing hash form to the app", async () => {
    for (const h of ["", "#scenario=fan-bill", "#scenario=fan-bill&t=900", "#lab=spread-the-heat", "#labs", "#phase=x", "#step=2"]) {
      setHash(h);
      const { hook, apply, validate } = mount();
      await act(async () => { await new Promise((r) => setTimeout(r, 20)); });
      expect(validate).not.toHaveBeenCalled();
      expect(apply).not.toHaveBeenCalled();
      expect(hook.result.current.notice).toBeNull();
      expect(window.location.hash).toBe(h);
      hook.unmount();
    }
  });

  it("opens a run link: validates the body, then applies it at the tick", async () => {
    setHash(await encodeRun({ v: 1, body: SHARED, t: 421, sel: "fan-1" }));
    const opened = window.location.hash;
    const { hook, apply, validate } = mount();
    // Twice, the second time after the app's effects: see useSharedRun.
    await waitFor(() => expect(apply).toHaveBeenCalledTimes(2));
    expect(validate).toHaveBeenCalledTimes(1);
    expect(validate).toHaveBeenCalledWith(SHARED);
    expect(apply).toHaveBeenNthCalledWith(1, SHARED, { t: 421, sel: "fan-1" });
    expect(apply).toHaveBeenNthCalledWith(2, SHARED, { t: 421, sel: "fan-1" });
    expect(apply.mock.calls[1][0]).toBe(apply.mock.calls[0][0]);
    expect(hook.result.current.notice).toBeNull();
    // The link the reader opened stays in the address bar...
    hook.rerender({ scenario: structuredClone(SHARED), ready: true });
    expect(window.location.hash).toBe(opened);
    // ...until they change a setting.
    hook.rerender({ scenario: { ...SHARED, durationS: 1200 }, ready: true });
    expect(window.location.hash).toBe("");
  });

  it("says so when the app did not load every field of the link", async () => {
    setHash(await encodeRun({ v: 1, body: SHARED }));
    const { hook, apply } = mount();
    await waitFor(() => expect(apply).toHaveBeenCalled());
    // The app's request after apply is not the link's body (a field was dropped).
    hook.rerender({ scenario: { ...SHARED, events: [] }, ready: true });
    expect(hook.result.current.notice).toMatch(/some of its settings could not be loaded/);
  });

  it("clamps the tick to the run and drops a region the map does not have", async () => {
    setHash(await encodeRun({ v: 1, body: SHARED, t: 5000, sel: "no-such-part" }));
    const { apply } = mount();
    await waitFor(() => expect(apply).toHaveBeenCalledWith(SHARED, { t: 900, sel: null }));
  });

  it("waits until the app is ready", async () => {
    setHash(await encodeRun({ v: 1, body: SHARED }));
    const validate = vi.fn(async () => ({ trace: [0] }));
    const apply = vi.fn();
    const hook = renderHook(
      (p: { ready: boolean }) => useSharedRun<Scenario>({ scenario: DEFAULT, ready: p.ready, validate, apply }),
      { initialProps: { ready: false } },
    );
    await act(async () => { await new Promise((r) => setTimeout(r, 20)); });
    expect(validate).not.toHaveBeenCalled();
    hook.rerender({ ready: true });
    await waitFor(() => expect(apply).toHaveBeenCalledWith(SHARED, { t: null, sel: null }));
  });

  it("a malformed link changes nothing and says so", async () => {
    setHash("#run=1.this-is-not-a-run");
    const { hook, apply, validate } = mount();
    await waitFor(() => expect(hook.result.current.notice).toBe(
      "This link could not be opened; showing the default run."));
    expect(validate).not.toHaveBeenCalled();
    expect(apply).not.toHaveBeenCalled();
    act(() => hook.result.current.dismiss());
    expect(hook.result.current.notice).toBeNull();
  });

  it("names a version mismatch", async () => {
    setHash("#run=7.AAAA");
    const { hook, apply } = mount();
    await waitFor(() => expect(hook.result.current.notice).toMatch(/different version of this page/));
    expect(apply).not.toHaveBeenCalled();
  });

  it("a body without the app's own shape never reaches the request", async () => {
    setHash(await encodeRun({ v: 1, body: { config: "x", durationS: 1, events: [] } }));
    const { hook, apply, validate } = mount();
    await waitFor(() => expect(hook.result.current.notice).toMatch(/could not be opened/));
    expect(validate).not.toHaveBeenCalled();
    expect(apply).not.toHaveBeenCalled();
  });

  it("a body the model refuses is not applied", async () => {
    setHash(await encodeRun({ v: 1, body: { ...SHARED, durationS: 10 ** 9 } }));
    const validate = vi.fn(async () => { throw new Error("simulate 422"); });
    const { hook, apply } = mount(validate);
    await waitFor(() => expect(hook.result.current.notice).toBe(
      "This link's settings were refused by the simulator; showing the default run."));
    expect(apply).not.toHaveBeenCalled();
  });

  it("follows a run link typed into an open tab, and ignores other hashes", async () => {
    const { hook, apply } = mount();
    setHash("#scenario=fan-bill");
    act(() => { window.dispatchEvent(new HashChangeEvent("hashchange")); });
    setHash(await encodeRun({ v: 1, body: SHARED, t: 2 }));
    act(() => { window.dispatchEvent(new HashChangeEvent("hashchange")); });
    await waitFor(() => expect(apply).toHaveBeenCalledTimes(2));
    expect(apply).toHaveBeenCalledWith(SHARED, { t: 2, sel: null });
    setHash("#run=1.broken");
    act(() => { window.dispatchEvent(new HashChangeEvent("hashchange")); });
    await waitFor(() => expect(hook.result.current.notice).toBe(
      "This link could not be opened; the run on screen is unchanged."));
  });
});

describe("RunTools", () => {
  const trace = [
    { t: 0, fanPowerW: 10.5, on: true, regionTemps: { cpu: 40 } },
    { t: 1, fanPowerW: 11.25, on: false, regionTemps: { cpu: 41 } },
  ];

  it("copies a link that decodes to the request and the tick", async () => {
    const writeText = vi.fn(async (_: string) => {});
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText } });
    render(<RunTools twin="PhysicsXR" scenario={SHARED} cursor={1} sel="fan-1" trace={trace} />);
    fireEvent.click(screen.getByText("Copy link to this moment"));
    await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1));
    const url = writeText.mock.calls[0][0];
    expect(url.startsWith("https://twins.test/site/DellPowerStore/#run=1")).toBe(true);
    expect(await decodeRun(url.slice(url.indexOf("#")))).toEqual({ v: 1, body: SHARED, t: 1, sel: "fan-1" });
    await waitFor(() => expect(screen.getByRole("status").textContent).toBe(`Link copied · ${url.length} characters`));
  });

  it("shows the link when there is no clipboard", async () => {
    vi.stubGlobal("navigator", { ...navigator, clipboard: undefined });
    render(<RunTools twin="PhysicsXR" scenario={SHARED} cursor={0} trace={trace} />);
    fireEvent.click(screen.getByText("Copy link to this moment"));
    const box = (await screen.findByLabelText("Link to this moment")) as HTMLInputElement;
    expect((await decodeRun(box.value.slice(box.value.indexOf("#"))))?.body).toEqual(SHARED);
  });

  it("says so when the run is too long for a link", async () => {
    let seed = 5;
    const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed; };
    const events = Array.from({ length: 4000 }, () => ({ atS: rnd(), note: `n${rnd()}` }));
    render(<RunTools twin="PhysicsXR" scenario={{ ...SHARED, events }} cursor={0} trace={trace} />);
    fireEvent.click(screen.getByText("Copy link to this moment"));
    await waitFor(() => expect(screen.getByRole("status").textContent).toMatch(/too long for a link/));
  });

  it("saves the trace as <twin>-<scenario>.csv and shows rows and size first", async () => {
    const blobs: Blob[] = [];
    vi.stubGlobal("URL", Object.assign(URL, {
      createObjectURL: (b: Blob) => { blobs.push(b); return "blob:x"; },
      revokeObjectURL: () => {},
    }));
    let name = "";
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
      name = this.download;
    });
    const { container } = render(
      <RunTools twin="PhysicsXR" scenarioId="dust-storm" scenario={SHARED} cursor={0} trace={trace} level={2} />);
    await waitFor(() => expect(container.querySelector(".run-csv-size")?.textContent).toMatch(/^2 rows · \d+ B$/), { timeout: 2000 });
    fireEvent.click(screen.getByText("Download CSV"));
    expect(name).toBe("PhysicsXR-dust-storm.csv");
    const text = await new Promise<string>((resolve) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.readAsText(blobs[0]);
    });
    const lines = text.replace(/^﻿/, "").split("\r\n");
    expect(lines.filter((l) => l.startsWith("#")).some((l) => l === "# scenario: dust-storm")).toBe(true);
    expect(lines.filter((l) => l.startsWith("#")).some((l) => l === "# reading level: 2")).toBe(true);
    const data = lines.filter((l) => l !== "" && !l.startsWith("#"));
    expect(data).toEqual(["t [s],fan_power_w [W],on,region_temps.cpu [°C]", "0,10.5,true,40", "1,11.25,false,41"]);
  });

  it("shows the hook's notice in the app's error style", () => {
    const { container } = render(
      <RunTools twin="PhysicsXR" scenario={SHARED} cursor={0} trace={[]} notice="This link could not be opened; showing the default run." />);
    expect(container.querySelector(".mini.an-error")?.textContent).toMatch(/could not be opened/);
    expect((screen.getByText("Download CSV") as HTMLButtonElement).disabled).toBe(true);
  });
});
