import { cleanup, fireEvent, render } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, describe, expect, it } from "vitest";
import { TurboPanel } from "../../src/components/turbo/TurboPanel";
import { bindingSegments } from "../../src/components/turbo/turboSegments";
import type { TurboBinding, TurboSample } from "../../src/components/turbo/turboSegments";

afterEach(cleanup);

const sample = (seconds: number, binding: TurboBinding, powerW = 100): TurboSample => ({
  seconds,
  binding,
  powerW,
  averageW: powerW,
  heatsinkC: 40,
  junctionC: 60,
});

describe("bindingSegments", () => {
  it("splits on every change of binding and keeps the line joined", () => {
    const run = [sample(0, "rail"), sample(1, "rail"), sample(2, "budget"), sample(3, "thermal")];
    const got = bindingSegments(run);
    expect(got.map((s) => s.binding)).toEqual(["rail", "budget", "thermal"]);
    expect(got.map((s) => s.points.map((p) => p.seconds))).toEqual([[0, 1, 2], [2, 3], [3]]);
  });

  it("is one segment when nothing changes, and none for no samples", () => {
    expect(bindingSegments([sample(0, "turbo"), sample(1, "turbo")])).toHaveLength(1);
    expect(bindingSegments([])).toEqual([]);
  });

  it("keeps a binding that returns as its own segment", () => {
    const run = [sample(0, "turbo"), sample(1, "demand"), sample(2, "turbo")];
    expect(bindingSegments(run).map((s) => s.binding)).toEqual(["turbo", "demand", "turbo"]);
  });
});

describe("TurboPanel", () => {
  const profile = (id: string, binding: TurboBinding) => ({
    id,
    label: id,
    note: "",
    pl1W: 125,
    pl2W: 250,
    railCapW: null,
    sustainedW: 125,
    changes: [sample(0, binding)],
    samples: [sample(0, binding), sample(10, "budget")],
    parameters: [],
  });

  it("strokes each stretch with its binding and switches profile", () => {
    const data = {
      mode: "m",
      modes: ["m"],
      title: "Turbo",
      intro: "",
      notes: [],
      profiles: [profile("one", "turbo"), profile("two", "rail")],
    };
    const { container, getByText } = render(createElement(TurboPanel, { data }));
    const strokes = () =>
      [...container.querySelectorAll(".tw-turbo-power")].map((p) => p.getAttribute("data-binding"));
    expect(strokes()).toEqual(["turbo", "budget"]);
    fireEvent.click(getByText("two"));
    expect(strokes()).toEqual(["rail", "budget"]);
  });
});
