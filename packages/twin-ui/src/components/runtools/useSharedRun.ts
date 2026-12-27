import { useCallback, useEffect, useRef, useState } from "react";
import { decodeRunDetailed, isRunHash, runKey, sameTopLevelShape } from "../../shareLink.ts";

export interface SharedRunOptions<S> {
  /** The request body the app sends to `simulate` right now. */
  scenario: S;
  /** False until the app can take a run (its map is loaded). Default true. */
  ready?: boolean;
  /** Region ids of the loaded map; a link's `sel` outside them is dropped. */
  regionIds?: readonly string[];
  /**
   * Send the body down the app's ordinary request path (its `simulate`).
   * Resolving means the model accepted it; rejecting means it did not.
   */
  validate: (body: S) => Promise<unknown>;
  /**
   * Load an accepted body into the app's controls, paused, and seek to the
   * tick. Called twice with the same arguments (the second time once the
   * app's playback timer has been cleared), so it must set state and do
   * nothing else.
   */
  apply: (body: S, at: { t: number | null; sel: string | null }) => void;
}

export interface SharedRunState {
  /** One line to show when a link could not be opened, else null. */
  notice: string | null;
  dismiss: () => void;
}

/**
 * Opens `#run=` links (packages/twin-ui/src/shareLink.ts) for a scenario app.
 *
 * On load, and whenever the hash changes to a run link, the link is decoded
 * under its limits, compared with the shape of the app's own request, and
 * sent to `validate`. Only a body the model accepted reaches `apply`; anything
 * else leaves the app as it was and sets `notice`. `#scenario=`, `#lab=` and
 * every other hash are not run links and are left to the app.
 *
 * `apply` must load every field of the body: if the app's request is not the
 * link's body afterwards, the hook says so in `notice`. The opened link stays
 * in the address bar until the reader changes a setting, then the hash is
 * cleared, because it no longer describes the page.
 */
export function useSharedRun<S>(opts: SharedRunOptions<S>): SharedRunState {
  const { scenario, ready = true } = opts;
  const [notice, setNotice] = useState<string | null>(null);
  const latest = useRef(opts);
  latest.current = opts;
  // The request as the app first built it: the shape a link must have.
  const template = useRef(scenario);
  const seq = useRef(0);
  const applied = useRef<{ key: string; matched: boolean } | null>(null);
  const loaded = useRef(false);
  const [pin, setPin] = useState<{ body: S; at: { t: number | null; sel: string | null }; key: string } | null>(null);

  const open = useCallback(async (hash: string, onLoad: boolean) => {
    const mine = ++seq.current;
    const fallback = onLoad ? "showing the default run" : "the run on screen is unchanged";
    const refuse = (why: string) => {
      if (mine === seq.current) setNotice(`${why}; ${fallback}.`);
    };
    const decoded = await decodeRunDetailed(hash);
    if (mine !== seq.current) return;
    if (!decoded.ok) {
      refuse(decoded.reason === "version"
        ? "This link was made for a different version of this page and could not be opened"
        : "This link could not be opened");
      return;
    }
    const { body, t, sel } = decoded.run;
    if (!sameTopLevelShape(template.current, body)) {
      refuse("This link could not be opened");
      return;
    }
    let answer: unknown;
    try {
      answer = await latest.current.validate(body as S);
    } catch {
      refuse("This link's settings were refused by the simulator");
      return;
    }
    if (mine !== seq.current) return;
    const trace = (answer as { trace?: unknown } | null)?.trace;
    const last = Array.isArray(trace) ? Math.max(trace.length - 1, 0) : null;
    const tick = t === undefined ? null : last === null ? t : Math.min(t, last);
    const ids = latest.current.regionIds;
    const region = sel !== undefined && (!ids || ids.includes(sel)) ? sel : null;
    const key = runKey(body);
    applied.current = { key, matched: runKey(latest.current.scenario) === key };
    setNotice(null);
    const at = { t: tick, sel: region };
    latest.current.apply(body as S, at);
    setPin({ body: body as S, at, key });
  }, []);

  useEffect(() => {
    if (!ready || loaded.current) return;
    loaded.current = true;
    if (isRunHash(window.location.hash)) void open(window.location.hash, true);
  }, [ready, open]);

  useEffect(() => {
    if (!ready) return;
    const onHash = () => {
      if (isRunHash(window.location.hash)) void open(window.location.hash, false);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [ready, open]);

  // After a link is applied the app's request must be the link's body. Then,
  // once the reader changes a setting, the link no longer describes the page.
  useEffect(() => {
    const a = applied.current;
    if (!a) return;
    const same = runKey(scenario) === a.key;
    if (same) { a.matched = true; return; }
    applied.current = null;
    if (!a.matched) {
      // The app did not take every field of the body: say so, never pass a
      // different run off as the shared one.
      setNotice("This link opened, but some of its settings could not be loaded; the run on screen is not the shared one.");
      return;
    }
    if (isRunHash(window.location.hash)) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
  }, [scenario]);

  // `pin` is set in the same batch as the first `apply`, so this effect runs
  // in the same flush as the app's own effect clean-ups: the playback timer
  // the app was running is cleared by now, and a tick that fired between the
  // first call and that clean-up has already moved the cursor. Applying again
  // puts it back on the shared tick. Same body object, so the app's setters
  // see no change and nothing is simulated twice.
  useEffect(() => {
    if (pin && applied.current?.key === pin.key) latest.current.apply(pin.body, pin.at);
  }, [pin]);

  const dismiss = useCallback(() => setNotice(null), []);
  return { notice, dismiss };
}
