import { useCallback, useEffect, useMemo, useState } from "react";
import { Legend } from "../legend";
import { LiveCompare } from "../livecompare";
import { PhotoComparison } from "../photocompare";
import type { IdeaApi } from "./IdeaTwin";
import { IdeaMap } from "./IdeaMap";
import type { IdeaAnatomy, IdeaCategory, IdeaFact, IdeaUseCase } from "./types";

const TOOLTIP_W = 280; // px; keep in sync with .an-tooltip width

/** Load on mount and again when the reading level changes. */
function useLoaded<T>(load: () => Promise<T>, level: number): [T | null, string | null] {
  const [value, setValue] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    load().then((v) => live && setValue(v)).catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
    // `load` is a method of a module-level object and never changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level]);
  return [value, error];
}

const KNOWN: { known: IdeaFact["known"]; title: string }[] = [
  { known: "dell", title: "Read on Dell's pages" },
  { known: "other", title: "Read elsewhere" },
  { known: "arithmetic", title: "Worked out from those" },
  { known: "memory", title: "From memory, not checked" },
  { known: "illustrative", title: "Chosen for this example" },
];

/** What the twin rests on, sorted by how it is known. */
function Facts({ facts }: { facts: IdeaFact[] }) {
  return (
    <section className="an-card idea-facts" aria-label="Where the numbers come from">
      <h3>Where the numbers come from</h3>
      {KNOWN.map(({ known, title }) => {
        const rows = facts.filter((f) => f.known === known);
        if (rows.length === 0) return null;
        return (
          <div key={known}>
            <h4>{title}</h4>
            <ul>
              {rows.map((f) => (
                <li key={f.text}>
                  {f.text}
                  {f.source && (
                    <>
                      {" "}
                      <a href={f.source.url} target="_blank" rel="noreferrer">
                        {f.source.label}
                      </a>
                      , read {f.readOn}
                    </>
                  )}
                </li>
              ))}
            </ul>
          </div>
        );
      })}
    </section>
  );
}

export function InsidePage({ api, level }: { api: IdeaApi; level: number }) {
  const [anatomy, error] = useLoaded<IdeaAnatomy>(api.anatomy, level);
  const [regionId, setRegionId] = useState<string | null>(() => window.location.hash.split("/")[1] ?? null);
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(null);
  // The part pointed at in Dell's picture or in the part-by-part list.
  const [keyId, setKeyId] = useState<string | null>(null);
  const onHover = useCallback((id: string | null, x: number, y: number) => setHover(id ? { id, x, y } : null), []);
  useEffect(() => {
    window.location.hash = regionId ? `anatomy/${regionId}` : "anatomy";
  }, [regionId]);
  if (!anatomy) return <div className="stage">{error && <div className="mini an-error">{error}</div>}</div>;
  const region = anatomy.regions.find((r) => r.id === regionId) ?? null;
  const hovered = anatomy.regions.find((r) => r.id === hover?.id) ?? null;
  const kind = (k: string) => anatomy.kindLabels[k] ?? k;

  return (
    <>
      <div className="an-hero">
        <h2>{anatomy.name}</h2>
        <p>{anatomy.tagline}</p>
      </div>
      <div className="stage">
        <div className="an-card">
          <LiveCompare
            pictures={anatomy.livePictures}
            regions={anatomy.regions}
            mapWidth={anatomy.width}
            mapHeight={anatomy.height}
            activeId={hover?.id ?? keyId}
            onActive={setKeyId}
            onSelect={setRegionId}
          >
            <IdeaMap anatomy={anatomy} selected={regionId} highlighted={keyId} onSelect={setRegionId} onHover={onHover} />
          </LiveCompare>
          <div className="mini an-hint">
            Click a block to read what it is. The map shows what belongs to what; it is not to scale.
          </div>
        </div>
        <Facts facts={anatomy.facts} />
        {hovered && hover && (
          <div
            className="an-tooltip"
            style={{ left: Math.min(hover.x + 16, window.innerWidth - TOOLTIP_W - 16), top: hover.y + 16 }}
          >
            <div className="an-tooltip-label">{hovered.label}</div>
            <div className="mini">{kind(hovered.kind)}</div>
          </div>
        )}
      </div>
      <aside className="controls">
        <section className="an-panel">
          <h2>{region ? region.label : "Overview"}</h2>
          {region && <div className="mini an-kind">{kind(region.kind)}</div>}
          <p className="an-desc">{region ? region.description : anatomy.overview}</p>
        </section>
        <section className="an-panel">
          <h2>At a glance</h2>
          {anatomy.stats.map((s) => (
            <div className="stat" key={s.label}>
              <span>{s.label}</span>
              <span>{s.value}</span>
            </div>
          ))}
        </section>
        <section className="an-panel">
          <Legend regions={anatomy.regions} kindLabel={kind} />
        </section>
        <PhotoComparison regions={anatomy.regions} onSelect={setRegionId} />
        {anatomy.sources.length > 0 && (
          <section className="an-panel">
            <h2>Sources</h2>
            <div className="an-sources">
              {anatomy.sources.map((s) => (
                <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
              ))}
            </div>
          </section>
        )}
      </aside>
    </>
  );
}

export function OptionsPage({ api, level, title }: { api: IdeaApi; level: number; title: string }) {
  const [catalog, error] = useLoaded<IdeaCategory[]>(api.catalog, level);
  const [anatomy] = useLoaded<IdeaAnatomy>(api.anatomy, level);
  const [activeId, setActiveId] = useState<string | null>(null);
  const active = catalog?.find((c) => c.id === activeId) ?? null;
  const jump = (id: string) => {
    setActiveId(id);
    document.getElementById(`cat-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  return (
    <>
      <div className="an-hero">
        <h2>Options</h2>
        <p>What there is to choose around the {title}, and what each choice costs. Point at a group to see where it is on the map.</p>
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {(catalog ?? []).map((cat) => (
          <section key={cat.id} id={`cat-${cat.id}`} className="an-card cat-section" onMouseEnter={() => setActiveId(cat.id)}>
            <h3 className="cat-name">{cat.name}</h3>
            <p className="cat-blurb">{cat.blurb}</p>
            <div className="mini cat-limits">{cat.limits}</div>
            <div className="cat-grid">
              {cat.options.map((o) => (
                <article key={o.id} className="cat-card">
                  <h4>{o.name}</h4>
                  <div className="cat-summary">{o.summary}</div>
                  <p className="cat-details">{o.details}</p>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>
      <aside className="controls">
        {anatomy && (
          <section className="an-panel cat-map">
            <h2>Where it is</h2>
            <IdeaMap anatomy={anatomy} active={new Set(active?.regionIds ?? [])} />
            <div className="mini">
              {active
                ? active.regionIds.length > 0
                  ? `${active.name}: lit on the map.`
                  : `${active.name}: not a place on the map.`
                : "Point at a group to light its place on the map."}
            </div>
          </section>
        )}
        <section className="an-panel">
          <h2>Groups</h2>
          <nav className="cat-index">
            {(catalog ?? []).map((c) => (
              <button key={c.id} className={c.id === activeId ? "active" : ""} onClick={() => jump(c.id)}>
                {c.name}
              </button>
            ))}
          </nav>
        </section>
      </aside>
    </>
  );
}

export function UseCasesPage({ api, level }: { api: IdeaApi; level: number }) {
  const [cases, error] = useLoaded<IdeaUseCase[]>(api.useCases, level);
  const [catalog] = useLoaded<IdeaCategory[]>(api.catalog, level);
  const [anatomy] = useLoaded<IdeaAnatomy>(api.anatomy, level);
  const [caseId, setCaseId] = useState<string | null>(() => window.location.hash.split("/")[1] ?? null);
  const uc = cases?.find((u) => u.id === caseId) ?? cases?.[0] ?? null;
  const ucId = uc?.id;
  useEffect(() => {
    if (ucId) window.location.hash = `usecases/${ucId}`;
  }, [ucId]);
  const rows = useMemo(
    () =>
      (uc?.config ?? []).map((item) => {
        const cat = catalog?.find((c) => c.id === item.categoryId);
        return {
          item,
          category: cat?.name ?? item.categoryId,
          option: cat?.options.find((o) => o.id === item.optionId)?.name ?? item.optionId,
          regionIds: cat?.regionIds ?? [],
        };
      }),
    [uc, catalog],
  );
  const lit = useMemo(() => new Set(rows.flatMap((r) => r.regionIds)), [rows]);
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
        <nav className="uc-tabs">
          {(cases ?? []).map((u) => (
            <button key={u.id} className={u.id === ucId ? "active" : ""} onClick={() => setCaseId(u.id)}>
              {u.title}
            </button>
          ))}
        </nav>
        {uc && (
          <div className="an-card">
            {uc.narrative.map((p) => (
              <p className="uc-para" key={p}>
                {p}
              </p>
            ))}
          </div>
        )}
        {rows.length > 0 && (
          <div className="an-card uc-build">
            <h3>Build sheet</h3>
            <p className="mini">What this customer picks, and why.</p>
            <table>
              <thead>
                <tr>
                  <th>Qty</th>
                  <th>Choice</th>
                  <th>Group</th>
                  <th>Why</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={`${r.item.categoryId}/${r.item.optionId}`}>
                    <td className="uc-qty">{r.item.qty}×</td>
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
        {uc && (
          <section className="an-panel">
            <h2>What they get</h2>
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
            <h2>On the map</h2>
            <IdeaMap anatomy={anatomy} active={lit} />
            <div className="mini">Lit blocks are where this build made a choice.</div>
          </section>
        )}
      </aside>
    </>
  );
}
