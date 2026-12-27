// The twelve sockets, one per channel, with the failed module hatched.
export function DimmStrip({ failed, fitted }: { failed: string; fitted: number }) {
  const slots = "abcdefghijkl".split("");
  return (
    <div className="dimm-strip" role="list" aria-label="DIMM sockets by channel">
      {slots.map((c) => {
        const isFailed = failed === `dimm-${c}`;
        const empty = isFailed && fitted < slots.length;
        const what = empty ? "empty" : isFailed ? "failed" : "in use";
        return (
          <div key={c} role="listitem" className={`dimm-slot ${what.replace(" ", "-")}`}>
            <strong>{c.toUpperCase()}</strong>
            <span>{what}</span>
          </div>
        );
      })}
    </div>
  );
}
