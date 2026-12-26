import { useEffect, useMemo, useRef, useState } from "react";
import { Background, NodeToolbar, Position, ReactFlow, useViewportStore, type NodeChangeset, type OnNodeDrag } from "@xyflow/react";
import { Details } from "./Details.tsx";
import { Line } from "./kinds.tsx";
import { edit } from "./editor.ts";
import { deleteIt, renameVersion } from "./edits.ts";
import {
  HEAD,
  headsHere,
  hasEditor,
  hits,
  isEntry,
  isInside,
  isScene,
  isState,
  isUnder,
  isWhole,
  laid,
  nameOf,
  thingAt,
  twinsOf,
  wayTo,
  type Laid,
} from "./layout.ts";
import { nodeTypes, type CardNode, type HeadingNode, type LinesNode, type ThingNode, type WholeNode } from "./nodes.tsx";
import { Player } from "./Player.tsx";
import { undo, useChosen } from "./scene.ts";
import type { SceneNode } from "./SceneThing.tsx";
import type { Entry } from "./types.ts";
import { add, dragEnds, dragStarts, goToScene, moved, remove, set, skip, useCanvas, zoomBy, ZOOMS } from "./store.ts";
import { wheelSteps } from "./zoom.ts";
import { Tools } from "./Tools.tsx";

type Any = ThingNode | SceneNode | WholeNode | CardNode | LinesNode | HeadingNode;
export const DRAGGED = "application/x-assetcraft";
const OPEN = 3000; // branches are over everything else

function nodeOf(one: Laid, picked: boolean, lit: boolean, twin: boolean, pulled: boolean, drops: Laid[]): ThingNode | SceneNode | WholeNode | CardNode {
  const { thing, path, x, y, w, h, depth, count, open, name } = one;
  const measured = { width: w, height: h };
  const same = { id: path, position: { x, y }, ...measured, measured, selected: picked };
  if (depth || !thing)
    return {
      ...{ ...same, type: "card", deletable: false, draggable: !!thing, zIndex: OPEN + (pulled ? 3 : picked ? 2 : 1), data: { one, lit, twin } },
      ariaLabel: name,
    };
  const back = isUnder(thing);
  // What stands on a backdrop or a scene has no box, which would hide it.
  const over = !back && drops.some((d) => hits({ x, y, w, h }, d));
  const base = { ...same, zIndex: back ? (isEntry(thing) ? 0 : 1) : picked ? 2000 : 1000 };
  if (isScene(thing))
    return {
      ...{ ...base, type: "scene", data: { stood: thing, count, open, over, twin } },
      ariaLabel: `${thing.scene.name}, ${isState(thing.scene) ? "a state of an object" : "a scene"}`,
    };
  if (isWhole(thing)) return { ...base, type: "whole", data: { whole: thing, count, open, over, twin }, ariaLabel: `${thing.object.name}, an object` };
  // A name over a backdrop or a scene would be over the art too, so it's only there when it's pointed at.
  const named = !over;
  const ariaLabel = `${nameOf(thing)}, ${thing.asset.type} of ${thing.object.name}${thing.item.draft ? ", a draft" : ", published"}`;
  return { ...base, type: "thing", data: { entry: thing, named, twin }, ariaLabel };
}

/* Everything that's on, as React Flow's nodes. Where they are is the store's to say. */
function useNodes(): Any[] {
  const things = useCanvas((s) => s.things);
  const layout = useCanvas((s) => s.layout);
  const selected = useCanvas((s) => s.selected);
  const pulled = useCanvas((s) => s.pulled);
  return useMemo(() => {
    const all = laid(things, layout);
    const drops = all.things.filter((one) => !one.depth && !!one.thing && isUnder(one.thing));
    const picked = new Set(selected);
    const heads = headsHere(things, layout).map((heading): HeadingNode => {
      const measured = { width: HEAD.w, height: HEAD.h };
      return {
        id: heading.id,
        type: "heading",
        position: { x: heading.x, y: heading.y },
        ...measured,
        measured,
        zIndex: 500,
        deletable: false,
        data: { heading },
      };
    });
    const twins = new Set(twinsOf(things, all.things, selected));
    const lit = wayTo([...selected, ...twins]);
    const lines = all.trees.map((tree): LinesNode => {
      const measured = { width: tree.w, height: tree.h };
      const still = { draggable: false, selectable: false, focusable: false, deletable: false };
      return {
        id: `lines:${tree.path}`,
        type: "lines",
        position: { x: tree.x, y: tree.y },
        ...measured,
        measured,
        ...still,
        zIndex: OPEN,
        data: { tree, lit },
      };
    });
    const nodes = all.things.map((one) =>
      nodeOf(pulled[one.path] ? { ...one, ...pulled[one.path] } : one, picked.has(one.path), lit.has(one.path), twins.has(one.path), !!pulled[one.path], drops),
    );
    return [...heads, ...lines, ...nodes];
  }, [things, layout, selected, pulled]);
}

function changed(changes: NodeChangeset<Any>) {
  const to: Record<string, { x: number; y: number }> = {};
  const gone: string[] = [];
  const picked = new Set(useCanvas.getState().selected);
  let picks = false;
  for (const c of changes) {
    if (c.type === "position" && c.position) to[c.id] = c.position;
    else if (c.type === "remove") gone.push(c.id);
    else if (c.type === "select" && !c.id.startsWith("heading:")) {
      picks = true;
      if (c.selected) picked.add(c.id);
      else picked.delete(c.id);
    }
  }
  if (picks) set({ selected: [...picked] });
  if (Object.keys(to).length) moved(to);
  if (gone.length) remove(gone);
}

export function Stage({ onMoved }: { onMoved: () => void }) {
  const nodes = useNodes();
  const stage = useRef<HTMLElement>(null);
  const ready = useCanvas((s) => !!s.game);
  const editing = useCanvas((s) => !!s.editing);

  useEffect(() => {
    const el = stage.current!;
    set({ stage: el });
    const stepOf = wheelSteps();
    // Zooming goes by the steps in zoom.ts, which React Flow's own doesn't.
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      e.stopPropagation();
      const by = stepOf(e);
      if (!by) return;
      const { left, top } = el.getBoundingClientRect();
      zoomBy(by, { x: e.clientX - left, y: e.clientY - top });
    };
    const key = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === "z" && !(e.target as HTMLElement).closest("input, textarea")) {
        e.preventDefault();
        undo();
      }
    };
    // While a sound is heard by itself, the arrows skip in it, before anything that's selected would be moved by them.
    const arrow = (e: KeyboardEvent) => {
      const by = { ArrowLeft: -1, ArrowRight: 1 }[e.key] as 1 | -1 | undefined;
      if (!by || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
      // In the editor they still move what has the focus in the lines or the picture.
      if ((e.target as Element).closest?.("input:not([type=checkbox]), select, textarea, .timeline, .viewer") || !skip(by)) return;
      e.preventDefault();
      e.stopPropagation();
    };
    el.addEventListener("wheel", wheel, { passive: false, capture: true });
    window.addEventListener("keydown", arrow, { capture: true });
    window.addEventListener("keydown", key);
    return () => {
      el.removeEventListener("wheel", wheel, { capture: true });
      window.removeEventListener("keydown", key);
      window.removeEventListener("keydown", arrow, { capture: true });
    };
  }, []);

  const pick: OnNodeDrag<Any> = (_, node) => {
    if (node.type === "heading") set({ selected: [] });
    dragStarts();
  };
  return (
    <main ref={stage} aria-label="Canvas" className="stage" onDragOver={(e) => e.dataTransfer.types.includes(DRAGGED) && e.preventDefault()} onDrop={drop}>
      <ReactFlow<Any>
        nodes={nodes}
        edges={[]}
        nodeTypes={nodeTypes}
        onNodesChange={changed}
        onInit={(flow) => set({ flow: flow as never })}
        onNodeClick={(_, node) => {
          if (node.type === "heading") set({ selected: node.data.heading.ids.filter((id) => nodes.some((n) => n.id === id)) });
        }}
        onNodeDoubleClick={(_, node) => node.type !== "heading" && edit(node.id)}
        onNodeDragStart={pick}
        onNodeDragStop={dragEnds}
        onSelectionDragStart={dragStarts}
        onSelectionDragStop={dragEnds}
        onMoveEnd={onMoved}
        defaultViewport={{ x: 24, y: 16, zoom: 2 }}
        minZoom={ZOOMS[0]}
        maxZoom={ZOOMS.at(-1)}
        panOnScroll
        zoomOnScroll={false}
        zoomOnPinch={false}
        zoomOnDoubleClick={false}
        snapToGrid
        snapGrid={[1, 1]}
        nodesConnectable={false}
        elevateNodesOnSelect={false}
        onlyRenderVisibleElements
        multiSelectionKeyCode={["Shift", "Meta", "Control"]}
        deleteKeyCode={editing ? null : ["Delete", "Backspace"]}
      >
        <Dots />
        <Zoom />
        <Bar />
        <Player />
      </ReactFlow>
      {ready && !nodes.length && <p className="nothing">Click anything in the sidebar to add it here, or drag it.</p>}
      <Tools />
      <div className="corner">
        <Details />
      </div>
    </main>
  );
}

function drop(e: React.DragEvent) {
  const ids = JSON.parse(e.dataTransfer.getData(DRAGGED) || "[]") as string[];
  const at = useCanvas.getState().flow?.screenToFlowPosition({ x: e.clientX, y: e.clientY });
  if (ids.length && at) add(ids, at);
}

const zoomOf = (s: { transform: [number, number, number] }) => s.transform[2];

function Dots() {
  const zoom = useViewportStore(zoomOf);
  return <Background gap={zoom >= 4 ? 8 : zoom >= 1 ? 16 : 16 / zoom} size={1.6 / zoom} color="#1c2a3d" />;
}

/* For what has the same size on the screen at any zoom. */
function Zoom() {
  const zoom = useViewportStore(zoomOf);
  const stage = useCanvas((s) => s.stage);
  useEffect(() => {
    stage?.style.setProperty("--zoom", String(zoom));
    stage?.classList.toggle("far", zoom < 2);
    stage?.classList.toggle("small", zoom < 1);
  }, [stage, zoom]);
  return null;
}

/* What can be done with the things that are selected, right above them. What's on a branch has that on its card. */
function Bar() {
  const selected = useCanvas((s) => s.selected);
  const things = useCanvas((s) => s.things);
  const dragging = useCanvas((s) => s.dragging);
  const scene = useChosen();
  const [renaming, setRenaming] = useState<string | null>(null);
  const mine = selected.filter((path) => !isInside(path));
  const one = selected.length === 1 ? thingAt(things, selected[0]) : undefined;
  const version = one && isEntry(one) && one.item.label ? one : undefined;
  return (
    <NodeToolbar nodeId={mine} isVisible={mine.length > 0 && !dragging} position={Position.Top} offset={12} className="bar" aria-label="Selected" role="group">
      {version && renaming === version.id ? (
        <Relabel version={version} done={() => setRenaming(null)} />
      ) : (
        <>
          {one && hasEditor(one) && (
            <button type="button" className="do yes" data-tip="Open it in the editor (double-click it)" onClick={() => edit(selected[0])}>
              <Line name="drafts" size={17} />
              Edit
            </button>
          )}
          {scene && (
            <button type="button" className="do" data-tip="Have it fill the view" onClick={() => goToScene(scene)}>
              <Line name="search" size={16} />
              Zoom to it
            </button>
          )}
          {version && (
            <button
              type="button"
              className="do"
              data-tip="Call this version by what makes it different, which your agent calls it too"
              onClick={() => setRenaming(version.id)}
            >
              <Line name="drafts" size={17} />
              Rename
            </button>
          )}
          <button type="button" className="do" data-tip="Remove from the canvas (Delete key)" onClick={() => remove(mine)}>
            <Line name="remove" size={20} />
            Remove
          </button>
          {/* Apart from Remove, and with no word, so that it's never clicked for it. */}
          {one && (
            <>
              <span className="rule" />
              <button
                type="button"
                className="do harms"
                aria-label={`Delete ${nameOf(one)}`}
                data-tip={`Delete ${nameOf(one)} from the project…`}
                onClick={() => deleteIt(one)}
              >
                <Line name="trash" size={17} />
              </button>
            </>
          )}
        </>
      )}
    </NodeToolbar>
  );
}

/* What a version is called, typed over. Another of the same asset is never called the same, and what assetcraft refuses stays to be changed. */
function Relabel({ version, done }: { version: Entry; done: () => void }) {
  const [wrong, setWrong] = useState("");
  const busy = useRef(false);
  const others = version.asset.items.filter((i) => i.id !== version.item.id && i.label).map((i) => i.label!.toLowerCase());
  const end = async (to: string | null) => {
    const label = to?.trim().replace(/\s+/g, " ") ?? "";
    if (busy.current) return;
    if (to === null || !label || label === version.item.label) return done();
    if (others.includes(label.toLowerCase())) return setWrong(`Another version is called ${label} already.`);
    busy.current = true;
    const said = await renameVersion(version, label);
    busy.current = false;
    if (said.ok) done();
    else setWrong(said.said);
  };
  return (
    <span className="relabel">
      <input
        className="rename nodrag nopan"
        aria-label={`What ${nameOf(version)} is called`}
        aria-invalid={!!wrong}
        defaultValue={version.item.label}
        maxLength={40}
        autoFocus
        onFocus={(e) => e.currentTarget.select()}
        onChange={() => setWrong("")}
        onBlur={(e) => void end(e.currentTarget.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") void end(e.currentTarget.value);
          else if (e.key === "Escape") void end(null);
          else return;
          e.preventDefault();
        }}
      />
      {wrong && (
        <span className="wrong" role="alert">
          {wrong}
        </span>
      )}
    </span>
  );
}
