/* A scene or a state on the canvas. It moves like anything else there. Once it's selected, what's in it can be picked and moved too. */
import { memo, useEffect, useRef, useState, type KeyboardEvent, type MouseEvent, type PointerEvent } from "react";
import type { Node, NodeProps } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { isState } from "./layout.ts";
import { Name } from "./Name.tsx";
import { areaOf, draw, imageOf, solidOf } from "./pictures.ts";
import { covers, pointed, type Area, type Cell } from "./player.ts";
import { cellsNow, overOf, pause, pick, play, tryOut, usePlayed, useScene, type Picked } from "./scene.ts";
import { set, useCanvas } from "./store.ts";
import type { Played, Stood } from "./types.ts";

export type SceneNode = Node<{ stood: Stood }, "scene">;

export const SceneThing = memo(function SceneThing({ id, data, selected }: NodeProps<SceneNode>) {
  const { scene } = data.stood;
  const hover = useCanvas((s) => s.hover === scene.ref);
  const played = usePlayed(scene.ref);
  const enter = () => !useCanvas.getState().dragging && set({ hover: scene.ref });
  return (
    <div
      className={`thing ${isState(scene) ? "state" : "scene"}${selected ? " picked" : ""}${hover ? " hover" : ""}`}
      onPointerEnter={enter}
      onPointerLeave={() => set({ hover: null })}
    >
      {played?.size ? (
        <Screen path={id} id={scene.ref} name={scene.name} played={played} size={played.size} fixed={isState(scene)} />
      ) : (
        <div className="fill unsized" />
      )}
      <Name path={id} thing={data.stood} strong={selected || hover} icon={<Line name={isState(scene) ? "object" : "scene"} size={15} />}>
        {scene.newest.wrong.length > 0 && <span className="todo">can't play</span>}
      </Name>
    </div>
  );
});

/* One that only shows how something looks, with nothing in it to pick. */
export function StillScene({ stood }: { stood: Stood }) {
  const { scene } = stood;
  const played = usePlayed(scene.ref);
  return played?.size ? <Screen path={null} id={scene.ref} name={scene.name} played={played} size={played.size} fixed /> : <div className="fill unsized" />;
}

type Shift = { key: string; x: number; y: number };
/* What's drawn over the pictures: a box with its name for each thing that there's nothing of here, and one around what's picked. */
type Boxes = { unmade: (Area & { name: string })[]; mark: Area | null };

/* All of a state is one object, so what's picked in it is one of its assets. */
const isPicked = ({ track }: Cell, p: Picked, fixed: boolean) =>
  fixed ? track.asset === p.asset : p.key ? track.owner === p.key : track.owner === null && track.asset === p.asset;

function boxesOf(cells: Cell[], picked: Picked | null, fixed: boolean): Boxes {
  const unmade = cells.filter((c) => c.track.todo).map(({ track, x, y }) => ({ name: track.todo!, x, y, w: track.w, h: track.h }));
  return { unmade, mark: picked && areaOf(cells.filter((c) => isPicked(c, picked, fixed))) };
}

/* `path` is which one on the canvas it is, as there can be more of it. It has none when it only shows how something looks. */
type Shows = { path: string | null; id: string; name: string; played: Played; size: [number, number]; fixed: boolean };

/* What's in a scene can be moved. In a state, it's `fixed`: only its object's doc says where each piece goes. */
function Screen({ path, id, name, played, size, fixed }: Shows) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const shift = useRef<Shift | null>(null);
  const grabbed = useRef<{ key: string; x: number; y: number } | null>(null);
  /* Whether a click is for what's in it. The first one only selects it. */
  const inside = useRef(false);
  const chosen = useCanvas((s) => s.selected.length === 1 && s.selected[0] === path);
  const [boxes, setBoxes] = useState<Boxes>({ unmade: [], mark: null });
  const [w, h] = size;

  useEffect(() => {
    const ctx = canvas.current!.getContext("2d")!;
    let frame = 0;
    let drawn = "";
    let boxed = "";
    const next = () => {
      const by = shift.current;
      const cells = cellsNow(id).map((c) => (by && c.track.owner === by.key ? { ...c, x: c.x + by.x, y: c.y + by.y } : c));
      // There can be many scenes, and most of them are the same as a moment ago.
      const looks = cells.map(({ track: r, cell, x, y }) => (r.file ? `${r.file} ${r.stamp} ${!!imageOf(r)} ${r.flip} ${cell} ${x} ${y}` : "")).join();
      if (looks !== drawn) draw(ctx, cells);
      drawn = looks;
      const { path: open, playing, picked } = useScene.getState();
      const found = boxesOf(cells, path && open === path && !playing ? picked : null, fixed);
      const said = JSON.stringify(found);
      if (said !== boxed) setBoxes(found);
      boxed = said;
      frame = requestAnimationFrame(next);
    };
    frame = requestAnimationFrame(next);
    return () => cancelAnimationFrame(frame);
  }, [path, id, w, h, fixed]);

  const at = (e: PointerEvent | MouseEvent) => {
    const { left, top, width, height } = canvas.current!.getBoundingClientRect();
    return { x: Math.floor(((e.clientX - left) * w) / width), y: Math.floor(((e.clientY - top) * h) / height) };
  };
  const under = (e: PointerEvent | MouseEvent) => {
    const { x, y } = at(e);
    return pointed(cellsNow(id), size, x, y, solidOf);
  };
  /* Things are moved where the scene starts, since that's what its doc says. What fills the scene stays where it is. */
  const canMove = (c: Cell | null) => !fixed && !!c?.track.owner && useScene.getState().t === null && !covers(c, size);

  const down = (e: PointerEvent) => {
    inside.current = chosen && !e.button && !e.shiftKey && !e.ctrlKey && !e.metaKey;
    const c = inside.current ? under(e) : null;
    // Whatever isn't in the way of this moves the scene itself, which React Flow does.
    canvas.current!.classList.toggle("nodrag", canMove(c));
    if (!canMove(c)) return;
    pick(c!.track);
    inside.current = false; // or the click at the end would pick what's behind it
    grabbed.current = { key: c!.track.owner!, ...at(e) };
    canvas.current!.setPointerCapture(e.pointerId);
  };
  const move = (e: PointerEvent) => {
    const g = grabbed.current;
    if (!g) {
      const c = chosen && !e.buttons ? under(e) : null;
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
    const from = overOf(useCanvas.getState(), id)[key]?.at ?? played.objects!.find((o) => o.key === key)!.at;
    return tryOut(id, key, { at: [from[0] + x, from[1] + y] }, keys);
  };
  const key = (e: KeyboardEvent) => {
    if (!chosen) return;
    const { picked, t, playing } = useScene.getState();
    const by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    const far = e.shiftKey ? 8 : 1;
    if (e.key === " ") void (playing ? pause() : play());
    else if (e.key === "Escape" && picked) pick(null);
    else if (by && !fixed && picked?.key && t === null) void nudge(picked.key, by[0] * far, by[1] * far, true);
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
        tabIndex={chosen ? 0 : -1}
        role={path ? "application" : "img"}
        aria-label={
          !path
            ? name
            : fixed
              ? `${name}. Click something in it to see which asset it is. Space plays.`
              : `${name}. Click an object to see what it's made of. Arrow keys move the one that's picked, and Space plays.`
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
