/* What React Flow draws on the canvas: things, scenes, objects, what's on their branches, and headings. Sizes are in the game's own pixels, and --zoom undoes the zoom for text. */
import { memo, type CSSProperties } from "react";
import type { Node, NodeProps } from "@xyflow/react";
import { edit } from "./editor.ts";
import { deleteIt } from "./edits.ts";
import { Frames, Thumb, Wave } from "./Frames.tsx";
import { Head as Along, HearIt } from "./HearIt.tsx";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { hasEditor, inBox, isEntry, isScene, picOf, sizeOf, TILE, type Heading, type Laid, type Tree, type Way } from "./layout.ts";
import { Look } from "./Look.tsx";
import { Changed, Name, Title } from "./Name.tsx";
import { SceneThing, StillScene } from "./SceneThing.tsx";
import { play, set, useCanvas } from "./store.ts";
import { Turn } from "./Turn.tsx";
import type { Entry, Whole } from "./types.ts";

export type ThingNode = Node<{ entry: Entry; named: boolean; twin: boolean }, "thing">;
export type WholeNode = Node<{ whole: Whole; count: number; open: boolean; over: boolean; twin: boolean }, "whole">;
/* `lit` is what's on the way to what's selected, and a `twin` is the same as that, in another place. */
export type CardNode = Node<{ one: Laid; lit: boolean; twin: boolean }, "card">;
export type LinesNode = Node<{ tree: Tree; lit: Set<string> }, "lines">;
export type HeadingNode = Node<{ heading: Heading }, "heading">;

const points = (id: string | null) => ({
  onPointerEnter: () => !useCanvas.getState().dragging && set({ hover: id }),
  onPointerLeave: () => set({ hover: null }),
});

const Thing = memo(function Thing({ data, selected }: NodeProps<ThingNode>) {
  const { entry, named, twin } = data;
  const { item, asset } = entry;
  const hover = useCanvas((s) => s.hover === entry.id);
  const strong = selected || twin || hover;
  const kind = asset.type === "backdrop" ? " backdrop" : item.sound ? " sound" : "";
  return (
    <div className={`thing${kind}${selected ? " picked" : twin ? " twin" : ""}${hover ? " hover" : ""}`} {...points(entry.id)}>
      {item.picture ? <Frames entry={entry} /> : <SoundCard entry={entry} />}
      {(strong || named) && <Name thing={entry} strong={strong} />}
    </div>
  );
});

/* An object as one thing. It looks like its first state, or like its assets. */
const WholeThing = memo(function WholeThing({ id, data, selected }: NodeProps<WholeNode>) {
  const { whole } = data;
  const hover = useCanvas((s) => s.hover === whole.id);
  const lead = useCanvas((s) => whole.lead[s.layout.mode]);
  const { x, y, w, h } = inBox(whole, sizeOf(lead));
  const place = { left: x, top: y, width: w, height: h };
  return (
    <div className={`thing boxed${data.over ? " over" : ""}${selected ? " picked" : data.twin ? " twin" : ""}${hover ? " hover" : ""}`} {...points(whole.id)}>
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
      <Title thing={whole} />
      <Turn path={id} name={whole.object.name} count={data.count} open={data.open} />
    </div>
  );
});

/* What's on a branch: what it is, small enough to see many of them at once. The way to what's selected is lit, and moves. */
const Card = memo(function Card({ data, selected }: NodeProps<CardNode>) {
  const { one, lit, twin } = data;
  const { path, thing, kind, name, count, open } = one;
  const hover = useCanvas((s) => !!thing && s.hover === thing.id);
  return (
    <div className={`leaf${selected ? " picked" : twin ? " twin" : lit ? " lit" : ""}${hover ? " hover" : ""}`} {...points(thing?.id ?? null)}>
      <span className="pic" style={{ width: picOf(kind) + 4 }}>
        {thing ? <Look thing={thing} size={picOf(kind)} live={selected || lit || hover} /> : <Icon of={kind} size={20} />}
      </span>
      {thing && <Icon of={kind} size={16} />}
      <span className="name" data-tip={name}>
        {name}
      </span>
      <Changed of={thing} />
      {selected && thing && hasEditor(thing) && (
        <button type="button" className="edit nodrag nopan" aria-label={`Edit ${name}`} onClick={() => edit(path)}>
          Edit
        </button>
      )}
      {selected && thing && (
        <button
          type="button"
          className="tool round harms nodrag nopan"
          aria-label={`Delete ${name}`}
          data-tip={`Delete ${name}…`}
          onClick={() => deleteIt(thing)}
        >
          <Line name="trash" size={16} />
        </button>
      )}
      {thing && isEntry(thing) && thing.item.sound && <HearIt entry={thing} name={name} />}
      <Turn path={path} name={name} count={count} open={open} />
    </div>
  );
});

/* The lines from everything that's open to what it opens to. */
const Lines = memo(function Lines({ data }: NodeProps<LinesNode>) {
  const { tree, lit } = data;
  const lineOf = ({ from, to }: Way) => {
    const middle = (from.x + to.x) / 2;
    return `M${from.x} ${from.y}C${middle} ${from.y} ${middle} ${to.y} ${to.x} ${to.y}`;
  };
  const [bright, faint] = [tree.ways.filter((way) => lit.has(way.path)), tree.ways.filter((way) => !lit.has(way.path))];
  return (
    <svg aria-hidden="true" className="ways" width={tree.w} height={tree.h}>
      <path d={faint.map(lineOf).join("")} />
      <path className="lit" d={bright.map(lineOf).join("")} />
    </svg>
  );
});

function SoundCard({ entry }: { entry: Entry }) {
  const playing = useCanvas((s) => s.playing === entry.id);
  return (
    <div className="card fill" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
      <button type="button" className="play nodrag" aria-label={`${playing ? "Stop" : "Play"} ${entry.item.name}`} onClick={() => play(entry)}>
        <svg aria-hidden="true" viewBox="0 0 16 16">
          <path d={playing ? "M3 2h4v12H3zM9 2h4v12H9z" : "M3 1.5v13l11-6.5z"} />
        </svg>
      </button>
      <div className="heard">
        <Wave entry={entry} />
        <Along entry={entry} />
      </div>
    </div>
  );
}

const Head = memo(function Head({ data }: NodeProps<HeadingNode>) {
  const { name, type } = data.heading;
  return (
    <div className="heading" data-tip="Drag to move all of it">
      {type && <Icon of={type} size={21} />}
      {name}
    </div>
  );
});

export const nodeTypes = { thing: Thing, scene: SceneThing, whole: WholeThing, card: Card, lines: Lines, heading: Head };
