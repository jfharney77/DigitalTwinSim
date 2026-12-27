import { HeroCounter, HeroCounterRow } from "../../src";

const MEANING = "a tenant lost work to a neighbour's load or fault";

/** The three states the hero counter has: expected, not expected, and beside its counterfactual. */
export function HeroCounterDemo() {
  return (
    <div style={{ display: "grid", gap: 16, maxWidth: 720 }}>
      <div>
        <div className="mini">Zero: the expected value</div>
        <div style={{ maxWidth: 260 }}>
          <HeroCounter
            label="neighbours disturbed"
            value={0}
            expected={0}
            meaning={MEANING}
            history={[0, 0, 0, 0, 0, 0, 0, 0]}
            cursor={5}
          />
        </div>
      </div>
      <div>
        <div className="mini">Non-zero: the shape changes as well as the colour</div>
        <div style={{ maxWidth: 260 }}>
          <HeroCounter
            label="frames past deadline"
            value={9}
            expected={0}
            meaning="a frame reached the screen after its slot"
            history={[0, 0, 0, 2, 5, 9, 9, 9]}
            cursor={5}
          />
        </div>
      </div>
      <div>
        <div className="mini">Counterfactual: the same count for the other design, dashed on the same scale</div>
        <div style={{ maxWidth: 260 }}>
          <HeroCounter
            label="neighbours disturbed"
            value={0}
            expected={0}
            meaning={MEANING}
            counterfactual={{ label: "time-slicing", value: 3, history: [0, 0, 0, 2, 2, 3, 3, 3] }}
            history={[0, 0, 0, 0, 0, 0, 0, 0]}
            cursor={5}
          />
        </div>
      </div>
      <div>
        <div className="mini">A short row of three</div>
        <HeroCounterRow
          counters={[
            { label: "frames past deadline", value: 0, expected: 0, meaning: "a frame reached the screen after its slot", history: [0, 0, 0, 0], cursor: 1 },
            { label: "game data on the device", value: 0, expected: 0, unit: "GB", meaning: "the game was installed on the device", history: [0, 0, 0, 0], cursor: 1 },
            { label: "rendering watts at the device", value: 12, expected: 0, unit: "W", meaning: "the device was doing the rendering", history: [0, 12, 12, 12], cursor: 1 },
          ]}
        />
      </div>
    </div>
  );
}
