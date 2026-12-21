/* All that a state's doc can say of one of its pieces, and of a cue of what leads it. What's changed here is tried at once, and written. */
import { useState } from "react";
import { flushSync } from "react-dom";
import { toMissing } from "./Ask.tsx";
import { Volume } from "./BalancePanel.tsx";
import { canShow, idFrom, isSound, spotsOf } from "./changing.ts";
import { pickCue, moveCue, step } from "./editor.ts";
import { removePiece, sayCues, swapPiece } from "./edits.ts";
import { Field, Num } from "./Fields.tsx";
import { Icon, Line } from "./kinds.tsx";
import { columnAt, columnOf, frameAt, inRound, tieOf, waitingFor, type Columns } from "./lanes.ts";
import { Sways, Turned } from "./MotionParts.tsx";
import { Part, Swap, Top, Way } from "./Panel.tsx";
import { exactly } from "./player.ts";
import { tryOut, useScene } from "./scene.ts";
import { useCanvas } from "./store.ts";
import type { AssetType, Piece, PieceTried, State } from "./types.ts";

export const typeOf = (piece: Piece) => piece.asset.split("/")[2] as AssetType;
export const nameOf = (piece: Piece) => piece.asset.split("/")[1];
const ownerOf = (piece: Piece) => piece.asset.split("/")[0];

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

type PieceProps = { state: State; piece: Piece; lead: Piece; columns: Columns; length: number };

export function PiecePanel({ state, piece, lead, columns, length }: PieceProps) {
  const id = state.ref;
  const put = (what: PieceTried, nudged = false) => tryOut(id, piece.key, what, nudged);
  return (
    <>
      <Top kind={<Icon of={typeOf(piece)} size={20} />} name={nameOf(piece)}>
        In {state.short}, from {exactly(piece.comes)} {piece.ms === null ? "on" : `to ${exactly(piece.comes + piece.ms)}`}
      </Top>
      <div className="parts">
        <Part title="Comes on">
          <Swap
            kind={typeOf(piece)}
            name={nameOf(piece)}
            object={state.object}
            now={piece.asset}
            fits={(a) => canShow(a) && isSound(a) === piece.sound}
            pick={(a) => void swapPiece(id, piece.key, a)}
          />
        </Part>
        <Starts {...{ id, piece, lead, columns, put }} />
        <Ends {...{ piece, length, put }} />
        {piece.sound ? (
          <Volume where={state.short} asset={piece.asset} type={typeOf(piece)} value={piece.volume ?? 1} set={(volume) => void put({ volume })} />
        ) : (
          <>
            <Place {...{ piece, lead, put }} />
            <Part title="Look">
              <div className="ways-of">
                <button type="button" className="do" aria-pressed={!!piece.flip} onClick={() => void put({ flip: piece.flip ? null : true })}>
                  <Line name="mirror" size={17} />
                  Mirrored
                </button>
                <button
                  type="button"
                  className="do"
                  aria-pressed={!!piece.behind}
                  data-tip={`Draw it behind ${nameOf(lead)}, not in front`}
                  onClick={() => void put({ behind: piece.behind ? null : true })}
                >
                  <Line name="behind" size={17} />
                  Behind
                </button>
                <Turned turn={piece.turn} put={(turn) => put({ turn })} />
              </div>
            </Part>
            <Sways sways={piece.sways} put={put} />
          </>
        )}
        <button type="button" className="do harms" data-tip="The asset itself stays" onClick={() => void removePiece(id, piece.key)}>
          <Line name="trash" size={17} />
          Remove from {state.short}
        </button>
      </div>
    </>
  );
}

type Put = (what: PieceTried, nudged?: boolean) => unknown;

/* `after` in the doc: nothing, so many ms, or a cue and how many ms from that. */
function Starts({ id, piece, lead, columns, put }: { id: string; piece: Piece; lead: Piece; columns: Columns; put: Put }) {
  const tie = tieOf(piece.after);
  const waits = !tie && !!piece.after;
  const cues = Object.keys(lead.cues ?? {}).map((cue) => `${lead.key}.${cue}`);
  if (tie && !cues.includes(tie.to)) cues.push(tie.to); // another piece's
  const off = (ms: number) => put({ after: ms ? `${tie!.to} ${ms < 0 ? "-" : "+"} ${Math.abs(ms)}` : tie!.to }, true);
  const last = columnAt(columns, piece.comes) >= columns.starts.length;
  return (
    <Part title="Starts">
      <div role="group" aria-label="When it starts" className="ways-of down">
        <Way icon="play" on={!tie && !waits} set={() => put({ after: null })}>
          With the state
        </Way>
        <Way icon="wait" on={waits} set={() => put({ after: piece.comes || 100 })}>
          After a time
        </Way>
        {cues.map((to) => (
          <Way key={to} icon="flag" on={tie?.to === to} set={() => put({ after: to })}>
            On {to.split(".")[0].replaceAll("-", " ")}’s {to.split(".")[1]}
          </Way>
        ))}
      </div>
      {tie && <Num name="Later by" unit="ms" step={10} value={tie.off} set={off} />}
      {waits && <Num name="Waits" unit="ms" step={10} min={1} value={Number(piece.after)} set={(after) => put({ after }, true)} />}
      {columns.frames && (
        <Stepper
          says={last ? `After ${nameOf(lead)}’s last frame` : "On frame"}
          what="it"
          value={last ? "" : `${frameAt(columns, piece.comes) + 1}`}
          go={(by) => void step(id, piece, columns, by)}
        />
      )}
    </Part>
  );
}

/* `ms` in the doc. Without it, it's there for as long as it plays. */
function Ends({ piece, length, put }: { piece: Piece; length: number; put: Put }) {
  const long = piece.ms ?? Math.max(1, length - piece.comes);
  if (piece.cut)
    return (
      <Part title="Ends">
        <Num name="After" unit="ms" step={50} min={1} value={long} set={(ms) => put({ ms }, true)} />
        <button type="button" className="do link" onClick={() => put({ ms: null })}>
          Let it go on for as long as it does by itself
        </button>
      </Part>
    );
  return (
    <Part title="Ends">
      <span className="inline">
        {piece.ms === null ? "With the state" : `Once it has played, ${exactly(piece.ms)}`}
        <button type="button" className="do link" onClick={() => put({ ms: long })}>
          Change
        </button>
      </span>
    </Part>
  );
}

/* `at`, or `follows` with its `offset`. Both are in the first piece's own frame. */
function Place({ piece, lead, put }: { piece: Piece; lead: Piece; put: Put }) {
  const game = useCanvas((s) => s.game!);
  const spots = spotsOf(game, ownerOf(lead)).map((a) => a.name);
  const { follows, place } = piece;
  if (follows && !spots.includes(follows)) spots.push(follows);
  const at = follows ? (piece.offset ?? [0, 0]) : place;
  const go = (to: [number, number]) => put(follows ? { offset: to } : { at: to }, true);
  return (
    <Part title="Place">
      {spots.length > 0 && (
        <div role="group" aria-label="Where it is" className="ways-of">
          <Way icon="spot" on={!follows} set={() => put({ follows: null, offset: null, at: place ?? null })}>
            Stays there
          </Way>
          {spots.map((spot) => (
            <Way key={spot} icon="turn" on={follows === spot} set={() => put({ follows: spot, at: null, offset: null })}>
              Goes with {spot.replaceAll("-", " ")}
            </Way>
          ))}
        </div>
      )}
      {at ? (
        <span className="inline">
          {follows && "Off by"}
          <Num name="X" value={at[0]} set={(x) => go([x, at[1]])} />
          <Num name="Y" value={at[1]} set={(y) => go([at[0], y])} />
        </span>
      ) : (
        <span className="soft">It has no place while {follows ? follows.replaceAll("-", " ") : nameOf(lead)} isn’t there.</span>
      )}
      <span className="soft">Or drag it in the picture.</span>
    </Part>
  );
}

// ---------------------------------------------------------------- cues

const some = (n: number, one: string) => `${n} ${n === 1 ? one : `${one}s`}`;

type CueProps = { state: State; lead: Piece; rest: Piece[]; cue: string; columns: Columns };

/* A cue belongs to the animation, so moving it is felt wherever that's used. */
export function CuePanel({ state, lead, rest, cue, columns }: CueProps) {
  const asset = useCanvas((s) => s.game!.assets.find((a) => a.id === lead.asset));
  const states = useCanvas((s) => s.game!.states);
  const what = `${nameOf(lead)}.${cue}`;
  const here = waitingFor(rest, what).length;
  const others = states.filter((s) => s.ref !== state.ref && s.pieces.some((p) => p.shows === lead.shows) && waitingFor(s.pieces, what).length);
  const both = !!asset?.items.some((i) => i.draft) && asset.items.some((i) => !i.draft);
  const frame = frameAt(columns, lead.cues![cue]);
  const go = (by: number) => void moveCue(state.ref, lead, cue, Math.min(columns.starts.length - 1, Math.max(0, frame + by)), true);
  const remove = async () => {
    const said = await sayCues(state.object, lead.asset, (cues) => Object.fromEntries(Object.entries(cues).filter(([name]) => name !== cue)));
    if (said.ok) useScene.setState({ picked: null });
  };
  return (
    <>
      <Top kind={<Line name="flag" size={20} />} name={cue}>
        A cue in {nameOf(lead)}, at {exactly(lead.cues![cue])}
      </Top>
      <div className="parts">
        <Part title="Comes">
          <Stepper says="On frame" what={cue} value={`${frame + 1}`} go={go} />
          <span className="soft">Or drag it to another frame.</span>
        </Part>
        <Part title="What waits for it">
          <span>
            {here ? `${some(here, "piece")} here` : "Nothing here"}
            {others.length > 0 && `, and in ${others.map((s) => s.name).join(", ")}`}. Whatever waits for it in a scene moves along too.
          </span>
          {both && <span className="warn">The published version and the draft share it, so look at both.</span>}
        </Part>
        <button type="button" className="do harms" onClick={() => void remove()}>
          <Line name="trash" size={17} />
          Remove this cue
        </button>
      </div>
    </>
  );
}

/* A name for the frame that's shown. */
export function NewCue({ state, lead, columns }: { state: State; lead: Piece; columns: Columns }) {
  const [name, setName] = useState("");
  const frame = useScene((s) => frameAt(columns, inRound(columns, lead, s.t ?? 0)));
  const id = idFrom(name);
  const [asked, setAsked] = useState(false);
  const taken = !!id && id in (lead.cues ?? {});
  const wrong = taken ? `${nameOf(lead)} has a cue called ${id} already.` : asked && !id ? "It needs a name, with letters or numbers in it." : "";
  const make = async () => {
    const said = await sayCues(state.object, lead.asset, (cues) => ({ ...cues, [id]: lead.numbers![frame] }));
    if (said.ok) pickCue(state.object, lead.asset, id, columnOf(columns, columns.starts[frame]).from);
  };
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (id && !taken) return void make();
        flushSync(() => setAsked(true));
        toMissing(e.currentTarget);
      }}
    >
      <Top kind={<Line name="flag" size={20} />} name="Add cue">
        A moment of {nameOf(lead)} that sounds and effects can wait for
      </Top>
      <div className="parts">
        <Field name="Name" wrong={wrong} note="Such as land, for the moment that it lands">
          <input type="text" autoFocus aria-invalid={!!wrong} value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <Part title="Comes">
          <span>On frame {frame + 1}, the one that’s shown. Go to another one to have it there.</span>
        </Part>
        <div className="answers">
          <button type="button" className="do" onClick={() => useScene.setState({ panel: null })}>
            Cancel
          </button>
          <button type="submit" className="do yes">
            Add cue
          </button>
        </div>
      </div>
    </form>
  );
}
