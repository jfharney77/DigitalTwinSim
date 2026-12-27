import { useEffect, useState } from "react";
import { fetchAnatomy, fetchUpgradeNotes, fetchUpgrades } from "../api";
import { useLevel } from "../level";
import { ServerView, type SlotLook } from "./ServerView";
import { UpgradeScatter } from "./UpgradeScatter";
import type { ServerAnatomy, UpgradeNotes, UpgradeOption, UpgradePlan } from "../types";

const gb = (n: number) => `${n.toLocaleString("en-US")} GB`;
const DEFAULT_STEP_GB = 256;

function slotLooks(o: UpgradeOption): Map<string, SlotLook> {
  const looks = new Map<string, SlotLook>();
  o.keptSlots.forEach((s) => looks.set(`slot-a${s}`, "kept"));
  o.movedSlots.forEach((s) => looks.set(`slot-a${s}`, "moved"));
  o.newSlots.forEach((s) => looks.set(`slot-a${s}`, "new"));
  return looks;
}

export function UpgradePage() {
  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [notes, setNotes] = useState<UpgradeNotes | null>(null);
  const [plan, setPlan] = useState<UpgradePlan | null>(null);
  const [count, setCount] = useState(12);
  const [dimm, setDimm] = useState(64);
  // The reader's target in GB; null until they move the slider.
  const [wanted, setWanted] = useState<number | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchUpgradeNotes()])
      .then(([a, n]) => {
        setAnatomy(a);
        setNotes(n);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    let live = true;
    fetchUpgrades(count, dimm)
      .then((p) => live && setPlan(p))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [count, dimm]);

  const startGb = plan?.start.capacityGb ?? 0;
  // Slider stops: every capacity above today's that some allowed build holds.
  const stops = plan
    ? [...new Set(plan.options.map((o) => o.capacityGb))]
        .filter((c) => c > startGb)
        .sort((a, b) => a - b)
    : [];
  const target =
    stops.find((c) => c >= (wanted ?? startGb + DEFAULT_STEP_GB)) ?? stops[stops.length - 1] ?? null;
  const options = plan && target !== null ? plan.options.filter((o) => o.capacityGb >= target) : [];
  // Default: the build of today's module size that buys the fewest, so the
  // page opens on the cheap path; the table's first row is the fast one.
  const cheapest = options
    .filter((o) => o.kept > 0)
    .sort((a, b) => a.bought - b.bought)[0];
  const selected = options.find((o) => o.id === chosen) ?? cheapest ?? options[0] ?? null;
  const looks = selected ? slotLooks(selected) : new Map<string, SlotLook>();
  const lit = new Set(looks.keys());
  if (lit.size) lit.add("cpu");

  return (
    <>
      <div className="an-hero">
        <h2>{notes?.introTitle ?? ""}</h2>
        <p>{notes?.intro ?? ""}</p>
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {plan && target === null && (
          <div className="an-card">
            <p className="uc-para">
              {gb(startGb)} is the most Dell allows in this server. There is nothing larger to plan.
            </p>
          </div>
        )}
        {plan && target !== null && (
          <>
            <div className="an-card">
              <UpgradeScatter
                options={options}
                selected={selected}
                startGbps={plan.start.bandwidthGbps}
                onSelect={setChosen}
              />
              <p className="mini">{notes?.bandwidthNote}</p>
            </div>
            {anatomy && selected && (
              <div className="an-card up-drawing">
                <p className="uc-para up-chosen">
                  <strong>
                    {selected.count} × {selected.dimmGb} GB
                  </strong>
                  : {gb(selected.capacityGb)} at {selected.busMts.toLocaleString("en-US")} MT/s, ceiling{" "}
                  {selected.bandwidthGbps.toFixed(1)} GB/s. Keeps {selected.kept}, buys {selected.bought},
                  pulls {selected.pulled}
                  {selected.moved > 0 ? `, moves ${selected.moved}` : ""}.
                </p>
                <ServerView anatomy={anatomy} active={lit} slotLook={(id) => looks.get(id)} />
                <p className="mini">
                  Solid slot: a module that stays where it is. Solid with a dashed edge: a kept module
                  moved into this slot. Outlined: a bought module.
                </p>
              </div>
            )}
            <div className="an-card uc-build up-table">
              <h3>
                {options.length} builds that hold at least {gb(target)}
              </h3>
              <p className="mini">Highest bandwidth ceiling first, then fewest modules bought.</p>
              <table>
                <thead>
                  <tr>
                    {["Build", "Capacity", "Kept", "Bought", "Pulled", "Moved", "Speed and ceiling", "Fans"].map(
                      (h) => (
                        <th scope="col" key={h}>
                          {h}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {options.map((o) => (
                    <tr key={o.id} className={o.id === selected?.id ? "up-row-selected" : ""}>
                      <th scope="row">
                        <button aria-pressed={o.id === selected?.id} onClick={() => setChosen(o.id)}>
                          {o.count} × {o.dimmGb} GB
                        </button>
                      </th>
                      <td data-label="Capacity">{gb(o.capacityGb)}</td>
                      <td data-label="Kept">{o.kept}</td>
                      <td data-label="Bought">{o.bought}</td>
                      <td data-label="Pulled">{o.pulled}</td>
                      <td data-label="Moved">{o.moved}</td>
                      <td data-label="Speed and ceiling">
                        {o.busMts.toLocaleString("en-US")} MT/s · {o.bandwidthGbps.toFixed(1)} GB/s
                      </td>
                      <td data-label="Fans">{o.needsHprFans ? "HPR Silver" : "not set by memory"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>In the server now</h2>
          <label className="field">
            Modules fitted
            <select
              aria-label="Modules fitted"
              value={count}
              onChange={(e) => {
                setCount(Number(e.target.value));
                setWanted(null);
                setChosen(null);
              }}
            >
              {(plan?.counts ?? [count]).map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Module size
            <select
              aria-label="Module size"
              value={dimm}
              onChange={(e) => {
                setDimm(Number(e.target.value));
                setWanted(null);
                setChosen(null);
              }}
            >
              {(plan?.sizesGb ?? [dimm]).map((s) => (
                <option key={s} value={s}>
                  {s} GB
                </option>
              ))}
            </select>
          </label>
          {plan && (
            <>
              <div className="stat">
                <span>Capacity</span>
                <span>{gb(plan.start.capacityGb)}</span>
              </div>
              <div className="stat">
                <span>Bandwidth ceiling</span>
                <span>{plan.start.bandwidthGbps.toFixed(1)} GB/s</span>
              </div>
            </>
          )}
        </section>
        {target !== null && (
          <section className="an-panel">
            <h2>Needed</h2>
            <label className="field">
              At least {gb(target)}
              <input
                type="range"
                aria-label="Target capacity"
                aria-valuetext={gb(target)}
                min={0}
                max={stops.length - 1}
                value={stops.indexOf(target)}
                onChange={(e) => {
                  setWanted(stops[Number(e.target.value)]);
                  setChosen(null);
                }}
              />
            </label>
          </section>
        )}
        <section className="an-panel">
          <h2>What is assumed</h2>
          <p className="mini">{notes?.movingNote}</p>
          <p className="mini">{notes?.readingNote}</p>
        </section>
      </aside>
    </>
  );
}
