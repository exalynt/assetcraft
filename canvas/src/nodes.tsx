/* What React Flow draws on the canvas: things, scenes and headings. Sizes are in the game's own pixels, and --zoom undoes the zoom for text. */
import { memo, type CSSProperties } from "react";
import type { Node, NodeProps } from "@xyflow/react";
import { Frames, SpriteSheet, Wave } from "./Frames.tsx";
import { KindIcon, KINDS, Line } from "./kinds.tsx";
import type { Heading, Sheet } from "./layout.ts";
import { SceneThing } from "./SceneThing.tsx";
import { play, set, useCanvas } from "./store.ts";
import type { AssetType, Entry, Level } from "./types.ts";

export type ThingNode = Node<{ entry: Entry; sheet?: Sheet; named: boolean }, "thing">;
export type HeadingNode = Node<{ heading: Heading }, "heading">;

export const labelOf = (e: Entry) => e.item.name;

const Thing = memo(function Thing({ id, data, selected }: NodeProps<ThingNode>) {
  const { entry, sheet, named } = data;
  const { item, asset } = entry;
  const hover = useCanvas((s) => s.hover === id);
  const strong = selected || hover;
  const kind = asset.type === "backdrop" ? " backdrop" : item.sound ? " sound" : "";
  const enter = () => !useCanvas.getState().dragging && set({ hover: id });
  return (
    <div className={`thing${kind}${selected ? " picked" : ""}${hover ? " hover" : ""}`} onPointerEnter={enter} onPointerLeave={() => set({ hover: null })}>
      {item.picture ? <Frames entry={entry} /> : <SoundCard entry={entry} />}
      {(strong || named) && (
        <div className={`label${strong ? " strong" : ""}`}>
          <KindIcon type={asset.type} size={15} />
          {labelOf(entry)}
          {item.draft && <span className="draft">draft</span>}
        </div>
      )}
      {sheet && item.picture && (
        <div className="strip" style={{ top: entry.h + sheet.dy, width: item.picture.cols * entry.w, height: item.picture.rows * entry.h }}>
          <SpriteSheet entry={entry} />
        </div>
      )}
    </div>
  );
});

function SoundCard({ entry }: { entry: Entry }) {
  const playing = useCanvas((s) => s.playing === entry.id);
  const { seconds } = entry.item.sound!;
  return (
    <div className="card fill" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
      <button type="button" className="play nodrag" aria-label={`${playing ? "Stop" : "Play"} ${labelOf(entry)}`} onClick={() => play(entry)}>
        <svg aria-hidden="true" viewBox="0 0 16 16">
          <path d={playing ? "M3 2h4v12H3zM9 2h4v12H9z" : "M3 1.5v13l11-6.5z"} />
        </svg>
      </button>
      <div className="heard">
        <Wave entry={entry} />
        {playing && <div className="head" style={{ animationDuration: `${seconds}s` }} />}
      </div>
    </div>
  );
}

const isLevel = (type: AssetType | Level): type is Level => !(type in KINDS);

const Head = memo(function Head({ data }: NodeProps<HeadingNode>) {
  const { name, type } = data.heading;
  return (
    <div className="heading" title="Drag to move all of it">
      {type && (isLevel(type) ? <Line name={type} size={21} /> : <KindIcon type={type} size={21} />)}
      {name}
    </div>
  );
});

export const nodeTypes = { thing: Thing, scene: SceneThing, heading: Head };
