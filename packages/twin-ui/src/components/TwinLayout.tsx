import { useEffect, type ReactNode } from "react";
import { ThemeToggle } from "./theme";

export type TwinTab<Id extends string = string> = {
  id: Id;
  label: string;
};

/**
 * The page shell every twin frontend opens with: the `.app dell` grid, a flat
 * white header carrying the twin's name and its tabs, and the `dell-body`
 * class on `<body>` that paints the page ground.
 *
 * Two breakpoints, both in the shared CSS so that twins not yet on this
 * component get them too. Under 880 px (skin.css) the page is one column and
 * the header wraps. Under 600 px (skin.css and shell.css) the header's
 * controls move below the title, every button is a 44 px touch target, the
 * shared `ControlPanel`'s buttons become a bottom bar, the shared
 * `MetricReadout` becomes a collapsible sheet, and build tables stack as
 * cards.
 *
 * The skin's rules live here so they cannot drift per component: no eyebrow
 * text above the title, no numbering on the tabs, no divider rule between
 * header and content beyond the single border the tokens define.
 */
export function TwinLayout<Id extends string>({
  title,
  subtitle,
  tabs,
  active,
  onTab,
  aside,
  children,
}: {
  title: string;
  /** The one-line "what this is". Optional — some twins put it in the page. */
  subtitle?: ReactNode;
  tabs?: readonly TwinTab<Id>[];
  active?: Id;
  onTab?: (id: Id) => void;
  /** Header right-hand slot: the reading-level control, usually. */
  aside?: ReactNode;
  children: ReactNode;
}) {
  useEffect(() => {
    document.body.classList.add("dell-body");
    return () => document.body.classList.remove("dell-body");
  }, []);

  return (
    <div className="app dell">
      <header>
        <h1>{title}</h1>
        {tabs && tabs.length > 0 && (
          <nav className="nav">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                className={tab.id === active ? "active" : ""}
                onClick={() => onTab?.(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        )}
        {subtitle && <span className="sub">{subtitle}</span>}
        <span className="tw-header-aside">
          {aside}
          {/* The theme control rides with the layout, so an adopting twin
              gets it without asking. */}
          <ThemeToggle />
        </span>
      </header>
      {children}
    </div>
  );
}
