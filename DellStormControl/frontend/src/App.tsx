import { IdeaTwin, ThemeToggle } from "@twinsim/twin-ui";
import { api } from "./api";
import { LevelControl } from "./components/LevelControl";
import { useLevel } from "./level";
import { TITLE } from "./product";

/** The page is IdeaTwin (packages/twin-ui); what it shows is the backend's data. */
export function App() {
  return (
    <IdeaTwin
      title={TITLE}
      api={api}
      useLevel={useLevel}
      controls={
        <>
          <LevelControl />
          <ThemeToggle />
        </>
      }
    />
  );
}
