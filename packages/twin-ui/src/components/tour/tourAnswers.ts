// A reader's first answer to each tour question (DCI-059). Pure except for
// the storage wrapper at the bottom, which takes the storage it is given.
//
// One entry per question per browser, keyed
//   twin + "/" + tourId + "/" + stepId + "@" + qhash
// where qhash is a short hash of the prompt and the choice texts in order, so
// an edited question starts a new record instead of mixing with the old.
// The first answer is the one item analysis measures: a later answer to the
// same key is never written. Skips are not answers and are never recorded.
//
// An entry holds no name, no time of day and nothing typed by the reader:
// which twin, which step, which question, which choice, and the day. Learn's
// progress file (Learn/progress.js) carries these entries as `tourAnswers`,
// and the teacher page's Questions view (Learn/itemstats.js) reads them.

import type { TourQuestion } from "./types";

/** The localStorage key every twin and Learn share on the hosted site. */
export const TOUR_ANSWERS_KEY = "twinsim-tour-answers-v1";
/** The `format` of the file "Save my answers" downloads in development. */
export const TOUR_ANSWERS_FORMAT = "twinsim-tour-answers";

export interface TourAnswer {
  twin: string;
  tourId: string;
  stepId: string;
  qhash: string;
  /** Index of the committed choice. */
  choice: number;
  correct: boolean;
  /** ISO date, day precision. */
  at: string;
  /** The question as asked, so the teacher page can name it and its choices. */
  prompt: string;
  choices: string[];
  /** Index of the correct choice (-1 for a malformed question). */
  key: number;
}

/** What a store holds: entries by answer key. */
export type TourAnswerMap = Record<string, TourAnswer>;

export interface TourAnswerStore {
  read(): TourAnswerMap;
  write(all: TourAnswerMap): void;
}

/** FNV-1a over the UTF-16 code units, as 8 hex digits. Short, stable, no crypto. */
export function fnv1a(text: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

/** The question's fingerprint: prompt and choice texts in order. */
export function qhash(question: TourQuestion): string {
  return fnv1a([question.prompt, ...question.choices.map((c) => c.text)].join("\u0000"));
}

export function answerKey(e: Pick<TourAnswer, "twin" | "tourId" | "stepId" | "qhash">): string {
  return `${e.twin}/${e.tourId}/${e.stepId}@${e.qhash}`;
}

/** Build the entry for a committed choice. `day` is an ISO date (YYYY-MM-DD). */
export function makeAnswer(
  twin: string,
  tourId: string,
  stepId: string,
  question: TourQuestion,
  choice: number,
  day: string,
): TourAnswer {
  const key = question.choices.findIndex((c) => c.correct);
  return {
    twin,
    tourId,
    stepId,
    qhash: qhash(question),
    choice,
    correct: choice === key,
    at: day.slice(0, 10),
    prompt: question.prompt,
    choices: question.choices.map((c) => c.text),
    key,
  };
}

/**
 * Write `entry` only when the store has nothing under its key. Returns true
 * when it wrote. A store that throws on read or write changes nothing and
 * the call returns false.
 */
export function recordFirstAnswer(store: TourAnswerStore, entry: TourAnswer): boolean {
  const k = answerKey(entry);
  let all: TourAnswerMap;
  try {
    all = store.read();
  } catch {
    return false;
  }
  if (Object.prototype.hasOwnProperty.call(all, k)) return false;
  try {
    store.write({ ...all, [k]: entry });
    return true;
  } catch {
    return false;
  }
}

/** Entries sorted by key: the array a progress file or a saved file carries. */
export function answerList(all: TourAnswerMap): TourAnswer[] {
  return Object.keys(all)
    .sort()
    .map((k) => all[k]);
}

/** The file "Save my answers" downloads, which Learn's progress page imports. */
export function answersFile(all: TourAnswerMap, savedAt: string): string {
  const body = { format: TOUR_ANSWERS_FORMAT, formatVersion: 1, savedAt, tourAnswers: answerList(all) };
  return JSON.stringify(body, null, 1) + "\n";
}

/**
 * localStorage (or any Storage) under TOUR_ANSWERS_KEY. Every access is
 * guarded: a blocked or full store reads as empty and drops writes, so the
 * tour behaves exactly as it does without one.
 */
export function storageAnswerStore(storage?: Storage | null): TourAnswerStore {
  const get = (): Storage | null => {
    if (storage !== undefined) return storage;
    try {
      return typeof window !== "undefined" ? window.localStorage : null;
    } catch {
      return null;
    }
  };
  return {
    read() {
      try {
        const raw = get()?.getItem(TOUR_ANSWERS_KEY);
        const data = raw ? JSON.parse(raw) : {};
        return data && typeof data === "object" && !Array.isArray(data) ? (data as TourAnswerMap) : {};
      } catch {
        return {};
      }
    },
    write(all) {
      try {
        get()?.setItem(TOUR_ANSWERS_KEY, JSON.stringify(all));
      } catch {
        /* blocked or full: the answer is simply not kept */
      }
    },
  };
}

/**
 * Which twin this page is. On the hosted site each twin lives in its own
 * directory (`.../DellPowerStore/`), so the directory names it. In
 * development every twin is its own origin, and the name is `localhost:<port>`;
 * the teacher page maps that back to a directory through components.json.
 */
export function twinFromLocation(href: string, hosted: boolean): string {
  try {
    const u = new URL(href);
    if (hosted) {
      const parts = u.pathname.split("/").filter(Boolean);
      if (parts.length && /\.[a-z0-9]+$/i.test(parts[parts.length - 1])) parts.pop();
      if (parts.length) return decodeURIComponent(parts[parts.length - 1]);
    }
    return `${u.hostname}:${u.port || (u.protocol === "https:" ? "443" : "80")}`;
  } catch {
    return "unknown";
  }
}
