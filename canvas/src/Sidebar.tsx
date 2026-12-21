import { useMemo, useRef, useState, type ReactNode } from "react";
import logo from "../../docs/logo/assetcraft-logo.svg";
import mark from "../../docs/logo/assetcraft-mark-32.png";
import markTwice from "../../docs/logo/assetcraft-mark-64.png";
import { AddAndRemoveAll, AddOrRemove, useOn } from "./Buttons.tsx";
import { Thumb } from "./Frames.tsx";
import { aboutOf, Icon, KindIcon, KINDS, Line, NAMES, NOTHING } from "./kinds.tsx";
import { changesOf, idAt, isScene, isState, isWhole, type Kind } from "./layout.ts";
import { Changed } from "./Name.tsx";
import { SceneThumb } from "./SceneThumb.tsx";
import { Blanks } from "./Sign.tsx";
import { DRAGGED } from "./Stage.tsx";
import { goTo, groupBy, lookFor, set, useCanvas } from "./store.ts";
import { foundIn, TYPES, type Found, type FoundObject, type Level, type Status } from "./tree.ts";
import type { Asset, AssetType, Scene, State } from "./types.ts";

const LEVELS: { level: Level; name: string; icon: ReactNode; none: string }[] = [
  { level: "all", name: "All", icon: <Line name="all" size={17} />, none: "There's nothing here yet. Ask your agent to make something." },
  { level: "scene", name: "Scenes", icon: <Icon of="scene" size={17} />, none: "There are no scenes yet. Add one with Add scene." },
  { level: "object", name: "Objects", icon: <Icon of="object" size={17} />, none: "There are no objects yet. Add one with Add object." },
  { level: "asset", name: "Assets", icon: <Line name="asset" size={17} />, none: "There are no assets yet. Ask your agent to make some." },
];
const STATUSES: { status: Status; name: string }[] = [
  { status: "", name: "Any status" },
  { status: "drafts", name: "Changed" },
  { status: "published", name: "Published" },
  { status: "not published", name: "Not published" },
];
/* Only assets have types. */
const pickLevel = (level: Level) => lookFor(level === "scene" || level === "object" ? { level, only: [] } : { level });

const pickType = (type: AssetType) => {
  const { only } = useCanvas.getState();
  lookFor({ only: only.includes(type) ? only.filter((t) => t !== type) : [...only, type] });
};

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
  const project = useCanvas((s) => s.game?.name);
  const only = useCanvas((s) => s.only);
  return (
    <nav aria-label="What there is" className="rail">
      {/* The project's name has no room here, so the mark says it. */}
      <img src={mark} srcSet={`${markTwice} 2x`} alt="AssetCraft" data-tip={project} width={32} height={32} />
      <button type="button" className="tool round" aria-label="Open the sidebar" data-tip="Open the sidebar" onClick={() => set({ open: true })}>
        <Line name="panelOpen" />
      </button>
      <button type="button" className="tool round" aria-label="Search" data-tip="Search" onClick={seek}>
        <Line name="search" />
      </button>
      <hr />
      {TYPES.map((t) => (
        <button
          key={t}
          type="button"
          className={`tool round${only.includes(t) ? " on" : ""}`}
          aria-label={`Find ${NAMES[t]}`}
          data-tip={NAMES[t]}
          onClick={() => {
            lookFor({ level: "asset", only: [t] });
            set({ open: true });
          }}
        >
          <KindIcon type={t} size={25} />
        </button>
      ))}
    </nav>
  );
}

function Library({ focus }: { focus: boolean }) {
  const game = useCanvas((s) => s.game);
  const things = useCanvas((s) => s.things);
  const query = useCanvas((s) => s.query);
  /* One that's gone from the docs since is no longer asked for. */
  const collection = useCanvas((s) => (s.game?.collections.some((c) => c.id === s.collection) ? s.collection : ""));
  const level = useCanvas((s) => s.level);
  const only = useCanvas((s) => s.only);
  const by = useCanvas((s) => s.layout.by);
  const status = useCanvas((s) => s.status);
  const found = useMemo(
    () => (game ? foundIn(game, things, NAMES, { query, collection, level, only, by, status }) : null),
    [game, things, query, collection, level, only, by, status],
  );
  const input = useRef<HTMLInputElement>(null);
  return (
    <aside aria-label="What there is" className="side">
      <header>
        <img src={logo} alt="AssetCraft" width={209} height={30} />
        <button type="button" className="tool round" aria-label="Collapse the sidebar" data-tip="Collapse the sidebar" onClick={() => set({ open: false })}>
          <Line name="panelShut" />
        </button>
      </header>
      <h1 data-tip={game?.name}>{game?.name}</h1>
      {game && (
        <div className="starts">
          <button
            type="button"
            className="do raised"
            data-tip="Add an object: anything that's put together from assets"
            onClick={() => set({ asking: { what: "new-object" } })}
          >
            <Line name="plus" size={17} />
            Add object
          </button>
          <button
            type="button"
            className="do raised"
            data-tip="Add a scene: objects together, and what happens with them"
            onClick={() => set({ asking: { what: "new-scene" } })}
          >
            <Line name="plus" size={17} />
            Add scene
          </button>
        </div>
      )}
      <div className="find">
        <div className="search">
          <Line name="search" size={18} />
          <input
            ref={input}
            type="search"
            aria-label="Search"
            placeholder="Search"
            value={query}
            autoFocus={focus}
            onChange={(e) => lookFor({ query: e.target.value })}
          />
          {query && (
            <button
              type="button"
              className="tool round"
              aria-label="Clear the search"
              onClick={() => {
                lookFor({ query: "" });
                input.current?.focus();
              }}
            >
              <Line name="close" size={18} />
            </button>
          )}
        </div>
        <div role="group" aria-label="What to list" className="levels">
          {LEVELS.map((l) => (
            <button key={l.level} type="button" aria-pressed={level === l.level} onClick={() => pickLevel(l.level)}>
              {l.icon}
              {l.name}
            </button>
          ))}
        </div>
        {(level === "all" || level === "asset") && (
          <div role="group" aria-label="Only these types of assets" className="types">
            {TYPES.map((t) => (
              <button key={t} type="button" aria-pressed={only.includes(t)} onClick={() => pickType(t)}>
                <KindIcon type={t} size={24} />
                {NAMES[t]}
              </button>
            ))}
          </div>
        )}
        <div className="narrow">
          <Pick
            label="Only this status"
            value={status}
            options={STATUSES.map((one) => [one.status, one.name])}
            pick={(to) => lookFor({ status: to as Status })}
          />
          {game && game.collections.length > 0 && (
            <Pick
              label="Only this collection"
              value={collection}
              options={[["", "Any collection"], ...game.collections.map((c): [string, string] => [c.id, c.name])]}
              pick={(to) => lookFor({ collection: to })}
            />
          )}
          {game && game.collections.length > 0 && level !== "asset" && (
            <button
              type="button"
              aria-label="Group by collection"
              data-tip="Group by collection"
              aria-pressed={by !== ""}
              onClick={() => groupBy(by ? "" : "collection")}
            >
              <Line name="collection" size={17} />
            </button>
          )}
        </div>
      </div>
      <div className="list">
        {!found && <Blanks />}
        {found?.map((section) => (
          <SectionGroup key={section.id} section={section} />
        ))}
        {found && !found.length && (
          <p className="none">
            {query
              ? `Nothing here matches “${query}”.`
              : collection || only.length || status
                ? "There's nothing like that now."
                : LEVELS.find((l) => l.level === level)!.none}
          </p>
        )}
      </div>
    </aside>
  );
}

type PickProps = { label: string; value: string; options: [string, string][]; pick: (to: string) => void };

/* A menu to narrow the list with. A select can't shorten what's chosen in it by itself, so its name is over it. The first option is all of them. */
function Pick({ label, value, options, pick }: PickProps) {
  const name = options.find(([id]) => id === value)?.[1] ?? "";
  return (
    <span className={`pick${value ? " narrowed" : ""}`}>
      <select aria-label={label} value={value} data-tip={value ? name : undefined} onChange={(e) => pick(e.target.value)}>
        {options.map(([id, called]) => (
          <option key={id} value={id}>
            {called}
          </option>
        ))}
      </select>
      <span aria-hidden="true" className="chosen">
        {name}
      </span>
    </span>
  );
}

const SectionGroup = ({ section: { id, name, kind, scenes, objects, assets } }: { section: Found }) => (
  <Group
    id={id}
    name={name}
    icon={kind ? <Icon of={kind} size={18} /> : <Line name="collection" size={18} />}
    bases={[...scenes.map((s) => s.ref), ...objects.map((o) => `object:${o.object.id}`), ...assets.map((a) => a.id)]}
  >
    {scenes.map((s) => (
      <SceneRow key={s.ref} scene={s} />
    ))}
    {objects.map((o) => (
      <ObjectRow key={o.object.id} within={id} found={o} />
    ))}
    {assets.map((a) => (
      <AssetRow key={a.id} asset={a} />
    ))}
  </Group>
);

// ---------------------------------------------------------------- headings, and what's opened

/* Whether it's open in the sidebar, and how to turn that around. While something is looked for, that's kept apart from how it is otherwise. */
function useFold(id: string, opens: boolean): [boolean, () => void] {
  const key = useCanvas((s) => `${s.query || s.only.length ? "found/" : ""}${s.layout.by}/${id}`);
  const open = useCanvas((s) => s.turned[key] ?? opens);
  return [open, () => set((s) => ({ turned: { ...s.turned, [key]: !open } }))];
}

function Group({ id, name, icon, bases, children }: { id: string; name: string; icon: ReactNode; bases: string[]; children: ReactNode }) {
  const [open, turn] = useFold(id, true);
  return (
    <section>
      <div className="group">
        <button type="button" className="fold" aria-expanded={open} onClick={turn}>
          <Line name="turn" size={16} />
          {icon}
          <span className="name">{name}</span>
          <span className="count">{bases.length}</span>
        </button>
        <AddAndRemoveAll name={name} bases={bases} />
      </div>
      {open && children}
    </section>
  );
}

/* An object, which opens to its states and assets. */
function ObjectRow({ within, found: { object, set: isSet, states, assets, rest, opens } }: { within: string; found: FoundObject }) {
  const [open, turn] = useFold(`${within}/${object.id}`, opens);
  const count = states.length + assets.length + rest.length;
  const game = useCanvas((s) => s.game!);
  const whole = useCanvas((s) => s.things.find((e) => e.id === `object:${object.id}`));
  const lead = whole && isWhole(whole) ? [whole.lead.newest].flat()[0] : undefined;
  const parts = [
    {
      name: "States",
      icon: "state" as const,
      of: `${object.name}'s states`,
      bases: states.map((s): string => s.ref),
      rows: states.map((s) => <SceneRow key={s.ref} scene={s} />),
    },
    {
      name: rest.length || game.states.some((s) => s.object === object.id) ? "Assets in states" : "Assets",
      icon: null,
      of: `${object.name}'s assets`,
      bases: assets.map((a) => a.id),
      rows: assets.map((a) => <AssetRow key={a.id} asset={a} />),
    },
    {
      name: "Assets in no state",
      icon: null,
      of: `${object.name}'s other assets`,
      bases: rest.map((a) => a.id),
      rows: rest.map((a) => <AssetRow key={a.id} asset={a} />),
    },
  ];
  return (
    <>
      <Row
        kind={isSet ? "set" : "object"}
        base={`object:${object.id}`}
        called={`${object.name}, ${isSet ? "assets that belong to no object" : "object"}${whole && changesOf(whole).hasDrafts ? ", changed" : ""}`}
        nothing="There's nothing of it on this computer yet"
        before={
          <button
            type="button"
            className="fold"
            disabled={!count}
            aria-expanded={open && count > 0}
            aria-label={`States and assets of ${object.name}`}
            data-tip={open ? "Hide what it has" : "List what it has"}
            onClick={turn}
          >
            {count > 0 && <Line name="turn" size={16} />}
          </button>
        }
      >
        {lead && isScene(lead) ? <SceneThumb scene={lead.scene} /> : <span className="thumb">{lead && <Thumb entry={lead} />}</span>}
        <span className="name">{object.name}</span>
        <Changed of={whole} />
        <span className="count">{count || ""}</span>
      </Row>
      {open && count > 0 && (
        <div className="within">
          {parts.map(
            (part) =>
              part.bases.length > 0 && (
                <div key={part.name} role="group" aria-label={part.of}>
                  <div className="group small">
                    {part.icon ? <Icon of={part.icon} size={16} /> : <Line name="asset" size={16} />}
                    <span className="name">{part.name}</span>
                    <span className="count">{part.bases.length}</span>
                    <AddAndRemoveAll name={part.of} bases={part.bases} />
                  </div>
                  {part.rows}
                </div>
              ),
          )}
        </div>
      )}
    </>
  );
}

// ---------------------------------------------------------------- one thing

type RowProps = {
  kind: Kind;
  base: string;
  called: string;
  about?: string;
  /* Why there's nothing to put on, when there isn't. */
  nothing?: string;
  before?: ReactNode;
  children: ReactNode;
};

/* A click adds it to the canvas, or goes to it when it's there by itself. Pointed at, it's shown wherever it is, on the branches too. */
function Row({ kind, base, called, about, nothing, before, children }: RowProps) {
  const { mine, on, seen } = useOn([base]);
  const isOn = on.length > 0;
  const selected = useCanvas((s) => s.selected.some((path) => mine.includes(idAt(path))));
  const hover = useCanvas((s) => !!s.hover && mine.includes(s.hover));
  const what = !mine.length ? nothing : isOn ? "Click to go to it on the canvas" : "Click to add it to the canvas, or drag it there";
  return (
    <div
      className={`part${selected ? " picked" : ""}${hover ? " hover" : ""}`}
      onPointerEnter={() => seen && set({ hover: seen })}
      onPointerLeave={() => set({ hover: null })}
    >
      {before}
      <button
        type="button"
        className={`row${isOn ? " on" : ""}`}
        aria-label={`${called}${isOn ? ", on the canvas" : ""}`}
        disabled={!mine.length}
        data-tip={[about, what].filter(Boolean).join("\n\n")}
        draggable={mine.length > 0}
        onDragStart={(e) => {
          e.dataTransfer.setData(DRAGGED, JSON.stringify(mine));
          e.dataTransfer.effectAllowed = "copy";
        }}
        onClick={() => goTo(mine)}
      >
        <Icon of={kind} size={18} />
        {children}
      </button>
      <AddOrRemove base={base} name={called} />
    </div>
  );
}

function AssetRow({ asset }: { asset: Asset }) {
  const all = useCanvas((s) => s.entries);
  const things = all.filter((e) => e.asset.id === asset.id);
  const object = useCanvas((s) => s.game!.objects.find((o) => o.id === asset.object)!.name);
  const first = things.find((e) => e.item.draft) ?? things[0];
  const about = aboutOf(asset);
  return (
    <Row
      kind={asset.type}
      base={asset.id}
      called={`${asset.name}, ${KINDS[asset.type].one.toLowerCase()} of ${object}${about ? `, ${about}` : ""}`}
      about={asset.description}
      nothing={asset.points ? "It's only a spot that other things follow, so there's nothing to see" : NOTHING}
    >
      <span className="thumb">{first ? <Thumb entry={first} /> : null}</span>
      <span className="name">{asset.name}</span>
      <Changed of={asset} />
      {things.some((e) => e.item.off.length) && (
        <span role="img" aria-label="Has colors outside its palette" data-tip="Has colors outside its palette" className="odd" />
      )}
      {!!asset.points && <span className="todo">only a spot</span>}
      {!asset.hasDrafts && about && <span className="todo">{about}</span>}
    </Row>
  );
}

function SceneRow({ scene }: { scene: Scene | State }) {
  const state = isState(scene);
  const wrong = scene.newest.wrong.length > 0;
  const stood = useCanvas((s) => s.scenes.find((one) => one.id === scene.ref));
  return (
    <Row
      kind={state ? "state" : "scene"}
      base={scene.ref}
      called={`${scene.name}, ${state ? "state of an object" : "scene"}${stood?.hasDrafts ? ", changed" : ""}${wrong ? ", can't play" : ""}`}
      about={scene.description || scene.id}
    >
      <SceneThumb scene={scene} />
      <span className="name">{state ? scene.short : scene.name}</span>
      <Changed of={stood} />
      {wrong && <span className="todo">can't play</span>}
    </Row>
  );
}
