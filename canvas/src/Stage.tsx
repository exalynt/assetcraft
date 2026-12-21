import { useEffect, useMemo, useRef } from "react";
import { Background, NodeToolbar, Position, ReactFlow, useViewportStore, type NodeChangeset, type OnNodeDrag } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { countOf, HEAD, headsHere, hits, idAt, isEntry, isInside, isScene, isState, isUnder, isWhole, laid, thingAt, type Laid } from "./layout.ts";
import { nodeTypes, type FrameNode, type HeadingNode, type ThingNode, type WholeNode } from "./nodes.tsx";
import { Player } from "./Player.tsx";
import { forget, overOf, placesOf, savePlaces, useChosen } from "./scene.ts";
import type { SceneNode } from "./SceneThing.tsx";
import { add, dragEnds, dragStarts, expand, goToScene, moved, remove, set, undo, useCanvas, zoomBy, ZOOMS } from "./store.ts";
import { Tools } from "./Tools.tsx";

type Any = ThingNode | SceneNode | WholeNode | FrameNode | HeadingNode;
export const DRAGGED = "application/x-assetcraft";
const OPEN = 3000; // frames are over everything else, and each is over what it's in

function nodeOf({ thing, path, x, y, w, h, depth }: Laid, picked: boolean, drops: Laid[]): ThingNode | SceneNode | WholeNode {
  const inside = depth > 0;
  const back = !inside && isUnder(thing);
  const front = picked ? 2000 : 1000;
  const measured = { width: w, height: h };
  const same = {
    ...{ id: path, position: { x, y }, ...measured, measured, selected: picked, deletable: !inside },
    zIndex: inside ? OPEN + 2 * depth : back ? (isEntry(thing) ? 0 : 1) : front,
  };
  if (isScene(thing))
    return { ...same, type: "scene", data: { stood: thing }, ariaLabel: `${thing.scene.name}, ${isState(thing.scene) ? "a state of an object" : "a scene"}` };
  if (isWhole(thing)) return { ...same, type: "whole", data: { whole: thing }, ariaLabel: `${thing.object.name}, an object` };
  // A name over a backdrop or a scene would be over the art too, so it's only there when it's pointed at.
  const named = inside || back || !drops.some((d) => hits({ x, y, w, h }, d));
  const ariaLabel = `${thing.item.name}, ${thing.asset.type} of ${thing.object.name}${thing.item.draft ? ", a draft" : ""}`;
  return { ...same, type: "thing", data: { entry: thing, named }, ariaLabel };
}

/* Everything that's on, as React Flow's nodes. Where they are is the store's to say. */
function useNodes(): Any[] {
  const things = useCanvas((s) => s.things);
  const layout = useCanvas((s) => s.layout);
  const selected = useCanvas((s) => s.selected);
  const pulled = useCanvas((s) => s.pulled);
  return useMemo(() => {
    const all = laid(things, layout);
    const drops = all.things.filter((one) => !one.depth && isUnder(one.thing));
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
    const frames = all.frames.map((frame): FrameNode => {
      const measured = { width: frame.w, height: frame.h };
      const same = { id: `frame:${frame.path}`, position: { x: frame.x, y: frame.y }, ...measured, measured, zIndex: OPEN + 2 * frame.depth + 1 };
      return {
        ...same,
        type: "frame",
        draggable: false,
        selectable: false,
        focusable: false,
        deletable: false,
        data: { frame, strong: picked.has(frame.path) },
      };
    });
    const nodes = all.things.map((one) => nodeOf(pulled[one.path] ? { ...one, ...pulled[one.path], depth: 99 } : one, picked.has(one.path), drops));
    return [...heads, ...frames, ...nodes];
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

  useEffect(() => {
    const el = stage.current!;
    set({ stage: el });
    let last = 0;
    // Zooming goes by whole steps, which React Flow's own doesn't.
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      e.stopPropagation();
      if (e.timeStamp - last < 140) return;
      last = e.timeStamp;
      const { left, top } = el.getBoundingClientRect();
      zoomBy(e.deltaY < 0 ? 1 : -1, { x: e.clientX - left, y: e.clientY - top });
    };
    const key = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === "z" && !(e.target as HTMLElement).closest("input")) {
        e.preventDefault();
        undo();
      }
    };
    el.addEventListener("wheel", wheel, { passive: false, capture: true });
    window.addEventListener("keydown", key);
    return () => {
      el.removeEventListener("wheel", wheel, { capture: true });
      window.removeEventListener("keydown", key);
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
          if (node.type === "frame") set({ selected: [node.data.frame.path] });
        }}
        onNodeDoubleClick={(_, node) => node.type === "scene" && goToScene(node.data.stood.id)}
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
        deleteKeyCode={["Delete", "Backspace"]}
      >
        <Dots />
        <Zoom />
        <Bar />
        <Player />
      </ReactFlow>
      {ready && !nodes.length && <p className="nothing">Click anything in the sidebar to put it here, or drag it.</p>}
      <Tools />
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

/* What can be done with the things that are selected, right above them. */
function Bar() {
  const selected = useCanvas((s) => s.selected);
  const things = useCanvas((s) => s.things);
  const layout = useCanvas((s) => s.layout);
  const dragging = useCanvas((s) => s.dragging);
  const scene = useChosen();
  const opens = selected.filter((path) => countOf(things, thingAt(things, path)!, layout.show) > 0);
  const open = opens.length > 0 && opens.every((path) => layout.opened[path]);
  const inside = selected.filter(isInside);
  const one = selected.length === 1 ? thingAt(things, selected[0]) : undefined;
  const draft = one && isEntry(one) && one.item.draft ? one : null;
  return (
    <NodeToolbar
      nodeId={selected}
      isVisible={selected.length > 0 && !dragging}
      position={Position.Top}
      offset={12}
      className="bar"
      aria-label="Selected"
      role="group"
    >
      {draft && (
        <button type="button" className="do yes" onClick={() => set({ asking: { what: "publish", entry: draft } })}>
          <Line name="check" size={17} />
          Publish
        </button>
      )}
      {scene && <SceneActions id={scene} />}
      {opens.length > 0 && (
        <button type="button" className="do" aria-pressed={open} onClick={() => expand(opens, !open)}>
          <Line name="sheet" size={18} />
          {open ? "Collapse" : "Expand"}
        </button>
      )}
      {inside.length > 0 ? (
        <button type="button" className="do" title="Put it on the canvas by itself too. Dragging it out does the same" onClick={() => add(inside.map(idAt))}>
          Take out
        </button>
      ) : (
        <button type="button" className="do" onClick={() => remove(selected)}>
          Take off
        </button>
      )}
    </NodeToolbar>
  );
}

function SceneActions({ id }: { id: string }) {
  const over = useCanvas((s) => overOf(s, id));
  const moved = Object.keys(placesOf(over)).length;
  return (
    <>
      {moved > 0 && (
        <button type="button" className="do yes" title="Write where they stand in the scene's file" onClick={() => void savePlaces(id)}>
          <Line name="check" size={17} />
          Save {moved > 1 ? `${moved} places` : "place"}
        </button>
      )}
      {Object.keys(over).length > 0 && (
        <button type="button" className="do" title="Everything as the scene's file says" onClick={() => forget(id)}>
          Put back
        </button>
      )}
      <button type="button" className="do" title="Have it fill the view (double-click it)" onClick={() => goToScene(id)}>
        <Line name="search" size={16} />
        Zoom to it
      </button>
    </>
  );
}
