// The page-chrome colour theme: light, dark, or whatever the system asks for.
//
// One module-level store, one localStorage key shared by every twin (as
// `twin-reading-level` is), and one attribute on the root element. The CSS in
// tokens.css does the rest: with no attribute it follows
// `prefers-color-scheme`; `data-theme="light" | "dark"` overrides it.
//
// The diagram palette does not move. Only the `--dell-*` chrome tokens do.

import { useEffect, useState } from "react";

export const THEMES = ["light", "dark", "system"] as const;
export type Theme = (typeof THEMES)[number];

export const DEFAULT_THEME: Theme = "system";

export const THEME_LABEL: Record<Theme, string> = {
  light: "Light",
  dark: "Dark",
  system: "Auto",
};

export const THEME_HINT: Record<Theme, string> = {
  light: "Light page, whatever the system setting.",
  dark: "Dark page, whatever the system setting.",
  system: "Follow this device's light or dark setting.",
};

export const THEME_STORAGE_KEY = "twin-theme";

function load(): Theme {
  try {
    const raw = window.localStorage.getItem(THEME_STORAGE_KEY);
    if ((THEMES as readonly string[]).includes(raw ?? "")) return raw as Theme;
  } catch {
    // Private browsing, storage disabled. Following the system is fine.
  }
  return DEFAULT_THEME;
}

function apply(theme: Theme): void {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  if (theme === "system") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", theme);
}

let current: Theme = typeof window === "undefined" ? DEFAULT_THEME : load();
const subscribers = new Set<(theme: Theme) => void>();

// Applied at import, before React renders, so a dark-theme reader never sees
// a light frame first.
apply(current);

if (typeof window !== "undefined") {
  // Another twin's tab changed the theme: follow it.
  window.addEventListener("storage", (event) => {
    if (event.key !== THEME_STORAGE_KEY) return;
    current = load();
    apply(current);
    subscribers.forEach((fn) => fn(current));
  });
}

export function getTheme(): Theme {
  return current;
}

export function setTheme(theme: Theme): void {
  if (theme === current) return;
  current = theme;
  apply(theme);
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // Not being able to remember the choice is not a reason to ignore it.
  }
  subscribers.forEach((fn) => fn(theme));
}

/** Current theme choice, re-rendering the caller when it changes. */
export function useTheme(): Theme {
  const [theme, setLocal] = useState<Theme>(current);
  useEffect(() => {
    setLocal(current);
    subscribers.add(setLocal);
    return () => {
      subscribers.delete(setLocal);
    };
  }, []);
  return theme;
}
