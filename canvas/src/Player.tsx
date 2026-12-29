/* What plays a scene or a state, in the dock and in the editor. */
import { useEffect, useEffectEvent, type ReactNode } from "react";
import { Line } from "./kinds.tsx";
import { isState } from "./layout.ts";
import { clock } from "./player.ts";
import { hear, nudge, pause, play, scrub, seek, stop, undo, usePlayed, useScene } from "./scene.ts";
import { nextUndo, useCanvas } from "./store.ts";
import type { Script, Stood } from "./types.ts";

/* All of what plays this one, in the dock. */
export function Player({ stood }: { stood: Stood }) {
  const wrong = useScene((s) => s.wrong);
  const played = usePlayed(stood.scene.ref);
  if (wrong)
    return (
      <p role="alert" className="cannot">
        {wrong}
      </p>
    );
  if (!played?.script) return <p className="hint">Nothing happens in it yet. Its steps say what does, which its editor has.</p>;
  return <Controls script={played.script} still={isState(stood.scene) ? "Play it to hear it too." : "It's where it starts. Drag things in it to move them."} />;
}

function Controls({ script, still }: { script: Script; still: string }) {
  const { length, steps, says, sounds } = script;
  const t = useScene((s) => s.t);
  const now = Math.min(length - 1, Math.round(t ?? 0));
  const since = says.findLast(([at]) => at <= now)?.[0];
  const happening = t === null ? [] : says.filter(([at]) => at === since);
  return (
    <div className="controls">
      <button type="button" className="tool square" aria-label="Back to the start" data-tip="Back to the start" disabled={t === null} onClick={stop}>
        <Line name="stop" />
      </button>
      <PlayButton />
      <div className="track">
        <div aria-hidden="true" className="steps">
          {steps.map((at, n) => (
            <i key={n} style={{ left: `${(at / length) * 100}%` }} />
          ))}
        </div>
        <input
          type="range"
          aria-label="The moment that's shown"
          aria-valuetext={clock(now)}
          min={0}
          max={length - 1}
          value={now}
          onChange={(e) => seek(Number(e.target.value))}
        />
        <div className="says">{happening.length ? happening.map(([, said]) => said).join(". ") : still}</div>
      </div>
      <span className="zoom">
        {clock(now)} / {clock(length)}
      </span>
      {sounds.length > 0 && <HearButton />}
    </div>
  );
}

export function PlayButton() {
  const starting = useScene((s) => s.starting);
  const playing = useScene((s) => s.playing) || starting;
  return (
    <button
      type="button"
      className={`tool square big${starting ? " starting" : ""}`}
      aria-label={playing ? "Pause" : "Play"}
      aria-busy={starting}
      data-tip={playing ? "Pause (Space)" : "Play (Space)"}
      onClick={() => void (playing ? pause() : play())}
    >
      <Line name={playing ? "pause" : "play"} size={22} />
      {starting && <span className="spin" />}
    </button>
  );
}

type FrameProps = { go: (t: number, by: 1 | -1) => number; to?: (t: number) => void; back: string; on: string; children: ReactNode };

/*
 * The picture before and the one after, always right beside Play. The comma and the period do the same, and so do the arrow keys when nothing is
 * picked that they move. `go` returns the moment to show, and `to` goes there: it stops at a picture, and a sound plays on.
 */
export function FrameButtons({ go, to = scrub, back, on, children }: FrameProps) {
  const step = useEffectEvent((by: 1 | -1) => to(go(useScene.getState().t ?? 0, by)));
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const { asking } = useCanvas.getState();
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || asking || (e.target as Element).closest("input, select, textarea")) return;
      const by = { ",": -1, ".": 1, ArrowLeft: -1, ArrowRight: 1 }[e.key] as 1 | -1 | undefined;
      if (!nudge(e)) {
        if (!by) return;
        step(by);
      }
      e.preventDefault();
    };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, []);
  return (
    <div role="group" aria-label="Play it" className="plays">
      <button type="button" className="tool square" aria-label={back} data-tip={`${back} (comma)`} onClick={() => to(go(useScene.getState().t ?? 0, -1))}>
        <Line name="frameBack" size={22} />
      </button>
      {children}
      <button type="button" className="tool square" aria-label={on} data-tip={`${on} (period)`} onClick={() => to(go(useScene.getState().t ?? 0, 1))}>
        <Line name="frameOn" size={22} />
      </button>
    </div>
  );
}

export function HearButton() {
  const heard = useScene((s) => s.heard);
  return (
    <button type="button" className="tool square" aria-label="Sounds" aria-pressed={heard} data-tip={heard ? "Mute" : "Unmute"} onClick={() => hear(!heard)}>
      <Line name={heard ? "heard" : "muted"} />
    </button>
  );
}

/* At the top of the editor, for what was changed in what's open there. */
export function UndoButton() {
  const can = useCanvas((s) => nextUndo(s) >= 0);
  return (
    <button type="button" className="tool" data-tip="Undo the last change (Ctrl+Z)" disabled={!can} onClick={undo}>
      <Line name="undo" size={18} />
      Undo
    </button>
  );
}
