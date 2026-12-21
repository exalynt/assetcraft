/* Hearing a sound by itself, at how loud it is in the sound balance. It's the same button wherever there's a sound. */
import { useEffect, useState, type CSSProperties } from "react";
import { dragsAlong } from "./along.ts";
import { Wave } from "./Frames.tsx";
import { KINDS, Line, NOTHING } from "./kinds.tsx";
import { clock, momentOf } from "./player.ts";
import { heardAt, play, playFrom, skip, stepOf, useCanvas } from "./store.ts";
import type { Entry } from "./types.ts";

/* How far along it is, over its waveform. */
export function Head({ entry }: { entry: Entry }) {
  const along = useCanvas((s) => (s.playing === entry.id ? s.along : null));
  return along === null ? null : <Going key={along} seconds={entry.item.sound!.seconds} />;
}
/* It starts from what's heard at that moment, also where it's only shown later on. */
function Going({ seconds }: { seconds: number }) {
  const [at] = useState(heardAt);
  return <span className="head" style={{ animationDuration: `${seconds}s`, animationDelay: `${-at}s` }} />;
}

/* Its waveform, which plays it from wherever it's clicked or dragged to. It's never on the canvas, where that would be in the way of dragging the thing itself. */
function Along({ entry }: { entry: Entry }) {
  const { seconds } = entry.item.sound!;
  return (
    <span className="heard along" {...dragsAlong((share) => playFrom(entry, share * seconds))}>
      <Wave entry={entry} />
      <Head entry={entry} />
    </span>
  );
}

const Sign = ({ playing }: { playing: boolean }) => (
  <svg aria-hidden="true" viewBox="0 0 16 16">
    <path d={playing ? "M3 2h4v12H3zM9 2h4v12H9z" : "M3 1.5v13l11-6.5z"} />
  </svg>
);

/* Without an entry there's nothing of it here to hear. */
export function HearIt({ entry, name }: { entry: Entry | undefined; name: string }) {
  const playing = useCanvas((s) => !!entry && s.playing === entry.id);
  return (
    <button
      type="button"
      className={`hear-it nodrag nopan${playing ? " on" : ""}`}
      disabled={!entry}
      aria-label={`${playing ? "Stop" : "Play"} ${name}`}
      data-tip={entry ? undefined : NOTHING}
      onClick={() => play(entry!)}
    >
      <Sign playing={playing} />
    </button>
  );
}

/* The same with its waveform beside it, and with how long it is, unless that's said already. */
export function Heard({ entry, name, long }: { entry: Entry; name: string; long?: boolean }) {
  return (
    <div className="hear" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
      <HearIt entry={entry} name={name} />
      <Along entry={entry} />
      {long && <small>{clock(entry.item.sound!.seconds * 1000)}</small>}
    </div>
  );
}

/* A sound by itself, with all there is to go through it: where it is, and the ways back and on. */
export function Listen({ entry, name }: { entry: Entry; name: string }) {
  const { seconds } = entry.item.sound!;
  const along = useCanvas((s) => (s.playing === entry.id ? s.along : null));
  const by = Number(stepOf(seconds).toFixed(2));
  return (
    <div className="listen" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
      <Along entry={entry} />
      <div>
        <button
          type="button"
          className="tool round"
          disabled={along === null}
          aria-label="Back"
          data-tip={`Back ${by} s (left arrow)`}
          onClick={() => skip(-1)}
        >
          <Line name="frameBack" size={22} />
        </button>
        <HearIt entry={entry} name={name} />
        <button
          type="button"
          className="tool round"
          disabled={along === null}
          aria-label="Forward"
          data-tip={`Forward ${by} s (right arrow)`}
          onClick={() => skip(1)}
        >
          <Line name="frameOn" size={22} />
        </button>
        <small>
          {along === null ? momentOf(0, seconds) : <Clock key={along} seconds={seconds} />} / {momentOf(seconds, seconds)}
        </small>
      </div>
    </div>
  );
}

function Clock({ seconds }: { seconds: number }) {
  const [at, setAt] = useState(heardAt);
  useEffect(() => {
    const timer = setInterval(() => setAt(heardAt()), 100);
    return () => clearInterval(timer);
  }, []);
  return momentOf(at, seconds);
}
