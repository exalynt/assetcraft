/* The step of a scene that's open in the editor: a line for each that does something in it, and for what comes on by itself, by its time. */
import type { CSSProperties, KeyboardEvent } from "react";
import { useShown } from "./AssetList.tsx";
import { SOUNDS } from "./changing.ts";
import { addHere, chooseAct } from "./editor.ts";
import { removeAct, setAct } from "./edits.ts";
import { Wave } from "./Frames.tsx";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { later } from "./lanes.ts";
import type { Kind } from "./layout.ts";
import { exactly } from "./player.ts";
import type { Doing } from "./ScenePanel.tsx";
import { seek, useScene } from "./scene.ts";
import { actsOf, addsOf, calledIn, stepsOf, VIEW, whoIn, type Spot } from "./scripting.ts";
import { loudOf, useCanvas } from "./store.ts";
import { NAMES, Row, Rule, Timeline, useGathered, useSeen, useSlide } from "./Timeline.tsx";
import type { AssetType, Entry, SaidAct, SaidAdded, StepPlayed } from "./types.ts";

const FINE = 10; // ms that something is moved by
const NONE = 500; // ms that something is shown for when it can't be told how long it is

export function StepLines({ scene, doc, played, step }: Doing & { step: number }) {
  const game = useCanvas((s) => s.game!);
  const panel = useScene((s) => s.panel);
  const shown = useShown();
  useCanvas((s) => s.loud); // how high the waveforms are goes by it
  const said = stepsOf(doc)[step];
  // Each has the same place among the others in every step, however the script lists them.
  const placed = (who: string) => (played.objects ?? []).findIndex((o) => o.key === who);
  const everyone = whoIn(said).toSorted((a, b) => placed(a) - placed(b));
  const part: StepPlayed = played.script?.parts?.[step] ?? { at: 0, ends: NONE, acts: [], adds: [] };
  const lasts = part.ends - part.at;
  const span = Math.max(300, lasts * 1.12);
  const flags = part.acts.flatMap((a) => Object.entries(a.cues).flatMap(([cue, ms]) => (ms < a.ms ? [{ who: a.who, cue, at: a.at + ms }] : [])));
  const each = [100, 200, 500, 1000, 2000, 5000, 10000].find((ms) => span / ms <= 12) ?? 20000;
  const marks = Array.from({ length: Math.ceil(lasts / each) }, (_, n) => n * each).filter((ms) => ms < lasts - each * 0.6);
  return (
    <Timeline label={`What happens in step ${step + 1}`} long={(room) => room} at={(t, long) => (Math.min(span, Math.max(0, t - part.at)) * long) / span}>
      {(room) => {
        const wide = room / span;
        const line = { scene: scene.ref, step, wide, span };
        return (
          <>
            <i aria-hidden="true" className="ends" style={{ left: NAMES + lasts * wide }} />
            <Row high={26} first head={<Only step={step} />}>
              <Rule to={(x) => part.at + Math.min(lasts - 1, x / wide)} />
              {marks.map((ms) => (
                <button key={ms} type="button" className="mark-at" style={{ left: ms * wide }} onClick={() => seek(part.at + ms)}>
                  {ms / 1000} s
                </button>
              ))}
              <span className="ends-at" style={{ left: lasts * wide + 6 }}>
                ends
              </span>
            </Row>
            {flags.length > 0 && (
              <Row high={24}>
                {flags.map((f) => (
                  <button
                    key={`${f.who} ${f.cue} ${f.at}`}
                    type="button"
                    className="flag still"
                    style={{ left: (f.at - part.at) * wide }}
                    data-tip={`${calledIn(game, played.objects ?? [], f.who)}’s ${f.cue}, at ${exactly(f.at)}`}
                    onClick={() => seek(f.at)}
                  >
                    <Line name="flag" size={14} />
                    {f.cue}
                  </button>
                ))}
              </Row>
            )}
            {everyone.map((who) => (
              <Row key={who} name={calledIn(game, played.objects ?? [], who)} kind={who === VIEW ? "scene" : "object"} high={42}>
                {actsOf(said, who).map((act, n) => {
                  const mine = part.acts.filter((a) => a.who === who);
                  const [now, before] = [mine.find((a) => a.n === n), mine.find((a) => a.n === n - 1)];
                  const object = played.objects?.find((o) => o.key === who)?.object ?? who;
                  const state = game.states.some((s) => s.ref === `object:${object}#${act.play}`);
                  const kind = state ? "state" : (game.assets.find((a) => a.object === object && a.name === act.play)?.type ?? null);
                  const least = before ? before.at + before.ms - part.at : 0;
                  return (
                    <Bar
                      key={n}
                      {...line}
                      {...{ spot: { who, n }, said: act, name: toldOf(act), kind, least }}
                      from={(now?.at ?? part.at) - part.at}
                      ms={now?.ms ?? NONE}
                    />
                  );
                })}
              </Row>
            ))}
            {addsOf(said).map((added, n) => {
              const [object, name] = added.shows.replace("object:", "").split("#");
              const asset = game.assets.find((a) => a.object === object && a.name === name);
              const type = asset?.type ?? "effect";
              const entry = asset && shown(asset);
              const now = part.adds[n];
              return (
                <Row key={n} name={name ?? object} kind={type} high={42}>
                  <Bar
                    {...line}
                    {...{
                      spot: { who: null, n },
                      said: added,
                      name: added.follows ? `on ${added.follows.replaceAll("-", " ")}` : (name ?? object),
                      kind: type,
                      sound: entry?.item.sound && { entry, volume: (added.volume ?? 1) * loudOf(asset!.id) },
                    }}
                    {...{ least: 0, from: (now?.at ?? part.at) - part.at, ms: now ? now.ms : NONE }}
                  />
                </Row>
              );
            })}
            {!everyone.length && !addsOf(said).length && <p className="soft pause-says">Nothing happens in it yet, so it’s a pause.</p>}
            <button type="button" className="do raised add-to" aria-pressed={panel === "add"} onClick={addHere}>
              <Line name="plus" size={17} />
              Add to step {step + 1}
            </button>
          </>
        );
      }}
    </Timeline>
  );
}

/* Whether it plays over and over by itself, or goes on with the next one. */
function Only({ step }: { step: number }) {
  const only = useScene((s) => s.only);
  return (
    <button
      type="button"
      role="switch"
      className="do link only"
      aria-checked={only}
      data-tip={only ? "It plays this step over and over. Play all of it instead" : "Play this step over and over"}
      onClick={() => useScene.setState({ only: !only })}
    >
      <span className="box">{only && <Line name="check" size={13} />}</span>
      Play only step {step + 1}
    </button>
  );
}

/* What it does, in a few words. */
export function toldOf(act: SaidAct): string {
  const does = act.play?.replaceAll("-", " ");
  const place = act.to ? `goes to ${act.to.join(", ")}` : act.at ? `is at ${act.at.join(", ")}` : "";
  const flips = !does && act.flip !== undefined ? (act.flip ? "is mirrored" : "isn’t mirrored") : "";
  const turns = act.turn === undefined ? "" : `turns to ${act.turn}°`;
  const wears = !does && act.wears ? `wears ${Object.keys(act.wears).join(", ")}` : "";
  return [does, place, flips, turns, wears].filter(Boolean).join(", ");
}

type BarProps = {
  scene: string;
  step: number;
  spot: Spot;
  said: SaidAct | SaidAdded;
  name: string;
  kind: Kind | null;
  /* The waveform of one that's heard, as high as it's loud. */
  sound?: { entry: Entry; volume: number };
  from: number;
  ms: number | null;
  least: number;
  wide: number;
  span: number;
};

/* One thing in it, which is dragged to when it comes on. `from` and `least`, which it can't come before, are in ms from the step's start. */
function Bar({ scene, step, spot, said, name, kind, sound, from, ms, least, wide, span }: BarProps) {
  const on = useScene((s) => s.act?.who === spot.who && s.act.n === spot.n);
  /* It waits for the same as before, so it still goes along with that. */
  const held = (by: number) => Math.max(least - from, by * FINE);
  const move = (by: number) => {
    const off = Math.round(held(by));
    return off ? setAct(scene, step, spot, { after: later(said.after, off) || null }) : Promise.resolve();
  };
  const pick = () => chooseAct(step, spot);
  const slide = useSlide(wide * FINE, move, pick, true);
  const keyed = useGathered(move);
  const ref = useSeen(on);
  const left = (from + held(slide.by + keyed.by)) * wide;
  const width = Math.max(26, Math.min(ms ?? Infinity, span - from) * wide - 2);
  const isHeard = !!kind && SOUNDS.includes(kind);
  const loud = { "--color": isHeard ? KINDS[kind as AssetType].color : undefined, "--loud": Math.max(0.15, sound?.volume ?? 1) } as CSSProperties;
  const paint = kind === "effect" ? "shows" : isHeard ? "sounds" : "acts-as";
  const key = (e: KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") pick();
    else if (e.key === "Delete" || e.key === "Backspace") void removeAct(scene, step, spot);
    else if (e.key === "ArrowLeft" || e.key === "ArrowRight") keyed.add((e.key === "ArrowLeft" ? -1 : 1) * (e.shiftKey ? 10 : 1));
    else return;
    e.preventDefault();
    e.stopPropagation();
  };
  return (
    <>
      <button
        ref={ref}
        type="button"
        className={`block ${paint}`}
        style={{ left, width, ...loud }}
        aria-pressed={on}
        aria-label={`${name}, from ${exactly(from)} into the step. Move it with the arrow keys`}
        data-tip={name}
        onKeyDown={key}
        {...slide.grab}
      >
        {sound ? <Wave entry={sound.entry} /> : kind && <Icon of={kind} size={16} />}
        {!sound && width > 60 && <span className="name">{name}</span>}
      </button>
      {said.ms !== undefined && ms !== null && !slide.by && !keyed.by && from + ms <= span && (
        <End {...{ scene, step, spot, name, ms, wide }} left={left + width} />
      )}
    </>
  );
}

type EndProps = Pick<BarProps, "scene" | "step" | "spot" | "name" | "wide"> & { ms: number; left: number };

/* Where one ends whose doc says how long it takes. */
function End({ scene, step, spot, name, ms, wide, left }: EndProps) {
  const off = (by: number) => Math.max(FINE - ms, by * FINE);
  const move = (by: number) => (off(by) ? setAct(scene, step, spot, { ms: Math.round(ms + off(by)) }) : Promise.resolve());
  const slide = useSlide(wide * FINE, move, () => chooseAct(step, spot), true);
  const keyed = useGathered(move);
  const key = (e: KeyboardEvent) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    keyed.add((e.key === "ArrowLeft" ? -1 : 1) * (e.shiftKey ? 10 : 1));
    e.preventDefault();
    e.stopPropagation();
  };
  return (
    <button
      type="button"
      className="end-of"
      style={{ left: left - 10 + off(slide.by + keyed.by) * wide }}
      aria-label={`Where ${name} ends. Move it with the arrow keys`}
      data-tip="Drag it to change how long it takes"
      onKeyDown={key}
      {...slide.grab}
    />
  );
}
