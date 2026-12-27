import { useEffect, useId, useRef } from "react";
import { correctIndex, verdict } from "./question";
import type { TourQuestion } from "./types";

// The question a tour step asks (spec 29). Presentational: the player owns
// the answer and the clock. The explanation is not in the document until the
// reader has committed to a choice, so neither a screen reader nor the
// narrator can reach it early.

export interface TourQuestionPanelProps {
  question: TourQuestion;
  /** The committed choice, or undefined while the question is open. */
  answer: number | undefined;
  /** True when playback stopped here to ask; the panel then takes focus. */
  waiting: boolean;
  /** False on a step nothing follows. */
  canContinue: boolean;
  onAnswer: (choice: number) => void;
  onSkip: () => void;
  onContinue: () => void;
}

export function TourQuestionPanel({
  question,
  answer,
  waiting,
  canContinue,
  onAnswer,
  onSkip,
  onContinue,
}: TourQuestionPanelProps) {
  const promptId = useId();
  const promptRef = useRef<HTMLParagraphElement>(null);
  const continueRef = useRef<HTMLButtonElement>(null);
  const answered = answer !== undefined;
  const right = correctIndex(question);

  // Playback stopped to ask: bring a keyboard or screen-reader user to the
  // question. Stepping to the beat by hand leaves focus where it was.
  useEffect(() => {
    if (waiting && !answered) promptRef.current?.focus();
  }, [waiting, answered]);

  // The choice buttons leave the page on commit; keep focus inside the panel.
  const hadChoices = useRef(!answered);
  useEffect(() => {
    if (answered && hadChoices.current) continueRef.current?.focus();
    hadChoices.current = !answered;
  }, [answered]);

  return (
    <section
      className="tour-question"
      role="group"
      aria-labelledby={promptId}
      onKeyDown={(e) => {
        if (e.key === "Escape" && !answered) {
          e.preventDefault();
          e.stopPropagation();
          onSkip();
        }
      }}
    >
      <p id={promptId} ref={promptRef} tabIndex={-1} className="tour-question-prompt">
        {question.prompt}
      </p>
      {!answered ? (
        <>
          <div className="tour-choices">
            {question.choices.map((c, i) => (
              <button key={i} className="tour-choice" onClick={() => onAnswer(i)}>
                {c.text}
              </button>
            ))}
          </div>
          <div className="tour-question-actions">
            <button className="tour-question-skip" onClick={onSkip} disabled={!canContinue}>
              Skip the question
            </button>
            <span className="tour-question-hint">
              {waiting ? "The tour is waiting for your answer. " : ""}
              The next beat shows the answer. Escape skips.
            </span>
          </div>
        </>
      ) : (
        <>
          <ul className="tour-choices-done">
            {question.choices.map((c, i) => {
              const mark =
                i === right ? (i === answer ? "Your answer, and correct" : "Correct answer")
                : i === answer ? "Your answer" : null;
              return (
                <li key={i} className={i === right ? "tour-choice-done tour-choice-right" : "tour-choice-done"}>
                  <span>{c.text}</span>
                  {mark && <span className="tour-choice-mark">{mark}</span>}
                </li>
              );
            })}
          </ul>
          <p className="tour-question-result" role="status">
            <strong>{verdict(question, answer)}</strong> {question.explanation}
          </p>
          <div className="tour-question-actions">
            <button ref={continueRef} className="primary" onClick={onContinue} disabled={!canContinue}>
              Continue the tour
            </button>
          </div>
        </>
      )}
    </section>
  );
}
