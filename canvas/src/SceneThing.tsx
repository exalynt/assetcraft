/* A scene or a state on the canvas. It moves like anything else there. Once it's selected, what's in it can be picked and moved too. */
import { memo } from "react";
import type { Node, NodeProps } from "@xyflow/react";
import { inBox, isState } from "./layout.ts";
import { Title } from "./Name.tsx";
import { usePlayed } from "./scene.ts";
import { Screen } from "./Screen.tsx";
import { set, useCanvas } from "./store.ts";
import { Turn } from "./Turn.tsx";
import type { Stood } from "./types.ts";

export type SceneNode = Node<{ stood: Stood; count: number; open: boolean; over: boolean; twin: boolean }, "scene">;

export const SceneThing = memo(function SceneThing({ id, data, selected }: NodeProps<SceneNode>) {
  const { scene, art } = data.stood;
  const { x, y, w, h } = inBox(data.stood, art);
  const hover = useCanvas((s) => s.hover === scene.ref);
  const active = useCanvas((s) => !s.editing && s.selected.length === 1 && s.selected[0] === id);
  const played = usePlayed(scene.ref);
  const enter = () => !useCanvas.getState().dragging && set({ hover: scene.ref });
  return (
    <div
      className={`thing boxed${isState(scene) ? "" : " scene"}${data.over ? " over" : ""}${selected ? " picked" : data.twin ? " twin" : ""}${hover ? " hover" : ""}`}
      onPointerEnter={enter}
      onPointerLeave={() => set({ hover: null })}
    >
      <div className="look" style={{ left: x, top: y, width: w, height: h }}>
        {played?.size ? (
          <Screen id={scene.ref} name={scene.name} played={played} size={played.size} active={active} moves={isState(scene) ? undefined : "objects"} />
        ) : (
          <div className="fill unsized" />
        )}
      </div>
      <Title thing={data.stood}>{scene.newest.wrong.length > 0 && <span className="todo">can't play</span>}</Title>
      <Turn path={id} name={scene.name} count={data.count} open={data.open} />
    </div>
  );
});

/* One that only shows how something looks, with nothing in it to pick. */
export function StillScene({ stood }: { stood: Stood }) {
  const { scene } = stood;
  const played = usePlayed(scene.ref);
  if (!played?.size) return <div className="fill unsized" />;
  return <Screen id={scene.ref} name={scene.name} played={played} size={played.size} active={false} />;
}
