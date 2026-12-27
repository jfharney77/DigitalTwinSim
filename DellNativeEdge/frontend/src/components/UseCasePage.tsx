import { useEffect, useMemo, useState } from "react";
import {
  fetchAnatomy,
  fetchAvailability,
  fetchCatalog,
  fetchUseCases,
} from "../api";
import { useLevel } from "../level";
import { PlatformView } from "./PlatformView";
import type {
  CatalogCategory,
  PlatformMap,
  UseCase,
  UseCaseItem,
} from "../types";

// Resolve a config row's ids against the catalog; fall back to the raw ids so
// a stale reference degrades to something readable instead of a blank row.
function resolve(item: UseCaseItem, catalog: CatalogCategory[]) {
  const cat = catalog.find((c) => c.id === item.categoryId) ?? null;
  const opt = cat?.options.find((o) => o.id === item.optionId) ?? null;
  return {
    category: cat?.name ?? item.categoryId,
    option: opt?.name ?? item.optionId,
    regionIds: cat?.regionIds ?? [],
  };
}

export function UseCasePage() {
  const [useCases, setUseCases] = useState<UseCase[]>([]);
  const [catalog, setCatalog] = useState<CatalogCategory[]>([]);
  const [anatomy, setAnatomy] = useState<PlatformMap | null>(null);
  // Honor a /#usecases/<id> deep link for the initial selection.
  const [caseId, setCaseId] = useState<string | null>(
    () => window.location.hash.split("/")[1] ?? null,
  );
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchUseCases(), fetchCatalog(), fetchAnatomy()])
      .then(([ucs, cats, an]) => {
        setUseCases(ucs);
        setCatalog(cats);
        setAnatomy(an);
        setCaseId((cur) =>
          ucs.some((u) => u.id === cur) ? cur : ucs[0]?.id ?? null,
        );
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    // replaceState, not a hash assignment: picking a case (or the default
    // one) refines the current entry, so Back leaves the tab in one press.
    if (caseId) window.history.replaceState(null, "", `#usecases/${caseId}`);
  }, [caseId]);

  const uc = useCases.find((u) => u.id === caseId) ?? null;

  // DCI-210: what a second node buys the 400-site estate. The note and its
  // numbers come from the availability model, at its default estimates.
  const [siteNote, setSiteNote] = useState<string | null>(null);
  useEffect(() => {
    fetchAvailability({
      mtbfHours: 100000,
      repairHours: 72,
      witnessAvailability: 0.999,
      witnessOutageHours: 4,
      sites: 400,
      level,
    })
      .then((a) => setSiteNote(a.useCaseNote))
      .catch(() => setSiteNote(null));
  }, [level]);

  const rows = useMemo(
    () => (uc ? uc.config.map((item) => ({ item, ...resolve(item, catalog) })) : []),
    [uc, catalog],
  );

  // Union of every used capability's home regions — the scenario, on the diagram.
  const litRegions = useMemo(
    () => new Set(rows.flatMap((r) => r.regionIds)),
    [rows],
  );

  return (
    <>
      {uc && (
        <div className="an-hero">
          <h2>{uc.title}</h2>
          <p>{uc.summary}</p>
        </div>
      )}
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {useCases.length > 1 && (
          <nav className="uc-tabs">
            {useCases.map((u) => (
              <button
                key={u.id}
                className={u.id === caseId ? "active" : ""}
                onClick={() => setCaseId(u.id)}
              >
                {u.title}
              </button>
            ))}
          </nav>
        )}
        {uc && (
          <div className="an-card">
            {uc.narrative.map((p, i) => (
              <p className="uc-para" key={i}>
                {p}
              </p>
            ))}
            {uc.id === "retail-branches" && siteNote && (
              <p className="uc-para uc-availability">{siteNote}</p>
            )}
          </div>
        )}
        {uc && rows.length > 0 && (
          <div className="an-card uc-build">
            <h3>Capabilities used</h3>
            <p className="mini">
              Which parts of the platform this estate leans on, and why.
            </p>
            <table>
              <thead>
                <tr>
                  <th>Capability</th>
                  <th>Area</th>
                  <th>Why</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    <td className="uc-part">{r.option}</td>
                    <td className="uc-cat">{r.category}</td>
                    <td className="uc-why">{r.item.rationale}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <aside className="controls">
        {uc && uc.outcomes.length > 0 && (
          <section className="an-panel">
            <h2>What you get</h2>
            {uc.outcomes.map((s) => (
              <div className="stat" key={s.label}>
                <span>{s.label}</span>
                <span>{s.value}</span>
              </div>
            ))}
          </section>
        )}
        {anatomy && (
          <section className="an-panel">
            <h2>This scenario on the diagram</h2>
            <PlatformView anatomy={anatomy} active={litRegions} />
            <div className="mini">
              Highlighted blocks are the platform areas this scenario uses.
            </div>
          </section>
        )}
        <section className="an-panel">
          <h2>Go deeper</h2>
          <div className="btnrow">
            <button onClick={() => (window.location.hash = "architecture")}>
              See where these run
            </button>
            <button onClick={() => (window.location.hash = "capabilities")}>
              Browse all capabilities
            </button>
          </div>
        </section>
      </aside>
    </>
  );
}
