import type { PoeClass, PoeRequest, PortGroup } from "../types";

const PORTS = 48;

/** The planner's inputs. The planner page and the lab share them. */
export function PoeControls({
  value,
  onChange,
}: {
  value: PoeRequest;
  onChange: (next: PoeRequest) => void;
}) {
  const used = value.groups.reduce((n, g) => n + g.count, 0);
  const set = (patch: Partial<PoeRequest>) => onChange({ ...value, ...patch });
  const setGroup = (i: number, patch: Partial<PortGroup>) =>
    set({
      groups: value.groups.map((g, j) => (j === i ? { ...g, ...patch } : g)),
    });

  return (
    <div className="poe-form">
      {value.groups.map((g, i) => (
        <fieldset key={i}>
          <legend>
            {value.groups.length > 1 ? "Port group" : "Ports"} ({g.count})
          </legend>
          <label className="field">
            ports in this group: {g.count}
            <input
              type="range"
              min={1}
              max={PORTS - used + g.count}
              value={g.count}
              onChange={(e) => setGroup(i, { count: Number(e.target.value) })}
            />
          </label>
          <label className="field">
            class asked for
            <select
              value={g.requestedClass}
              onChange={(e) =>
                setGroup(i, {
                  requestedClass: Number(e.target.value) as PoeClass,
                })
              }
            >
              <option value={8}>Class 8 (71.3 W at the device)</option>
              <option value={6}>Class 6 (51 W)</option>
              <option value={4}>Class 4 (25.5 W)</option>
            </select>
          </label>
          <label className="field">
            cable run: {g.cableM} m
            <input
              type="range"
              min={5}
              max={100}
              step={5}
              value={g.cableM}
              onChange={(e) => setGroup(i, { cableM: Number(e.target.value) })}
            />
          </label>
          {value.groups.length > 1 && (
            <button
              onClick={() =>
                set({ groups: value.groups.filter((_, j) => j !== i) })
              }
            >
              Remove group
            </button>
          )}
        </fieldset>
      ))}
      {used < PORTS && value.groups.length < 4 && (
        <button
          onClick={() =>
            set({
              groups: [
                ...value.groups,
                {
                  count: Math.min(12, PORTS - used),
                  requestedClass: 6,
                  cableM: 50,
                },
              ],
            })
          }
        >
          Add a group of ports
        </button>
      )}
      <label className="field">
        bundles the cables are split into: {value.bundles}
        <input
          type="range"
          min={1}
          max={8}
          value={value.bundles}
          onChange={(e) => set({ bundles: Number(e.target.value) })}
        />
      </label>
      <label className="field">
        ceiling temperature: {value.ambientC} C
        <input
          type="range"
          min={20}
          max={60}
          value={value.ambientC}
          onChange={(e) => set({ ambientC: Number(e.target.value) })}
        />
      </label>
      <label className="field">
        cable rating
        <select
          value={value.ratingC}
          onChange={(e) => set({ ratingC: Number(e.target.value) })}
        >
          <option value={60}>60 C</option>
          <option value={75}>75 C</option>
          <option value={90}>90 C</option>
        </select>
      </label>
      <label className="field">
        power supplies in the switch
        <select
          value={value.internalPsus}
          onChange={(e) => set({ internalPsus: Number(e.target.value) })}
        >
          <option value={1}>1 x 1600 W</option>
          <option value={2}>2 x 1600 W</option>
        </select>
      </label>
      <label className="field">
        supplies in the external shelf
        <select
          value={value.shelfPsus}
          onChange={(e) => set({ shelfPsus: Number(e.target.value) })}
        >
          {[0, 1, 2, 3].map((n) => (
            <option key={n} value={n}>
              {n === 0 ? "no shelf" : `${n} x 1600 W`}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        12.5 ohm cable limit read as
        <select
          value={value.reading}
          onChange={(e) =>
            set({ reading: e.target.value as PoeRequest["reading"] })
          }
        >
          <option value="hot">a warm-cable figure (65 C)</option>
          <option value="cold">a 20 C figure</option>
        </select>
      </label>
    </div>
  );
}
