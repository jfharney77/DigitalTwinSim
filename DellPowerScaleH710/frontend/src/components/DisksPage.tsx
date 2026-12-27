import { useEffect, useState } from "react";
import { DriveHealthPanel } from "./DriveHealthPanel";
import { FanTonePanel } from "./FanTonePanel";

// The sixty hard disks one H710 or A310 chassis holds, looked at as
// machines: what the fans do to them (DCI-323) and which to retire before
// they fail (DCI-268). #disks, #disks/<tab>.

type Tab = "fans" | "health";
const TABS: { id: Tab; label: string }[] = [
  { id: "fans", label: "Fan tones" },
  { id: "health", label: "Drive health" },
];

function tabFromHash(): Tab {
  const m = window.location.hash.match(/^#disks\/([a-z-]+)/);
  return TABS.find((t) => t.id === m?.[1])?.id ?? "fans";
}

export function DisksPage({ level }: { level: number }) {
  const [tab, setTab] = useState<Tab>(tabFromHash);
  useEffect(() => {
    const onHash = () => setTab(tabFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  const pick = (id: Tab) => {
    setTab(id);
    window.history.replaceState(null, "", `#disks/${id}`);
  };
  return (
    <>
      <div className="an-hero">
        <h2>Sixty disks in one box</h2>
        <p>
          {level <= 2
            ? "The other pages treat a hard disk as a number: 200 MB/s. A disk is also a machine with a spinning platter and a head that has to stay on a track far thinner than a hair, and sixty of them share one box with its fans. This page asks what the fans do to them, and which disks are worth replacing before they fail. Everything here is a model built on estimates, with the few published figures marked."
            : "The trace treats a drive as a constant, 200 MB/s. This page treats the sixty drives of one chassis as mechanisms sharing a box with its fans, some of which will fail. Everything here is a model on estimates, with the few published figures marked; none of it changes the trace."}
        </p>
      </div>
      <div className="stage disks-stage">
        <div className="an-card">
          {TABS.length > 1 && (
            <nav className="uc-tabs" aria-label="Disk topics">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  className={t.id === tab ? "active" : ""}
                  aria-pressed={t.id === tab}
                  onClick={() => pick(t.id)}
                >
                  {t.label}
                </button>
              ))}
            </nav>
          )}
          {tab === "fans" && <FanTonePanel level={level} />}
          {tab === "health" && <DriveHealthPanel level={level} />}
        </div>
      </div>
    </>
  );
}
