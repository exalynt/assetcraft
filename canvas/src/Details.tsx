import { useEffect, useMemo, useState } from "react";
import { Crop } from "./Crop.tsx";
import { Thumb } from "./Frames.tsx";
import { turn, useGuides } from "./guides.ts";
import { Listen } from "./HearIt.tsx";
import { Icon, Line, oneOf } from "./kinds.tsx";
import { idAt, isEntry, isScene, isSet, isState, isWhole, kindOf, nameOf, versionName } from "./layout.ts";
import { percent, playsIn } from "./loud.ts";
import { trackOf } from "./player.ts";
import { ObjectDetails } from "./ObjectDetails.tsx";
import { pick, useChosen, useScene } from "./scene.ts";
import { SceneDetails } from "./SceneDetails.tsx";
import { StateDetails } from "./StateDetails.tsx";
import { goTo, loudOf, set, useCanvas } from "./store.ts";
import type { Asset, Entry, Thing } from "./types.ts";

const time = (s: number) => (s >= 10 ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}` : `${s} s`);

function sizeOf({ item }: Entry) {
  if (item.sound) return time(item.sound.seconds);
  const p = item.picture!;
  return `${p.w}×${p.h}${p.steps.length ? `, ${p.steps.length} frames` : ""}`;
}

/* What's selected, over the right side of the canvas: one thing in full, what a scene is made of, or the colors that a few of them have. Minimized, it's only the name, whatever is selected next. */
export function Details() {
  const selected = useCanvas((s) => s.selected);
  const all = useCanvas((s) => s.things);
  const scene = useChosen();
  const ids = new Set(selected.map(idAt));
  const picked = all.filter((e) => ids.has(e.id));
  const [one] = picked;
  const dragging = useCanvas((s) => s.dragging);
  const open = useGuides((s) => s.details);
  if (!picked.length) return null;
  return (
    <section aria-label="Selected" className={`details${scene || isWhole(one) ? " inside" : ""}${dragging ? " away" : ""}${open ? "" : " minimized"}`}>
      <Top picked={picked} open={open} />
      {!open ? null : picked.length > 1 ? (
        <Few picked={picked} />
      ) : isEntry(one) ? (
        <One entry={one} />
      ) : isWhole(one) ? (
        <ObjectDetails whole={one} />
      ) : isState(one.scene) ? (
        <StateDetails key={one.id} state={one.scene} />
      ) : (
        <SceneDetails key={one.id} scene={one.scene} />
      )}
    </section>
  );
}

/* What kind of thing it is, with the way back from an object to the scene that it was picked in. While it's minimized, it's the name instead. */
function Top({ picked, open }: { picked: Thing[]; open: boolean }) {
  const one = picked.length === 1 ? picked[0] : null;
  const game = useCanvas((s) => s.game!);
  const inScene = useScene((s) => s.picked);
  const from = one && isScene(one) && !isState(one.scene) && inScene ? one.scene : null;
  const object = from && game.objects.find((o) => o.id === inScene!.object);
  const kind = object ? (isSet(game, object) ? "set" : "object") : one && kindOf(one);
  const name = from ? (object?.name ?? inScene!.object) : one ? nameOf(one) : `${picked.length} selected`;
  return (
    <header>
      {open && from && (
        <button type="button" className="tool round" aria-label={`Back to ${from.name}`} data-tip={`Back to ${from.name}`} onClick={() => pick(null)}>
          <Line name="back" size={18} />
        </button>
      )}
      {kind && <Icon of={kind} size={18} />}
      {open ? (
        <span>
          {kind && oneOf(kind)}
          {from ? ` in ${from.name}` : one && isEntry(one) ? ` of ${one.object.name}` : ""}
        </span>
      ) : (
        <strong className="name">{name}</strong>
      )}
      <button
        type="button"
        className="tool round folds"
        aria-label={open ? "Minimize" : "Maximize"}
        data-tip={open ? "Minimize" : "Maximize"}
        onClick={() => turn("details")}
      >
        <Line name={open ? "minus" : "down"} size={18} />
      </button>
      <button type="button" className="tool round" aria-label="Close" data-tip="Close" onClick={() => set({ selected: [] })}>
        <Line name="close" size={18} />
      </button>
    </header>
  );
}

function One({ entry }: { entry: Entry }) {
  const { item, asset, object } = entry;
  const entries = useCanvas((s) => s.entries);
  const versions = entries.filter((e) => e.asset === asset);
  const loud = useCanvas(() => loudOf(asset.id));
  const n = item.colors.length;
  const fits = n - item.off.length;
  return (
    <>
      <span className={`status${item.draft ? " draft" : ""}`}>{item.draft ? "Draft" : "Published"}</span>
      <h2>{nameOf(entry)}</h2>
      <p className="facts">
        {sizeOf(entry)}
        {item.sound && `, ${percent(loud)} in the sound balance`}
      </p>
      <p className="soft">{standing(entry, versions)}</p>
      {item.sound && <Listen entry={entry} name={item.name} />}
      {(item.picture?.steps.length ?? 0) > 1 && <Watch key={entry.id} entry={entry} />}
      {asset.description && <p>{asset.description}</p>}
      {versions.length > 1 && (
        <div role="group" aria-label="Versions" className="versions">
          {versions.map((e) => (
            <button
              key={e.id}
              type="button"
              aria-pressed={e === entry}
              aria-label={`${versionName(e)}${e.item.draft ? ", a draft" : ""}`}
              data-tip={e.item.draft ? versionName(e) : "The published one"}
              onClick={() => goTo([e.id])}
            >
              <span className="pic">
                <Thumb entry={e} />
                {!e.item.draft && <Line name="check" size={13} />}
              </span>
              <span className="called">{versionName(e)}</span>
            </button>
          ))}
        </div>
      )}
      <Colors entry={entry} />
      {n > 0 && object.palette.length > 0 && (
        <p className={item.off.length ? "warn" : "good"}>
          {item.off.length ? `${fits || "None"} of its ${n} colors ${fits === 1 ? "is" : "are"} in the palette.` : "All of its colors are in the palette."}
        </p>
      )}
      {item.sound && <Plays asset={asset} loud={loud} />}
    </>
  );
}

/* Whether it's what the project has, or a draft that's only on this computer, and how many it's chosen from. */
function standing({ item, asset }: Entry, versions: Entry[]) {
  const drafts = versions.filter((e) => e.item.draft).length;
  const published = asset.status === "published" || versions.some((e) => !e.item.draft);
  const from = item.from ? ` Made from ${item.from}.` : "";
  if (!item.draft) return `What the project has.${drafts ? ` There ${drafts === 1 ? "is a newer draft" : `are ${drafts} newer drafts`} of it.` : ""}`;
  const which = drafts > 1 ? `One of ${drafts} versions to choose from` : "A draft";
  return `${which}, only on this computer. ${published ? "The project has the published one until another is." : "Nothing of it is published yet."}${from}`;
}

/* An animation as it plays in the game, over and over until it's paused. A frame that's stepped to stays. */
function Watch({ entry }: { entry: Entry }) {
  const { steps } = entry.item.picture!;
  const tracks = useMemo(() => [trackOf(entry)], [entry]);
  const starts = useMemo(() => steps.map((_, n) => steps.slice(0, n).reduce((sum, [, ms]) => sum + ms, 0)), [steps]);
  const [n, setN] = useState(0);
  const [playing, setPlaying] = useState(() => !matchMedia("(prefers-reduced-motion: reduce)").matches);
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(() => setN((n + 1) % steps.length), steps[n][1]);
    return () => clearTimeout(timer);
  }, [playing, n, steps]);
  const go = (by: 1 | -1) => {
    setPlaying(false);
    setN((n + by + steps.length) % steps.length);
  };
  const { w, h } = entry.item.picture!;
  return (
    <div className="watch">
      <div className="seen">
        <Crop tracks={tracks} t={starts[n]} whole={[w, h]} size={WATCH} />
      </div>
      <div role="group" aria-label="Play it" className="plays">
        <button type="button" className="tool square" aria-label="The frame before" data-tip="The frame before" onClick={() => go(-1)}>
          <Line name="frameBack" size={20} />
        </button>
        <button
          type="button"
          className="tool square big"
          aria-label={playing ? "Pause" : "Play"}
          data-tip={playing ? "Pause" : "Play"}
          onClick={() => setPlaying(!playing)}
        >
          <Line name={playing ? "pause" : "play"} size={20} />
        </button>
        <button type="button" className="tool square" aria-label="The frame after" data-tip="The frame after" onClick={() => go(1)}>
          <Line name="frameOn" size={20} />
        </button>
        <span className="soft">
          Frame {n + 1} of {steps.length}
        </span>
      </div>
    </div>
  );
}
const WATCH = 240; // screen pixels at most, as wide as the panel has room for

/* The states and the scenes that a sound comes on in, and how loud it is there. */
function Plays({ asset, loud }: { asset: Asset; loud: number }) {
  const game = useCanvas((s) => s.game!);
  const plays = playsIn(game, asset);
  if (!plays.length) return null;
  return (
    <>
      <h3>Where it plays</h3>
      <ul className="plays-in">
        {plays.map(({ ref, kind, name, volumes }) => (
          <li key={ref}>
            <Icon of={kind} size={16} />
            <span className="name">{name}</span>
            <small>at {volumes.map((volume) => percent(volume * loud)).join(" and ")}</small>
          </li>
        ))}
      </ul>
    </>
  );
}

function Few({ picked }: { picked: Thing[] }) {
  const drawn = picked.filter(isEntry).filter((e) => e.item.colors.length);
  const shared = drawn.length > 1 ? drawn[0].item.colors.filter((c) => drawn.every((e) => e.item.colors.includes(c))).length : 0;
  return (
    <>
      <h2>{picked.length} selected</h2>
      <p className="facts">{[...new Set(picked.map((e) => (isEntry(e) ? e.object.name : nameOf(e))))].join(", ")}</p>
      {drawn.length <= 6 && drawn.map((e) => <Colors key={e.id} entry={e} name={e.item.name} />)}
      {drawn.length > 1 && <p>{shared ? `They share ${shared} color${shared > 1 ? "s" : ""}.` : "They share no colors."}</p>}
    </>
  );
}

function Colors({ entry, name }: { entry: Entry; name?: string }) {
  const { colors, off } = entry.item;
  if (!colors.length) return null;
  return (
    <div className="colors">
      {name && <div>{name}</div>}
      {colors.map((c) => (
        <span key={c} data-tip={off.includes(c) ? `${c}, outside the palette` : c} className={off.includes(c) ? "off" : ""} style={{ background: c }} />
      ))}
    </div>
  );
}
