import { useLayoutEffect, useRef, type CSSProperties } from "react";
import { fileUrl } from "./api.ts";
import { KINDS } from "./kinds.tsx";
import type { Entry, Picture } from "./types.ts";

const share = (i: number, n: number) => (n > 1 ? (i / (n - 1)) * 100 : 0);

/* Each step as a keyframe that holds until the next. */
function keyframes(p: Picture, at: (frame: number) => Keyframe): { frames: Keyframe[]; duration: number } {
  const duration = p.steps.reduce((sum, [, ms]) => sum + ms, 0);
  let t = 0;
  const frames = p.steps.map(([frame, ms]) => {
    const offset = t / duration;
    t += ms;
    return { ...at(frame), offset, easing: "steps(1, end)" };
  });
  return { frames: [...frames, { ...at(p.steps.at(-1)![0]), offset: 1 }], duration };
}

/* Plays it on this element. All of them count from the same moment, so a sprite and its sheet are always at the same frame. */
function usePlay(picture: Picture, at: (p: Picture, frame: number) => Keyframe, still = false) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (still || picture.steps.length < 2 || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const { frames, duration } = keyframes(picture, (frame) => at(picture, frame));
    const playing = ref.current!.animate(frames, { duration, iterations: Infinity });
    playing.startTime = 0;
    return () => playing.cancel();
  }, [picture, at, still]);
  return ref;
}

const backAt = (p: Picture, frame: number): Keyframe => ({
  backgroundPosition: `${share(frame % p.cols, p.cols)}% ${share(Math.floor(frame / p.cols), p.rows)}%`,
});
const cellAt = (p: Picture, frame: number): Keyframe => ({ transform: `translate(${(frame % p.cols) * 100}%, ${Math.floor(frame / p.cols) * 100}%)` });

/* One thing as it moves in the game, or its first frame when it's still. It fills whatever it's in. */
export function Frames({ entry, still }: { entry: Entry; still?: boolean }) {
  const p = entry.item.picture!;
  const ref = usePlay(p, backAt, still);
  // An effect starts from nothing, so a still of it is from its middle.
  const first = p.steps[still && entry.asset.type === "effect" ? Math.floor(p.steps.length / 3) : 0]?.[0] ?? 0;
  const style = {
    backgroundImage: `url("${fileUrl(entry.item)}")`,
    backgroundSize: `${p.cols * 100}% ${p.rows * 100}%`,
    ...backAt(p, first),
  } as CSSProperties;
  return <div ref={ref} className="px fill" style={style} />;
}

/* Its whole sheet, with the frame that's shown right now lit. */
export function SpriteSheet({ entry }: { entry: Entry }) {
  const p = entry.item.picture!;
  const ref = usePlay(p, cellAt);
  const grid = { "--cell-w": `${entry.w}px`, "--cell-h": `${entry.h}px` } as CSSProperties;
  return (
    <>
      <div ref={ref} className="cell" style={{ width: entry.w, height: entry.h }} />
      <div className="px fill" style={{ backgroundImage: `url("${fileUrl(entry.item)}")`, backgroundSize: "100% 100%" }} />
      <div className="grid fill" style={grid} />
    </>
  );
}

/* A sound's waveform, from its middle up and down. */
export function Wave({ entry }: { entry: Entry }) {
  const { wave } = entry.item.sound!;
  return (
    <svg aria-hidden="true" className="wave" viewBox={`0 0 ${wave.length * 2} 40`} preserveAspectRatio="none">
      <path d={wave.map((v, i) => `M${i * 2 + 1} ${20 - Math.max(0.8, v * 18)}V${20 + Math.max(0.8, v * 18)}`).join("")} />
    </svg>
  );
}

/* A small still of it, for wherever it's listed. */
export function Thumb({ entry, size = 30 }: { entry: Entry; size?: number }) {
  if (entry.item.sound)
    return (
      <span className="heard" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
        <Wave entry={entry} />
      </span>
    );
  const k = Math.min(1, size / Math.max(entry.w, entry.h));
  return (
    <span className={`frame${k < 1 ? " shrunk" : ""}`} style={{ width: Math.round(entry.w * k), height: Math.round(entry.h * k) }}>
      <Frames entry={entry} still />
    </span>
  );
}
