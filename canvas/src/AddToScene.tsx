/* What can be put in a scene, or in the step of it that's open: any state and asset of the project. */
import { useRef, useState } from "react";
import { isSound } from "./changing.ts";
import { addToStep, placeIn } from "./edits.ts";
import { Icon, Line } from "./kinds.tsx";
import { exactly, seenFrom } from "./player.ts";
import { useScene } from "./scene.ts";
import type { Doing } from "./ScenePanel.tsx";
import { actsOf, afterAt, calledIn, lasting, standsAt, stepsOf, VIEW } from "./scripting.ts";
import { OptionRow, useOptions, type Option } from "./Showing.tsx";
import { useCanvas } from "./store.ts";
import type { Placed, SaidAct, SaidPlaced } from "./types.ts";

type Group = { key: string; name: string; options: Option[]; add: (option: Option) => Promise<unknown> };

/* A character, or anything else that an object is itself, and not what comes on around it. */
const ITSELF = ["state", "sprite", "animation"];

export function AddToScene({ scene, doc, played }: Doing) {
  const open = useScene((s) => s.step);
  const [toStep, setToStep] = useState(open !== null);
  const step = toStep ? open : null;
  const [query, setQuery] = useState("");
  const list = useRef<HTMLDivElement>(null);
  const game = useCanvas((s) => s.game!);
  const options = useOptions();
  const part = step === null ? undefined : played.script?.parts?.[step];
  const comes = useScene((s) => {
    const after = afterAt(part, s.t);
    if (after === undefined) return "Comes on with the step";
    return typeof after === "string" ? `Comes on with ${after.split(".")[1]}, which is shown now` : `Comes on ${exactly(after)} into it, which is shown now`;
  });
  const seen = played.objects ?? [];
  /* Those that do things, before the weather and the backdrop. */
  const still = (one: Placed) => Number(/\/(backdrop|effect)$/.test(one.shows));

  const place = (o: Option) => {
    const [w] = doc.size;
    const others = doc.objects.filter((one) => one.at && !one.shows.includes("backdrop"));
    // It stands where the others do. An effect and a backdrop go in the middle by themselves.
    const at: SaidPlaced["at"] = ITSELF.includes(o.kind) && others.length ? [Math.round(w / 2), others.at(-1)!.at![1]] : undefined;
    return placeIn(scene.ref, { shows: o.ref, ...(at ? { at } : {}) }, o.kind === "backdrop");
  };
  /* After what it does in there already. */
  const act = (one: Placed) => (o: Option) => {
    const first = !actsOf(stepsOf(doc)[step!] ?? {}, one.key).length;
    const after = first ? afterAt(part, useScene.getState().t) : undefined;
    const does: SaidAct = { play: o.id, ...lasting(options.lasts(o.ref).ms), ...(after === undefined ? {} : { after }) };
    return addToStep(scene.ref, step!, one.key, does);
  };
  const bring = (o: Option) => {
    const [w, h] = doc.size;
    const { t } = useScene.getState();
    const after = afterAt(part, t);
    const [left, top] = seenFrom(played, null, t, null).zero; // in the middle of what's seen now, wherever the view is
    const at: [number, number] = [Math.round(w / 2) - left, (ITSELF.includes(o.kind) || o.kind === "ui" ? h : Math.round(h / 2)) - top];
    const sound = !!o.asset && isSound(o.asset);
    const what = {
      shows: o.ref,
      ...(sound || o.kind === "backdrop" ? {} : { at }),
      ...lasting(options.lasts(o.ref).ms),
      ...(after === undefined ? {} : { after }),
    };
    return addToStep(scene.ref, step!, null, what);
  };

  const look = () => {
    const [x, y] = standsAt(doc, VIEW, [0, 0], step!, Infinity);
    const first = !actsOf(stepsOf(doc)[step!] ?? {}, VIEW).length;
    const after = first ? afterAt(part, useScene.getState().t) : undefined;
    return addToStep(scene.ref, step!, VIEW, { to: [x + Math.round(doc.size[0] / 2), y], ms: 2000, ...(after === undefined ? {} : { after }) });
  };

  const groups: Group[] =
    step === null
      ? game.objects.map((o) => ({ key: o.id, name: o.name, options: options.of(o.id, () => true), add: place }))
      : [
          ...seen
            .filter((one) => !one.sound)
            .toSorted((a, b) => still(a) - still(b))
            .map((one) => ({
              ...{ key: `does ${one.key}`, name: `${calledIn(game, seen, one.key)} does this` },
              ...{ options: options.of(one.object, (a) => ITSELF.includes(a.type)), add: act(one) },
            })),
          ...game.objects.map((o) => ({
            ...{ key: o.id, name: `${o.name}, by itself`, add: bring },
            options: options.of(o.id, (a) => !ITSELF.includes(a.type) || !seen.some((one) => one.object === o.id), false),
          })),
        ];
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const found = groups
    .map((g) => ({ ...g, options: g.options.filter((o) => words.every((word) => `${g.name} ${o.name} ${o.kind} ${o.words}`.toLowerCase().includes(word))) }))
    .filter((g) => g.options.length);
  const go = (to: boolean) => {
    setToStep(to);
    list.current?.scrollTo(0, 0);
  };
  return (
    <>
      <header>
        <h2>Add to</h2>
        <button type="button" className="tool round" aria-label="Close" data-tip="Close" onClick={() => useScene.setState({ panel: null })}>
          <Line name="close" size={18} />
        </button>
        <div role="group" aria-label="Where it goes" className="to-where">
          <button type="button" className="where" aria-pressed={step === null} onClick={() => go(false)}>
            <Icon of="scene" size={20} />
            <span>
              <b>The scene</b>
              <small className="soft">There from its start</small>
            </span>
          </button>
          {open !== null && (
            <button type="button" className="where" aria-pressed={step !== null} onClick={() => go(true)}>
              <Line name="play" size={20} />
              <span>
                <b>Step {open + 1}</b>
                <small className="soft">{comes}</small>
              </span>
            </button>
          )}
        </div>
      </header>
      <div className="assets">
        <input
          type="search"
          aria-label="Find anything"
          placeholder="Find anything"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            list.current?.scrollTo(0, 0);
          }}
        />
        <div className="found" ref={list}>
          {step !== null && words.every((word) => "the view moves scroll camera".includes(word)) && (
            <button type="button" className="row on" onClick={() => void look()}>
              <span className="name">
                <span className="kind">
                  <Line name="view" size={16} />
                  Move the view
                </span>
                <small>What’s far away goes by more slowly, if it says so</small>
              </span>
            </button>
          )}
          {found.map((g) => (
            <div key={g.key} role="group" aria-label={g.name}>
              <h3>
                <Icon of="object" size={16} />
                {g.name}
              </h3>
              {g.options.map((o) => (
                <OptionRow key={o.ref} option={o} adds pick={() => void g.add(o)} />
              ))}
            </div>
          ))}
          {!found.length && (
            <p className="soft">{query ? `Nothing here matches “${query}”.` : "There's nothing to add yet. Add an object with something in it first."}</p>
          )}
        </div>
      </div>
      <footer>
        <span className="soft">
          {step === null
            ? "Not in the list? Add a state or an asset to its object first."
            : "A state only comes on when its object is in the scene, so add that to the scene first."}
        </span>
      </footer>
    </>
  );
}
