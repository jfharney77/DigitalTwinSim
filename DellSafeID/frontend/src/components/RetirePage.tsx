import { useEffect, useState } from "react";
import { fetchAnatomy, fetchRetire } from "../api";
import { useLevel } from "../level";
import { VaultView, type MapHolding } from "./VaultView";
import type { RetireResponse, SafeIdAnatomy, SourceState } from "../types";

// The retirement planner: tick what you would do to the laptop before it
// changes hands, and the holdings it removes leave the map. Which action
// removes what, and why, comes from backend/app/retire.py.

const STATE_LABEL: Record<SourceState, string> = {
  read: "a source says so",
  reading: "the twin's reading",
  excerpt: "assumption: source seen only as a search excerpt",
};

// #retire=erase,reimage starts with those actions ticked.
function actionsFromHash(): string[] {
  const m = window.location.hash.match(/^#retire=([a-z,-]+)$/);
  return m ? m[1].split(",").filter(Boolean) : [];
}

const bytes = (n: number) => `${n.toLocaleString("en-US")} B`;

export function RetirePage() {
  const [ticked, setTicked] = useState<string[]>(actionsFromHash);
  const [implanted, setImplanted] = useState(false);
  const [data, setData] = useState<RetireResponse | null>(null);
  const [anatomy, setAnatomy] = useState<SafeIdAnatomy | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchAnatomy()
      .then(setAnatomy)
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    let stale = false;
    fetchRetire(ticked)
      .then((d) => {
        if (stale) return;
        setData(d);
        setError(null);
        // A hand-typed link may name them in another order.
        if (d.applied.join() !== ticked.join()) setTicked(d.applied);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [ticked, level]);

  useEffect(() => {
    const onHash = () => {
      if (window.location.hash.startsWith("#retire=")) setTicked(actionsFromHash());
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // Keep the planner's own order, so a request has one spelling.
  const choose = (ids: string[]) => {
    const order = data?.actions.map((a) => a.id) ?? [];
    const next = order.filter((id) => ids.includes(id));
    setTicked(next);
    window.history.replaceState(null, "", next.length ? `#retire=${next.join(",")}` : "#retire");
  };
  const toggle = (id: string) =>
    choose(ticked.includes(id) ? ticked.filter((a) => a !== id) : [...ticked, id]);

  const actionLabel = (id: string) => data?.actions.find((a) => a.id === id)?.label ?? id;
  const holdings: MapHolding[] = data ? [...data.remaining] : [];
  if (data && implanted) {
    holdings.push({
      id: "implant",
      label: data.implant.label,
      regionId: data.implant.regionId,
      sizeBytes: 0,
      klass: "implant",
    });
  }

  return (
    <>
      <div className="an-hero">
        <h2>Retire the laptop</h2>
        <p>{data?.intro ?? ""}</p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {anatomy && data && (
          <div className="an-card">
            <VaultView anatomy={anatomy} holdings={holdings} smallCaptions />
            <div className="mini an-hint">
              The pills are what the laptop still holds after the ticked
              actions. Red is a credential or a device key, grey a reference,
              amber the session token.
            </div>
          </div>
        )}
        {data && (
          <section className="an-card retire-card">
            <h3>Still on the laptop</h3>
            <table className="ledger-table retire-kept">
              <thead>
                <tr>
                  <th>Data</th>
                  <th>Why it is still there</th>
                  <th>Removed by</th>
                </tr>
              </thead>
              <tbody>
                {data.kept.map((k) => (
                  <tr key={k.holdingId} data-holding={k.holdingId}>
                    <td>{data.start.find((h) => h.id === k.holdingId)?.label}</td>
                    <td>
                      {k.reason}
                      <span className="ledger-class">{STATE_LABEL[k.state]}</span>
                    </td>
                    <td>
                      {k.removableBy.length ? k.removableBy.map(actionLabel).join(" or ") : "no listed action"}
                    </td>
                  </tr>
                ))}
                {implanted && (
                  <tr data-holding="implant">
                    <td>{data.implant.label}</td>
                    <td>
                      {data.implant.note}
                      <span className="ledger-class">{STATE_LABEL[data.implant.state]}</span>
                      <span className="ledger-class">Fixed firmware: {data.implant.fixedVersions}</span>
                    </td>
                    <td>no listed action</td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>
        )}
        {data && (
          <section className="an-card retire-card">
            <h3>What each action removes and leaves</h3>
            {data.actions.map((a) => (
              <div key={a.id} className="retire-action">
                <h4>{a.label}</h4>
                <p>{a.summary}</p>
                {a.removes.map((e) => (
                  <p key={e.holdingId}>
                    <strong>Removes {data.start.find((h) => h.id === e.holdingId)?.label}.</strong> {e.basis}
                    <span className="ledger-class">{STATE_LABEL[e.state]}</span>
                  </p>
                ))}
                <p>
                  {a.leaves}
                  <span className="ledger-class">{STATE_LABEL[a.leavesState]}</span>
                </p>
              </div>
            ))}
          </section>
        )}
        {data && (
          <section className="an-card retire-card an-sources">
            <h3>Sources</h3>
            {data.sources.map((s) => (
              <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            ))}
          </section>
        )}
      </div>

      <aside className="controls">
        {data && (
          <>
            <section className="an-panel">
              <h2>Before handover</h2>
              {data.actions.map((a) => (
                <label key={a.id} className="retire-check">
                  <input
                    type="checkbox"
                    data-action={a.id}
                    checked={ticked.includes(a.id)}
                    onChange={() => toggle(a.id)}
                  />
                  <span>{a.label}</span>
                </label>
              ))}
              <label className="retire-check">
                <input
                  type="checkbox"
                  data-action="implanted"
                  checked={implanted}
                  onChange={() => setImplanted(!implanted)}
                />
                <span>Suppose the chip was implanted</span>
              </label>
              <div className="btnrow">
                <button onClick={() => choose(data.actions.map((a) => a.id))}>Tick all</button>
                <button onClick={() => choose([])}>Clear ticks</button>
              </div>
            </section>
            <section className="an-panel">
              <h2>What remains</h2>
              <div className="stat">
                <span>user credential bytes</span>
                <span className="retire-user">{bytes(data.userCredentialBytes)}</span>
              </div>
              <div className="stat">
                <span>factory device key bytes</span>
                <span>{bytes(data.factoryKeyBytes)}</span>
              </div>
              <div className="stat">
                <span>session token bytes</span>
                <span>{bytes(data.sessionBytesRemaining)}</span>
              </div>
              <div className="stat">
                <span>credential bytes on the host</span>
                <span>{data.credentialBytesOnHost}</span>
              </div>
              <div className="mini">Byte counts are illustrative.</div>
            </section>
            <section className="an-panel">
              <h2>Suggested order</h2>
              <p className="mini">{data.orderNote}</p>
              {data.order.map((s) => (
                <div key={s.title} className="retire-step">
                  <strong>{s.title}</strong>
                  <p className="an-desc">{s.why}</p>
                  <span className="ledger-class">{STATE_LABEL[s.state]}</span>
                </div>
              ))}
            </section>
          </>
        )}
      </aside>
    </>
  );
}
