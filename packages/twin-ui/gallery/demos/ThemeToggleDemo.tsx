import { ThemeToggle, useTheme } from "../../src";

/** The theme control, with the stored choice spelled out beside it. */
export function ThemeToggleDemo() {
  const theme = useTheme();
  return (
    <div className="an-panel">
      <h2>Theme</h2>
      <ThemeToggle />
      <div className="mini" style={{ marginTop: 8 }}>
        Stored choice: {theme}. The page chrome follows it; the diagram palette does not change.
      </div>
    </div>
  );
}
