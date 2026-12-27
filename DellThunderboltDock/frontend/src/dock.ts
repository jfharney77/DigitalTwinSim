// Which dock the pages show (DCI-202): the Thunderbolt 5 dock by default, or
// its USB-C sibling. A module-level store like level.ts, so api.ts can read
// it. The guided tour and the use cases are the Thunderbolt dock's only.
import { useEffect, useState } from "react";

export type DockModel = "sd25tb5" | "wd25";

export const DOCK_LABEL: Record<DockModel, string> = {
  sd25tb5: "Thunderbolt 5 dock",
  wd25: "USB-C dock (WD25)",
};

let current: DockModel = /^#wd25/.test(window.location.hash) ? "wd25" : "sd25tb5";
const subscribers = new Set<(m: DockModel) => void>();

export function getDockModel(): DockModel {
  return current;
}

export function setDockModel(model: DockModel): void {
  if (model === current) return;
  current = model;
  subscribers.forEach((fn) => fn(model));
}

export function useDockModel(): DockModel {
  const [model, setLocal] = useState<DockModel>(current);
  useEffect(() => {
    setLocal(current);
    subscribers.add(setLocal);
    return () => {
      subscribers.delete(setLocal);
    };
  }, []);
  return model;
}
