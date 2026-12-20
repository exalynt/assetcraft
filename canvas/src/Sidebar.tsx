import { useMemo, useRef, useState } from "react";
import { Details } from "./Details.tsx";
import { Frames, Wave } from "./Frames.tsx";
import { KindIcon, KINDS, Line, NAMES } from "./kinds.tsx";
import { isShown, sections, TYPES, waysToSort, type Section } from "./layout.ts";
import { add, remove, set, sortBy, useCanvas } from "./store.ts";
import { openScene, toBoard, useScene } from "./scene.ts";
import { DRAGGED } from "./Stage.tsx";
import type { Asset, AssetType, Entry } from "./types.ts";

const pickType = (type: AssetType) => set((s) => ({ only: s.only.includes(type) ? s.only.filter((t) => t !== type) : [...s.only, type] }));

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
      <button type="button" className="tool round" aria-label="Search all assets" title="Search all assets" onClick={seek}>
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
    </nav>
  );
}

/* What's asked for, under the headings it's sorted by. */
function useFound(): { section: Section; assets: Asset[] }[] {
  const game = useCanvas((s) => s.game);
  const query = useCanvas((s) => s.query);
  const only = useCanvas((s) => s.only);
  const by = useCanvas((s) => s.layout.by);
  const show = useCanvas((s) => s.layout.show);
  return useMemo(() => {
    if (!game) return [];
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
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
      const text = about.join(" ").toLowerCase();
      return words.every((w) => text.includes(w));
    };
    return sections(game, by, NAMES)
      .map((section) => ({ section, assets: section.assets.filter(fits) }))
      .filter((s) => s.assets.length);
  }, [game, query, only, by, show]);
}

function Library({ focus }: { focus: boolean }) {
  const game = useCanvas((s) => s.game);
  const query = useCanvas((s) => s.query);
  const only = useCanvas((s) => s.only);
  const by = useCanvas((s) => s.layout.by);
  const found = useFound();
  const scene = useScene((s) => !!s.id);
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
            aria-label="Search all assets"
            placeholder="Search all assets"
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
        <Scenes />
        {found.map(({ section, assets }) => (
          <Group key={section.id} section={section} assets={assets} />
        ))}
        {game && !found.length && <p className="none">{query ? `Nothing matches “${query}”.` : "There's nothing like that yet."}</p>}
      </div>
      {!scene && <Details />}
    </aside>
  );
}

function Group({ section, assets }: { section: Section; assets: Asset[] }) {
  const key = useCanvas((s) => `${s.layout.by}/${section.id}`);
  const folded = useCanvas((s) => !s.query && !!s.folded[key]);
  const { mine, on } = useOn(assets);
  const full = on.length === mine.length;
  const fold = () =>
    set((s) => {
      const next = { ...s.folded };
      if (next[key]) delete next[key];
      else next[key] = true;
      return { folded: next };
    });
  const all = () => (full ? remove(on) : add(mine.filter((id) => !on.includes(id))));
  return (
    <section>
      <div className="group">
        <button type="button" className="fold" aria-expanded={!folded} onClick={fold}>
          <Line name="turn" size={16} />
          <span className="name">{section.name}</span>
          <span className="count">{assets.length}</span>
        </button>
        {mine.length > 0 && (
          <button type="button" className="tool all" aria-label={`${full ? "Remove" : "Add"} all of ${section.name}`} onClick={all}>
            {full ? "Remove all" : "Add all"}
          </button>
        )}
      </div>
      {!folded && assets.map((a) => <Row key={a.id} asset={a} />)}
    </section>
  );
}

/* The game's scenes, before its assets, while nothing else is looked for. */
function Scenes() {
  const scenes = useCanvas((s) => s.game?.scenes);
  const query = useCanvas((s) => s.query.toLowerCase().trim());
  const only = useCanvas((s) => s.only.length);
  const id = useScene((s) => s.id);
  const found = only ? [] : (scenes ?? []).filter((s) => `${s.name} ${s.id} ${s.description} scene`.toLowerCase().includes(query));
  if (!found.length) return null;
  return (
    <section aria-label="Scenes" className="scenes">
      <h3>
        Scenes <span className="count">{found.length}</span>
      </h3>
      {found.map((s) => (
        <button
          key={s.id}
          type="button"
          className={`row on${s.id === id ? " picked" : ""}`}
          aria-current={s.id === id}
          title={s.description}
          onClick={() => openScene(s.id)}
        >
          <span className="thumb">
            <Line name="scene" />
          </span>
          <span className="name">{s.name}</span>
          {s.newest.wrong.length > 0 && <span className="todo">can't play</span>}
        </button>
      ))}
    </section>
  );
}

/* The things of these assets that are shown now, and those of them that are on the canvas. */
function useOn(assets: Asset[]) {
  const entries = useCanvas((s) => s.entries);
  const show = useCanvas((s) => s.layout.show);
  const off = useCanvas((s) => s.layout.off);
  const mine = entries.filter((e) => assets.includes(e.asset) && isShown(e, show));
  return { things: mine, mine: mine.map((e) => e.id), on: mine.filter((e) => !off[e.id]).map((e) => e.id) };
}

function Row({ asset }: { asset: Asset }) {
  const { things, mine, on } = useOn([asset]);
  const selected = useCanvas((s) => on.some((id) => s.selected.includes(id)));
  const hover = useCanvas((s) => !!s.hover && mine.includes(s.hover));
  const object = useCanvas((s) => s.layout.by !== "object" && s.game!.objects.find((o) => o.id === asset.object)!.name);
  const drafts = things.filter((e) => e.item.draft).length;
  const odd = things.some((e) => e.item.off.length);
  const first = things.find((e) => e.item.draft) ?? things[0];
  const scene = useScene((s) => !!s.id);
  const about = asset.status === "to make" ? "to make" : drafts > 1 ? `${drafts} drafts` : drafts ? "draft" : "";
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
          ? asset.description || "Still to be made"
          : scene
            ? "Show it on the canvas"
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
      onClick={() => (scene ? toBoard(asset) : on.length ? remove(on) : add(mine))}
    >
      <span className="thumb">{first ? <Thumb entry={first} /> : null}</span>
      <span className="name">
        {asset.name}
        {object && object.toLowerCase() !== asset.name.replaceAll("-", " ") && <small>{object}</small>}
      </span>
      {odd && <span role="img" aria-label="Has colors outside its palette" title="Has colors outside its palette" className="odd" />}
      {about && <span className={asset.status === "to make" ? "todo" : "draft"}>{about}</span>}
      <KindIcon type={asset.type} size={17} />
      {mine.length > 0 && (
        <span className="mark">
          <Line name={on.length ? "on" : "add"} />
        </span>
      )}
    </button>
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
