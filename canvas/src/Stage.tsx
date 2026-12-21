import { useEffect, useMemo, useRef } from "react";
import { Background, NodeToolbar, Position, ReactFlow, useViewportStore, type NodeChangeset, type OnNodeDrag } from "@xyflow/react";
import { Line } from "./kinds.tsx";
import { HEAD, headsHere, here, hits, isScene, isState, isUnder, moves } from "./layout.ts";
import { nodeTypes, type HeadingNode, type ThingNode } from "./nodes.tsx";
import { Player } from "./Player.tsx";
import { forget, overOf, placesOf, savePlaces, useChosen } from "./scene.ts";
import type { SceneNode } from "./SceneThing.tsx";
import { add, dragEnds, dragStarts, goToScene, moved, remove, set, sheets, undo, useCanvas, zoomBy, ZOOMS } from "./store.ts";
import { Tools } from "./Tools.tsx";

type Any = ThingNode | SceneNode | HeadingNode;
export const DRAGGED = "application/x-assetcraft";

/* Everything that's on, as React Flow's nodes. Where they are is the store's to say. */
function useNodes(): Any[] {
  const all = useCanvas((s) => s.things);
  const layout = useCanvas((s) => s.layout);
  const selected = useCanvas((s) => s.selected);
  return useMemo(() => {
    const on = here(all, layout);
    const bare = (e: (typeof on)[number]) => ({ ...layout.pos[e.id], w: e.w, h: e.h });
    const drops = on.filter(isUnder).map(bare);
    const picked = new Set(selected);
    const heads = headsHere(all, layout).map((heading): HeadingNode => {
      const measured = { width: HEAD.w, height: HEAD.h };
      return { id: heading.id, type: "heading", position: { x: heading.x, y: heading.y }, ...measured, measured, zIndex: 500, data: { heading } };
    });
    const things = on.map((entry): ThingNode | SceneNode => {
      const back = isUnder(entry);
      const measured = { width: entry.w, height: entry.h };
      const same = { id: entry.id, position: layout.pos[entry.id], ...measured, measured, selected: picked.has(entry.id) };
      const front = picked.has(entry.id) ? 2000 : 1000;
      if (isScene(entry)) {
        const what = isState(entry.scene) ? "a state of an object" : "a scene";
        return { ...same, type: "scene", zIndex: back ? 1 : front, data: { stood: entry }, ariaLabel: `${entry.scene.name}, ${what}` };
      }
      // A name over a backdrop or a scene would be over the art too, so it's only there when it's pointed at.
      const named = back || !drops.some((d) => hits(bare(entry), d));
      return {
        ...same,
        type: "thing",
        zIndex: back ? 0 : front,
        data: { entry, sheet: layout.sheet[entry.id], named },
        ariaLabel: `${entry.item.name}, ${entry.asset.type} of ${entry.object.name}${entry.item.draft ? ", a draft" : ""}`,
      };
    });
    return [...heads, ...things];
  }, [all, layout, selected]);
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
  if (gone.length) remove(gone.filter((id) => !id.startsWith("heading:")));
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
        }}
        onNodeDoubleClick={(_, node) => node.type === "scene" && goToScene(node.id)}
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
      {ready && !nodes.length && <p className="nothing">Click anything in the sidebar, or drag it here.</p>}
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
  const entries = useCanvas((s) => s.entries);
  const sheet = useCanvas((s) => s.layout.sheet);
  const dragging = useCanvas((s) => s.dragging);
  const picked = entries.filter((e) => selected.includes(e.id));
  const moving = picked.filter(moves).map((e) => e.id);
  const open = moving.length > 0 && moving.every((id) => sheet[id]);
  const scene = useChosen();
  const draft = picked.length === 1 && picked[0].item.draft ? picked[0] : null;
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
      {moving.length > 0 && (
        <button type="button" className="do" aria-pressed={open} onClick={() => sheets(moving, !open)}>
          <Line name="sheet" size={18} />
          {open ? "Hide sheet" : "Show sheet"}
        </button>
      )}
      <button type="button" className="do" onClick={() => remove(selected)}>
        Take off
      </button>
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
