// The photo comparison's verdicts on the isometric drawing: off until the
// reader asks, the right outline per verdict, faded where the photo says
// nothing, a key, and never in a tour.
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { IsoSwitch, IsoView } from "../../src/components/isometric";
import {
  VERDICT_COLOUR,
  resetPhotoVerdicts,
  setPhotoVerdicts,
  setShowPhotoVerdicts,
} from "../../src/components/photocompare/verdicts";

const REGIONS = [
  { id: "cpu", label: "CPU", x: 10, y: 5, w: 20, h: 20, z: 0, height: 4 },
  { id: "fan", label: "Fans", x: 40, y: 5, w: 30, h: 10, z: 0, height: 6 },
  { id: "psu", label: "PSU", x: 75, y: 5, w: 20, h: 10, z: 0, height: 5 },
];
const PAINT = () => ({ fill: "#123", stroke: "#456", text: "#fff" });

function view(camera?: { x: number; y: number; w: number; h: number }) {
  return render(
    <IsoView width={100} height={40} regions={REGIONS} paint={PAINT} ariaLabel="toy" camera={camera} />,
  );
}

function faceStroke(container: HTMLElement, id: string): string | null {
  return container.querySelector(`[data-iso-region="${id}"] [data-iso-face="top"]`)!.getAttribute("stroke");
}

beforeEach(() => {
  window.localStorage.clear();
  resetPhotoVerdicts();
});
afterEach(cleanup);

describe("photo verdicts on the isometric view", () => {
  it("draws nothing extra until the reader turns them on", () => {
    act(() => setPhotoVerdicts({ cpu: "match", fan: "moved", psu: "not_visible" }));
    const { container } = view();
    expect(faceStroke(container, "cpu")).toBe("#456");
    expect(container.querySelector(".iso-verdict-key")).toBeNull();
  });

  it("outlines each part in its verdict's colour, fades the silent ones, and keys them", () => {
    act(() => {
      setPhotoVerdicts({ cpu: "match", fan: "moved", psu: "not_visible" });
      setShowPhotoVerdicts(true);
    });
    const { container } = view();
    expect(faceStroke(container, "cpu")).toBe(VERDICT_COLOUR.match);
    expect(faceStroke(container, "fan")).toBe(VERDICT_COLOUR.moved);
    const psu = container.querySelector<SVGGElement>('[data-iso-region="psu"]')!;
    expect(psu.style.opacity).toBe("0.45");
    expect(psu.getAttribute("aria-label")).toBe("PSU: Hidden in this photo");
    const key = container.querySelector(".iso-verdict-key")!;
    expect(key.textContent).toContain("Matches the photo");
    expect(key.textContent).toContain("In a different place");
    expect(key.textContent).not.toContain("Not in the photo");
  });

  it("never colours a tour's camera view", () => {
    act(() => {
      setPhotoVerdicts({ cpu: "match" });
      setShowPhotoVerdicts(true);
    });
    const { container } = view({ x: 0, y: 0, w: 50, h: 40 });
    expect(faceStroke(container, "cpu")).toBe("#456");
    expect(container.querySelector(".iso-verdict-key")).toBeNull();
  });

  it("offers the switch only in the isometric view and only when there are verdicts", () => {
    const props = { onMode: () => {}, exploded: false, onExploded: () => {} };
    const { rerender } = render(<IsoSwitch mode="iso" {...props} />);
    expect(screen.queryByText("Photo verdicts")).toBeNull();
    act(() => setPhotoVerdicts({ cpu: "match" }));
    rerender(<IsoSwitch mode="top" {...props} />);
    expect(screen.queryByText("Photo verdicts")).toBeNull();
    rerender(<IsoSwitch mode="iso" {...props} />);
    const button = screen.getByText("Photo verdicts");
    expect(button.getAttribute("aria-pressed")).toBe("false");
    fireEvent.click(button);
    expect(screen.getByText("Photo verdicts").getAttribute("aria-pressed")).toBe("true");
    expect(window.localStorage.getItem("twin-photo-verdicts")).toBe("on");
  });
});
