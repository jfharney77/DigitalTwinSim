// The one-idea page's colours: the ledger is painted by meaning, the key
// explains what the step shows, and the what-if hands its choices to the page.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { LedgerBook, ToneKey, WhatIfPanel } from "../../src/components/ideatwin";
import type { IdeaLedger, IdeaState, IdeaWhatIf } from "../../src/components/ideatwin";
import { Legend } from "../../src/components/legend";

afterEach(cleanup);
const colours = { meanings: { on: "Moving", warn: "Broken", off: "Not there" }, ledger: { Fine: "on", Lost: "warn" } } as const;
const ledger = (fine: number): IdeaLedger => ({
  title: "Requests", unit: "", totalLabel: "All", total: 10, basis: "arithmetic",
  rows: [{ label: "Fine", value: fine, note: "" }, { label: "Lost", value: 10 - fine, note: "" }],
});

test("a ledger row has its tone, a row at zero has no bar, and without a key the old colours stay", () => {
  const { container, rerender } = render(<LedgerBook ledger={ledger(7)} colours={colours} />);
  const painted = () => [...container.querySelectorAll(".ledger-bar > span")].map((e) => e.getAttribute("data-tone") ?? e.getAttribute("data-slot"));
  expect(painted()).toEqual(["on", "warn"]);
  rerender(<LedgerBook ledger={ledger(10)} colours={colours} />);
  expect(painted()).toEqual(["on"]);
  rerender(<LedgerBook ledger={ledger(7)} />);
  expect(painted()).toEqual(["0", "1"]);
});

test("the key lists the tones of this step, cells and lines included, and no others", () => {
  const state = {
    looks: [{ regionId: "a", tone: "off", text: "", fill: null, cells: [{ tone: "warn", count: 2 }, { tone: "good", count: 0 }] }],
    lines: [],
  } as unknown as IdeaState;
  render(<ToneKey state={state} colours={colours} />);
  expect(screen.getAllByRole("listitem").map((e) => e.textContent)).toEqual(["Broken", "Not there"]);
});

test("choosing an option hands the page the new choices", () => {
  const whatIf = {
    title: "Try", intro: "", knobs: [{ id: "a", label: "Size", options: ["small", "large"], default: 0 }],
    cells: [0, 1].map((i) => ({ key: String(i), headline: `answer ${i}`, tone: "good", ledger: ledger(5 + i) })),
  } as IdeaWhatIf;
  const onPicks = vi.fn();
  render(<WhatIfPanel whatIf={whatIf} picks={[0]} onPicks={onPicks} />);
  expect(screen.getByRole("status").textContent).toBe("answer 0");
  fireEvent.change(screen.getByLabelText("Size"), { target: { value: "1" } });
  expect(onPicks).toHaveBeenCalledWith([1]);
});

test("the legend says what a dashed outline means on this map", () => {
  const { rerender, container } = render(<Legend regions={[{ kind: "psu" }]} />);
  expect(container.textContent).toContain("Failed: dashed outline");
  rerender(<Legend regions={[{ kind: "psu" }]} dashed="Not in use, or not there" />);
  expect(container.textContent).not.toContain("Failed");
});
