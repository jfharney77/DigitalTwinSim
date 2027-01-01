import { apiFetch } from "@twinsim/twin-ui";
import type { IdeaApi } from "@twinsim/twin-ui";
import { getLevel } from "./level";

// Every request carries the reader's current level; the backend resolves the
// prose and returns plain strings (backend/app/leveling.py).
async function get<T>(path: string): Promise<T> {
  const r = await apiFetch(`/api${path}?level=${getLevel()}`);
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

export const api: IdeaApi = {
  anatomy: () => get("/anatomy"),
  trace: () => get("/two-in-the-morning"),
  catalog: () => get("/catalog"),
  useCases: () => get("/usecases"),
  tour: () => get("/tour"),
};
