import { DOCK_LABEL, setDockModel, useDockModel, type DockModel } from "../dock";

// Two buttons, the dock in force filled. Used on the three pages that exist
// for both docks.
export function DockPicker() {
  const model = useDockModel();
  return (
    <div className="btnrow dock-picker" role="group" aria-label="Which dock">
      {(Object.keys(DOCK_LABEL) as DockModel[]).map((m) => (
        <button
          key={m}
          className={m === model ? "primary" : ""}
          aria-pressed={m === model}
          onClick={() => setDockModel(m)}
        >
          {DOCK_LABEL[m]}
        </button>
      ))}
    </div>
  );
}
