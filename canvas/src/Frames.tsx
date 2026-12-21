import { useLayoutEffect, useMemo, useRef, type CSSProperties } from "react";
import { fileUrl } from "./api.ts";
import { Crop } from "./Crop.tsx";
import { useHere } from "./here.ts";
import { KINDS } from "./kinds.tsx";
import { trackOf } from "./player.ts";
import { Sign } from "./Sign.tsx";
import type { Entry, Picture, Track } from "./types.ts";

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

/* Plays it on this element. All of them count from the same moment, so the same thing twice is always at the same frame. */
function usePlay(picture: Picture, at: (p: Picture, frame: number) => Keyframe) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (picture.steps.length < 2 || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const { frames, duration } = keyframes(picture, (frame) => at(picture, frame));
    const playing = ref.current!.animate(frames, { duration, iterations: Infinity });
    playing.startTime = 0;
    return () => playing.cancel();
  }, [picture, at]);
  return ref;
}

const backAt = (p: Picture, frame: number): Keyframe => ({
  backgroundPosition: `${share(frame % p.cols, p.cols)}% ${share(Math.floor(frame / p.cols), p.rows)}%`,
});

/* One thing as it moves in the game. It fills whatever it's in. */
export function Frames({ entry }: { entry: Entry }) {
  const p = entry.item.picture!;
  const here = useHere(useMemo(() => [entry.item], [entry.item]));
  const ref = usePlay(p, backAt);
  const first = p.steps[0]?.[0] ?? 0;
  const style = {
    backgroundImage: here === "there" ? `url("${fileUrl(entry.item)}")` : undefined,
    backgroundSize: `${p.cols * 100}% ${p.rows * 100}%`,
    ...backAt(p, first),
  } as CSSProperties;
  return (
    <>
      <div ref={ref} className="px fill" style={style} />
      <Sign here={here} />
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
  const { item, asset } = entry;
  const tracks = useMemo(() => (item.picture ? [stillOf(entry)] : []), [entry, item]);
  if (item.sound)
    return (
      <span className="heard" style={{ "--color": KINDS[asset.type].color } as CSSProperties}>
        <Wave entry={entry} />
      </span>
    );
  return <Crop tracks={tracks} t={0} of={asset.id} whole={[item.picture!.w, item.picture!.h]} size={size} />;
}

/* An effect starts from nothing, so a still of it is from its middle. */
const stillAt = (entry: Entry) => {
  const { steps } = entry.item.picture!;
  return steps[entry.asset.type === "effect" ? Math.floor(steps.length / 3) : 0]?.[0] ?? 0;
};

const stillOf = (entry: Entry): Track => ({ ...trackOf(entry), every: null, steps: [[stillAt(entry), 1]] });
