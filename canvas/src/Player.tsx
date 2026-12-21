/* What plays a scene or a state, right under it on the canvas. It stays the same size at any zoom. */
import { NodeToolbar, Position, useViewportStore } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { isInside, isScene, isState, laid } from "./layout.ts";
import { clock } from "./player.ts";
import { hear, pause, play, scrub, stop, usePlayed, useScene } from "./scene.ts";
import { playWith, useCanvas } from "./store.ts";
import type { Mode, Script } from "./types.ts";

/* It's there for the scene that's selected, and for one that goes on playing while something else is. */
export function Player() {
  const id = useScene((s) => s.id);
  const path = useScene((s) => s.path);
  const chosen = useCanvas((s) => s.selected.length === 1 && s.selected[0] === path);
  const playing = useScene((s) => s.playing);
  const wrong = useScene((s) => s.wrong);
  const dragging = useCanvas((s) => s.dragging);
  const stood = useCanvas((s) => laid(s.things, s.layout).things.find((one) => one.path === path)?.thing);
  const played = usePlayed(id);
  const zoom = useViewportStore((s) => s.transform[2]);
  if (!path || isInside(path) || !stood || !isScene(stood)) return null;
  const width = Math.min(760, Math.max(380, stood.w * zoom));
  return (
    <NodeToolbar nodeId={path} isVisible={(chosen || playing) && !dragging} position={Position.Bottom} offset={32} className="nopan nowheel">
      <div className="player" role="group" aria-label={`Play ${stood.scene.name}`} style={{ width }}>
        {wrong && (
          <p role="alert" className="cannot">
            {wrong}
          </p>
        )}
        {played?.script ? (
          <Controls script={played.script} still={isState(stood.scene) ? "Play it to hear it too." : "It's where it starts. Drag things in it to move them."} />
        ) : (
          <p className="hint">Nothing happens in it yet. Its file can have a `script`.</p>
        )}
        <Modes />
      </div>
    </NodeToolbar>
  );
}

const MODES: { mode: Mode; name: string; about: string }[] = [
  { mode: "newest", name: "Newest", about: "Play every scene and state with the newest drafts" },
  { mode: "published", name: "Published", about: "Play every scene and state with only what's published" },
];

export function Modes() {
  const now = useCanvas((s) => s.layout.mode);
  return (
    <div role="group" aria-label="Play it with" className="switch">
      {MODES.map(({ mode, name, about }) => (
        <button key={mode} type="button" className="tool" aria-pressed={now === mode} data-tip={about} onClick={() => now !== mode && playWith(mode)}>
          {name}
        </button>
      ))}
    </div>
  );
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
          onChange={(e) => scrub(Number(e.target.value))}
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
  const playing = useScene((s) => s.playing);
  return (
    <button
      type="button"
      className="tool square big"
      aria-label={playing ? "Pause" : "Play"}
      data-tip="Space"
      onClick={() => void (playing ? pause() : play())}
    >
      <Line name={playing ? "pause" : "play"} size={22} />
    </button>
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
