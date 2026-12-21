/* The picture of a scene, a state or an asset at a moment, on the canvas and in the editor. What's in it can be picked, and what its doc says the place of can be moved. */
import { useLayoutEffect, useRef, useState, type KeyboardEvent, type MouseEvent, type PointerEvent } from "react";
import { boundsOf } from "./moving.ts";
import { areaOf, draw, hereOf, imageOf, solidOf, type Here } from "./pictures.ts";
import { layerOf, nextOf, pointed, type Area, type Cell } from "./player.ts";
import { canMove, cellsNow, drag, drop, nudge, pause, pick, play, useScene, type Picked } from "./scene.ts";
import { Sign } from "./Sign.tsx";

/* What's drawn over the pictures: a box with its name for each thing that there's nothing of here, one around what's picked, and one around what's pointed at in the list of layers. */
type Boxes = { unmade: (Area & { name: string })[]; mark: Area | null; hint: Area | null };

/* All of a state is one object, so what's picked in it is one of its pieces, or else one of its assets. */
const isPicked = ({ track }: Cell, p: Picked, scene: boolean) => {
  if (!scene) return p.piece ? track.piece === p.piece : track.asset === p.asset;
  return p.key ? track.owner === p.key : track.owner === null && track.asset === p.asset;
};

function boxesOf(cells: Cell[], picked: Picked | null, key: string | null, scene: boolean): Boxes {
  const unmade = cells.filter((c) => c.track.todo).map((c) => ({ name: c.track.todo!, ...boundsOf(c, { x: 0, y: 0, w: c.track.w, h: c.track.h }) }));
  const hint = key === null ? null : areaOf(cells.filter((c) => layerOf(c.track, scene) === key));
  return { unmade, hint, mark: picked && areaOf(cells.filter((c) => isPicked(c, picked, scene))) };
}

/*
 * It can be `active`, when what's in it can be picked, or else it only shows how something looks. In a scene, `moves` is "objects", and in a state
 * that's in the editor, "pieces". With a `view`, that's how much is seen, with the corner of the picture at `origin` in it.
 */
type Shows = {
  id: string;
  name: string;
  size: [number, number];
  active: boolean;
  moves?: "objects" | "pieces";
  view?: [number, number];
  origin?: [number, number];
};

const HERE: [number, number] = [0, 0];

export function Screen({ id, name, size, active, moves, view = size, origin = HERE }: Shows) {
  const canvas = useRef<HTMLCanvasElement>(null);
  /* `cell` is what's picked when it's let go of without having been moved. */
  const grabbed = useRef<{ key: string; x: number; y: number; cell: Cell | null } | null>(null);
  /* Whether a click is for what's in it. The first one only selects it. */
  const inside = useRef(false);
  const [boxes, setBoxes] = useState<Boxes>({ unmade: [], mark: null, hint: null });
  const [here, setHere] = useState<Here>("there");
  const [w, h] = view;
  const [left, top] = origin;
  const scene = id.startsWith("scene:");

  // Before it's shown, since at another size the canvas is empty until it's drawn again.
  useLayoutEffect(() => {
    const ctx = canvas.current!.getContext("2d")!;
    let frame = 0;
    let drawn = "";
    let boxed = "";
    let was: Here = "waiting";
    const next = () => {
      const { playing, picked, pointed: key, shift: by } = useScene.getState();
      const cells = cellsNow(id).map((c) => {
        const mine = by?.id === id && layerOf(c.track, scene) === by.key;
        return { ...c, x: c.x + left + (mine ? by.x : 0), y: c.y + top + (mine ? by.y : 0) };
      });
      // There can be many scenes, and most of them are the same as a moment ago.
      const looks = cells
        .map(({ track: r, cell, x, y, turn }) => (r.file ? `${r.file} ${r.stamp} ${!!imageOf(r)} ${r.flip} ${r.light} ${cell} ${x} ${y} ${turn}` : ""))
        .join();
      if (looks !== drawn) draw(ctx, cells);
      // One that couldn't be had looks the same as one that's on its way.
      if (looks !== drawn || was === "waiting") setHere((was = hereOf(cells.map((c) => c.track))));
      drawn = looks;
      const found = boxesOf(cells, active && !playing ? picked : null, active ? key : null, scene);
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
  const keyOf = ({ track }: Cell) => layerOf(track, scene);
  /* What's under the pointer, the front one first, and each only once. `mine` is the one that's picked, when it's one of them, and `next` is for another click. */
  const under = (e: PointerEvent | MouseEvent) => {
    const { x, y } = at(e);
    const cells = pointed(cellsNow(id), size, x, y, solidOf);
    const { picked } = useScene.getState();
    const mine = cells.find((c) => picked && isPicked(c, picked, scene)) ?? null;
    const next = nextOf([...new Set(cells.map(keyOf))], mine && keyOf(mine));
    return { mine, first: cells[0] ?? null, next: cells.find((c) => keyOf(c) === next) ?? null };
  };
  const goes = (c: Cell | null): c is Cell => !!c && !!moves && canMove(id, keyOf(c));

  /* The one that's picked is dragged also where something is in front of it. */
  const down = (e: PointerEvent) => {
    inside.current = active && !e.button && !e.shiftKey && !e.ctrlKey && !e.metaKey;
    const { mine, first, next } = inside.current ? under(e) : { mine: null, first: null, next: null };
    const c = goes(mine) ? mine : first;
    // Whatever isn't in the way of this moves the scene itself, which React Flow does.
    canvas.current!.classList.toggle("nodrag", goes(c));
    if (!goes(c)) return;
    if (c !== mine) pick(c.track);
    inside.current = false; // or the click at the end would pick another
    pause();
    grabbed.current = { key: keyOf(c), cell: c === mine ? next : null, ...at(e) };
    canvas.current!.setPointerCapture(e.pointerId);
  };
  const move = (e: PointerEvent) => {
    const g = grabbed.current;
    if (!g) {
      const { mine, first } = active && !e.buttons ? under(e) : { mine: null, first: null };
      canvas.current!.style.cursor = goes(mine) || goes(first) ? "move" : "";
      return;
    }
    const { x, y } = at(e);
    if (useScene.getState().shift || x !== g.x || y !== g.y) drag(id, g.key, x - g.x, y - g.y);
  };
  const up = () => {
    const g = grabbed.current;
    grabbed.current = null;
    if (!g) return;
    if (useScene.getState().shift) void drop();
    else if (g.cell) pick(g.cell.track);
  };
  const click = (e: MouseEvent) => {
    if (inside.current) pick(under(e).next?.track ?? null);
  };
  const key = (e: KeyboardEvent) => {
    if (!active) return;
    const { picked, playing } = useScene.getState();
    if (e.key === " ") void (playing ? pause() : play());
    else if (e.key === "Escape" && picked) pick(null);
    else if (!moves || !nudge(e)) return; // React Flow moves the scene, or lets go of it, and the editor goes to another frame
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
        onPointerUp={up}
        onPointerCancel={up}
        onClick={click}
        onKeyDown={key}
      />
      <Sign here={here} />
      {boxes.unmade.map(({ name, x, y, w, h }, n) => (
        <div key={n} className="unmade" style={{ left: x, top: y, width: w, height: h }}>
          <span>{name}</span>
        </div>
      ))}
      {boxes.hint && <div className="around hint" style={{ left: boxes.hint.x, top: boxes.hint.y, width: boxes.hint.w, height: boxes.hint.h }} />}
      {boxes.mark && <div className="around" style={{ left: boxes.mark.x, top: boxes.mark.y, width: boxes.mark.w, height: boxes.mark.h }} />}
    </div>
  );
}
