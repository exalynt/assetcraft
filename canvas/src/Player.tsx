/* What plays a scene or a state, right under it on the canvas. It stays the same size at any zoom. */
import { NodeToolbar, Position, useViewportStore } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { isScene, isState, laid } from "./layout.ts";
import { clock } from "./player.ts";
import { hear, pause, play, scrub, stop, usePlayed, useScene } from "./scene.ts";
import { useCanvas } from "./store.ts";
import type { Script } from "./types.ts";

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
  if (!path || !stood || !isScene(stood)) return null;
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
      </div>
    </NodeToolbar>
  );
}

function Controls({ script, still }: { script: Script; still: string }) {
  const { length, steps, says, sounds } = script;
  const t = useScene((s) => s.t);
  const playing = useScene((s) => s.playing);
  const heard = useScene((s) => s.heard);
  const now = Math.min(length - 1, Math.round(t ?? 0));
  const since = says.findLast(([at]) => at <= now)?.[0];
  const happening = t === null ? [] : says.filter(([at]) => at === since);
  return (
    <div className="controls">
      <button type="button" className="tool square" aria-label="Back to the start" title="Back to the start" disabled={t === null} onClick={stop}>
        <Line name="stop" />
      </button>
      <button type="button" className="tool square big" aria-label={playing ? "Pause" : "Play"} onClick={() => void (playing ? pause() : play())}>
        <Line name={playing ? "pause" : "play"} size={22} />
      </button>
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
      {sounds.length > 0 && (
        <button type="button" className="tool square" aria-label="Sounds" aria-pressed={heard} title={heard ? "Mute" : "Unmute"} onClick={() => hear(!heard)}>
          <Line name={heard ? "heard" : "muted"} />
        </button>
      )}
    </div>
  );
}
