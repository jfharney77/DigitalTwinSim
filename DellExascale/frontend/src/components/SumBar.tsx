import {
  DELL_READ_LINE_GBPS,
  DELL_READ_LINE_TB_PER_S,
  gbpsText,
  sumBar,
} from "../stripeGlyphs";
import type { DataState } from "../types";

// DCI-356: the pipes added up, against Dell's read figure for a rack. The
// line is a read claim; a write or a move inside the rack is drawn on the
// same scale and is never said to meet it.

const NOTE = {
  read: "Reads, from every data server at once.",
  write:
    "This is a write. Dell publishes a read figure and, as far as we found, no write figure: the write rate is this twin's estimate, and the line is here only for scale.",
  tier: "Data moving inside the rack, from file to object. Illustrative, and not a read.",
} as const;

export function SumBar({ state }: { state: DataState | null }) {
  const bar = sumBar(state);
  const servers = state?.dataServersStreaming ?? 0;
  const each = servers > 0 ? bar.gbps / servers : 0;
  return (
    <section
      className="sumbar"
      data-sum-percent={bar.percent}
      data-direction={bar.direction ?? "none"}
      aria-label="The pipes added together, against Dell's read figure"
    >
      <div className="sumbar-head">
        <strong>
          {servers > 0
            ? `${servers} pipes of ${gbpsText(each)} add up to ${gbpsText(bar.gbps)}`
            : "No bulk data is moving: 0 Gb/s"}
        </strong>
        <span>
          {bar.meetsReadLine
            ? "the reads meet Dell's line"
            : `${bar.percent}% of the way to Dell's line`}
        </span>
      </div>
      <div className="sumbar-track">
        <i className={`sumbar-fill sumbar-${bar.direction ?? "none"}`} style={{ width: `${bar.fraction * 100}%` }} />
        <b className="sumbar-mark" />
      </div>
      <div className="sumbar-scale">
        <span>0</span>
        <span>
          {DELL_READ_LINE_TB_PER_S} TB/s of reads per rack (Dell's figure), which is{" "}
          {gbpsText(DELL_READ_LINE_GBPS)}
        </span>
      </div>
      <p className="mini">
        {bar.direction ? `${NOTE[bar.direction]} ` : ""}
        Each drawn server stands for a quarter of the rack's data servers, not
        for one machine: a real rack holds many more than four. Dell's figure
        is "up to", from its own analysis of read I/O. Every other rate here
        is illustrative.
      </p>
    </section>
  );
}
