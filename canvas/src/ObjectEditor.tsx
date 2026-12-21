/* An object in the editor: its states, the one that's open with its pieces by the frames of the first, and beside it all that can be changed of what's picked. It's written at once. */
import { useEffect, useMemo, type CSSProperties, type KeyboardEvent } from "react";
import { AddPanel } from "./AddPanel.tsx";
import { BalanceButton, BalancePanel } from "./BalancePanel.tsx";
import { choose, cueOf, endAt, moveCue, moveTo, pickCue, show, shownOf, step } from "./editor.ts";
import { moveState, removePiece } from "./edits.ts";
import { Frame, useUsed } from "./Frame.tsx";
import { Wave } from "./Frames.tsx";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { compares, isScene, isState, kindOf } from "./layout.ts";
import { columnAt, columnsFor, fitted, frameAt, frameFrom, inRound, lanesOf, linesOf, momentAt, startOf, type Bar, type Columns } from "./lanes.ts";
import { Look } from "./Look.tsx";
import { soundsOf } from "./loud.ts";
import { Moved } from "./Moved.tsx";
import { Changed } from "./Name.tsx";
import { CuePanel, nameOf, NewCue, PiecePanel, typeOf } from "./PiecePanel.tsx";
import { FrameButtons, HearButton, Modes, PlayButton } from "./Player.tsx";
import { clock, exactly } from "./player.ts";
import { pick, scrub, seek, usePlayed, useScene } from "./scene.ts";
import { loudOf, set, stepOf, useCanvas } from "./store.ts";
import { Split } from "./Split.tsx";
import { NAMES, Row, Rule, Timeline, useSeen, useSlide } from "./Timeline.tsx";
import type { Entry, GameObject, Piece, Played, Stood, Thing } from "./types.ts";
import { Viewer } from "./Viewer.tsx";
import { AssetPanel, ObjectPanel, StatePanel } from "./WholePanel.tsx";

type Known = { object: GameObject; shows: string | null };

export function ObjectEditor({ object, shows }: Known) {
  useCanvas((s) => s.things);
  const mode = useCanvas((s) => s.layout.mode);
  const game = useCanvas((s) => s.game!);
  const { states, loose } = shownOf(object.id);
  const thing = useCanvas((s) => s.things.find((e) => e.id === shows));
  const played = usePlayed(shows);
  // It was published or thrown away since, so another version of it has taken its place, or it was deleted.
  const other = thing ? null : (loose.find((e) => e.asset.id === shows?.split("@")[0])?.id ?? states[0]?.id ?? loose[0]?.id);
  useEffect(() => {
    if (other) show(other);
  }, [other]);
  const listed = (list: Entry[]) => list.some((e) => "asset" in (thing ?? {}) && e.asset.id === (thing as Entry).asset.id);
  const alone = thing && "item" in thing && !listed(loose) ? [thing] : [];
  const lines = useMemo(() => (played ? linesOf(played) : null), [played]);
  return (
    <div className="desk">
      <nav aria-label="What it has" className="shelf">
        <States object={object} list={states} shows={shows} />
        <List title={states.length ? "In no state" : "Assets"} list={loose} shows={shows} />
        <List title="By itself" list={alone} shows={shows} />
      </nav>
      <div className="work">
        {played && thing && shows ? (
          <>
            <Viewer id={shows} name={isScene(thing) ? thing.scene.name : (thing as Entry).item.name} played={played} />
            {played.wrong.length > 0 && <p className="cannot">{played.wrong.join(". ")}</p>}
            {played.pieces?.[0] && lines ? (
              <Pieces
                key={shows}
                id={shows}
                object={object.id}
                balances={soundsOf(game, object).length > 0}
                thing={thing}
                played={played}
                pieces={played.pieces}
                lines={lines}
              />
            ) : (
              compares(thing, mode) && (
                <div className="deck">
                  <Modes thing={thing} />
                </div>
              )
            )}
          </>
        ) : (
          !other && <Empty object={object} />
        )}
      </div>
      <aside aria-label="What's picked" className="panel">
        <Picked object={object} thing={thing} played={played} lines={lines} />
      </aside>
    </div>
  );
}

/* Without a doc it can't have states, so what it is comes first. */
const startState = (object: GameObject) => (object.doc ? set({ asking: { what: "new-state", object } }) : useScene.setState({ picked: null, panel: "whole" }));

function Empty({ object }: { object: GameObject }) {
  return (
    <div className="empty">
      <p>There’s nothing in {object.name} yet.</p>
      <p className="soft">A state is one way that it looks and sounds, put together from any assets. Or describe an asset for your agent to make first.</p>
      <div>
        <button type="button" className="do yes" onClick={() => startState(object)}>
          <Line name="plus" size={17} />
          Add state
        </button>
        {object.doc && (
          <button type="button" className="do raised" onClick={() => set({ asking: { what: "new-asset", object } })}>
            <Line name="pen" size={16} />
            Add asset
          </button>
        )}
      </div>
    </div>
  );
}

type PickedProps = { object: GameObject; thing?: Thing; played: Played | null; lines: Lines | null };

/* What the panel at the right is for: what's picked, or else the state or the asset that's open, or all of the object. */
function Picked({ object, thing, played, lines }: PickedProps) {
  const panel = useScene((s) => s.panel);
  const key = useScene((s) => s.picked?.piece);
  const game = useCanvas((s) => s.game!);
  if (panel === "balance") return <BalancePanel key={object.id} groups={soundsOf(game, object)} of={`object:${object.id}`} />;
  if (panel === "whole" || !thing) return <ObjectPanel key={object.id} object={object} />;
  if (!isScene(thing)) return "item" in thing ? <AssetPanel key={thing.asset.id} asset={thing.asset} object={object} /> : null;
  if (!isState(thing.scene)) return null;
  const state = thing.scene;
  const [lead, ...rest] = played?.pieces ?? [];
  if (!lead || !lines) return <StatePanel key={state.ref} state={state} />;
  const { columns } = lines;
  if (panel === "add") return <AddPanel state={state} lead={lead} columns={columns} />;
  if (panel === "cue") return <NewCue state={state} lead={lead} columns={columns} />;
  const cue = cueOf(key);
  if (cue && lead.cues && cue in lead.cues) return <CuePanel key={cue} {...{ state, lead, rest, cue, columns }} />;
  const piece = rest.find((p) => p.key === key);
  if (piece) return <PiecePanel key={piece.key} {...{ state, piece, lead, columns }} length={played!.script!.length} />;
  return <StatePanel key={state.ref} state={state} lead={lead} columns={columns} />;
}

// ---------------------------------------------------------------- what it has

const isIt = (thing: Thing, shows: string | null) => ("item" in thing ? shows?.split("@")[0] === thing.asset.id : thing.id === shows);

/* They're dragged into another order, since the first is how the object is when nothing else is said. */
function States({ object, list, shows }: { object: GameObject; list: Stood[]; shows: string | null }) {
  const states = list.map((one) => one.scene).filter(isState);
  return (
    <>
      <div className="over-list">
        <h3>States</h3>
        <button type="button" className="do link" onClick={() => startState(object)}>
          <Line name="plus" size={17} />
          Add state
        </button>
      </div>
      {list.map((one, n) => (
        <Moved key={one.id} n={n} count={states.length} name={states[n].short} to={(to) => moveState(states[n], states[to])}>
          <Item one={one} shows={shows} />
        </Moved>
      ))}
      {list.length > 1 && <p className="soft">The first is how it looks when nothing else is said.</p>}
    </>
  );
}

function List({ title, list, shows }: { title: string; list: Entry[]; shows: string | null }) {
  if (!list.length) return null;
  return (
    <>
      <h3>{title}</h3>
      {list.map((one) => (
        <Item key={one.id} one={one} shows={shows} />
      ))}
    </>
  );
}

/* A click on the one that's open lets go of what's picked in it, and shows what there is to say of all of it. */
function Item({ one, shows }: { one: Stood | Entry; shows: string | null }) {
  const on = isIt(one, shows);
  const state = isScene(one) && isState(one.scene) ? one.scene : null;
  return (
    <button type="button" className="row on" aria-pressed={on} onClick={() => (on ? pick(null) : show(one.id))}>
      <span className="pic">
        <Look thing={one} size={42} live={on} />
      </span>
      <Icon of={kindOf(one)} size={16} />
      <span className="name">{state?.short ?? ("item" in one ? one.asset.name : one.scene.name)}</span>
      <Changed of={"item" in one ? one.asset : one} />
    </button>
  );
}

// ---------------------------------------------------------------- what comes on in a state, by its frames

type Lines = NonNullable<ReturnType<typeof linesOf>>;
/* `balances` is whether it has any sounds to have a balance of. */
type PiecesProps = { id: string; object: string; balances: boolean; thing: Thing; played: Played; pieces: Piece[]; lines: Lines };

function Pieces({ id, object, balances, thing, played, pieces, lines: { columns, track } }: PiecesProps) {
  const [lead, ...rest] = pieces;
  const script = played.script!;
  const assets = useCanvas((s) => s.game!.assets);
  const assetOf = (asset: string) => assets.find((a) => a.id === asset);
  const editable = id.startsWith("object:");
  const others = lead.sound ? [lead] : rest;
  const count = columnsFor(columns, others);
  const lanes = lanesOf(others, columns, count);
  const area = useUsed(columns.frames ? track : undefined);
  const picked = useScene((s) => s.picked);
  const piece = rest.find((p) => p.key === picked?.piece);
  const cue = cueOf(picked?.piece);
  const state = isScene(thing) && isState(thing.scene) ? thing.scene : null;
  const panel = useScene((s) => s.panel);
  const open = (panel: "add" | "cue") => useScene.setState({ picked: null, panel });
  const ends = columns.frames && !lead.loop && count > columns.starts.length;
  const width = (room: number) => fitted(count, room, area?.w ?? 44);
  const during = (t: number) => inRound(columns, lead, t);
  const one = columns.frames ? "frame" : "moment";
  const skips = Number(stepOf(script.length / 1000).toFixed(2));
  return (
    <>
      <Split />
      <div className="deck">
        <button type="button" className="tool square" aria-label="Back to the start" data-tip="Back to the start" onClick={() => scrub(0)}>
          <Line name="stop" />
        </button>
        <FrameButtons
          {...(lead.sound
            ? { go: (t, by) => t + by * skips * 1000, to: seek, back: `Back ${skips} s`, on: `Forward ${skips} s` }
            : { go: (t, by) => frameFrom(columns, during(t), by, count), back: `Previous ${one}`, on: `Next ${one}` })}
        >
          <PlayButton />
        </FrameButtons>
        <Now columns={columns} during={during} length={columns.frames && lead.loop ? columns.ends : script.length} />
        {script.sounds.length > 0 && <HearButton />}
        {balances && <BalanceButton />}
        <Modes thing={thing} />
      </div>
      <Timeline
        label="Its frames, and what comes on in them"
        long={(room) => count * width(room).wide}
        at={(t, long) => (Math.min(columnAt(columns, during(t)), count) * long) / count}
      >
        {(room) => {
          const { wide, every } = width(room);
          return (
            <>
              {ends && <i aria-hidden="true" className="ends" style={{ left: NAMES + columns.starts.length * wide }} />}
              <Row
                high={26}
                first
                head={
                  editable &&
                  columns.frames &&
                  !!lead.numbers?.length && (
                    <button type="button" className="do link" aria-pressed={panel === "cue"} onClick={() => open("cue")}>
                      <Line name="flag" size={15} />
                      Add cue
                    </button>
                  )
                }
              >
                <Rule to={(x) => momentAt(columns, x / wide)} />
                {ends && (
                  <span className="ends-at" style={{ left: columns.starts.length * wide + 6 }}>
                    ends {exactly(columns.ends)}
                  </span>
                )}
                {columns.frames
                  ? Object.keys(lead.cues ?? {}).map((name) => (
                      <Flag key={name} id={id} object={object} lead={lead} cue={name} columns={columns} wide={wide} on={name === cue} can={editable} />
                    ))
                  : columns.starts.map((ms, n) => n % Math.ceil(64 / wide) === 0 && <Mark key={ms} x={n * wide} ms={ms} />)}
              </Row>
              {columns.frames && track && (
                <Row name={nameOf(lead)} kind={typeOf(lead)} of={assetOf(lead.asset)} high={98}>
                  <Lit columns={columns} wide={wide} during={during} />
                  {columns.starts.map(
                    (_, n) =>
                      n % every === 0 && (
                        <button
                          key={n}
                          type="button"
                          className="frame"
                          style={{ left: n * wide, width: Math.min(every, columns.starts.length - n) * wide }}
                          aria-label={`Frame ${n + 1}`}
                          onClick={(e) => {
                            const into = e.detail ? Math.floor((e.clientX - e.currentTarget.getBoundingClientRect().left) / wide) : 0;
                            scrub(startOf(columns, Math.min(columns.starts.length - 1, n + into)));
                          }}
                        >
                          {area && <Frame track={track} cell={track.steps[n]?.[0] ?? 0} area={area} size={[every * wide - 4, 70]} />}
                          <span>{n + 1}</span>
                        </button>
                      ),
                  )}
                </Row>
              )}
              {lanes.map((lane) => (
                <Row key={lane.asset} name={lane.name} kind={typeOf(lane.bars[0].piece)} of={assetOf(lane.asset)} high={42}>
                  {lane.bars.map((bar) => (
                    <Block
                      key={bar.piece.key}
                      {...{ id, object, bar, columns, count, wide }}
                      on={bar.piece.key === piece?.key}
                      can={editable && bar.piece !== lead}
                    />
                  ))}
                </Row>
              ))}
              {state && (
                <button type="button" className="do raised add-to" aria-pressed={panel === "add"} onClick={() => open("add")}>
                  <Line name="plus" size={17} />
                  Add to {state.short}
                </button>
              )}
            </>
          );
        }}
      </Timeline>
    </>
  );
}

const Mark = ({ x, ms }: { x: number; ms: number }) => (
  <button type="button" className="mark-at" style={{ left: x }} onClick={() => seek(ms)}>
    {clock(ms)}
  </button>
);

type During = { columns: Columns; during: (t: number) => number };

function Now({ columns, during, length }: During & { length: number }) {
  const n = useScene((s) => frameAt(columns, during(s.t ?? 0)));
  const at = useScene((s) => exactly(Math.min(length, during(s.t ?? 0))));
  return (
    <>
      <span className="count-of">
        {at} of {exactly(length)}
      </span>
      {columns.frames && (
        <span className="soft">
          Frame {n + 1} of {columns.starts.length}
        </span>
      )}
    </>
  );
}

/* Which frame is shown. */
function Lit({ columns, wide, during }: During & { wide: number }) {
  const n = useScene((s) => frameAt(columns, during(s.t ?? 0)));
  return <i aria-hidden="true" className="lit-frame" style={{ left: n * wide, width: wide }} />;
}

const keys = (go: () => void, by: (by: 1 | -1) => void, remove?: () => void) => (e: KeyboardEvent) => {
  if (e.key === "Enter" || e.key === " ") go();
  else if (remove && (e.key === "Delete" || e.key === "Backspace")) remove();
  else if (e.key === "ArrowLeft" || e.key === "ArrowRight") by(e.key === "ArrowLeft" ? -1 : 1);
  else return;
  e.preventDefault();
  e.stopPropagation();
};

type BlockProps = { id: string; object: string; bar: Bar; columns: Columns; count: number; wide: number; on: boolean; can: boolean };

/* One time that a piece is there. It's dragged from frame to frame. */
function Block({ id, object, bar: { piece, from, to }, columns, count, wide, on, can }: BlockProps) {
  const entry = useCanvas((s) => s.entries.find((e) => e.item.file === piece.file));
  const target = (by: number) => Math.min(count - 1, Math.max(0, Math.round(from + by)));
  const pick = () => can && choose(object, piece);
  const { by, grab } = useSlide(wide, (by) => void moveTo(id, piece, columns, target(by)), pick, can);
  const left = (by ? target(by) : from) * wide;
  const ref = useSeen(on);
  const width = Math.max(28, (to - from) * wide - 2);
  const balance = useCanvas(() => loudOf(piece.asset));
  const loud = { "--color": KINDS[typeOf(piece)].color, "--loud": Math.max(0.15, (piece.volume ?? 1) * balance) } as CSSProperties;
  return (
    <>
      <button
        ref={ref}
        type="button"
        className={`block ${piece.sound ? "sounds" : "shows"}${can ? "" : " still"}`}
        style={{ left, width, ...loud }}
        aria-pressed={on}
        aria-label={`${nameOf(piece)}, from ${columns.frames ? `frame ${frameAt(columns, piece.comes) + 1}` : clock(piece.comes)}`}
        onKeyDown={
          can
            ? keys(
                pick,
                (by) => void step(id, piece, columns, by),
                () => void removePiece(id, piece.key),
              )
            : undefined
        }
        {...grab}
      >
        {entry?.item.sound ? <Wave entry={entry} /> : entry ? <Look thing={entry} size={30} live={false} /> : null}
        {!piece.sound && width > 90 && <span>{nameOf(piece)}</span>}
      </button>
      {can && piece.cut && !by && <End {...{ id, piece, columns, wide }} left={left + width} />}
    </>
  );
}

/* Where one ends whose doc says when it does. */
function End({ id, piece, columns, wide, left }: { id: string; piece: Piece; columns: Columns; wide: number; left: number }) {
  const column = columnAt(columns, piece.comes + piece.ms!);
  const target = (by: number) => Math.max(Math.floor(columnAt(columns, piece.comes)) + 1, Math.round(column + by));
  const { by, grab } = useSlide(
    wide,
    (by) => void endAt(id, piece, columns, target(by)),
    () => {},
    true,
  );
  return (
    <button
      type="button"
      className="end-of"
      style={{ left: left - 10 + (by ? (target(by) - column) * wide : 0) }}
      aria-label={`Where ${nameOf(piece)} ends. Move it with the arrow keys`}
      data-tip="Drag it to change how long it lasts"
      onKeyDown={keys(
        () => {},
        (by) => void endAt(id, piece, columns, target(by)),
      )}
      {...grab}
    />
  );
}

// ---------------------------------------------------------------- cues

type FlagProps = { id: string; object: string; lead: Piece; cue: string; columns: Columns; wide: number; on: boolean; can: boolean };

/* A moment of the animation that others wait for. */
function Flag({ id, object, lead, cue, columns, wide, on, can: may }: FlagProps) {
  const frame = frameAt(columns, lead.cues![cue]);
  const can = may && !!lead.numbers?.length;
  const target = (by: number) => Math.min(columns.starts.length - 1, Math.max(0, frame + by));
  const pick = () => pickCue(object, lead.asset, cue, lead.cues![cue]);
  const { by, grab } = useSlide(wide, (by) => void moveCue(id, lead, cue, target(by)), pick, can);
  return (
    <button
      type="button"
      className={`flag${can ? "" : " still"}`}
      style={{ left: target(by) * wide }}
      aria-pressed={on}
      aria-label={`${cue}, a cue on frame ${frame + 1}`}
      onKeyDown={can ? keys(pick, (by) => void moveCue(id, lead, cue, target(by), true)) : undefined}
      {...grab}
    >
      <Line name="flag" size={14} />
      {cue}
    </button>
  );
}
