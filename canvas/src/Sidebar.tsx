import { useEffect, useMemo, useRef, useState } from "react";
import { Details } from "./Details.tsx";
import { Frames, Wave } from "./Frames.tsx";
import { ELSEWHERE, KindIcon, KINDS, Line, NAMES } from "./kinds.tsx";
import { baseOf, isEntry, isShown, said, SCENE, scenesFor, sections, TYPES, waysToSort, type Section } from "./layout.ts";
import { allThere, draw } from "./pictures.ts";
import { cellsAt } from "./player.ts";
import { add, goToScene, remove, set, sortBy, useCanvas } from "./store.ts";
import { DRAGGED } from "./Stage.tsx";
import type { Asset, Entry, Scene, Wanted } from "./types.ts";

const pickType = (type: Wanted) => set((s) => ({ only: s.only.includes(type) ? s.only.filter((t) => t !== type) : [...s.only, type] }));

const foldOrNot = (key: string) =>
  set((s) => {
    const next = { ...s.folded };
    if (next[key]) delete next[key];
    else next[key] = true;
    return { folded: next };
  });

export function Sidebar() {
  const open = useCanvas((s) => s.open);
  const [seeking, setSeeking] = useState(false);
  return open ? (
    <Library focus={seeking} />
  ) : (
    <Rail
      seek={() => {
        setSeeking(true);
        set({ open: true });
      }}
    />
  );
}

function Rail({ seek }: { seek: () => void }) {
  const only = useCanvas((s) => s.only);
  return (
    <nav aria-label="Assets" className="rail">
      <img src="/mark.svg" alt="AssetCraft" width={32} height={32} />
      <button type="button" className="tool round" aria-label="Open the sidebar" title="Open the sidebar" onClick={() => set({ open: true })}>
        <Line name="panelOpen" />
      </button>
      <button type="button" className="tool round" aria-label="Search assets and scenes" title="Search assets and scenes" onClick={seek}>
        <Line name="search" />
      </button>
      <hr />
      {TYPES.map((t) => (
        <button
          key={t}
          type="button"
          className={`tool round${only.includes(t) ? " on" : ""}`}
          aria-label={`Find ${NAMES[t]}`}
          title={NAMES[t]}
          onClick={() => set({ open: true, only: [t] })}
        >
          <KindIcon type={t} size={25} />
        </button>
      ))}
      <button
        type="button"
        className={`tool round scenic${only.includes("scene") ? " on" : ""}`}
        aria-label="Find Scenes"
        title="Scenes"
        onClick={() => set({ open: true, only: ["scene"] })}
      >
        <Line name="scene" size={25} />
      </button>
    </nav>
  );
}

/* What's asked for, under the headings it's sorted by. */
function useFound(): Section[] {
  const game = useCanvas((s) => s.game);
  const query = useCanvas((s) => s.query);
  const only = useCanvas((s) => s.only);
  const by = useCanvas((s) => s.layout.by);
  const show = useCanvas((s) => s.layout.show);
  const stood = useCanvas((s) => s.scenes);
  return useMemo(() => {
    if (!game) return [];
    const objects = new Map(game.objects.map((o) => [o.id, o]));
    const groups = new Map(game.groups.map((g) => [g.id, g.name]));
    const collections = new Map(game.collections.map((c) => [c.id, c.name]));
    const fits = (a: Asset) => {
      if (only.length && !only.includes(a.type)) return false;
      if (show !== "all" && !(show === "working" ? a.working : a.inGame)) return false;
      const o = objects.get(a.object)!;
      const about = [
        a.name,
        a.object,
        o.name,
        KINDS[a.type].one,
        NAMES[a.type],
        a.status,
        a.description,
        collections.get(o.collection ?? ""),
        ...o.groups.map((g) => groups.get(g)),
      ];
      return said(query, about);
    };
    const shown = new Set(stood.filter((s) => isShown(s, show)).map((s) => s.scene));
    const scenes = new Set(scenesFor(game, query, only).filter((s) => shown.has(s)));
    return sections(game, by, NAMES)
      .map((section) => ({ ...section, assets: section.assets.filter(fits), scenes: section.scenes.filter((s) => scenes.has(s)) }))
      .filter((s) => s.assets.length + s.scenes.length);
  }, [game, query, only, by, show, stood]);
}

function Library({ focus }: { focus: boolean }) {
  const game = useCanvas((s) => s.game);
  const query = useCanvas((s) => s.query);
  const only = useCanvas((s) => s.only);
  const by = useCanvas((s) => s.layout.by);
  const found = useFound();
  const input = useRef<HTMLInputElement>(null);
  return (
    <aside aria-label="Assets" className="side">
      <header>
        <img src="/logo.svg" alt="AssetCraft" width={212} height={26} />
        <button type="button" className="tool round" aria-label="Collapse the sidebar" title="Collapse the sidebar" onClick={() => set({ open: false })}>
          <Line name="panelShut" />
        </button>
      </header>
      <div className="find">
        <div className="search">
          <Line name="search" size={18} />
          <input
            ref={input}
            type="search"
            aria-label="Search assets and scenes"
            placeholder="Search assets and scenes"
            value={query}
            autoFocus={focus}
            onChange={(e) => set({ query: e.target.value })}
          />
          {query && (
            <button
              type="button"
              className="tool round"
              aria-label="Clear the search"
              onClick={() => {
                set({ query: "" });
                input.current?.focus();
              }}
            >
              <Line name="close" size={18} />
            </button>
          )}
        </div>
        <div role="group" aria-label="Show only these types" className="types">
          {TYPES.map((t) => (
            <button key={t} type="button" aria-pressed={only.includes(t)} onClick={() => pickType(t)}>
              <KindIcon type={t} size={24} />
              {NAMES[t]}
            </button>
          ))}
          <button type="button" className="scenic" aria-pressed={only.includes("scene")} onClick={() => pickType("scene")}>
            <Line name="scene" size={22} />
            Scenes
          </button>
        </div>
        {game && (
          <label className="by">
            Sort by
            <select value={by} onChange={(e) => sortBy(e.target.value)}>
              {waysToSort(game).map((w) => (
                <option key={w.by} value={w.by}>
                  {w.name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div className="list">
        {found.map((section) => (
          <Group key={section.id} section={section} />
        ))}
        {game && !found.length && (
          <p className="none">
            {query
              ? `Nothing matches “${query}”.`
              : only.join() === "scene"
                ? "There are no scenes yet. Ask your agent to show some of the project's objects together."
                : "There's nothing like that yet."}
          </p>
        )}
      </div>
      <Details />
    </aside>
  );
}

function Group({ section }: { section: Section }) {
  const { assets, scenes } = section;
  const key = useCanvas((s) => `${s.layout.by}/${section.id}`);
  const folded = useCanvas((s) => !s.query && !!s.folded[key]);
  const { mine, on } = useOn([...assets.map((a) => a.id), ...scenes.map((s) => SCENE + s.id)]);
  const full = on.length === mine.length;
  const all = () => (full ? remove(on) : add(mine.filter((id) => !on.includes(id))));
  return (
    <section>
      <div className="group">
        <button type="button" className="fold" aria-expanded={!folded} onClick={() => foldOrNot(key)}>
          <Line name="turn" size={16} />
          <span className="name">{section.name}</span>
          <span className="count">{assets.length + scenes.length}</span>
        </button>
        {mine.length > 0 && (
          <button type="button" className="tool all" aria-label={`${full ? "Remove" : "Add"} all of ${section.name}`} onClick={all}>
            {full ? "Remove all" : "Add all"}
          </button>
        )}
      </div>
      {!folded && assets.map((a) => <Row key={a.id} asset={a} />)}
      {!folded && scenes.map((s) => <SceneRow key={s.id} scene={s} />)}
    </section>
  );
}

/* What there is of these assets and scenes that's shown now, and which of it is on the canvas. */
function useOn(ids: string[]) {
  const all = useCanvas((s) => s.things);
  const show = useCanvas((s) => s.layout.show);
  const off = useCanvas((s) => s.layout.off);
  const mine = all.filter((e) => ids.includes(baseOf(e)) && isShown(e, show));
  return { things: mine, mine: mine.map((e) => e.id), on: mine.filter((e) => !off[e.id]).map((e) => e.id) };
}

function Row({ asset }: { asset: Asset }) {
  const { things: all, mine, on } = useOn([asset.id]);
  const things = all.filter(isEntry);
  const selected = useCanvas((s) => on.some((id) => s.selected.includes(id)));
  const hover = useCanvas((s) => !!s.hover && mine.includes(s.hover));
  const object = useCanvas((s) => s.layout.by !== "object" && s.game!.objects.find((o) => o.id === asset.object)!.name);
  const drafts = things.filter((e) => e.item.draft).length;
  const odd = things.some((e) => e.item.off.length);
  const first = things.find((e) => e.item.draft) ?? things[0];
  const about = asset.status === "to make" ? "to make" : drafts > 1 ? `${drafts} drafts` : drafts ? "draft" : asset.elsewhere ? "draft elsewhere" : "";
  const what = `${asset.name}, ${KINDS[asset.type].one.toLowerCase()}${object ? ` of ${object}` : ""}${about ? `, ${about}` : ""}`;
  return (
    <button
      type="button"
      className={`row${selected ? " picked" : ""}${hover ? " hover" : ""}${on.length ? " on" : ""}`}
      aria-label={what}
      aria-pressed={on.length > 0}
      disabled={!mine.length}
      title={
        !mine.length
          ? asset.elsewhere
            ? ELSEWHERE
            : asset.description || "Still to be made"
          : on.length
            ? "Click to take it off"
            : "Click to add it, or drag it"
      }
      draggable={mine.length > 0}
      onDragStart={(e) => {
        e.dataTransfer.setData(DRAGGED, JSON.stringify(mine));
        e.dataTransfer.effectAllowed = "copy";
      }}
      onPointerEnter={() => on.length && set({ hover: on[0] })}
      onPointerLeave={() => set({ hover: null })}
      onClick={() => (on.length ? remove(on) : add(mine))}
    >
      <span className="thumb">{first ? <Thumb entry={first} /> : null}</span>
      <span className="name">
        {asset.name}
        {object && object.toLowerCase() !== asset.name.replaceAll("-", " ") && <small>{object}</small>}
      </span>
      {odd && <span role="img" aria-label="Has colors outside its palette" title="Has colors outside its palette" className="odd" />}
      {about && <span className={asset.status === "to make" || asset.elsewhere ? "todo" : "draft"}>{about}</span>}
      <KindIcon type={asset.type} size={17} />
      {mine.length > 0 && (
        <span className="mark">
          <Line name={on.length ? "on" : "add"} />
        </span>
      )}
    </button>
  );
}

/* A scene, which is put on and taken off as an asset is. It's large, so there's a button to go to it too. */
function SceneRow({ scene }: { scene: Scene }) {
  const id = SCENE + scene.id;
  const { mine, on } = useOn([id]);
  const isOn = on.length > 0;
  const selected = useCanvas((s) => s.selected.includes(id));
  const hover = useCanvas((s) => s.hover === id);
  const wrong = scene.newest.wrong.length > 0;
  return (
    <div
      className={`part${selected ? " picked" : ""}${hover ? " hover" : ""}`}
      onPointerEnter={() => isOn && set({ hover: id })}
      onPointerLeave={() => set({ hover: null })}
    >
      <button
        type="button"
        className={`row${isOn ? " on" : ""}`}
        aria-label={`${scene.name}, scene${wrong ? ", can't play" : ""}`}
        aria-pressed={isOn}
        title={`${scene.description || scene.id}\n${isOn ? "Click to take it off" : "Click to add it, or drag it"}`}
        draggable
        onDragStart={(e) => {
          e.dataTransfer.setData(DRAGGED, JSON.stringify(mine));
          e.dataTransfer.effectAllowed = "copy";
        }}
        onClick={() => (isOn ? remove(on) : add(mine))}
      >
        <SceneThumb scene={scene} />
        <span className="name">{scene.name}</span>
        {wrong && <span className="todo">can't play</span>}
        <span className="scenic">
          <Line name="scene" size={17} />
        </span>
        <span className="mark">
          <Line name={isOn ? "on" : "add"} />
        </span>
      </button>
      <button type="button" className="tool round" aria-label={`Go to ${scene.name}`} title="Go to it on the canvas" onClick={() => goToScene(id)}>
        <Line name="goto" size={18} />
      </button>
    </div>
  );
}

/* How it starts, or its icon while nothing of that is made. */
function SceneThumb({ scene }: { scene: Scene }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { size, still } = scene.newest;
  const drawn = !!size && !!still?.some((t) => t.file);
  useEffect(() => {
    let left = false;
    if (drawn) void allThere(still!).then(() => !left && draw(canvas.current!.getContext("2d")!, cellsAt(still!, 0)));
    return () => void (left = true);
  }, [drawn, still]);
  if (!drawn)
    return (
      <span className="thumb scenic">
        <Line name="scene" />
      </span>
    );
  const k = 32 / Math.max(...size);
  return (
    <span className="thumb">
      <canvas ref={canvas} aria-hidden="true" width={size[0]} height={size[1]} style={{ width: size[0] * k, height: size[1] * k }} />
    </span>
  );
}

export function Thumb({ entry, size = 30 }: { entry: Entry; size?: number }) {
  if (entry.item.sound)
    return (
      <span className="heard" style={{ "--color": KINDS[entry.asset.type].color } as React.CSSProperties}>
        <Wave entry={entry} />
      </span>
    );
  const k = Math.min(1, size / Math.max(entry.w, entry.h));
  return (
    <span className={`frame${k < 1 ? " shrunk" : ""}`} style={{ width: Math.round(entry.w * k), height: Math.round(entry.h * k) }}>
      <Frames entry={entry} still />
    </span>
  );
}
