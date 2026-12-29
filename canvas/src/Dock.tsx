/*
 * What's always at the bottom of the canvas: its tools, and over them what can be done with what's selected, and what plays it. It's there at any zoom,
 * and never moves, so it's never among the things on the canvas, or out of sight with them.
 */
import { useEffect, useRef, useState } from "react";
import { edit } from "./editor.ts";
import { deleteIt, renameVersion } from "./edits.ts";
import { Heard } from "./HearIt.tsx";
import { Icon, Line, oneOf } from "./kinds.tsx";
import { canPlay, hasEditor, idAt, isEntry, isInside, isScene, isState, isWhole, kindOf, nameOf, thingAt } from "./layout.ts";
import { Look } from "./Look.tsx";
import { Player } from "./Player.tsx";
import { pause, play, useChosen, useScene } from "./scene.ts";
import { goToScene, remove, set, useCanvas } from "./store.ts";
import { Tools } from "./Tools.tsx";
import type { Entry, Stood, Thing } from "./types.ts";

export function Dock() {
  const selected = useCanvas((s) => s.selected);
  const things = useCanvas((s) => s.things);
  const path = useScene((s) => s.path);
  const playing = useScene((s) => s.playing);
  useSpace();
  const paths = selected.filter((one) => thingAt(things, one)); // what's in no state is on a branch together, which is no thing
  const picked = paths.map((one) => thingAt(things, one)!);
  // It goes on playing while something else is selected, or nothing is.
  const other = playing && path && !(selected.length === 1 && selected[0] === path) ? thingAt(things, path) : undefined;
  const going = other && isScene(other) ? other : undefined;
  const has = picked.length > 0 || !!going;
  return (
    <>
      {has && <div aria-hidden="true" className="shade" />}
      <div className={`dock${has ? " has" : ""}`}>
        {picked.length > 0 ? <Selected paths={paths} picked={picked} going={going} /> : going && <Going stood={going} />}
        <Tools />
      </div>
    </>
  );
}

/* Space plays what's selected, and pauses it, as it does in the editor. */
function useSpace() {
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const { selected, editing, asking } = useCanvas.getState();
      if (e.key !== " " || e.repeat || e.ctrlKey || e.metaKey || e.altKey || editing || asking) return;
      if ((e.target as Element).closest?.("button, input, select, textarea, a, [role=tab]")) return;
      if (selected.length !== 1 || isInside(selected[0]) || !canPlay(idAt(selected[0]))) return;
      e.preventDefault();
      const { playing, starting } = useScene.getState();
      if (playing || starting) pause();
      else void play();
    };
    // Before React Flow has it, which selects what has the focus with it.
    window.addEventListener("keydown", key, { capture: true });
    return () => window.removeEventListener("keydown", key, { capture: true });
  }, []);
}

/* How wide its picture is at the height there is for it. Only a scene is shown whole, and anything else as large as fits a square. */
const HIGH = 44;
function wideOf(thing: Thing): number {
  const size = isScene(thing) && !isState(thing.scene) ? thing.scene.newest.size : null;
  return size ? Math.min(80, HIGH * Math.max(1, size[0] / size[1])) : HIGH;
}

function Who({ thing }: { thing: Thing }) {
  const kind = kindOf(thing);
  const wide = wideOf(thing);
  return (
    <>
      <span className="pic" style={{ width: wide }}>
        <Look key={thing.id} thing={thing} size={wide} live={false} />
      </span>
      <span className="called-so">
        <strong data-tip={nameOf(thing)}>{nameOf(thing)}</strong>
        <small>
          <Icon of={kind} size={14} />
          {oneOf(kind)}
          {isEntry(thing) && ` of ${thing.object.name}`}
        </small>
      </span>
    </>
  );
}

const count = (n: number, one: string) => (n ? [`${n} ${one}${n > 1 ? "s" : ""}`] : []);
function kindsOf(picked: Thing[]): string {
  const [assets, wholes, stood] = [picked.filter(isEntry), picked.filter(isWhole), picked.filter(isScene)];
  const states = stood.filter((one) => isState(one.scene)).length;
  return [...count(stood.length - states, "scene"), ...count(wholes.length, "object"), ...count(states, "state"), ...count(assets.length, "asset")].join(", ");
}

/* What's selected, with all that can be done with it. What's on a branch is there because of what it's in, so it can't be removed by itself, or played where it's only a card. */
function Selected({ paths, picked, going }: { paths: string[]; picked: Thing[]; going?: Stood }) {
  const scene = useChosen();
  const [renaming, setRenaming] = useState<string | null>(null);
  const mine = paths.filter((path) => !isInside(path));
  const one = picked.length === 1 ? picked[0] : undefined;
  const version = one && isEntry(one) && one.item.label ? one : undefined;
  return (
    <div role="group" aria-label="Selected" className="at-hand">
      {one ? (
        <Who thing={one} />
      ) : (
        <span className="called-so">
          <strong>{picked.length} selected</strong>
          <small>{kindsOf(picked)}</small>
        </span>
      )}
      {one && isScene(one) && mine.length > 0 ? (
        <Player stood={one} />
      ) : one && isEntry(one) && one.item.sound ? (
        <Heard entry={one} name={nameOf(one)} long />
      ) : (
        <span className="room" />
      )}
      {going && (
        <button type="button" className="do" data-tip={`Pause ${going.scene.name}, which is still playing`} onClick={pause}>
          <Line name="pause" size={17} />
          <span className="name">{going.scene.name}</span>
        </button>
      )}
      {version && renaming === version.id ? (
        <Relabel version={version} done={() => setRenaming(null)} />
      ) : (
        <>
          <span className="rule" />
          {one && hasEditor(one) && (
            <button type="button" className="do yes" data-tip="Open it in the editor (double-click it)" onClick={() => edit(paths[0])}>
              <Line name="drafts" size={17} />
              Edit
            </button>
          )}
          {version && (
            <button
              type="button"
              className="do yes"
              data-tip="Call this version by what makes it different, which your agent calls it too"
              onClick={() => setRenaming(version.id)}
            >
              <Line name="drafts" size={17} />
              Rename
            </button>
          )}
          {scene && mine.length > 0 && (
            <button
              type="button"
              className="tool square"
              aria-label="Zoom to it"
              data-tip="Zoom to it, so that it fills the view"
              onClick={() => goToScene(scene)}
            >
              <Line name="search" size={18} />
            </button>
          )}
          {mine.length > 0 && (
            <button type="button" className="do" data-tip="Remove from the canvas (Delete key)" onClick={() => remove(mine)}>
              <Line name="remove" size={20} />
              Remove
            </button>
          )}
          {/* Apart from Remove, and with no word, so that it's never clicked for it. */}
          {one && (
            <>
              <span className="rule" />
              <button
                type="button"
                className="tool square harms"
                aria-label={`Delete ${nameOf(one)}`}
                data-tip={`Delete ${nameOf(one)} from the project…`}
                onClick={() => deleteIt(one)}
              >
                <Line name="trash" size={18} />
              </button>
            </>
          )}
        </>
      )}
      <button type="button" className="tool square" aria-label="Select nothing" data-tip="Select nothing" onClick={() => set({ selected: [] })}>
        <Line name="close" size={18} />
      </button>
    </div>
  );
}

/* What's still playing while nothing is selected. */
function Going({ stood }: { stood: Stood }) {
  return (
    <div role="group" aria-label={`Play ${stood.scene.name}`} className="at-hand">
      <Who thing={stood} />
      <Player stood={stood} />
    </div>
  );
}

/* What a version is called, typed over. Another of the same asset is never called the same, and what assetcraft refuses stays to be changed. */
function Relabel({ version, done }: { version: Entry; done: () => void }) {
  const [wrong, setWrong] = useState("");
  const busy = useRef(false);
  const others = version.asset.items.filter((i) => i.id !== version.item.id && i.label).map((i) => i.label!.toLowerCase());
  const end = async (to: string | null) => {
    const label = to?.trim().replace(/\s+/g, " ") ?? "";
    if (busy.current) return;
    if (to === null || !label || label === version.item.label) return done();
    if (others.includes(label.toLowerCase())) return setWrong(`Another version is called ${label} already.`);
    busy.current = true;
    const said = await renameVersion(version, label);
    busy.current = false;
    if (said.ok) done();
    else setWrong(said.said);
  };
  return (
    <span className="relabel">
      <input
        className="rename nodrag nopan"
        aria-label={`What ${nameOf(version)} is called`}
        aria-invalid={!!wrong}
        defaultValue={version.item.label}
        maxLength={40}
        autoFocus
        onFocus={(e) => e.currentTarget.select()}
        onChange={() => setWrong("")}
        onBlur={(e) => void end(e.currentTarget.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") void end(e.currentTarget.value);
          else if (e.key === "Escape") void end(null);
          else return;
          e.preventDefault();
        }}
      />
      {wrong && (
        <span className="wrong" role="alert">
          {wrong}
        </span>
      )}
    </span>
  );
}
