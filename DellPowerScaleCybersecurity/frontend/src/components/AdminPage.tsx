// The incident again with a stolen administrator (TI-088). Everything shown is
// served: the steps, what is left to restore from, and the counts. The page
// only holds the cursor and the two settings.
import { useEffect, useState } from "react";
import { Legend, TraceViz } from "@twinsim/twin-ui";
import { fetchAdminIncident } from "../api";
import { useLevel } from "../level";
import type {
  AdminResponse,
  MpaSetting,
  PlatformAnatomy,
  RestoreSource,
} from "../types";
import { KIND_LABEL } from "./AnatomyPage";
import { ClusterView } from "./ClusterView";

const n = (x: number) => x.toLocaleString("en-US");

const SOURCE_NAMES: Record<RestoreSource, string> = {
  "scheduled-snapshot": "scheduled snapshot",
  "protective-snapshots": "protective snapshots",
  vault: "vault copy",
};

const DELETE_NAMES = {
  "not-tried": "none yet",
  pending: "waiting for a second person",
  rejected: "rejected",
  done: "carried out",
};

const VAULT_AGES = [24, 48, 168];

// #scenario=stolen-admin[&mpa=on][&phase=<name>]
function fromHash() {
  const h = window.location.hash;
  return {
    mpa: (/&mpa=on\b/.test(h) ? "on" : "off") as MpaSetting,
    phase: h.match(/&phase=([a-z-]+)/)?.[1] ?? null,
  };
}

export function AdminPage({ anatomy }: { anatomy: PlatformAnatomy }) {
  const level = useLevel();
  const [mpa, setMpa] = useState<MpaSetting>(() => fromHash().mpa);
  const [age, setAge] = useState(24);
  const [data, setData] = useState<AdminResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchAdminIncident(mpa, age)
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [mpa, age, level]);

  // A deep-linked phase applies once the trace is here, and again when the
  // hash changes while the page is open.
  const ready = data !== null;
  useEffect(() => {
    if (!ready) return;
    const apply = () => {
      const h = fromHash();
      setMpa(h.mpa);
      const i = data!.trace.findIndex((s) => s.phase === h.phase);
      if (i >= 0) setCursor(i);
    };
    apply();
    window.addEventListener("hashchange", apply);
    return () => window.removeEventListener("hashchange", apply);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready]);

  const choose = (next: MpaSetting) => {
    setMpa(next);
    window.history.replaceState(
      null,
      "",
      `#scenario=stolen-admin${next === "on" ? "&mpa=on" : ""}`,
    );
  };

  const state = data?.trace[cursor] ?? null;
  const last = data ? data.trace.length - 1 : 0;
  const region = anatomy.regions.find((r) => r.id === regionId) ?? null;

  return (
    <>
      <div className="an-hero admin-intro">
        <h2>{data?.introTitle ?? ""}</h2>
        <p>{data?.intro ?? ""}</p>
        <div className="btnrow">
          <span>Multi-Party Authorization</span>
          {(["off", "on"] as const).map((v) => (
            <button
              key={v}
              className={v === mpa ? "primary" : ""}
              aria-pressed={v === mpa}
              onClick={() => choose(v)}
            >
              {v === "on" ? "On" : "Off"}
            </button>
          ))}
        </div>
      </div>
      <div className="stage">
        <div className="an-card">
          {error && <div className="mini an-error">{error}</div>}
          {data && state && (
            <>
              <ClusterView
                anatomy={anatomy}
                active={new Set(state.activeRegions)}
                access={data.access}
                denied={new Set(state.deniedUsers)}
                suspect={state.eventOpen ? data.compromisedUser : null}
                selected={regionId}
                onSelect={setRegionId}
              />
              <div className="poweron-desc">
                <strong>{state.label}.</strong> {state.description}
              </div>
              <TraceViz
                viz={data.viz ?? null}
                trace={data.trace}
                cursor={cursor}
                onCursor={setCursor}
              />
            </>
          )}
        </div>
      </div>

      <aside className="controls">
        <div className="an-panel">
          <h2>Playback</h2>
          <div className="btnrow">
            <button disabled={cursor === 0} onClick={() => setCursor(cursor - 1)}>
              Back
            </button>
            <button
              className="primary"
              disabled={cursor >= last}
              onClick={() => setCursor(cursor + 1)}
            >
              Step
            </button>
          </div>
          <div className="phase">{state?.label ?? ""}</div>
          <label className="field">
            Vault copy age (estimate)
            <select value={age} onChange={(e) => setAge(Number(e.target.value))}>
              {VAULT_AGES.map((h) => (
                <option key={h} value={h}>
                  {h} hours
                </option>
              ))}
            </select>
          </label>
        </div>

        {state && (
          <div className="an-panel admin-sources-panel">
            <h2>Left to restore from</h2>
            <ul className="admin-sources">
              {state.restoreSources.map((s) => (
                <li key={s}>{SOURCE_NAMES[s]}</li>
              ))}
            </ul>
            <div className="stat">
              <span>snapshot delete request</span>
              <span>{DELETE_NAMES[state.snapshotDelete]}</span>
            </div>
            <div className="stat">
              <span>account disabled</span>
              <span>{state.accountDisabled ? "yes" : "no"}</span>
            </div>
            <div className="stat">
              <span>vault link</span>
              <span>{state.vaultLinkOpen ? "open (restoring)" : "closed"}</span>
            </div>
            <div className="stat">
              <span>files encrypted</span>
              <span>{n(state.filesEncrypted)}</span>
            </div>
            <div className="stat">
              <span>from protective snapshots</span>
              <span>{n(state.filesRestoredFromEventSnapshot)}</span>
            </div>
            <div className="stat">
              <span>from the scheduled snapshot</span>
              <span>{n(state.filesRestoredFromScheduledSnapshot)}</span>
            </div>
            <div className="stat">
              <span>from the vault</span>
              <span>{n(state.filesRestoredFromVault)}</span>
            </div>
            <div className="stat">
              <span>oldest copy used</span>
              <span>
                {state.recoveryPointAgeHours > 0
                  ? `${state.recoveryPointAgeHours} h old`
                  : "not restoring yet"}
              </span>
            </div>
            <div className="stat">
              <span>other users interrupted</span>
              <span>{state.unaffectedUsersInterrupted}</span>
            </div>
          </div>
        )}

        {data && (
          <div className="an-panel">
            <h2>What this rests on</h2>
            {data.admin.assumptions.map((a) => (
              <p key={a} className="mini">
                {a}
              </p>
            ))}
            {data.admin.sources.map((s) => (
              <p key={s.url} className="mini">
                <a href={s.url} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
              </p>
            ))}
          </div>
        )}

        {region && (
          <section className="an-panel">
            <h2>{region.label}</h2>
            <p className="an-desc">{region.description}</p>
          </section>
        )}
        <section className="an-panel">
          <Legend
            regions={anatomy.regions}
            kindLabel={(k) => (KIND_LABEL as Record<string, string>)[k] ?? k}
          />
        </section>
      </aside>
    </>
  );
}
