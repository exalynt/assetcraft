/* A scene in the editor: what's in it, its steps, and what happens in all of them or in the one that's open. Beside it is all that can be changed of what's picked. */
import { useEffect, type CSSProperties, type ReactNode } from "react";
import { ActPanel, AddedPanel } from "./ActPanel.tsx";
import { AddToScene } from "./AddToScene.tsx";
import { useShown } from "./AssetList.tsx";
import { BalanceButton, BalancePanel } from "./BalancePanel.tsx";
import { chooseAct, choosePlaced, openStep, toStart } from "./editor.ts";
import { changeSteps, putScene } from "./edits.ts";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { blocksOf, runsOf, type Block, type Run } from "./lanes.ts";
import { Look } from "./Look.tsx";
import { soundsIn } from "./loud.ts";
import { Moved } from "./Moved.tsx";
import { Changed } from "./Name.tsx";
import { FrameButtons, HearButton, Modes, PlayButton } from "./Player.tsx";
import { changeFrom, clock } from "./player.ts";
import { scrub, seek, stop, usePlayed, useScene } from "./scene.ts";
import { OddPanel, PlacedPanel, ScenePanel, StepPanel, type Doing } from "./ScenePanel.tsx";
import { calledIn, isPause, movePlaced, stepsOf, whatBrings, whatDoes, withStep, type Spot } from "./scripting.ts";
import { Split, useUnder } from "./Split.tsx";
import { StepLines } from "./StepLines.tsx";
import { useCanvas } from "./store.ts";
import { NAMES, Row, Rule, Timeline } from "./Timeline.tsx";
import type { AssetType, Played, Scene, Script } from "./types.ts";
import { Viewer } from "./Viewer.tsx";

const SECOND = 112; // screen pixels
const HIGH = 25; // each row of what comes on

export function SceneEditor({ scene }: { scene: Scene }) {
  const played = usePlayed(scene.ref);
  const doc = scene.doc ?? null;
  const said = useScene((s) => s.step);
  const step = doc && said !== null && stepsOf(doc)[said] ? said : null;
  // It was deleted since, or Undo took it away.
  const gone = said !== null && step === null;
  useEffect(() => {
    if (gone) toStart();
  }, [gone]);
  const game = useCanvas((s) => s.game!);
  const soon = useScene((s) => (s.soon?.ref === scene.ref ? s.soon.doc : null));
  if (!played) return null;
  const doing = doc && { scene, doc, played };
  return (
    <div className="desk">
      <Cast scene={scene} played={played} can={!!doc} />
      <div className="work">
        <Viewer id={scene.ref} name={scene.name} played={played} />
        {played.wrong.length > 0 && <p className="cannot">{played.wrong.join(". ")}</p>}
        {(played.script || doing) && <Split />}
        {played.script && <Deck scene={scene} script={played.script} step={step} balances={!!doc && soundsIn(game, scene, played).length > 0} />}
        {doing && stepsOf(doing.doc).length > 0 && <Steps {...doing} open={step} />}
        {doing && step !== null ? (
          <StepLines key={step} {...doing} step={step} />
        ) : played.script ? (
          <Lanes doing={doing} played={played} script={played.script} />
        ) : (
          doing && !stepsOf(doing.doc).length && <NoScript doing={doing} />
        )}
      </div>
      <aside aria-label="What's picked" className="panel">
        {doing ? <Picked {...doing} doc={soon ?? doing.doc} step={step} /> : <OddPanel scene={scene} played={played} />}
      </aside>
    </div>
  );
}

const addStep = (scene: Scene, at: number) => void changeSteps(scene.ref, (doc) => withStep(doc, at), at);

function NoScript({ doing: { scene, played } }: { doing: Doing }) {
  const any = !!played.objects?.length;
  return (
    <div className="no-steps under" style={useUnder()}>
      <p>{any ? "Nothing happens in it yet." : "There’s nothing in it yet."}</p>
      <p className="soft">
        {any
          ? "Everything stands where it starts, and goes on by itself. In a step, they can do something: go somewhere, play a state, or have a sound or an effect come on."
          : "Add what’s there from its start, from any object of the project."}
      </p>
      <button type="button" className="do yes" onClick={() => (any ? addStep(scene, 0) : toStart({ panel: "add" }))}>
        <Line name="plus" size={17} />
        {any ? "Add step" : "Add to the scene"}
      </button>
    </div>
  );
}

/* What the panel at the right is for: what's picked, or else the step that's open, or all of the scene. */
function Picked({ step, ...doing }: Doing & { step: number | null }) {
  const panel = useScene((s) => s.panel);
  const act = useScene((s) => s.act);
  const key = useScene((s) => s.picked?.key);
  const game = useCanvas((s) => s.game!);
  if (panel === "balance") return <BalancePanel key={doing.scene.ref} groups={soundsIn(game, doing.scene, doing.played)} of={doing.scene.ref} />;
  if (panel === "whole") return <ScenePanel {...doing} />;
  if (panel === "add") return <AddToScene key={step} {...doing} />;
  if (act && step !== null) {
    const Panel = act.who === null ? AddedPanel : ActPanel;
    return <Panel key={`${step} ${act.who} ${act.n}`} {...doing} step={step} act={act} />;
  }
  const one = doing.played.objects?.find((o) => o.key === key);
  if (one) return <PlacedPanel key={one.key} {...doing} one={one} />;
  return step === null ? <ScenePanel {...doing} /> : <StepPanel key={step} {...doing} step={step} />;
}

// ---------------------------------------------------------------- what's in it

/* The front one first, as in any list of layers. They're dragged into another order. */
function Cast({ scene, played, can }: { scene: Scene; played: Played; can: boolean }) {
  const things = useCanvas((s) => s.things);
  const game = useCanvas((s) => s.game!);
  const shown = useShown();
  const picked = useScene((s) => s.picked?.key);
  const panel = useScene((s) => s.panel);
  const objects = played.objects ?? [];
  const last = objects.length - 1;
  return (
    <nav aria-label="What's in it" className="shelf">
      <div className="over-list">
        <h3>In this scene</h3>
        {can && (
          <button type="button" className="do link" aria-pressed={panel === "add"} onClick={() => toStart({ panel: "add" })}>
            <Line name="plus" size={17} />
            Add
          </button>
        )}
      </div>
      {objects.toReversed().map((o, n) => {
        const ref = o.state ? `object:${o.object}#${o.state}` : null;
        // A sound is there by itself, and not as its object.
        const heard = o.sound ? game.assets.find((a) => a.id === o.shows) : undefined;
        const thing = heard ? shown(heard) : things.find((e) => e.id === (ref ?? `object:${o.object}`));
        const name = calledIn(game, objects, o.key);
        const move = (to: number) => putScene(scene.ref, (doc) => movePlaced(doc, o.key, last - to));
        return (
          <Moved key={o.key} n={n} count={can ? objects.length : 1} name={name} to={move}>
            <button type="button" className="row on" aria-pressed={picked === o.key} onClick={() => choosePlaced(o)}>
              <span className="pic">{thing && <Look thing={thing} size={42} live={false} />}</span>
              <span className="name">
                <span className="kind">
                  <Icon of={heard?.type ?? "object"} size={15} />
                  {name}
                </span>
                <small>{o.state?.replaceAll("-", " ") ?? o.shows.split("/")[1]}</small>
              </span>
              <Changed of={thing} />
            </button>
          </Moved>
        );
      })}
      {last > 0 && <p className="soft">The higher one is, the more in front.</p>}
    </nav>
  );
}

// ---------------------------------------------------------------- playing it, and its steps

/* `balances` is whether there are any sounds in it to have a balance of. */
type DeckProps = { scene: Scene; script: Script; step: number | null; balances: boolean };

function Deck({ scene, script, step, balances }: DeckProps) {
  const stood = useCanvas((s) => s.things.find((e) => e.id === scene.ref));
  const part = step === null ? undefined : script.parts?.[step];
  return (
    <div className="deck">
      <button
        type="button"
        className="tool square"
        aria-label="Back to the start"
        data-tip={part ? "Back to the start of the step" : "Back to the start, where things can be moved"}
        onClick={() => (part ? scrub(part.at) : stop())}
      >
        <Line name="stop" />
      </button>
      <FrameButtons go={(t, by) => changeFrom(script.tracks, t, by, script.length)} back="Previous change" on="Next change">
        <PlayButton />
      </FrameButtons>
      <Seek length={script.length} />
      {script.sounds.length > 0 && <HearButton />}
      {balances && <BalanceButton />}
      {stood && <Modes thing={stood} />}
    </div>
  );
}

function Steps({ scene, doc, played, open }: Doing & { open: number | null }) {
  const steps = stepsOf(doc);
  const parts = played.script?.parts ?? [];
  const now = useScene((s) => (s.t === null ? -1 : parts.findLastIndex((part) => part.at <= s.t!)));
  return (
    <div role="group" aria-label="Its steps" className="its-steps">
      <button type="button" className="do" aria-pressed={open === null} onClick={() => toStart()}>
        <Icon of="scene" size={16} />
        All of it
      </button>
      <div className="chips">
        {steps.map((step, n) => {
          const [part, pause] = [parts[n], isPause(step)];
          const long = part ? clock(part.ends - part.at) : "";
          return (
            <button
              key={n}
              type="button"
              className={`chip${now === n ? " now-on" : ""}`}
              aria-pressed={open === n}
              aria-label={`Step ${n + 1}${pause ? ", a pause" : ""}${long && `, ${long}`}`}
              onClick={() => openStep(n)}
            >
              <b>
                {n + 1}
                {pause && <Line name="wait" size={14} />}
              </b>
              <small>{long}</small>
            </button>
          );
        })}
      </div>
      <button
        type="button"
        className="do raised"
        data-tip={open === null ? "Add a step at the end" : `Add a step after step ${open + 1}`}
        onClick={() => addStep(scene, open === null ? steps.length : open + 1)}
      >
        <Line name="plus" size={17} />
        Add step
      </button>
    </div>
  );
}

// ---------------------------------------------------------------- all of it, by its seconds

const STANDS = ["sprite", "animation", "ui"];

function Lanes({ doing, played, script }: { doing: Doing | null; played: Played; script: Script }) {
  const game = useCanvas((s) => s.game!);
  const things = useCanvas((s) => s.things);
  const { length, tracks, sounds, parts = [] } = script;
  const of = new Map(game.assets.map((a) => [a.id, a]));
  const typeOf = (id: string) => of.get(id)?.type ?? "";
  const objects = played.objects ?? [];
  const doingIn = (block: Block) => block.state?.replaceAll("-", " ") ?? block.asset.split("/")[1];
  // A backdrop or the weather is there all the time, and does nothing.
  const who = objects.filter((o) => STANDS.includes(typeOf(o.shows)));
  const effects = runsOf(tracks.filter((t) => typeOf(t.asset) === "effect" && of.get(t.asset)?.kind !== "overlay"), length); // prettier-ignore
  const heard = runsOf(sounds, length);
  const x = (ms: number) => (ms / 1000) * SECOND;
  /* The step that it's in, with it picked there. */
  const go = (found: { step: number; act: Spot | null } | null, t: number) => {
    if (!doing || !found) return scrub(t);
    if (found.act) chooseAct(found.step, found.act);
    else openStep(found.step, t);
  };
  const opens = (found: { step: number } | null) => (doing && found ? `. Open step ${found.step + 1}` : "");
  const broughtBy = ({ asset, at }: Run) => {
    const { object, name } = of.get(asset) ?? { object: "", name: "" };
    return doing && whatBrings(doing.doc, parts, `object:${object}#${name}`, at);
  };
  const run = { x, typeOf: (r: Run) => of.get(r.asset)?.type, go: (r: Run) => go(broughtBy(r), r.at), opens: (r: Run) => opens(broughtBy(r)) };
  return (
    <Timeline label="What happens in it" long={() => x(length) + 24} at={(t) => x(t)}>
      {() => (
        <>
          {parts.slice(1).map((part, n) => (
            <i key={n} aria-hidden="true" className="new-step" style={{ left: NAMES + x(part.at) }} />
          ))}
          <Row high={26} first>
            <Rule to={(wide) => (wide / SECOND) * 1000} />
            {Array.from({ length: Math.ceil(length / 1000) }, (_, n) => (
              <button key={n} type="button" className="mark-at" style={{ left: x(n * 1000) }} onClick={() => seek(n * 1000)}>
                {n} s
              </button>
            ))}
          </Row>
          {who.map((o) => (
            <Row key={o.key} name={calledIn(game, objects, o.key)} kind="object" of={things.find((e) => e.id === `object:${o.object}`)} high={50}>
              {blocksOf(tracks, o.key, length, (t) => STANDS.includes(typeOf(t.asset)) && of.get(t.asset)?.kind !== "overlay").map((block) => (
                <Does
                  key={block.at}
                  {...{ block, name: doingIn(block), opens: opens(whatDoes(parts, o.key, block.at)), left: x(block.at), width: x(block.to - block.at) - 3 }}
                  shows={block.state ? `object:${o.object}#${block.state}` : null}
                  go={() => go(whatDoes(parts, o.key, block.at), block.at)}
                />
              ))}
            </Row>
          ))}
          <Runs name="Effects" kind="effect" runs={effects} {...run} />
          <Runs name="Sounds" kind="sfx" runs={heard} {...run} />
        </>
      )}
    </Timeline>
  );
}

type DoesProps = { block: Block; shows: string | null; name: string; opens: string; left: number; width: number; go: () => void };

function Does({ block, shows, name, opens, left, width, go }: DoesProps) {
  const now = useScene((s) => (s.t ?? 0) >= block.at && (s.t ?? 0) < block.to);
  const thing = useCanvas((s) => s.things.find((e) => e.id === shows) ?? s.entries.find((e) => e.item.file === block.file));
  return (
    <button
      type="button"
      className={`does${now ? " now-on" : ""}`}
      style={{ left, width: Math.max(8, width) }}
      aria-label={`${name}, from ${clock(block.at)}${opens}`}
      data-tip={name + opens}
      onClick={go}
    >
      {thing && width > 52 && (
        <span className="pic">
          <Look thing={thing} size={38} live={false} />
        </span>
      )}
      {width > 100 && <span className="name">{name}</span>}
    </button>
  );
}

type RunsProps = {
  name: string;
  kind: "effect" | "sfx";
  runs: Run[];
  typeOf: (run: Run) => AssetType | undefined;
  x: (ms: number) => number;
  go: (run: Run) => void;
  opens: (run: Run) => string;
};

/* Music, voice lines and sound effects are all sounds, so each has the color and the icon of its type. */
function Runs({ name, kind, runs, typeOf, x, go, opens }: RunsProps): ReactNode {
  if (!runs.length) return null;
  const rows = Math.max(...runs.map((r) => r.row)) + 1;
  const wide = (r: Run) => Math.max(6, x(r.to - r.at) - 2);
  return (
    <Row name={name} kind={kind} high={rows * HIGH + 4}>
      {runs.map((r) => (
        <button
          key={`${r.asset} ${r.at}`}
          type="button"
          className={`run ${kind === "sfx" ? "sounds" : "shows"}`}
          style={{ "--color": KINDS[typeOf(r) ?? kind].color, left: x(r.at), top: r.row * HIGH, width: wide(r) } as CSSProperties}
          aria-label={`${r.name}, from ${clock(r.at)}${opens(r)}`}
          data-tip={`${r.name}, from ${clock(r.at)}${opens(r)}`}
          onClick={() => go(r)}
        >
          {kind === "sfx" && wide(r) > 60 && <Icon of={typeOf(r) ?? kind} size={14} />}
          {wide(r) > 34 && <span className="name">{r.name}</span>}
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
        onChange={(e) => seek(Number(e.target.value))}
      />
    </>
  );
}
