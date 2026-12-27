// Narrated tour mode (ACTIVE_TWIN_SPEC.md). Built in the DellPowerStore pilot
// and lifted here unchanged: it imports nothing from the twin that hosts it.
// The twin supplies its map through `regions`/`layers`/`bounds` and draws its
// own diagram in `renderStage`. Recipe: DellPowerStore/TOUR_PATTERN.md.
export { TourPlayer } from "./TourPlayer";
export type { TourPlayerProps } from "./TourPlayer";
export { useCameraTween, useReducedMotion, makeRegionLook } from "./motion";
export { TourQuestionPanel } from "./TourQuestionPanel";
export type { TourQuestionPanelProps } from "./TourQuestionPanel";
export { correctIndex, holdsForQuestion, questionOf, spokenAnswer, spokenQuestion, verdict } from "./question";
export { speak, silence, speechSupported } from "./narration";
export type * from "./types";
export {
  TOUR_ANSWERS_FORMAT,
  TOUR_ANSWERS_KEY,
  answerKey,
  answerList,
  answersFile,
  fnv1a,
  makeAnswer,
  qhash,
  recordFirstAnswer,
  storageAnswerStore,
  twinFromLocation,
} from "./tourAnswers";
export type { TourAnswer, TourAnswerMap, TourAnswerStore } from "./tourAnswers";
