/* What React Flow draws on the canvas: things, scenes, objects, frames and headings. Sizes are in the game's own pixels, and --zoom undoes the zoom for text. */
import { memo, type CSSProperties } from "react";
import type { Node, NodeProps } from "@xyflow/react";
import { Frames, SpriteSheet, Thumb, Wave } from "./Frames.tsx";
import { KindIcon, KINDS, Line } from "./kinds.tsx";
import { isScene, LABEL, modeFor, sizeOf, TILE, type Frame, type Heading } from "./layout.ts";
import { Name } from "./Name.tsx";
import { SceneThing, StillScene } from "./SceneThing.tsx";
import { play, set, useCanvas } from "./store.ts";
import type { Entry, Whole } from "./types.ts";

export type ThingNode = Node<{ entry: Entry; named: boolean }, "thing">;
export type WholeNode = Node<{ whole: Whole }, "whole">;
export type FrameNode = Node<{ frame: Frame; strong: boolean }, "frame">;
export type HeadingNode = Node<{ heading: Heading }, "heading">;

const points = (id: string) => ({
  onPointerEnter: () => !useCanvas.getState().dragging && set({ hover: id }),
  onPointerLeave: () => set({ hover: null }),
});

const Thing = memo(function Thing({ id, data, selected }: NodeProps<ThingNode>) {
  const { entry, named } = data;
  const { item, asset } = entry;
  const hover = useCanvas((s) => s.hover === entry.id);
  const strong = selected || hover;
  const kind = asset.type === "backdrop" ? " backdrop" : item.sound ? " sound" : "";
  return (
    <div className={`thing${kind}${selected ? " picked" : ""}${hover ? " hover" : ""}`} {...points(entry.id)}>
      {item.picture ? <Frames entry={entry} /> : <SoundCard entry={entry} />}
      {(strong || named) && (
        <Name path={id} thing={entry} strong={strong} icon={<KindIcon type={asset.type} size={15} />}>
          {item.draft && <span className="draft">draft</span>}
        </Name>
      )}
    </div>
  );
});

/* An object as one thing. It looks like its first state, or like its assets. */
const WholeThing = memo(function WholeThing({ id, data, selected }: NodeProps<WholeNode>) {
  const { whole } = data;
  const hover = useCanvas((s) => s.hover === whole.id);
  const lead = useCanvas((s) => whole.lead[modeFor(s.layout.show)]);
  const { w, h } = sizeOf(lead);
  const place = { left: Math.floor((whole.w - w) / 2), top: whole.h - h, width: w, height: h };
  return (
    <div className={`thing object${selected ? " picked" : ""}${hover ? " hover" : ""}`} {...points(whole.id)}>
      {Array.isArray(lead) ? (
        <div className="tiles" style={place}>
          {lead.map((e) => (
            <span key={e.id} style={{ width: TILE, height: TILE }}>
              <Thumb entry={e} />
            </span>
          ))}
        </div>
      ) : (
        <div className="look" style={place}>
          {isScene(lead) ? <StillScene stood={lead} /> : <Frames entry={lead} />}
        </div>
      )}
      <Name path={id} thing={whole} strong={selected || hover} icon={<Line name="object" size={15} />} />
    </div>
  );
});

/* What an open one is made of. The things in it are drawn over it, as nodes of their own. */
const FrameThing = memo(function FrameThing({ data }: NodeProps<FrameNode>) {
  const { sheet, up, at } = data.frame;
  return (
    <div className={`inner${sheet ? " strip" : ""}${data.strong ? " strong" : ""}`}>
      {up > LABEL && <i className="stalk" style={{ left: at, top: LABEL - up, height: up - LABEL }} />}
      {sheet && <SpriteSheet entry={sheet} />}
    </div>
  );
});

function SoundCard({ entry }: { entry: Entry }) {
  const playing = useCanvas((s) => s.playing === entry.id);
  const { seconds } = entry.item.sound!;
  return (
    <div className="card fill" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
      <button type="button" className="play nodrag" aria-label={`${playing ? "Stop" : "Play"} ${entry.item.name}`} onClick={() => play(entry)}>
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

const Head = memo(function Head({ data }: NodeProps<HeadingNode>) {
  const { name, type } = data.heading;
  return (
    <div className="heading" title="Drag to move all of it">
      {type && <Line name={type} size={21} />}
      {name}
    </div>
  );
});

export const nodeTypes = { thing: Thing, scene: SceneThing, whole: WholeThing, frame: FrameThing, heading: Head };
