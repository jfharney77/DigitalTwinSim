import { useEffect, useState } from "react";
import { fetchAnatomy, fetchCatalog, fetchCapacity } from "../api";
import { useLevel } from "../level";
import { ChassisView } from "./ChassisView";
import { BuildsTable } from "./BuildsTable";
import type { BuildRow, CatalogCategory, ApplianceAnatomy } from "../types";

// The parts a DM5500 is built and grown from. Hovering a category lights up
// where it lives on the map.

export function CatalogPage() {
  const [catalog, setCatalog] = useState<CatalogCategory[]>([]);
  const [anatomy, setAnatomy] = useState<ApplianceAnatomy | null>(null);
  const [builds, setBuilds] = useState<BuildRow[]>([]);
  const [activeCat, setActiveCat] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchCatalog(), fetchAnatomy(), fetchCapacity()])
      .then(([cats, an, cap]) => {
        setCatalog(cats);
        setAnatomy(an);
        setBuilds(cap.arithmetic.builds);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const active = catalog.find((c) => c.id === activeCat) ?? null;

  const jump = (id: string) => {
    setActiveCat(id);
    document
      .getElementById(`cat-${id}`)
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <>
      <div className="an-hero">
        <h2>Components &amp; options</h2>
        <p>
          Two server builds, one cache SSD, up to three enclosures and a
          licence. Everything here either adds disk, lifts a limit or pays
          for space, and no one part does all three. Hover a category to
          light up where it lives on the map.
        </p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {builds.length > 0 && (
          <section className="an-card cat-section">
            <h3 className="cat-name">The builds side by side</h3>
            <p className="cat-blurb">
              Drive counts and limits are Dell's; raw terabytes and ratios
              are this twin's arithmetic on them.
            </p>
            <div className="budget-scroll">
              <BuildsTable builds={builds} />
            </div>
          </section>
        )}
        {catalog.map((cat) => (
          <section
            key={cat.id}
            id={`cat-${cat.id}`}
            className="an-card cat-section"
            onMouseEnter={() => setActiveCat(cat.id)}
          >
            <h3 className="cat-name">{cat.name}</h3>
            <p className="cat-blurb">{cat.blurb}</p>
            {cat.limits && <div className="mini cat-limits">{cat.limits}</div>}
            <div className="cat-grid">
              {cat.options.map((opt) => (
                <article key={opt.id} className="cat-card">
                  <h4>{opt.name}</h4>
                  <div className="cat-summary">{opt.summary}</div>
                  <p className="cat-details">{opt.details}</p>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>

      <aside className="controls">
        {anatomy && (
          <section className="an-panel cat-map">
            <h2>Where it lives</h2>
            <ChassisView
              anatomy={anatomy}
              active={new Set(active?.regionIds ?? [])}
            />
            <div className="mini">
              {active
                ? active.regionIds.length > 0
                  ? `${active.name} — highlighted on the map.`
                  : `${active.name} — not a part of the box.`
                : "Hover a category to highlight its home on the map."}
            </div>
          </section>
        )}
        <section className="an-panel">
          <h2>Categories</h2>
          <nav className="cat-index">
            {catalog.map((cat) => (
              <button
                key={cat.id}
                className={cat.id === activeCat ? "active" : ""}
                onClick={() => jump(cat.id)}
              >
                {cat.name}
              </button>
            ))}
          </nav>
        </section>
      </aside>
    </>
  );
}
