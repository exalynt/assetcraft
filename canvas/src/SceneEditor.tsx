/* A scene in the editor: who is in it, and what they all do from its start to its end, by the seconds. Its script says when, so that's only looked at here. */
import { useState } from "react";
import { editObject } from "./editor.ts";
import { Num } from "./Fields.tsx";
import { Icon, Line } from "./kinds.tsx";
import { blocksOf, runsOf, type Block, type Run } from "./lanes.ts";
import { Look } from "./Look.tsx";
import { Changed } from "./Name.tsx";
import { FrameButtons, HearButton, Modes, PlayButton, UndoButton } from "./Player.tsx";
import { changeFrom, clock } from "./player.ts";
import { scrub, stop, tryOut, usePlayed, useScene } from "./scene.ts";
import { useCanvas } from "./store.ts";
import { Row, Timeline } from "./Timeline.tsx";
import type { Placed, Played, Ref, Scene, Script } from "./types.ts";
import { Viewer } from "./Viewer.tsx";

const SECOND = 112; // screen pixels
const HIGH = 21; // each row of what comes on

export function SceneEditor({ scene }: { scene: Scene }) {
  const played = usePlayed(scene.ref);
  if (!played) return null;
  return (
    <div className="desk">
      <Cast scene={scene.ref} played={played} />
      <div className="work">
        <Viewer id={scene.ref} name={scene.name} played={played} />
        {played.wrong.length > 0 && <p className="cannot">{played.wrong.join(". ")}</p>}
        {played.script ? <Lanes scene={scene.ref} played={played} script={played.script} /> : <NoScript />}
      </div>
    </div>
  );
}

const NoScript = () => (
  <div className="deck">
    <span className="soft">Nothing happens in it yet. Its file can have a `script`.</span>
  </div>
);

/* What an object shows, as something the editor can open. */
const refOf = (object: string, state: string | null) => (state ? `object:${object}#${state}` : null);

function useOpen(scene: Ref) {
  const entries = useCanvas((s) => s.entries);
  return (object: string, state: string | null, asset: string, file?: string) => {
    const of = entries.filter((e) => e.asset.id === asset);
    const shows = refOf(object, state) ?? (of.find((e) => e.item.file === file) ?? of[0])?.id;
    editObject(state ? object : asset.split("/")[0], shows, { scene, from: useScene.getState().t });
  };
}

function Cast({ scene, played }: { scene: Ref; played: Played }) {
  const things = useCanvas((s) => s.things);
  const names = useCanvas((s) => s.game!.objects);
  const open = useOpen(scene);
  return (
    <nav aria-label="Who is in it" className="shelf">
      <h3>In this scene</h3>
      {/* The front one first, as in any list of layers. */}
      {played.objects?.toReversed().map((o) => {
        const thing = things.find((e) => e.id === (refOf(o.object, o.state) ?? `object:${o.object}`));
        return (
          <button key={o.key} type="button" className="row on" data-tip="Open it in the editor" onClick={() => open(o.object, o.state, o.shows)}>
            <span className="pic">{thing && <Look thing={thing} size={42} live={false} />}</span>
            <span className="name">
              {names.find((one) => one.id === o.object)?.name ?? o.object}
              <small>{o.state?.replaceAll("-", " ") ?? o.shows.split("/")[1]}</small>
            </span>
            <Changed of={thing} />
            <Line name="turn" size={16} />
          </button>
        );
      })}
    </nav>
  );
}

const STANDS = ["sprite", "animation", "ui"];

function Lanes({ scene, played, script }: { scene: Ref; played: Played; script: Script }) {
  const assets = useCanvas((s) => s.game!.assets);
  const names = useCanvas((s) => s.game!.objects);
  const states = useCanvas((s) => s.game!.states);
  const things = useCanvas((s) => s.things);
  const stood = things.find((e) => e.id === scene);
  const [chosen, setChosen] = useState<Block | null>(null);
  const open = useOpen(scene);
  const { length, tracks, sounds } = script;
  const of = new Map(assets.map((a) => [a.id, a]));
  const typeOf = (id: string) => of.get(id)?.type ?? "";
  const nameOf = (object: string) => names.find((o) => o.id === object)?.name ?? object;
  const doing = (block: Block) => states.find((s) => s.ref === refOf(nameless(block), block.state))?.short ?? block.state ?? block.asset.split("/")[1];
  const nameless = (block: Block) => played.objects?.find((o) => o.key === block.track.owner)?.object ?? block.object;
  // A backdrop or the weather is there all the time, and does nothing.
  const who = (played.objects ?? []).filter((o) => STANDS.includes(typeOf(o.shows)));
  const effects = runsOf(tracks.filter((t) => typeOf(t.asset) === "effect" && of.get(t.asset)?.kind !== "overlay"), length); // prettier-ignore
  const heard = runsOf(sounds, length);
  const x = (ms: number) => (ms / 1000) * SECOND;
  const go = (block: Block) => open(nameless(block), block.state, block.asset, block.file);
  return (
    <>
      <div className="deck">
        <button type="button" className="tool square" aria-label="Back to the start" data-tip="Back to the start, where things can be moved" onClick={stop}>
          <Line name="stop" />
        </button>
        <FrameButtons go={(t, by) => changeFrom(tracks, t, by, length)} one="change">
          <PlayButton />
        </FrameButtons>
        <Seek length={length} />
        {sounds.length > 0 && <HearButton />}
        {stood && <Modes thing={stood} />}
        <UndoButton />
      </div>
      <div className="tune" role="group" aria-label="What's picked">
        {chosen ? (
          <button type="button" className="do yes" onClick={() => go(chosen)}>
            Open {doing(chosen)} in {nameOf(nameless(chosen))}
          </button>
        ) : (
          <Stands scene={scene} objects={played.objects ?? []} name={nameOf} />
        )}
      </div>
      <Timeline label="What happens in it" long={() => x(length) + 24} at={(t) => x(t)}>
        {() => (
          <>
            <Row high={22}>
              {Array.from({ length: Math.ceil(length / 1000) }, (_, n) => (
                <button key={n} type="button" className="mark-at" style={{ left: x(n * 1000) }} onClick={() => scrub(n * 1000)}>
                  {n} s
                </button>
              ))}
            </Row>
            {who.map((o) => (
              <Row
                key={o.key}
                name={`${nameOf(o.object)}${o.key.includes(":") ? ` ${o.key.split(":")[1]}` : ""}`}
                of={things.find((e) => e.id === `object:${o.object}`)}
                high={50}
              >
                {blocksOf(tracks, o.key, length, (t) => STANDS.includes(typeOf(t.asset)) && of.get(t.asset)?.kind !== "overlay").map((block) => (
                  <Does
                    key={block.at}
                    {...{ block, name: doing(block), left: x(block.at), width: x(block.to - block.at) - 3 }}
                    shows={refOf(nameless(block), block.state)}
                    on={chosen?.at === block.at && chosen.track.owner === block.track.owner}
                    pick={() => {
                      setChosen(block);
                      scrub(block.at);
                    }}
                    go={() => go(block)}
                  />
                ))}
              </Row>
            ))}
            <Runs name="Effects" kind="effect" runs={effects} x={x} />
            <Runs name="Sounds" kind="sfx" runs={heard} x={x} />
          </>
        )}
      </Timeline>
    </>
  );
}

type DoesProps = { block: Block; shows: string | null; name: string; left: number; width: number; on: boolean; pick: () => void; go: () => void };

function Does({ block, shows, name, left, width, on, pick, go }: DoesProps) {
  const now = useScene((s) => (s.t ?? 0) >= block.at && (s.t ?? 0) < block.to);
  const thing = useCanvas((s) => s.things.find((e) => e.id === shows) ?? s.entries.find((e) => e.item.file === block.file));
  return (
    <button
      type="button"
      className={`does${now ? " now-on" : ""}`}
      style={{ left, width: Math.max(8, width) }}
      aria-pressed={on}
      aria-label={`${name}, from ${clock(block.at)}`}
      data-tip={name}
      onClick={pick}
      onDoubleClick={go}
    >
      {thing && width > 52 && <Look thing={thing} size={38} live={false} />}
      {width > 100 && <span className="name">{name}</span>}
    </button>
  );
}

function Runs({ name, kind, runs, x }: { name: string; kind: "effect" | "sfx"; runs: Run[]; x: (ms: number) => number }) {
  if (!runs.length) return null;
  const rows = Math.max(...runs.map((r) => r.row)) + 1;
  return (
    <Row name={name} kind={kind} high={rows * HIGH + 4}>
      {runs.map((r) => (
        <button
          key={`${r.asset} ${r.at}`}
          type="button"
          className={`run ${kind === "sfx" ? "sounds" : "shows"}`}
          style={{ left: x(r.at), top: r.row * HIGH, width: Math.max(6, x(r.to - r.at) - 2) }}
          data-tip={`${r.name}, from ${clock(r.at)}`}
          onClick={() => scrub(r.at)}
        >
          {r.name}
        </button>
      ))}
    </Row>
  );
}

function Seek({ length }: { length: number }) {
  const t = useScene((s) => Math.min(length - 1, Math.round(s.t ?? 0)));
  return (
    <>
      <span className="count-of">
        {clock(t)} of {clock(length)}
      </span>
      <input
        type="range"
        aria-label="The moment that's shown"
        aria-valuetext={clock(t)}
        min={0}
        max={length - 1}
        value={t}
        onChange={(e) => scrub(Number(e.target.value))}
      />
    </>
  );
}

/* Where the one that's picked in the picture stands when the scene starts. */
function Stands({ scene, objects, name }: { scene: Ref; objects: Placed[]; name: (object: string) => string }) {
  const picked = useScene((s) => s.picked);
  const start = useScene((s) => s.t === null);
  const one = objects.find((o) => o.key === picked?.key);
  if (!one || one.sound)
    return <span className="soft">{start ? "Drag things to where they start, or click a block to open it" : "Click a block to open what it plays"}</span>;
  const put = (at: [number, number]) => void tryOut(scene, one.key, { at }, true);
  return (
    <>
      <b className="what-is">
        <Icon of="object" size={17} />
        {name(one.object)} starts
      </b>
      <Num name="X" value={one.at[0]} set={(x) => put([x, one.at[1]])} />
      <Num name="Y" value={one.at[1]} set={(y) => put([one.at[0], y])} />
    </>
  );
}
