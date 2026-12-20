/* One scene: its pictures on a canvas of their own, what plays it, and the panel of what's in it. */
import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { fileUrl } from "./api.ts";
import { Line } from "./kinds.tsx";
import { clock, covers, pointed, scaleFor, type Cell, type Solid } from "./player.ts";
import {
  cellsNow,
  closeScene,
  forget,
  hear,
  pause,
  pick,
  placesOf,
  play,
  savePlaces,
  sceneOf,
  scrub,
  show,
  stop,
  tick,
  tryOut,
  usePlayed,
  useScene,
  type Picked,
} from "./scene.ts";
import { ScenePanel } from "./ScenePanel.tsx";
import type { Mode, Played, Track } from "./types.ts";

// ---------------------------------------------------------------- its pictures

const images = new Map<string, HTMLImageElement>();
const solids = new Map<string, Solid>();
const EMPTY: Solid = { area: null, at: () => false };

function imageOf(track: Track): HTMLImageElement | null {
  const url = fileUrl({ file: track.file!, stamp: track.stamp! });
  let image = images.get(url);
  if (!image) {
    image = new Image();
    image.src = url;
    images.set(url, image);
  }
  return image.complete && image.naturalWidth ? image : null;
}

function drawCell(ctx: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D, image: HTMLImageElement, { track, cell }: Cell, x: number, y: number) {
  const { w, h, cols, flip } = track;
  ctx.save();
  ctx.translate(flip ? x + w : x, y);
  ctx.scale(flip ? -1 : 1, 1);
  ctx.drawImage(image, (cell % cols) * w, Math.floor(cell / cols) * h, w, h, 0, 0, w, h);
  ctx.restore();
}

/* Which of a frame's pixels have something on them, so that a click goes to what's seen there. */
function solidOf(c: Cell): Solid {
  const { w, h } = c.track;
  if (!c.track.file) return { area: { x: 0, y: 0, w, h }, at: (x, y) => x >= 0 && y >= 0 && x < w && y < h };
  const image = imageOf(c.track);
  if (!image) return EMPTY;
  const key = `${image.src} ${w} ${c.cell} ${c.track.flip}`;
  let found = solids.get(key);
  if (!found) {
    const ctx = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true })!;
    drawCell(ctx, image, c, 0, 0);
    const { data } = ctx.getImageData(0, 0, w, h);
    const at = (x: number, y: number) => x >= 0 && y >= 0 && x < w && y < h && data[(y * w + x) * 4 + 3] > 40;
    let [left, top, right, bottom] = [w, h, -1, -1];
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) if (at(x, y)) [left, top, right, bottom] = [Math.min(left, x), Math.min(top, y), Math.max(right, x), Math.max(bottom, y)];
    found = right < 0 ? EMPTY : { area: { x: left, y: top, w: right - left + 1, h: bottom - top + 1 }, at };
    if (solids.size > 600) solids.clear();
    solids.set(key, found);
  }
  return found;
}

type Shift = { key: string; x: number; y: number };

/* All of it at one moment. `k` is how many of the screen's own pixels one of the game's takes. */
function draw(ctx: CanvasRenderingContext2D, k: number, line: number, cells: Cell[], shift: Shift | null, marked: Picked | null) {
  const { width, height } = ctx.canvas;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, width, height);
  ctx.setTransform(k, 0, 0, k, 0, 0);
  ctx.imageSmoothingEnabled = k < 1;
  let [left, top, right, bottom] = [Infinity, Infinity, -Infinity, -Infinity];
  for (const c of cells) {
    const moved = shift && c.track.owner === shift.key;
    const [x, y] = moved ? [c.x + shift.x, c.y + shift.y] : [c.x, c.y];
    if (c.track.file) {
      const image = imageOf(c.track);
      if (image) drawCell(ctx, image, c, x, y);
    } else outline(ctx, k, line, c.track, x, y);
    if (!marked || (marked.key ? c.track.owner !== marked.key : c.track.owner !== null || c.track.asset !== marked.asset)) continue;
    const { area } = solidOf(c);
    if (!area) continue;
    [left, top] = [Math.min(left, x + area.x), Math.min(top, y + area.y)];
    [right, bottom] = [Math.max(right, x + area.x + area.w), Math.max(bottom, y + area.y + area.h)];
  }
  if (right < left) return;
  const off = (3 * line) / k;
  ctx.setLineDash([]);
  ctx.strokeStyle = "#7aa6f3";
  ctx.lineWidth = (2 * line) / k;
  ctx.strokeRect(left - off, top - off, right - left + 2 * off, bottom - top + 2 * off);
}

/* Something that isn't made or accepted yet. */
function outline(ctx: CanvasRenderingContext2D, k: number, line: number, track: Track, x: number, y: number) {
  const one = line / k;
  ctx.fillStyle = "rgb(122 166 243 / 14%)";
  ctx.fillRect(x, y, track.w, track.h);
  ctx.strokeStyle = "#8fb4f5";
  ctx.lineWidth = 1.5 * one;
  ctx.setLineDash([6 * one, 4 * one]);
  ctx.strokeRect(x, y, track.w, track.h);
  ctx.setLineDash([]);
  ctx.font = `600 ${12 * one}px "Exo 2 Variable", system-ui, sans-serif`;
  ctx.textAlign = "center";
  ctx.lineWidth = 3 * one;
  ctx.strokeStyle = "#080f1a";
  ctx.strokeText(track.todo!, x + track.w / 2, y + 16 * one);
  ctx.fillStyle = "#e6edf7";
  ctx.fillText(track.todo!, x + track.w / 2, y + 16 * one);
}

// ---------------------------------------------------------------- where it's shown

const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
/* While nothing plays, each thing goes on by itself, all from one moment. */
const standing = () => (calm() ? 0 : performance.now());

function Screen({ played, name }: { played: Played; name: string }) {
  const room = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const shift = useRef<Shift | null>(null);
  const grabbed = useRef<{ key: string; x: number; y: number } | null>(null);
  const [scale, setScale] = useState(0);
  const size = played.size!;
  const [w, h] = size;

  useEffect(() => {
    const el = room.current!;
    const fit = () => setScale(scaleFor([w, h], { w: el.clientWidth, h: el.clientHeight }));
    const seen = new ResizeObserver(fit);
    seen.observe(el);
    return () => seen.disconnect();
  }, [w, h]);

  useEffect(() => {
    if (!scale) return;
    const ctx = canvas.current!.getContext("2d")!;
    let frame = 0;
    let last = performance.now();
    const next = (at: number) => {
      tick(Math.max(0, at - last));
      last = Math.max(last, at);
      const line = window.devicePixelRatio || 1;
      const k = scale * line;
      const [width, height] = [Math.round(w * k), Math.round(h * k)];
      if (ctx.canvas.width !== width || ctx.canvas.height !== height) [ctx.canvas.width, ctx.canvas.height] = [width, height];
      const { playing, picked } = useScene.getState();
      draw(ctx, k, line, cellsNow(standing()), shift.current, playing ? null : picked);
      frame = requestAnimationFrame(next);
    };
    frame = requestAnimationFrame(next);
    // A page that isn't seen gets no frames, and its sounds would go on alone.
    const away = () => document.hidden && pause();
    document.addEventListener("visibilitychange", away);
    return () => (cancelAnimationFrame(frame), document.removeEventListener("visibilitychange", away));
  }, [scale, w, h]);

  const at = (e: PointerEvent) => {
    const { left, top } = canvas.current!.getBoundingClientRect();
    return { x: Math.floor((e.clientX - left) / scale), y: Math.floor((e.clientY - top) / scale) };
  };
  const under = (e: PointerEvent) => {
    const { x, y } = at(e);
    return pointed(cellsNow(standing()), size, x, y, solidOf);
  };
  /* Things are moved where the scene starts, since that's what its doc says. What fills the scene stays where it is. */
  const canMove = (c: Cell | null) => !!c?.track.owner && useScene.getState().t === null && !covers(c, size);

  const down = (e: PointerEvent) => {
    if (e.button) return;
    const c = under(e);
    pick(c && c.track);
    if (!canMove(c)) return;
    grabbed.current = { key: c!.track.owner!, ...at(e) };
    canvas.current!.setPointerCapture(e.pointerId);
  };
  const move = (e: PointerEvent) => {
    const g = grabbed.current;
    if (!g) {
      const c = under(e);
      canvas.current!.style.cursor = canMove(c) ? "grab" : c ? "pointer" : "";
      return;
    }
    const { x, y } = at(e);
    canvas.current!.style.cursor = "grabbing";
    if (shift.current || x !== g.x || y !== g.y) shift.current = { key: g.key, x: x - g.x, y: y - g.y };
  };
  const up = async () => {
    const [g, by] = [grabbed.current, shift.current];
    grabbed.current = null;
    if (!g || !by) return;
    if (by.x || by.y) await nudge(g.key, by.x, by.y);
    if (shift.current === by) shift.current = null;
  };
  const nudge = (key: string, x: number, y: number) => {
    const from = useScene.getState().over[key]?.at ?? played.objects!.find((o) => o.key === key)!.at;
    return tryOut(key, { at: [from[0] + x, from[1] + y] });
  };
  const key = (e: KeyboardEvent) => {
    const { picked, t, playing } = useScene.getState();
    const by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    const far = e.shiftKey ? 8 : 1;
    if (e.key === " ") void (playing ? pause() : play());
    else if (e.key === "Escape") pick(null);
    else if (by && picked?.key && t === null) void nudge(picked.key, by[0] * far, by[1] * far);
    else return;
    e.preventDefault();
  };
  return (
    <div ref={room} className="room">
      <canvas
        ref={canvas}
        tabIndex={0}
        role="application"
        aria-label={`${name}. Click an object to see what it's made of. Arrow keys move the one that's selected, and Space plays.`}
        style={{ width: w * scale, height: h * scale }}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={() => void up()}
        onPointerCancel={() => void up()}
        onKeyDown={key}
      />
    </div>
  );
}

// ---------------------------------------------------------------- around it

const MODES: { mode: Mode; name: string; title: string }[] = [
  { mode: "newest", name: "Newest", title: "With the newest drafts" },
  { mode: "accepted", name: "Accepted", title: "Only what's accepted, as the game has it" },
];

export function SceneView() {
  const played = usePlayed();
  const id = useScene((s) => s.id);
  const mode = useScene((s) => s.mode);
  const wrong = useScene((s) => s.wrong);
  const scene = sceneOf(id);
  if (!scene || !played) return null;
  return (
    <div className="scene">
      <main aria-label={scene.name} className="screen">
        <header>
          <button type="button" className="tool" onClick={closeScene}>
            <Line name="back" />
            Canvas
          </button>
          <h1 title={scene.description}>
            {scene.name}
            {/* What an agent and the commands call it. */}
            <small>scene:{scene.id}</small>
          </h1>
          <Unsaved />
          <div role="group" aria-label="Show" className="switch">
            {MODES.map((m) => (
              <button key={m.mode} type="button" className="tool" aria-pressed={mode === m.mode} title={m.title} onClick={() => show(m.mode)}>
                {m.name}
              </button>
            ))}
          </div>
        </header>
        {played.size ? <Screen played={played} name={scene.name} /> : <div className="room" />}
        {(played.wrong.length > 0 || wrong) && (
          <div role="alert" className="cannot">
            {wrong || "Its file needs a change before all of it can be shown:"}
            <ul>{!wrong && played.wrong.map((w) => <li key={w}>{w}</li>)}</ul>
          </div>
        )}
        {played.script ? <Player played={played} /> : <p className="hint">Nothing happens in it yet. Its file can have a `script`.</p>}
      </main>
      <ScenePanel played={played} />
    </div>
  );
}

function Unsaved() {
  const over = useScene((s) => s.over);
  const moved = Object.keys(placesOf(over)).length;
  const tried = Object.values(over).some((o) => Object.keys(o).length);
  if (!tried) return null;
  return (
    <div role="group" aria-label="Changes" className="unsaved">
      {moved > 0 && (
        <button type="button" className="do yes" title="Write where they stand in the scene's file" onClick={() => void savePlaces()}>
          Save {moved > 1 ? `${moved} places` : "place"}
        </button>
      )}
      <button type="button" className="do" title="Everything as the scene's file says" onClick={() => void forget()}>
        Put back
      </button>
    </div>
  );
}

function Player({ played }: { played: Played }) {
  const { length, steps, says, sounds } = played.script!;
  const t = useScene((s) => s.t);
  const playing = useScene((s) => s.playing);
  const heard = useScene((s) => s.heard);
  const now = Math.round(t ?? 0);
  const happening = t === null ? "" : says.filter(([at]) => at <= t && at === says.findLast(([last]) => last <= t)![0]);
  return (
    <div role="group" aria-label="Play the scene" className="player">
      <button type="button" className="tool square" aria-label="Back to the start" title="Back to the start" disabled={t === null} onClick={stop}>
        <Line name="stop" />
      </button>
      <button type="button" className="tool square big" aria-label={playing ? "Pause" : "Play"} onClick={() => void (playing ? pause() : play())}>
        <Line name={playing ? "pause" : "play"} size={24} />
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
        <div className="says">{happening ? happening.map(([, said]) => said).join(". ") : "It's where it starts. Drag things to move them."}</div>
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
