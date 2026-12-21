import { useMemo, useRef, useState, type ReactNode } from "react";
import logo from "../../docs/logo/assetcraft-logo.svg";
import mark from "../../docs/logo/assetcraft-mark-32.png";
import markTwice from "../../docs/logo/assetcraft-mark-64.png";
import { Details } from "./Details.tsx";
import { Thumb } from "./Frames.tsx";
import { aboutOf, KindIcon, KINDS, Line, NAMES, NOTHING } from "./kinds.tsx";
import { baseOf, idAt, isScene, isShown, isState, isWhole, laid } from "./layout.ts";
import { SceneThumb } from "./SceneThumb.tsx";
import { DRAGGED } from "./Stage.tsx";
import { add, goTo, groupBy, lookFor, remove, set, useCanvas } from "./store.ts";
import { foundIn, TYPES, waysToGroup, type Found, type FoundObject } from "./tree.ts";
import type { Asset, AssetType, Scene, State } from "./types.ts";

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
  const only = useCanvas((s) => s.only);
  return (
    <nav aria-label="What there is" className="rail">
      <img src={mark} srcSet={`${markTwice} 2x`} alt="AssetCraft" width={32} height={32} />
      <button type="button" className="tool round" aria-label="Open the sidebar" title="Open the sidebar" onClick={() => set({ open: true })}>
        <Line name="panelOpen" />
      </button>
      <button type="button" className="tool round" aria-label="Search" title="Search" onClick={seek}>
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
          onClick={() => {
            lookFor({ only: [t] });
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
  const only = useCanvas((s) => s.only);
  const by = useCanvas((s) => s.layout.by);
  const show = useCanvas((s) => s.layout.show);
  const found = useMemo(() => (game ? foundIn(game, things, NAMES, { query, only, by, show }) : null), [game, things, query, only, by, show]);
  const ways = useMemo(() => (game ? waysToGroup(game) : []), [game]);
  const input = useRef<HTMLInputElement>(null);
  return (
    <aside aria-label="What there is" className="side">
      <header>
        <img src={logo} alt="AssetCraft" width={209} height={30} />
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
        <div role="group" aria-label="Show only these types" className="types">
          {TYPES.map((t) => (
            <button key={t} type="button" aria-pressed={only.includes(t)} onClick={() => pickType(t)}>
              <KindIcon type={t} size={24} />
              {NAMES[t]}
            </button>
          ))}
        </div>
        {ways.length > 0 && (
          <label className="by">
            Group by
            <select value={by} onChange={(e) => groupBy(e.target.value)}>
              <option value="">Nothing</option>
              {ways.map((w) => (
                <option key={w.by} value={w.by}>
                  {w.name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div className="list">
        {found && found.drafts.length > 0 && (
          <Group id=":drafts" name="Drafts" bases={found.drafts.map((a) => a.id)}>
            {found.drafts.map((a) => (
              <AssetRow key={a.id} asset={a} of />
            ))}
          </Group>
        )}
        {found?.sections.map((section) => (
          <SectionGroup key={section.id} section={section} />
        ))}
        {found && !found.drafts.length && !found.sections.length && (
          <p className="none">
            {query
              ? `Nothing here matches “${query}”.`
              : only.length || show !== "all"
                ? "There's nothing like that now."
                : "There's nothing here yet. Ask your agent to make something."}
          </p>
        )}
      </div>
      <Details />
    </aside>
  );
}

const SectionGroup = ({ section: { id, name, scenes, objects } }: { section: Found }) => (
  <Group id={id} name={name} bases={[...scenes.map((s) => s.ref), ...objects.map((o) => `object:${o.object.id}`)]}>
    {scenes.map((s) => (
      <SceneRow key={s.ref} scene={s} />
    ))}
    {objects.map((o) => (
      <ObjectRow key={o.object.id} within={id} found={o} />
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

/* What there is of these that's shown now, and which of it is on the canvas by itself. */
function useOn(bases: string[]) {
  const all = useCanvas((s) => s.things);
  const show = useCanvas((s) => s.layout.show);
  const pos = useCanvas((s) => s.layout.pos);
  const mine = all.filter((e) => bases.includes(baseOf(e)) && isShown(e, show));
  return { things: mine, mine: mine.map((e) => e.id), on: mine.filter((e) => pos[e.id]).map((e) => e.id) };
}

/* Some of it can be on already, so then there's both to do. */
function All({ name, bases }: { name: string; bases: string[] }) {
  const { mine, on } = useOn(bases);
  const rest = mine.filter((id) => !on.includes(id));
  return (
    <>
      {rest.length > 0 && (
        <button type="button" className="tool all" aria-label={`Add all of ${name}`} onClick={() => add(rest)}>
          Add all
        </button>
      )}
      {on.length > 0 && (
        <button type="button" className="tool all" aria-label={`Remove all of ${name}`} onClick={() => remove(on)}>
          Remove all
        </button>
      )}
    </>
  );
}

function Group({ id, name, bases, children }: { id: string; name: string; bases: string[]; children: ReactNode }) {
  const [open, turn] = useFold(id, true);
  return (
    <section>
      <div className="group">
        <button type="button" className="fold" aria-expanded={open} onClick={turn}>
          <Line name="turn" size={16} />
          <span className="name">{name}</span>
          <span className="count">{bases.length}</span>
        </button>
        <All name={name} bases={bases} />
      </div>
      {open && children}
    </section>
  );
}

/* An object, which opens to its states and assets. */
function ObjectRow({ within, found: { object, states, assets, opens } }: { within: string; found: FoundObject }) {
  const [open, turn] = useFold(`${within}/${object.id}`, opens);
  const count = states.length + assets.length;
  const whole = useCanvas((s) => s.things.find((e) => e.id === `object:${object.id}`));
  const lead = whole && isWhole(whole) ? [whole.lead.newest].flat()[0] : undefined;
  const parts = [
    { name: "States", of: `${object.name}'s states`, bases: states.map((s): string => s.ref), rows: states.map((s) => <SceneRow key={s.ref} scene={s} />) },
    { name: "Assets", of: `${object.name}'s assets`, bases: assets.map((a) => a.id), rows: assets.map((a) => <AssetRow key={a.id} asset={a} />) },
  ];
  return (
    <>
      <Row
        base={`object:${object.id}`}
        called={`${object.name}, object`}
        nothing="There's nothing of it on this computer yet"
        before={
          <button
            type="button"
            className="fold"
            disabled={!count}
            aria-expanded={open && count > 0}
            aria-label={`States and assets of ${object.name}`}
            title={open ? "Hide what it has" : "List what it has"}
            onClick={turn}
          >
            {count > 0 && <Line name="turn" size={16} />}
          </button>
        }
      >
        {lead && isScene(lead) ? <SceneThumb scene={lead.scene} /> : <span className="thumb">{lead ? <Thumb entry={lead} /> : <Line name="object" />}</span>}
        <span className="name">{object.name}</span>
        <span className="count">{count || ""}</span>
      </Row>
      {open && count > 0 && (
        <div className="within">
          {parts.map(
            (part) =>
              part.bases.length > 0 && (
                <div key={part.name} role="group" aria-label={part.of}>
                  <div className="group small">
                    <span className="name">{part.name}</span>
                    <span className="count">{part.bases.length}</span>
                    <All name={part.of} bases={part.bases} />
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
  base: string;
  called: string;
  about?: string;
  /* Why there's nothing to put on, when there isn't. */
  nothing?: string;
  before?: ReactNode;
  children: ReactNode;
};

/* A click puts it on the canvas, or goes to it when it's there. Only its own button takes it off. */
function Row({ base, called, about, nothing, before, children }: RowProps) {
  const { mine, on } = useOn([base]);
  const isOn = on.length > 0;
  const inside = useCanvas((s) => !isOn && mine.some((id) => laid(s.things, s.layout).paths.has(id)));
  const selected = useCanvas((s) => s.selected.some((path) => mine.includes(idAt(path))));
  const hover = useCanvas((s) => !!s.hover && mine.includes(s.hover));
  const what = !mine.length ? nothing : isOn ? "Click to go to it" : inside ? "Click to go to it, in what it's part of" : "Click to add it, or drag it";
  return (
    <div
      className={`part${selected ? " picked" : ""}${hover ? " hover" : ""}`}
      onPointerEnter={() => (isOn || inside) && set({ hover: mine.find((id) => !isOn || on.includes(id)) ?? null })}
      onPointerLeave={() => set({ hover: null })}
    >
      {before}
      <button
        type="button"
        className={`row${isOn ? " on" : ""}`}
        aria-label={`${called}${isOn ? ", on the canvas" : ""}`}
        disabled={!mine.length}
        title={[about, what].filter(Boolean).join("\n\n")}
        draggable={mine.length > 0}
        onDragStart={(e) => {
          e.dataTransfer.setData(DRAGGED, JSON.stringify(mine));
          e.dataTransfer.effectAllowed = "copy";
        }}
        onClick={() => goTo(mine)}
      >
        {children}
        {mine.length > 0 && !isOn && (
          <span className="mark">
            <Line name={inside ? "turn" : "add"} />
          </span>
        )}
      </button>
      {isOn && (
        <button type="button" className="mark off" aria-label={`Take ${called} off the canvas`} title="Take it off the canvas" onClick={() => remove(on)}>
          <Line name="close" size={14} />
        </button>
      )}
    </div>
  );
}

/* With `of`, it says whose it is, for where that isn't over it. */
function AssetRow({ asset, of }: { asset: Asset; of?: boolean }) {
  const show = useCanvas((s) => s.layout.show);
  const all = useCanvas((s) => s.entries);
  const things = all.filter((e) => e.asset.id === asset.id && isShown(e, show));
  const object = useCanvas((s) => s.game!.objects.find((o) => o.id === asset.object)!.name);
  const first = things.find((e) => e.item.draft) ?? things[0];
  const about = aboutOf(asset);
  return (
    <Row
      base={asset.id}
      called={`${asset.name}, ${KINDS[asset.type].one.toLowerCase()} of ${object}${about ? `, ${about}` : ""}`}
      about={asset.description}
      nothing={asset.items.length ? undefined : NOTHING}
    >
      <span className="thumb">{first ? <Thumb entry={first} /> : null}</span>
      <span className="name">
        {asset.name}
        {of && object.toLowerCase() !== asset.name.replaceAll("-", " ") && <small>{object}</small>}
      </span>
      {things.some((e) => e.item.off.length) && (
        <span role="img" aria-label="Has colors outside its palette" title="Has colors outside its palette" className="odd" />
      )}
      {about && <span className={asset.status === "not published" ? "todo" : "draft"}>{about}</span>}
      <KindIcon type={asset.type} size={17} />
    </Row>
  );
}

function SceneRow({ scene }: { scene: Scene | State }) {
  const state = isState(scene);
  const wrong = scene.newest.wrong.length > 0;
  return (
    <Row
      base={scene.ref}
      called={`${scene.name}, ${state ? "state of an object" : "scene"}${wrong ? ", can't play" : ""}`}
      about={scene.description || scene.id}
    >
      <SceneThumb scene={scene} />
      <span className="name">{state ? scene.short : scene.name}</span>
      {wrong && <span className="todo">can't play</span>}
      <span className="scenic">
        <Line name={state ? "object" : "scene"} size={17} />
      </span>
    </Row>
  );
}
