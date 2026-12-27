import { useState } from "react";
import { Timeline } from "../../src";

const STEPS = [
  { phase: "pull", label: "Read the manifest", value: 2 },
  { phase: "pull", label: "Detect the GPUs", value: 1 },
  { phase: "select", label: "Choose a profile", value: 1 },
  { phase: "download", label: "Download the profile", value: 240 },
  { phase: "load", label: "Load the weights", value: 30 },
  { phase: "ready", label: "Serve the first request", value: 1 },
];

/** A trace with one 240-second step in it, on the square-root scale and on the linear one. */
export function TimelineDemo() {
  const [cursor, setCursor] = useState(3);
  return (
    <div style={{ display: "grid", gap: 24, maxWidth: 720 }}>
      <Timeline
        steps={STEPS}
        cursor={cursor}
        onCursor={setCursor}
        unit="s"
        longestReason="the weights are not in the image, so the first start downloads them"
      />
      <Timeline steps={STEPS} cursor={cursor} onCursor={setCursor} unit="s" scale="linear" ariaLabel="Linear timeline" />
    </div>
  );
}
