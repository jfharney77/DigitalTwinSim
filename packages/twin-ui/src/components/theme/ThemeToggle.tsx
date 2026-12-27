import { THEMES, THEME_HINT, THEME_LABEL, setTheme, useTheme } from "./theme";
import "./theme.css";

/**
 * The three-way theme control: light, dark, or follow the system.
 *
 * It sits beside the reading-level control in a twin's header and is built
 * the same way: a labelled group of discrete buttons, the active one carried
 * by weight and Dell blue rather than a filled block.
 */
export function ThemeToggle() {
  const theme = useTheme();
  return (
    <div className="themectl" role="group" aria-label="Colour theme">
      <span className="themectl-caption">Theme</span>
      <div className="themectl-scale">
        {THEMES.map((t) => (
          <button
            key={t}
            type="button"
            className={t === theme ? "active" : ""}
            aria-pressed={t === theme}
            title={THEME_HINT[t]}
            onClick={() => setTheme(t)}
          >
            {THEME_LABEL[t]}
          </button>
        ))}
      </div>
    </div>
  );
}
