/* An object in the editor: its states, and the one that's open with its pieces by the frames of the first. When, where and how loud each comes on is changed here, and written at once. */
import { useEffect, useMemo, type CSSProperties, type KeyboardEvent } from "react";
import { choose, moveCue, moveTo, show, shownOf, step } from "./editor.ts";
import { Num, Share } from "./Fields.tsx";
import { Frame, useUsed } from "./Frame.tsx";
import { Wave } from "./Frames.tsx";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { compares, isState, kindOf } from "./layout.ts";
import { columnAt, columnsFor, columnsOf, fitted, frameAt, frameFrom, lanesOf, startOf, tieOf, waitingFor, type Bar, type Columns } from "./lanes.ts";
import { Look } from "./Look.tsx";
import { Changed } from "./Name.tsx";
import { FrameButtons, HearButton, Modes, PlayButton, UndoButton } from "./Player.tsx";
import { clock } from "./player.ts";
import { scrub, tryOut, usePlayed, useScene } from "./scene.ts";
import { useCanvas } from "./store.ts";
import { Row, Timeline, useSlide } from "./Timeline.tsx";
import type { AssetType, Entry, Piece, Played, Stood, Thing } from "./types.ts";
import { Viewer } from "./Viewer.tsx";

export function ObjectEditor({ object, shows }: { object: string; shows: string }) {
  useCanvas((s) => s.things);
  const mode = useCanvas((s) => s.layout.mode);
  const { states, loose } = shownOf(object);
  const thing = useCanvas((s) => s.things.find((e) => e.id === shows));
  const played = usePlayed(shows);
  // It was published or thrown away since, so another version of it has taken its place.
  const other = thing ? null : (loose.find((e) => e.asset.id === shows.split("@")[0])?.id ?? states[0]?.id ?? loose[0]?.id);
  useEffect(() => {
    if (other) show(other);
  }, [other]);
  const listed = (list: Entry[]) => list.some((e) => "asset" in (thing ?? {}) && e.asset.id === (thing as Entry).asset.id);
  const alone = thing && "item" in thing && !listed(loose) ? [thing] : [];
  return (
    <div className="desk">
      <nav aria-label="What it has" className="shelf">
        <List title="States" list={states} shows={shows} />
        <List title={states.length ? "In no state" : "Assets"} list={loose} shows={shows} />
        <List title="By itself" list={alone} shows={shows} />
      </nav>
      <div className="work">
        {played && thing && (
          <>
            <Viewer id={shows} name={thing && "scene" in thing ? thing.scene.name : (thing as Entry).item.name} played={played} />
            {played.wrong.length > 0 && <p className="cannot">{played.wrong.join(". ")}</p>}
            {played.pieces?.[0] && played.script ? (
              <Pieces key={shows} id={shows} object={object} thing={thing} played={played} pieces={played.pieces} />
            ) : (
              compares(thing, mode) && (
                <div className="deck">
                  <Modes thing={thing} />
                </div>
              )
            )}
          </>
        )}
      </div>
    </div>
  );
}

const isIt = (thing: Thing, shows: string) => ("item" in thing ? shows.split("@")[0] === thing.asset.id : thing.id === shows);

function List({ title, list, shows }: { title: string; list: (Stood | Entry)[]; shows: string }) {
  if (!list.length) return null;
  return (
    <>
      <h3>{title}</h3>
      {list.map((one) => {
        const on = isIt(one, shows);
        const state = "scene" in one && isState(one.scene) ? one.scene : null;
        const sounds = state?.newest.pieces?.slice(1).map((p) => p.sound) ?? [];
        return (
          <button key={one.id} type="button" className="row on" aria-pressed={on} onClick={() => !on && show(one.id)}>
            <span className="pic">
              <Look thing={one} size={42} live={on} />
            </span>
            <span className="name">{state?.short ?? ("item" in one ? one.asset.name : one.scene.name)}</span>
            <Changed of={"item" in one ? one.asset : one} />
            {sounds.includes(false) && <Icon of="effect" size={14} />}
            {sounds.includes(true) && <Icon of="sfx" size={14} />}
            {!state && <Icon of={kindOf(one)} size={14} />}
          </button>
        );
      })}
    </>
  );
}

const typeOf = (piece: Piece) => piece.asset.split("/")[2] as AssetType;
const nameOf = (piece: Piece) => piece.asset.split("/")[1];

type PiecesProps = { id: string; object: string; thing: Thing; played: Played; pieces: Piece[] };

function Pieces({ id, object, thing, played, pieces }: PiecesProps) {
  const [lead, ...rest] = pieces;
  const script = played.script!;
  const assets = useCanvas((s) => s.game!.assets);
  const assetOf = (asset: string) => assets.find((a) => a.id === asset);
  const editable = id.startsWith("object:");
  const track = script.tracks.find((t) => t.asset === lead.asset && !t.piece);
  const steps = track?.steps;
  const columns = useMemo(() => columnsOf(lead, script.length, steps), [lead, script.length, steps]);
  const others = lead.sound ? [lead] : rest;
  const count = columnsFor(columns, others);
  const lanes = lanesOf(others, columns, count);
  const area = useUsed(columns.frames ? track : undefined);
  const picked = useScene((s) => s.picked);
  const piece = rest.find((p) => p.key === picked?.piece);
  const cue = lead.cues && picked?.piece?.startsWith(CUE) ? picked.piece.slice(CUE.length) : null;
  const width = (room: number) => fitted(count, room, area?.w ?? 44);
  /* One that goes on and on is played a few times over, which are all the same here. */
  const during = (t: number) => (columns.frames && lead.loop ? t % columns.ends : t);
  return (
    <>
      <div className="deck">
        <FrameButtons go={(t, by) => frameFrom(columns, during(t), by, count)} one={columns.frames ? "frame" : "moment"}>
          <PlayButton />
        </FrameButtons>
        <Now columns={columns} during={during} />
        {script.sounds.length > 0 && <HearButton />}
        <Modes thing={thing} />
        <UndoButton />
      </div>
      {editable && (rest.length > 0 || cue) && (
        <div className="tune" role="group" aria-label="What's picked">
          {piece ? (
            <Tune id={id} piece={piece} columns={columns} />
          ) : cue && cue in lead.cues! ? (
            <Cue id={id} object={object} lead={lead} rest={rest} cue={cue} columns={columns} />
          ) : (
            <span className="soft">Click an effect or a sound to change when and where it comes on, or drag it</span>
          )}
        </div>
      )}
      <Timeline
        label="Its frames, and what comes on in them"
        long={(room) => count * width(room).wide}
        at={(t, long) => (Math.min(columnAt(columns, during(t)), count) * long) / count}
      >
        {(room) => {
          const { wide, every } = width(room);
          return (
            <>
              <Row high={24}>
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
            </>
          );
        }}
      </Timeline>
    </>
  );
}

const Mark = ({ x, ms }: { x: number; ms: number }) => (
  <button type="button" className="mark-at" style={{ left: x }} onClick={() => scrub(ms)}>
    {clock(ms)}
  </button>
);

type During = { columns: Columns; during: (t: number) => number };

function Now({ columns, during }: During) {
  const n = useScene((s) => frameAt(columns, during(s.t ?? 0)));
  const at = useScene((s) => clock(during(s.t ?? 0)));
  return <span className="count-of">{columns.frames ? `Frame ${n + 1} of ${columns.starts.length}` : at}</span>;
}

/* Which frame is shown. */
function Lit({ columns, wide, during }: During & { wide: number }) {
  const n = useScene((s) => frameAt(columns, during(s.t ?? 0)));
  return <i aria-hidden="true" className="lit-frame" style={{ left: n * wide, width: wide }} />;
}

const keys = (go: () => void, by: (by: 1 | -1) => void) => (e: KeyboardEvent) => {
  if (e.key === "Enter" || e.key === " ") go();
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
  const width = Math.max(28, (to - from) * wide - 2);
  const loud = { "--color": KINDS[typeOf(piece)].color, "--loud": Math.max(0.15, piece.volume ?? 1) } as CSSProperties;
  return (
    <button
      type="button"
      className={`block ${piece.sound ? "sounds" : "shows"}${can ? "" : " still"}`}
      style={{ left, width, ...loud }}
      aria-pressed={on}
      aria-label={`${nameOf(piece)}, from ${columns.frames ? `frame ${frameAt(columns, piece.comes) + 1}` : clock(piece.comes)}`}
      onKeyDown={can ? keys(pick, (by) => void step(id, piece, columns, by)) : undefined}
      {...grab}
    >
      {entry?.item.sound ? <Wave entry={entry} /> : entry ? <Look thing={entry} size={30} live={false} /> : null}
      {!piece.sound && width > 90 && <span>{nameOf(piece)}</span>}
    </button>
  );
}

// ---------------------------------------------------------------- cues

const CUE = "cue:"; // a cue is picked as if it were a piece, since only one of all those is

type FlagProps = { id: string; object: string; lead: Piece; cue: string; columns: Columns; wide: number; on: boolean; can: boolean };

const pickCue = (object: string, lead: Piece, cue: string) => {
  useScene.setState({ picked: { key: object, object, asset: lead.asset, piece: CUE + cue } });
  scrub(lead.cues![cue]);
};

/* A moment of the animation that others wait for. */
function Flag({ id, object, lead, cue, columns, wide, on, can: may }: FlagProps) {
  const frame = frameAt(columns, lead.cues![cue]);
  const can = may && !!lead.numbers?.length;
  const target = (by: number) => Math.min(columns.starts.length - 1, Math.max(0, frame + by));
  const pick = () => pickCue(object, lead, cue);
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
      {cue}
    </button>
  );
}

const some = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/* A cue belongs to the animation, so moving it is felt wherever that's used. */
function Cue({ id, lead, rest, cue, columns }: { id: string; object: string; lead: Piece; rest: Piece[]; cue: string; columns: Columns }) {
  const asset = useCanvas((s) => s.game!.assets.find((a) => a.id === lead.asset));
  const states = useCanvas((s) => s.game!.states);
  const what = `${nameOf(lead)}.${cue}`;
  const here = waitingFor(rest, what).length;
  const others = states.filter((s) => s.ref !== id && s.pieces.some((p) => p.shows === lead.shows) && waitingFor(s.pieces, what).length);
  const both = !!asset?.items.some((i) => i.draft) && asset.items.some((i) => !i.draft);
  const frame = frameAt(columns, lead.cues![cue]);
  const go = (by: number) => void moveCue(id, lead, cue, Math.min(columns.starts.length - 1, Math.max(0, frame + by)), true);
  return (
    <>
      <b className="what-is">
        <Line name="flag" size={17} />
        {cue}
      </b>
      <Stepper says="On frame" what={cue} value={`${frame + 1}`} go={go} />
      <span className="soft">
        {here ? `Moves ${some(here, "piece")} here` : "Nothing here waits for it"}
        {others.length > 0 && `, and in ${others.map((s) => s.name).join(", ")}`}, and whatever waits for it in a scene.
        {both && <span className="warn"> The published version and the draft share it, so look at both.</span>}
      </span>
    </>
  );
}

// ---------------------------------------------------------------- the piece that's picked

function Stepper({ says, what, value, go }: { says: string; what: string; value: string; go: (by: 1 | -1) => void }) {
  return (
    <span className="stepper">
      {says}
      <button type="button" className="do" aria-label="Earlier" data-tip={`Have ${what} come earlier`} onClick={() => go(-1)}>
        <Line name="earlier" size={17} />
      </button>
      <b>{value}</b>
      <button type="button" className="do" aria-label="Later" data-tip={`Have ${what} come later`} onClick={() => go(1)}>
        <Line name="later" size={17} />
      </button>
    </span>
  );
}

function Tune({ id, piece, columns }: { id: string; piece: Piece; columns: Columns }) {
  const tie = tieOf(piece.after);
  const column = columnAt(columns, piece.comes);
  const on = columns.frames
    ? column >= columns.starts.length
      ? `${clock(piece.comes)}, after the last`
      : `${frameAt(columns, piece.comes) + 1}`
    : clock(piece.comes);
  const { follows } = piece;
  const place = follows ? (piece.offset ?? [0, 0]) : piece.place;
  const put = (to: [number, number]) => void tryOut(id, piece.key, follows ? { offset: to } : { at: to }, true);
  /* What it goes by. It's as long as it is, so it's last. */
  const by = [
    tie ? `Waits for ${tie.to.split(".").at(-1)}${tie.off ? ` ${tie.off > 0 ? "+" : "-"} ${Math.abs(tie.off)} ms` : ""}` : "",
    follows ? `${tie ? "goes" : "Goes"} along with ${follows}, and X and Y are from there` : "",
  ].filter(Boolean);
  return (
    <>
      <b className="what-is">
        <Icon of={typeOf(piece)} size={18} />
        {nameOf(piece)}
      </b>
      <Stepper says={columns.frames ? "From frame" : "From"} what="it" value={on} go={(by) => void step(id, piece, columns, by)} />
      {piece.sound ? (
        <Share name="volume" value={piece.volume ?? 1} set={(volume) => void tryOut(id, piece.key, { volume })} />
      ) : (
        <>
          {place && (
            <>
              <Num name="X" value={place[0]} set={(x) => put([x, place[1]])} />
              <Num name="Y" value={place[1]} set={(y) => put([place[0], y])} />
            </>
          )}
          <button
            type="button"
            className="do"
            aria-pressed={!!piece.behind}
            data-tip={piece.behind ? "Draw it in front" : "Draw it behind the animation, not in front"}
            onClick={() => void tryOut(id, piece.key, { behind: piece.behind ? null : true })}
          >
            <Line name="behind" size={16} />
            Behind
          </button>
        </>
      )}
      {by.length > 0 && <span className="soft">{by.join(", ")}</span>}
    </>
  );
}
