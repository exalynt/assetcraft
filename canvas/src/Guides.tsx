/*
 * Over the picture in the editor: its layers, to pick one that's behind another, and a grid with a point on both axes for the one that's picked. They're as
 * large as the rest of the page at any zoom.
 */
import { useRef, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { turn, useGuides } from "./guides.ts";
import { choose } from "./editor.ts";
import { ticksOf } from "./grid.ts";
import { Icon, Line } from "./kinds.tsx";
import { cellAt, layersOf, placeAt, seenFrom, type Layer } from "./player.ts";
import { canMove, drag, drop, nudge, pause, pick, placeOf, scrub, useScene, type Picked } from "./scene.ts";
import { calledIn } from "./scripting.ts";
import { useCanvas } from "./store.ts";
import type { AssetType, Played } from "./types.ts";
import "./guides.css";

const SOON = 60; // ms, since most effects start from nothing

type Of = { id: string; played: Played };

/* The key of the layer that's picked, or null. A cue is picked as a piece too, and is no layer. */
const pickedLayer = (picked: Picked | null, scene: boolean) =>
  !picked ? null : scene ? (picked.key ?? `+${picked.asset}`) : picked.piece?.startsWith("cue:") ? null : (picked.piece ?? "");

/* `children` are the tools beside these. */
export function GuideTools({ id, played, children }: Of & { children: ReactNode }) {
  const { grid, layers } = useGuides();
  const scene = id.startsWith("scene:");
  const all = layersOf((scene && !played.script ? played.still : played.script?.tracks) ?? played.still ?? [], scene);
  const several = all.length > 1;
  return (
    <div className="guides">
      <div className="guide-bar">
        {children}
        <div role="group" aria-label="Show with the picture" className="guide-tools">
          {several && (
            <button
              type="button"
              className="tool square"
              aria-label="Layers"
              aria-pressed={layers}
              data-tip={layers ? "Hide the layers" : "Show the layers"}
              onClick={() => turn("layers")}
            >
              <Line name="state" size={19} />
            </button>
          )}
          <button
            type="button"
            className="tool square"
            aria-label="Grid"
            aria-pressed={grid}
            data-tip={grid ? "Hide the grid" : "Show the grid, with X and Y to drag"}
            onClick={() => turn("grid")}
          >
            <Line name="grid" size={19} />
          </button>
        </div>
      </div>
      {several && layers && <Layers id={id} played={played} layers={all} />}
    </div>
  );
}

function Layers({ id, played, layers }: Of & { layers: Layer[] }) {
  const scene = id.startsWith("scene:");
  const picked = useScene((s) => pickedLayer(s.picked, scene));
  const start = new Set(layersOf(played.still ?? [], scene).map((l) => l.key));
  const isHere = ({ key, tracks }: Layer, t: number | null) => (t === null ? start.has(key) : tracks.some((track) => cellAt(track, t) !== null));
  /* As one text, or this would be drawn again at each moment. */
  const seen = useScene((s) => layers.map((l) => Number(isHere(l, s.t))).join(""));
  const game = useCanvas((s) => s.game!);
  const nameOf = ({ key, tracks: [track] }: Layer) => {
    const asset = track.asset.split("/")[1];
    if (!scene) return key || asset;
    return key.startsWith("+") ? asset : calledIn(game, played.objects ?? [], key);
  };
  /* What isn't in the picture at this moment is gone to, or nothing would be seen of it. */
  const go = ({ key, tracks: [track] }: Layer, here: boolean) => {
    const piece = played.pieces?.slice(1).find((p) => p.key === key);
    pause();
    if (here) return pick(track);
    if (piece) return choose(track.object, piece);
    scrub(track.at + SOON);
    pick(track);
  };
  const point = (key: string | null) => useScene.setState({ pointed: key });
  return (
    <div role="group" aria-label="Layers, the front one first" className="layers" onPointerLeave={() => point(null)}>
      {layers.map((layer, n) => {
        const here = seen[n] === "1";
        return (
          <button
            key={layer.key}
            type="button"
            className={`layer${here ? "" : " away"}`}
            aria-pressed={picked === layer.key}
            data-tip={here ? undefined : "It isn't there at this moment. Go to where it comes on"}
            onPointerEnter={() => point(layer.key)}
            onClick={() => go(layer, here)}
          >
            <Icon of={scene && !layer.key.startsWith("+") ? "object" : (layer.tracks[0].asset.split("/")[2] as AssetType)} size={16} />
            <span className="name">{nameOf(layer)}</span>
          </button>
        );
      })}
    </div>
  );
}

const TOP = 22; // screen pixels that the numbers take, as in guides.css
const LEFT = 38;

/* `zoom` is how large a pixel of the art is, and `corner` where the picture's left top is, in screen pixels. */
export function Grid({ id, played, zoom, corner, room }: Of & { zoom: number; corner: [number, number]; room: [number, number] }) {
  const on = useGuides((s) => s.grid);
  const t = useScene((s) => (s.playing ? null : (s.t ?? 0)));
  const playing = useScene((s) => s.playing);
  const picked = useScene((s) => s.picked);
  useScene((s) => s.act);
  const shift = useScene((s) => (s.shift?.id === id ? s.shift : null));
  if (!on || playing) return null;
  const scene = id.startsWith("scene:");
  const key = pickedLayer(picked, scene);
  const found = scene ? seenFrom(played, key, t, (key && placeOf(id, key)?.at) || null) : placeAt(played, key ?? "", t ?? 0);
  const [zx, zy] = [corner[0] + found.zero[0] * zoom, corner[1] + found.zero[1] * zoom];
  const [across, down] = [ticksOf(zx, zoom, room[0]), ticksOf(zy, zoom, room[1])];
  const lines = (named: boolean) =>
    [
      ...across.filter((tick) => tick.named === named).map(({ at }) => `M${at} 0V${room[1]}`),
      ...down.filter((tick) => tick.named === named).map(({ at }) => `M0 ${at}H${room[0]}`),
    ].join("");
  const by = shift && shift.key === key ? shift : { x: 0, y: 0 };
  const point = key && found.point && canMove(id, key) ? [found.point[0] + by.x, found.point[1] + by.y] : null;
  // It's in the middle of its pixel.
  const [x, y] = point ? [corner[0] + (point[0] + 0.5) * zoom, corner[1] + (point[1] + 0.5) * zoom] : [0, 0];
  const values = point && [point[0] - found.zero[0], point[1] - found.zero[1]];
  return (
    <div className="axes">
      <svg aria-hidden="true" width={room[0]} height={room[1]}>
        <path d={lines(false)} />
        <path className="named" d={lines(true)} />
        <path className="zero" d={`M${Math.round(zx)} 0V${room[1]}M0 ${Math.round(zy)}H${room[0]}`} />
        {point && <path className="to-it" d={`M${x} ${TOP}V${y}M${LEFT} ${y}H${x}`} />}
        {point && <circle cx={x} cy={y} r={5} />}
      </svg>
      <div aria-hidden="true" className="axis-x">
        <b>X</b>
        {across.map(({ value, at, named }) => named && at > LEFT + 14 && <span key={value} style={{ left: at }}>{value}</span>) /* prettier-ignore */}
      </div>
      <div aria-hidden="true" className="axis-y">
        <b>Y</b>
        {down.map(({ value, at, named }) => named && at > TOP + 22 && <span key={value} style={{ top: at }}>{value}</span>) /* prettier-ignore */}
      </div>
      {values && key && (
        <>
          <Handle id={id} of={key} zoom={zoom} side="x" at={Math.min(room[0] - 20, Math.max(LEFT + 20, x))} value={values[0]} />
          <Handle id={id} of={key} zoom={zoom} side="y" at={Math.min(room[1] - 12, Math.max(TOP + 12, y))} value={values[1]} />
        </>
      )}
    </div>
  );
}

type HandleProps = { id: string; of: string; zoom: number; side: "x" | "y"; at: number; value: number };

/* The point on one axis. Dragging it moves what's picked along that one only. */
function Handle({ id, of, zoom, side, at, value }: HandleProps) {
  const from = useRef<number | null>(null);
  const along = (e: PointerEvent) => (side === "x" ? e.clientX : e.clientY);
  const down = (e: PointerEvent<HTMLElement>) => {
    if (e.button) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    from.current = along(e);
  };
  const move = (e: PointerEvent) => {
    if (from.current === null) return;
    const by = Math.round((along(e) - from.current) / zoom);
    drag(id, of, side === "x" ? by : 0, side === "y" ? by : 0);
  };
  const up = () => {
    from.current = null;
    void drop();
  };
  const key = (e: KeyboardEvent) => {
    if (!nudge(e)) return;
    e.preventDefault();
    e.stopPropagation();
  };
  return (
    <button
      type="button"
      className={`handle ${side}`}
      style={side === "x" ? { left: at } : { top: at }}
      aria-label={`${side.toUpperCase()} ${value}`}
      data-tip={side === "x" ? "Drag it sideways, or use the arrow keys" : "Drag it up or down, or use the arrow keys"}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onKeyDown={key}
    >
      {value}
    </button>
  );
}
