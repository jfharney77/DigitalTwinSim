import { useEffect, useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { fetchAskStatus, postAsk } from "./askApi";
import type { AskAnswer } from "./askApi";
import "./ask.css";

export interface AskPanelProps {
  /** The id of the trace step the reader is on (the step's `step` field). */
  step: number | null;
  /** That step's label, shown so the reader knows what the question is about. */
  stepLabel?: string;
  /** The reading level (1 to 5) the answer should be written at. */
  level: number;
  /** Move the twin's cursor to a cited step. */
  onGoToStep?: (stepId: number) => void;
}

const MAX_QUESTION = 600;

/**
 * Ask the twin a question (future_enhancements/31).
 *
 * Optional: the panel renders nothing until the backend says a key is
 * configured, and on the static site it does not ask. An answer comes back
 * with the steps and sources it cites, already checked against the trace;
 * anything the check flagged is shown beside the answer, not hidden.
 */
export function AskPanel({ step, stepLabel, level, onGoToStep }: AskPanelProps) {
  const [enabled, setEnabled] = useState(false);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState<AskAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputId = useId();
  const latest = useRef(0);

  useEffect(() => {
    let live = true;
    fetchAskStatus().then((s) => {
      if (live) setEnabled(s.enabled);
    });
    return () => {
      live = false;
    };
  }, []);

  if (!enabled) return null;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || busy) return;
    const ticket = ++latest.current;
    setBusy(true);
    setError(null);
    postAsk(q, step, level)
      .then((a) => {
        if (ticket !== latest.current) return;
        setAnswer(a);
      })
      .catch((err) => {
        if (ticket !== latest.current) return;
        setAnswer(null);
        setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (ticket === latest.current) setBusy(false);
      });
  };

  return (
    <section className="an-panel tw-ask">
      <h2>Ask about this step</h2>
      <form onSubmit={submit}>
        <label htmlFor={inputId} className="tw-ask-label">
          {stepLabel ? `Your question about "${stepLabel}"` : "Your question"}
        </label>
        <textarea
          id={inputId}
          rows={3}
          maxLength={MAX_QUESTION}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" className="primary" disabled={busy || !question.trim()}>
          {busy ? "Answering" : "Ask"}
        </button>
      </form>
      <div aria-live="polite">
        {error && <p className="tw-ask-error">{error}</p>}
        {answer && (
          <div className="tw-ask-answer">
            <p>{answer.answer}</p>
            {(answer.citations.steps.length > 0 || answer.citations.sources.length > 0) && (
              <div className="tw-ask-cites">
                <span>Rests on</span>
                {answer.citations.steps.map((s) => (
                  <button key={`s${s}`} type="button" onClick={() => onGoToStep?.(s)}>
                    {answer.stepLabels[String(s)] || `Step ${s}`}
                  </button>
                ))}
                {answer.citations.sources.map((s) => (
                  <span key={s} className="tw-ask-source">
                    {s}
                  </span>
                ))}
              </div>
            )}
            {answer.flags.map((f, i) => (
              <p key={i} className="tw-ask-flag">
                Check this answer: {f.detail}.
              </p>
            ))}
          </div>
        )}
      </div>
      <p className="tw-ask-note">
        Answers come from this twin's own text and are written by an AI model,
        so read them against the step they cite. Trace figures are
        illustrative unless a source backs them. Your question and the twin's
        content are sent to the Claude API. Nothing that identifies you is
        sent.
      </p>
    </section>
  );
}
