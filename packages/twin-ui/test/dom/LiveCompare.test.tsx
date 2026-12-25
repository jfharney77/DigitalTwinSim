// LiveCompare in a page: the vendor's picture beside the drawing, each part
// paired, and an honest page when the picture does not come.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { LiveCompare, type LiveCompareProps, type LivePicture } from "../../src/components/livecompare";

const spot = (regionId: string, x: number, over = {}) => ({
  regionId, points: [[x, 0.1], [x + 0.1, 0.1], [x + 0.1, 0.3], [x, 0.3]] as [number, number][], ...over,
});
const picture = (id: string, over: Partial<LivePicture> = {}): LivePicture => ({
  id, label: `Picture ${id}`, imageUrl: `https://dl.dell.com/${id}.jpg`, pageUrl: "https://www.dell.com/manual", pageLabel: "The manual",
  width: 800, height: 600, front: "left", caption: "From above", credit: "Dell Technologies", hotspots: [], ...over,
});
const REGIONS = [
  { id: "cpu1", kind: "cpu", label: "CPU 1", x: 10, y: 10, w: 10, h: 10 },
  { id: "bay", kind: "storage", label: "Drive bay", x: 0, y: 0, w: 5, h: 50 },
  { id: "idrac", kind: "management", label: "iDRAC9", x: 40, y: 10, w: 10, h: 10 },
];
const ONE = picture("one", { hotspots: [spot("cpu1", 0.2, { callout: 10, vendorName: "Heat sink for processor 1" }), spot("bay", 0.5, { note: "The cover is on." })] });

// jsdom fetches no images, so the test plays the server.
let asked: { src: string; referrerPolicy: string; onload?: () => void; onerror?: () => void }[] = [];
beforeEach(() => {
  asked = [];
  vi.stubGlobal("Image", class { src = ""; referrerPolicy = ""; onload?: () => void; onerror?: () => void; constructor() { asked.push(this); } });
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const onActive = vi.fn();
const onSelect = vi.fn();
const show = (over: Partial<LiveCompareProps> = {}) =>
  render(<LiveCompare pictures={[ONE]} regions={REGIONS} mapWidth={100} mapHeight={58} activeId={null} onActive={onActive} onSelect={onSelect} {...over}><p>the drawing</p></LiveCompare>);
const answer = (how: "onload" | "onerror") => act(() => { asked.at(-1)![how]?.(); });

describe("LiveCompare", () => {
  it("asks for the picture without saying which page asked, and shows the drawing meanwhile", () => {
    show();
    expect(asked[0]).toMatchObject({ src: ONE.imageUrl, referrerPolicy: "no-referrer" });
    expect(screen.getByRole("status").textContent).toMatch(/Loading/);
    expect(screen.getByText("the drawing")).toBeTruthy();
  });

  it("pairs every outlined part, by Dell's number and name where there is one", () => {
    show();
    answer("onload");
    const cpu = document.querySelector('.lc-part[data-region="cpu1"]') as HTMLElement;
    expect(within(cpu).getByAltText("CPU 1 in Dell's picture").getAttribute("src")).toBe(ONE.imageUrl);
    expect(within(cpu).getByLabelText("CPU 1 in the drawing")).toBeTruthy();
    expect(within(cpu).getByText("Dell's figure, 10: Heat sink for processor 1")).toBeTruthy();
    expect(within(document.querySelector('.lc-part[data-region="bay"]') as HTMLElement).getByText("The cover is on.")).toBeTruthy();
  });

  it("names what the picture cannot show, and links the page it came from", () => {
    show();
    answer("onload");
    expect(screen.getByText(/not visible in this picture: iDRAC9\./)).toBeTruthy();
    expect(screen.getByRole("link", { name: "The manual" }).getAttribute("href")).toBe("https://www.dell.com/manual");
  });

  it("says so when the picture does not come, and keeps the drawing and the names", () => {
    show();
    answer("onerror");
    expect(screen.getByRole("status").textContent).toMatch(/could not be loaded/);
    expect(screen.getByText("the drawing")).toBeTruthy();
    expect(screen.getAllByText("Not loaded")).toHaveLength(2);
    expect(document.querySelectorAll("img")).toHaveLength(0);
  });

  it("selects a part from the list", () => {
    show();
    answer("onload");
    fireEvent.click(within(document.querySelector('.lc-part[data-region="cpu1"]') as HTMLElement).getByRole("button", { name: "CPU 1" }));
    expect(onSelect).toHaveBeenCalledWith("cpu1");
  });

  it("changes picture with the tabs, and shows none for a single picture", () => {
    const two = picture("two", { hotspots: [spot("idrac", 0.3)] });
    const { unmount } = show({ pictures: [ONE, two] });
    fireEvent.click(screen.getByRole("button", { name: "Picture two" }));
    expect(asked.at(-1)!.src).toBe(two.imageUrl);
    expect(document.querySelector('.lc-part[data-region="idrac"]')).toBeTruthy();
    expect(document.querySelector('.lc-part[data-region="cpu1"]')).toBeNull();
    unmount();
    show();
    expect(screen.queryByRole("group", { name: /pictures to compare/ })).toBeNull();
  });
});
