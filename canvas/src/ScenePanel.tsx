/* At the right of the editor for a scene: what there is to say of all of it, of one that's in it from the start, and of a step. */
import { Volume } from "./BalancePanel.tsx";
import { addHere, editScene, openFrom } from "./editor.ts";
import { changeSteps, copyName, newScene, putScene, sayScene, takeOut } from "./edits.ts";
import { Num, NumLater, Text } from "./Fields.tsx";
import { Icon, Line } from "./kinds.tsx";
import { isSound } from "./changing.ts";
import { Scrolls, Turned } from "./MotionParts.tsx";
import { Part, Top, Way } from "./Panel.tsx";
import { exactly, versionsOf } from "./player.ts";
import { tryOut, useScene } from "./scene.ts";
import { calledIn, changePlaced, copyStep, idOf, isPause, moveStep, placedAt, stepsOf, waitFor, withoutStep, withWorn } from "./scripting.ts";
import { SwapShown, useOptions } from "./Showing.tsx";
import { add, useCanvas } from "./store.ts";
import type { Asset, Placed, Played, Scene, SceneDoc } from "./types.ts";

export type Doing = { scene: Scene; doc: SceneDoc; played: Played };

export function ScenePanel({ scene, doc }: Doing) {
  const names = useCanvas((s) => s.game!.scenes.map((one) => one.name).join("\n"));
  const [w, h] = doc.size;
  const size = (size: [number, number]) => putScene(scene.ref, (doc) => ({ ...doc, size }), true);
  const repeat = (repeat?: boolean) => void putScene(scene.ref, (doc) => ({ ...doc, repeat }), true);
  const duplicate = async () => {
    const said = await newScene(copyName(scene.name, names.split("\n")), { description: scene.description, ...doc });
    if (!said.ok) return;
    add([said.ref]);
    editScene(said.ref);
  };
  return (
    <>
      <Top kind={<Icon of="scene" size={20} />} name="The scene">
        Pick anything in it to change that instead.
      </Top>
      <div className="parts">
        <Text name="Name" value={scene.name} set={(name) => sayScene(scene, { name })} wrong={(name) => (name ? "" : "It needs a name.")} />
        <Text
          name="What it shows"
          long
          value={scene.description}
          set={(description) => sayScene(scene, { description })}
          wrong={(text) => (text ? "" : "It needs a few words.")}
        />
        <Part title="Size, in pixels">
          <span className="inline">
            <NumLater name="" label="Width" min={1} value={w} set={(w) => size([w, h])} />
            <NumLater name="by" label="Height" min={1} value={h} set={(h) => size([w, h])} />
          </span>
        </Part>
        {doc.script && (
          <Part title="At its end">
            <div className="ways-of" role="group" aria-label="At its end">
              <Way icon="play" on={!!doc.repeat} set={() => repeat(true)}>
                Starts over
              </Way>
              <Way icon="pause" on={!doc.repeat} set={() => repeat()}>
                Stops there
              </Way>
            </div>
          </Part>
        )}
        <div className="acts">
          <button type="button" className="do" onClick={() => void duplicate()}>
            <Line name="copy" size={18} />
            Duplicate
          </button>
        </div>
      </div>
    </>
  );
}

// ---------------------------------------------------------------- one that's in it from the start

/* The overlays of an object that it can wear a version of. */
export const wornBy = (assets: Asset[], object: string) => assets.filter((a) => a.object === object && a.kind === "overlay" && !a.points && versionsOf(a) > 0);

export function PlacedPanel({ scene, doc, played, one }: Doing & { one: Placed }) {
  const game = useCanvas((s) => s.game!);
  const step = useScene((s) => s.step);
  const options = useOptions();
  const said = placedAt(doc, one.key);
  const asset = game.assets.find((a) => a.id === one.shows);
  if (!said) return null;
  const name = calledIn(game, played.objects ?? [], one.key);
  const object = game.objects.find((o) => o.id === one.object)?.name ?? name;
  const put = (what: Parameters<typeof changePlaced>[2]) => putScene(scene.ref, (doc) => changePlaced(doc, one.key, what), true);
  const at = (at: [number, number]) => void tryOut(scene.ref, one.key, { at }, true);
  const shows = `object:${one.object}#${one.state ?? asset?.name}`;
  const track = played.still?.find((t) => t.owner === one.key && !t.piece);
  const [w, h] = said.size ?? [track?.w ?? 0, track?.h ?? 0];
  const lead = one.state ? null : asset;
  return (
    <>
      <Top kind={<Icon of={(one.sound && asset?.type) || "object"} size={20} />} name={name}>
        {name === object ? "How it is when the scene starts" : `${object}, as it is when the scene starts`}
      </Top>
      <div className="parts">
        {step !== null && (
          <Part title={`In step ${step + 1}`}>
            <span>It does nothing new in this step.</span>
            <button type="button" className="do raised" onClick={addHere}>
              <Line name="plus" size={17} />
              Have it do something
            </button>
          </Part>
        )}
        <Part title={one.sound ? "Plays" : "Shows"}>
          <SwapShown options={options.of(one.object, (a) => isSound(a) === one.sound, !one.sound)} now={shows} pick={(o) => o && void put({ shows: o.ref })} />
        </Part>
        {one.sound ? (
          <Volume where="this scene" asset={one.shows} type={asset?.type ?? "sfx"} value={said.volume ?? 1} set={(volume) => void put({ volume })} />
        ) : (
          <>
            <Part title="Place">
              <span className="inline">
                <Num name="X" value={one.at[0]} set={(x) => at([x, one.at[1]])} />
                <Num name="Y" value={one.at[1]} set={(y) => at([one.at[0], y])} />
              </span>
              {step === null && <span className="soft">Or drag it in the picture.</span>}
            </Part>
            {lead?.type === "ui" && w > 0 && (
              <Part title="Size, in pixels">
                <span className="inline">
                  <NumLater name="" label="Width" min={1} value={w} set={(w) => put({ size: [w, h] })} />
                  <NumLater name="by" label="Height" min={1} value={h} set={(h) => put({ size: [w, h] })} />
                </span>
              </Part>
            )}
            <Part title="Look">
              <div className="ways-of">
                <button type="button" className="do" aria-pressed={!!said.flip} onClick={() => void put({ flip: said.flip ? null : true })}>
                  <Line name="mirror" size={17} />
                  Mirrored
                </button>
                <button
                  type="button"
                  className="do"
                  aria-pressed={!!said.repeats}
                  data-tip="Have the picture again and again to both sides, without end"
                  onClick={() => void put({ repeats: said.repeats ? null : true })}
                >
                  <Line name="repeats" size={17} />
                  Repeats sideways
                </button>
                <Turned turn={said.turn} put={(turn) => put({ turn })} />
              </div>
              {wornBy(game.assets, one.object).map((a) => (
                <Wears key={a.id} asset={a} on={said.wears?.[a.name] ?? 0} put={(n) => void put({ wears: withWorn(said.wears, a.name, n || null) })} />
              ))}
            </Part>
            <Scrolls scroll={said.scroll} put={(scroll) => put({ scroll })} />
          </>
        )}
        <div className="acts">
          <button type="button" className="do" onClick={() => openFrom(scene.ref, one.object, one.state ? shows : undefined)}>
            <Icon of="object" size={18} />
            Open in the object’s editor
          </button>
          <button
            type="button"
            className="do harms"
            data-tip={`The object itself stays${doc.script?.some((s) => idOf(said) in s) ? ", but what it does in the steps goes too" : ""}`}
            onClick={() => void takeOut(scene.ref, one.key)}
          >
            <Line name="trash" size={18} />
            Remove from the scene
          </button>
        </div>
      </div>
    </>
  );
}

type WearsProps = { asset: Asset; on: number | undefined; before?: boolean; put: (n: number | null) => void };

/* Which version of an overlay is on it. With `before`, it can also stay as it was. */
export function Wears({ asset, on, before, put }: WearsProps) {
  return (
    <div role="group" aria-label={`${asset.name} that it wears`} className="wears-one">
      <span className="kind">
        <Icon of={asset.type} size={16} />
        {asset.name}
      </span>
      <div className="ways-of">
        {before && (
          <button type="button" className="do" aria-pressed={on === undefined} onClick={() => on !== undefined && put(null)}>
            As before
          </button>
        )}
        {Array.from({ length: versionsOf(asset) + 1 }, (_, n) => (
          <button key={n} type="button" className="do" aria-pressed={on === n} onClick={() => on !== n && put(n)}>
            {n || "None"}
          </button>
        ))}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- a step

export function StepPanel({ scene, doc, played, step: n }: Doing & { step: number }) {
  const game = useCanvas((s) => s.game!);
  const steps = stepsOf(doc);
  const [said, part] = [steps[n], played.script?.parts?.[n]];
  const go = (how: (doc: SceneDoc) => SceneDoc, open: number | null) => void changeSteps(scene.ref, how, open);
  const over = [...(part?.acts ?? [])].sort((a, b) => b.at + b.ms - a.at - a.ms)[0];
  const why = () => {
    if (isPause(said)) return "It’s a pause, so it takes as long as you say.";
    if (over && part && over.at + over.ms >= part.ends - 1)
      return `Once everyone in it is done. The last one is ${calledIn(game, played.objects ?? [], over.who)}.`;
    if (said.wait) return "Everything in it is done before that, so it waits.";
    return "Once what’s added in it is over.";
  };
  return (
    <>
      <Top kind={<Line name={isPause(said) ? "wait" : "play"} size={20} />} name={`Step ${n + 1}`}>
        Everything in a step starts together, unless it waits for something.
      </Top>
      <div className="parts">
        <Part title={part ? `Starts at ${exactly(part.at)}` : "Starts"}>
          <span>{n ? `Once step ${n} has ended.` : "With the scene."}</span>
        </Part>
        <Part title={part ? `Ends at ${exactly(part.ends)}` : "Ends"}>
          <span>{why()}</span>
          <NumLater
            name="Lasts at least"
            unit="ms"
            step={100}
            min={isPause(said) ? 1 : 0}
            value={said.wait ?? 0}
            set={(ms) => putScene(scene.ref, (doc) => waitFor(doc, n, ms), true)}
          />
        </Part>
        <div className="acts">
          {n > 0 && (
            <button type="button" className="do" onClick={() => go((doc) => moveStep(doc, n, n - 1), n - 1)}>
              <Line name="earlier" size={18} />
              Move it earlier
            </button>
          )}
          {n < steps.length - 1 && (
            <button type="button" className="do" onClick={() => go((doc) => moveStep(doc, n, n + 1), n + 1)}>
              <Line name="later" size={18} />
              Move it later
            </button>
          )}
          <button type="button" className="do" onClick={() => go((doc) => copyStep(doc, n), n + 1)}>
            <Line name="copy" size={18} />
            Duplicate
          </button>
          <button type="button" className="do harms" onClick={() => go((doc) => withoutStep(doc, n), null)}>
            <Line name="trash" size={18} />
            Delete step
          </button>
        </div>
      </div>
    </>
  );
}

/* For what can't be told apart as its file is now. */
export function OddPanel({ scene, played }: { scene: Scene; played: Played }) {
  return (
    <>
      <Top kind={<Icon of="scene" size={20} />} name={scene.name}>
        Something in its file isn’t right, so it can only be looked at here.
      </Top>
      <div className="parts">
        <Part title="What’s wrong">
          {played.wrong.map((w) => (
            <span key={w}>{w}</span>
          ))}
        </Part>
        <span className="soft">Ask your agent to put it right.</span>
      </div>
    </>
  );
}
