/* The picture of a scene, a state or an asset at a moment, on the canvas and in the editor. What's in it can be picked, and what its doc says the place of can be moved. */
import { useEffect, useRef, useState, type KeyboardEvent, type MouseEvent, type PointerEvent } from "react";
import { areaOf, draw, imageOf, solidOf } from "./pictures.ts";
import { covers, pointed, type Area, type Cell } from "./player.ts";
import { cellsNow, overOf, pause, pick, play, tryOut, useScene, type Picked } from "./scene.ts";
import { useCanvas } from "./store.ts";
import type { Played } from "./types.ts";

/* What's dragged goes along with the pointer before it's tried. It's an object by its key, or one of a state's pieces. */
type Shift = { key: string; x: number; y: number };
/* What's drawn over the pictures: a box with its name for each thing that there's nothing of here, and one around what's picked. */
type Boxes = { unmade: (Area & { name: string })[]; mark: Area | null };

/* All of a state is one object, so what's picked in it is one of its pieces, or else one of its assets. */
const isPicked = ({ track }: Cell, p: Picked, scene: boolean) => {
  if (!scene) return p.piece ? track.piece === p.piece : track.asset === p.asset;
  return p.key ? track.owner === p.key : track.owner === null && track.asset === p.asset;
};

function boxesOf(cells: Cell[], picked: Picked | null, scene: boolean): Boxes {
  const unmade = cells.filter((c) => c.track.todo).map(({ track, x, y }) => ({ name: track.todo!, x, y, w: track.w, h: track.h }));
  return { unmade, mark: picked && areaOf(cells.filter((c) => isPicked(c, picked, scene))) };
}

/*
 * It can be `active`, when what's in it can be picked, or else it only shows how something looks. In a scene, `moves` is "objects", and in a state
 * that's in the editor, "pieces". With a `view`, that's how much is seen, with the corner of the picture at `origin` in it.
 */
type Shows = {
  id: string;
  name: string;
  played: Played;
  size: [number, number];
  active: boolean;
  moves?: "objects" | "pieces";
  view?: [number, number];
  origin?: [number, number];
};

const HERE: [number, number] = [0, 0];

export function Screen({ id, name, played, size, active, moves, view = size, origin = HERE }: Shows) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const shift = useRef<Shift | null>(null);
  const grabbed = useRef<{ key: string; x: number; y: number } | null>(null);
  /* Whether a click is for what's in it. The first one only selects it. */
  const inside = useRef(false);
  const [boxes, setBoxes] = useState<Boxes>({ unmade: [], mark: null });
  const [w, h] = view;
  const [left, top] = origin;
  const scene = id.startsWith("scene:");

  useEffect(() => {
    const ctx = canvas.current!.getContext("2d")!;
    let frame = 0;
    let drawn = "";
    let boxed = "";
    const next = () => {
      const by = shift.current;
      const cells = cellsNow(id).map((c) => {
        const mine = by && (scene ? c.track.owner : c.track.piece) === by.key;
        return { ...c, x: c.x + left + (mine ? by.x : 0), y: c.y + top + (mine ? by.y : 0) };
      });
      // There can be many scenes, and most of them are the same as a moment ago.
      const looks = cells.map(({ track: r, cell, x, y }) => (r.file ? `${r.file} ${r.stamp} ${!!imageOf(r)} ${r.flip} ${cell} ${x} ${y}` : "")).join();
      if (looks !== drawn) draw(ctx, cells);
      drawn = looks;
      const { playing, picked } = useScene.getState();
      const found = boxesOf(cells, active && !playing ? picked : null, scene);
      const said = JSON.stringify(found);
      if (said !== boxed) setBoxes(found);
      boxed = said;
      frame = requestAnimationFrame(next);
    };
    frame = requestAnimationFrame(next);
    return () => cancelAnimationFrame(frame);
  }, [id, w, h, left, top, scene, active]);

  const at = (e: PointerEvent | MouseEvent) => {
    const box = canvas.current!.getBoundingClientRect();
    return { x: Math.floor(((e.clientX - box.left) * w) / box.width) - left, y: Math.floor(((e.clientY - box.top) * h) / box.height) - top };
  };
  const under = (e: PointerEvent | MouseEvent) => {
    const { x, y } = at(e);
    return pointed(cellsNow(id), size, x, y, solidOf);
  };
  const placeOf = (key: string) => {
    const tried = overOf(useCanvas.getState(), id)[key]?.at;
    if (moves !== "pieces") return tried ?? played.objects!.find((o) => o.key === key)!.at;
    const piece = played.pieces?.find((p) => p.key === key);
    return piece?.follows ? null : (tried ?? piece?.place);
  };
  /*
   * Things are moved where the scene starts, since that's what its doc says. What fills the scene stays where it is. A piece is moved at any moment,
   * unless it follows something.
   */
  const canMove = (c: Cell | null) => {
    if (!c || !moves) return false;
    if (moves === "pieces") return !!c.track.piece && !!placeOf(c.track.piece);
    return !!c.track.owner && useScene.getState().t === null && !covers(c, size);
  };

  const down = (e: PointerEvent) => {
    inside.current = active && !e.button && !e.shiftKey && !e.ctrlKey && !e.metaKey;
    const c = inside.current ? under(e) : null;
    // Whatever isn't in the way of this moves the scene itself, which React Flow does.
    canvas.current!.classList.toggle("nodrag", canMove(c));
    if (!canMove(c)) return;
    pick(c!.track);
    inside.current = false; // or the click at the end would pick what's behind it
    pause();
    grabbed.current = { key: moves === "pieces" ? c!.track.piece! : c!.track.owner!, ...at(e) };
    canvas.current!.setPointerCapture(e.pointerId);
  };
  const move = (e: PointerEvent) => {
    const g = grabbed.current;
    if (!g) {
      const c = active && !e.buttons ? under(e) : null;
      canvas.current!.style.cursor = canMove(c) ? "move" : "";
      return;
    }
    const { x, y } = at(e);
    if (shift.current || x !== g.x || y !== g.y) shift.current = { key: g.key, x: x - g.x, y: y - g.y };
  };
  const up = async () => {
    const [g, by] = [grabbed.current, shift.current];
    grabbed.current = null;
    if (!g || !by) return;
    if (by.x || by.y) await nudge(g.key, by.x, by.y);
    if (shift.current === by) shift.current = null;
  };
  const click = (e: MouseEvent) => {
    if (inside.current) pick(under(e)?.track ?? null);
  };
  const nudge = (key: string, x: number, y: number, keys = false) => {
    const from = placeOf(key)!;
    return tryOut(id, key, { at: [from[0] + x, from[1] + y] }, keys);
  };
  const key = (e: KeyboardEvent) => {
    if (!active) return;
    const { picked, t, playing } = useScene.getState();
    const by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    const far = e.shiftKey ? 8 : 1;
    const mine = moves === "pieces" ? picked?.piece : moves && t === null ? picked?.key : null;
    if (e.key === " ") void (playing ? pause() : play());
    else if (e.key === "Escape" && picked) pick(null);
    else if (by && mine && placeOf(mine)) void nudge(mine, by[0] * far, by[1] * far, true);
    else return; // React Flow moves the scene, or lets go of it
    e.preventDefault();
    e.stopPropagation();
  };
  return (
    <div className="fill screen">
      <canvas
        ref={canvas}
        width={w}
        height={h}
        tabIndex={active ? 0 : -1}
        role={active ? "application" : "img"}
        aria-label={
          !active
            ? name
            : moves === "objects"
              ? `${name}. Click an object to see what it's made of. Arrow keys move the one that's picked, and Space plays.`
              : `${name}. Click something in it to see which asset it is.${moves ? " Arrow keys move the one that's picked." : ""} Space plays.`
        }
        className="px fill"
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={() => void up()}
        onPointerCancel={() => void up()}
        onClick={click}
        onKeyDown={key}
      />
      {boxes.unmade.map(({ name, x, y, w, h }, n) => (
        <div key={n} className="unmade" style={{ left: x, top: y, width: w, height: h }}>
          <span>{name}</span>
        </div>
      ))}
      {boxes.mark && <div className="around" style={{ left: boxes.mark.x, top: boxes.mark.y, width: boxes.mark.w, height: boxes.mark.h }} />}
    </div>
  );
}
