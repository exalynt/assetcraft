/* At the right of the editor for one thing in a step of a scene: what one that's in it does there, or what comes on by itself. */
import { Volume } from "./BalancePanel.tsx";
import { canShow, isSound, refOf } from "./changing.ts";
import { openFrom } from "./editor.ts";
import { removeAct, setAct } from "./edits.ts";
import { NumLater } from "./Fields.tsx";
import { Icon, Line } from "./kinds.tsx";
import { tieOf } from "./lanes.ts";
import { EaseWays, Scrolls, Turned } from "./MotionParts.tsx";
import { Part, Swap, Top, Way } from "./Panel.tsx";
import { exactly } from "./player.ts";
import { wornBy, Wears, type Doing } from "./ScenePanel.tsx";
import { actAt, addedAt, calledIn, cuesFor, doesMore, standsAt, stepsOf, VIEW, withWorn, type Spot, type With } from "./scripting.ts";
import { SwapShown, useOptions } from "./Showing.tsx";
import { useCanvas } from "./store.ts";
import type { SaidAct, SaidAdded, StepPlayed } from "./types.ts";

type Put = (what: With<SaidAct & SaidAdded>, cues?: string[]) => Promise<unknown>;
type Of = Doing & { step: number; act: Spot };

/* When it's there, in ms from the scene's start. */
const whenOf = (part: StepPlayed | undefined, act: Spot) => (act.who === null ? part?.adds[act.n] : part?.acts.find((a) => a.who === act.who && a.n === act.n));
const fromTo = (played: ReturnType<typeof whenOf>) =>
  !played ? "" : played.ms === null ? `, from ${exactly(played.at)} on` : played.ms ? `, from ${exactly(played.at)} to ${exactly(played.at + played.ms)}` : `, at ${exactly(played.at)}`; // prettier-ignore

/* What one that's in the scene does in a step. */
export function ActPanel({ scene, doc, played, step, act: spot }: Of) {
  const game = useCanvas((s) => s.game!);
  const options = useOptions();
  const who = spot.who!;
  const act = actAt(stepsOf(doc)[step], spot);
  const one = played.objects?.find((o) => o.key === who);
  const part = played.script?.parts?.[step];
  if (!act || !one) return null;
  const put: Put = (what, cues) => setAct(scene.ref, step, spot, what, cues);
  const now = act.play ? `object:${one.object}#${act.play}` : null;
  const lasts = now ? options.lasts(now) : null;
  const long = whenOf(part, spot)?.ms || 1000;
  const swap = (ref: string | null, id?: string) => {
    if (!ref) return put({ play: null, stay: null, ms: act.to ? long : null }, []);
    const next = options.lasts(ref);
    return put({ play: id, ms: next.ms === null || (act.to && act.ms) ? long : null }, next.cues);
  };
  /* Whether it still does something without these, since it has to. */
  const besides = (...keys: (keyof SaidAct)[]) => !!now || doesMore(Object.fromEntries(Object.entries(act).filter(([key]) => !keys.includes(key as keyof SaidAct)))); // prettier-ignore
  const turns = act.turn !== undefined;
  const timed = !!now || turns; // how long it takes, also when it goes nowhere
  const stands = standsAt(doc, who, one.at, step, spot.n);
  const further: [number, number] = [stands[0] + (stands[0] > doc.size[0] / 2 ? -40 : 40), stands[1]];
  return (
    <>
      <Top kind={<Icon of="object" size={20} />} name={calledIn(game, played.objects ?? [], who)}>
        In step {step + 1}
        {fromTo(whenOf(part, spot))}
      </Top>
      <div className="parts">
        <Part title="Plays">
          <SwapShown
            options={options.of(one.object, (a) => !isSound(a))}
            now={now}
            none={doesMore(act) ? "Nothing new" : undefined}
            pick={(o) => void swap(o?.ref ?? null, o?.id)}
          />
        </Part>
        <Starts {...{ part, spot, after: act.after, put, played }} />
        {(now || act.to || turns) && (
          <Part title="Ends">
            {act.ms !== undefined || lasts?.ms === null ? (
              <>
                <NumLater name="After" unit="ms" step={50} min={1} value={act.ms ?? long} set={(ms) => put({ ms })} />
                {(lasts ? lasts.ms !== null : !act.to) && (
                  <button type="button" className="do link" onClick={() => void put({ ms: null, ...(lasts ? {} : { ease: null }) })}>
                    {lasts ? "Let it play to its end" : "Do it at once"}
                  </button>
                )}
              </>
            ) : (
              <span className="inline">
                {now ? `Once it has played, ${exactly(long)}` : "At once"}
                <button type="button" className="do link" onClick={() => void put({ ms: long })}>
                  Change
                </button>
              </span>
            )}
            {now && (
              <div className="ways-of" role="group" aria-label="What it does after that">
                <Way icon="undo" on={!act.stay} set={() => void put({ stay: null })}>
                  Then goes back
                </Way>
                <Way icon="pause" on={!!act.stay} set={() => void put({ stay: true })}>
                  {lasts?.ms === null ? "Stays like that" : "Holds its last frame"}
                </Way>
              </div>
            )}
          </Part>
        )}
        <Part title="Place">
          <div className="ways-of" role="group" aria-label="Where it is">
            {besides("to", "at") && (
              <Way
                icon="spot"
                on={!act.to && !act.at}
                set={() => void put({ to: null, at: null, ...(timed ? {} : { ms: null }), ...(turns ? {} : { ease: null }) })}
              >
                Stays
              </Way>
            )}
            <Way icon="later" on={!!act.to} set={() => void put({ to: act.at ?? further, at: null, ...(now ? {} : { ms: long }) })}>
              Moves
            </Way>
            <Way
              icon="goto"
              on={!!act.at}
              set={() => void put({ at: act.to ?? further, to: null, ...(timed ? {} : { ms: null }), ...(turns ? {} : { ease: null }) })}
            >
              Jumps
            </Way>
          </div>
          {act.to && <Spots name="To" at={act.to} put={(to) => put({ to })} />}
          {act.at && <Spots name="At" at={act.at} put={(at) => put({ at })} />}
          {(act.to ?? act.at) && <span className="soft">Or drag it in the picture.</span>}
          {act.to && <EaseWays ease={act.ease} put={(ease) => void put({ ease })} />}
        </Part>
        <Part title="Turn">
          <div className="ways-of" role="group" aria-label="Whether it turns">
            {besides("turn") && (
              <Way icon="check" on={!turns} set={() => void put({ turn: null, ...(now || act.to ? {} : { ms: null }), ...(act.to ? {} : { ease: null }) })}>
                As before
              </Way>
            )}
            <Way icon="rotate" on={turns} set={() => void put({ turn: 90 })}>
              Turns
            </Way>
          </div>
          {turns && <NumLater name="To" unit="°" step={5} decimals value={act.turn!} set={(turn) => put({ turn })} />}
          {turns && !act.to && (now || act.ms !== undefined) && <EaseWays ease={act.ease} put={(ease) => void put({ ease })} />}
        </Part>
        <Part title="Look">
          <div className="ways-of" role="group" aria-label="Which way it faces">
            {besides("flip") && (
              <Way icon="check" on={act.flip === undefined} set={() => void put({ flip: null })}>
                As before
              </Way>
            )}
            <Way icon="mirror" on={act.flip === true} set={() => void put({ flip: true })}>
              Mirrored
            </Way>
            <Way icon="object" on={act.flip === false} set={() => void put({ flip: false })}>
              Not mirrored
            </Way>
          </div>
          {wornBy(game.assets, one.object).map(
            (a) =>
            <Wears key={a.id} asset={a} before={besides("wears") || Object.keys(act.wears ?? {}).length > 1} on={act.wears?.[a.name]} put={(n) => void put({ wears: withWorn(act.wears, a.name, n) })} />, // prettier-ignore
          )}
        </Part>
        <div className="acts">
          {now && (
            <button type="button" className="do" onClick={() => openFrom(scene.ref, one.object, game.states.some((s) => s.ref === now) ? now : undefined)}>
              <Icon of="object" size={18} />
              Open in the object’s editor
            </button>
          )}
          <Remove onClick={() => void removeAct(scene.ref, step, spot)} step={step} />
        </div>
      </div>
    </>
  );
}

/* Where the view goes in a step, or where it is from then on. */
export function ViewPanel({ scene, doc, played, step, act: spot }: Of) {
  const act = actAt(stepsOf(doc)[step], spot);
  const part = played.script?.parts?.[step];
  if (!act) return null;
  const put: Put = (what) => setAct(scene.ref, step, spot, what);
  const [x, y] = standsAt(doc, VIEW, [0, 0], step, spot.n);
  const further: [number, number] = [x + Math.round(doc.size[0] / 2), y];
  const at = act.to ?? act.at ?? further;
  return (
    <>
      <Top kind={<Line name="view" size={20} />} name="The view">
        In step {step + 1}
        {fromTo(whenOf(part, spot))}
      </Top>
      <div className="parts">
        <Starts {...{ part, spot, after: act.after, put, played }} />
        <Part title="Goes">
          <div className="ways-of" role="group" aria-label="How it gets there">
            <Way icon="later" on={!!act.to} set={() => void put({ to: at, at: null, ms: 2000 })}>
              Moves
            </Way>
            <Way icon="goto" on={!!act.at} set={() => void put({ at, to: null, ms: null, ease: null })}>
              Jumps
            </Way>
          </div>
          <Spots name="To" at={at} put={(at) => put(act.to ? { to: at } : { at })} />
          <span className="soft">The place that’s at the left top of the picture then. It starts at 0, 0.</span>
          {act.to && <NumLater name="In" unit="ms" step={50} min={1} value={act.ms ?? 1000} set={(ms) => put({ ms })} />}
          {act.to && <EaseWays ease={act.ease} put={(ease) => void put({ ease })} />}
        </Part>
        <div className="acts">
          <Remove onClick={() => void removeAct(scene.ref, step, spot)} step={step} />
        </div>
      </div>
    </>
  );
}

const Remove = ({ step, onClick }: { step: number; onClick: () => void }) => (
  <button type="button" className="do harms" data-tip="It stays in the project" onClick={onClick}>
    <Line name="trash" size={18} />
    Remove from step {step + 1}
  </button>
);

function Spots({ name, at, put }: { name: string; at: [number, number]; put: (at: [number, number]) => Promise<unknown> }) {
  return (
    <span className="inline">
      {name}
      <NumLater name="X" value={at[0]} set={(x) => put([x, at[1]])} />
      <NumLater name="Y" value={at[1]} set={(y) => put([at[0], y])} />
    </span>
  );
}

type StartsProps = { part?: StepPlayed; spot: Spot; after?: number | string; put: Put; played: Doing["played"] };

/* `after` in the doc: nothing, so many ms, or a cue of something else in the step, and how many ms from that. */
function Starts({ part, spot, after, put, played }: StartsProps) {
  const game = useCanvas((s) => s.game!);
  const tie = tieOf(after);
  const waits = !tie && !!after;
  const cues = cuesFor(part, spot).map(({ to }) => to);
  if (tie && !cues.includes(tie.to)) cues.push(tie.to);
  const second = spot.who !== null && spot.n > 0;
  const before = second ? part?.acts.find((a) => a.who === spot.who && a.n === spot.n - 1) : undefined;
  const late = Math.round((whenOf(part, spot)?.at ?? 0) - (before ? before.at + before.ms : (part?.at ?? 0)));
  const off = (ms: number) => put({ after: ms ? `${tie!.to} ${ms < 0 ? "-" : "+"} ${Math.abs(ms)}` : tie!.to });
  return (
    <Part title="Starts">
      <div role="group" aria-label="When it starts" className="ways-of down">
        <Way icon="play" on={!tie && !waits} set={() => void put({ after: null })}>
          {second ? "Once what it did before is over" : "With the step"}
        </Way>
        <Way icon="wait" on={waits} set={() => void put({ after: late > 0 ? late : 200 })}>
          After a time
        </Way>
        {cues.map((to) => (
          <Way key={to} icon="flag" on={tie?.to === to} set={() => void put({ after: to })}>
            On {calledIn(game, played.objects ?? [], to.split(".")[0])}’s {to.split(".")[1]}
          </Way>
        ))}
      </div>
      {tie && <NumLater name="Later by" unit="ms" step={10} value={tie.off} set={off} />}
      {waits && <NumLater name="Waits" unit="ms" step={10} min={1} value={Number(after)} set={(after) => put({ after })} />}
    </Part>
  );
}

// ---------------------------------------------------------------- what comes on by itself

export function AddedPanel({ scene, doc, played, step, act: spot }: Of) {
  const game = useCanvas((s) => s.game!);
  const options = useOptions();
  const added = addedAt(stepsOf(doc)[step], spot);
  const part = played.script?.parts?.[step];
  if (!added) return null;
  const [object, name] = added.shows.replace("object:", "").split("#");
  const asset = game.assets.find((a) => a.object === object && a.name === name);
  const put: Put = (what) => setAct(scene.ref, step, spot, what);
  const sound = !!asset && isSound(asset);
  const lasts = options.lasts(added.shows);
  const long = whenOf(part, spot)?.ms ?? lasts.ms ?? 1000;
  // Nothing goes along with a backdrop or the weather, and nothing is behind a backdrop.
  const seen = (played.objects ?? []).filter((o) => !o.sound && !o.shows.endsWith("/backdrop"));
  const called = (key: string) => calledIn(game, played.objects ?? [], key);
  const [w, h] = doc.size;
  const at: [number, number] = added.at ?? [Math.round(w / 2), Math.round(h / 2)];
  const along = seen.filter((o) => !o.shows.endsWith("/effect")).flatMap((o) => [
    { to: o.key, name: called(o.key) },
    ...game.assets.filter((a) => a.object === o.object && a.points).map((a) => ({ to: `${o.key}.${a.name}`, name: `${called(o.key)}’s ${a.name.replaceAll("-", " ")}` })),
  ]); // prettier-ignore
  return (
    <>
      <Top kind={<Icon of={asset?.type ?? "effect"} size={20} />} name={name ?? object}>
        In step {step + 1}
        {fromTo(whenOf(part, spot))}
      </Top>
      <div className="parts">
        <Part title="Comes on">
          <Swap
            kind={asset?.type ?? "effect"}
            name={name ?? object}
            object={object}
            now={asset?.id ?? ""}
            fits={(a) => canShow(a) && isSound(a) === sound}
            pick={(a) => {
              const next = options.lasts(refOf(a));
              void put({ shows: refOf(a), ms: added.stay ? null : next.ms === null ? long : added.to && added.ms ? added.ms : null });
            }}
          />
        </Part>
        <Starts {...{ part, spot, after: added.after, put, played }} />
        <Part title="Ends">
          <div className="ways-of" role="group" aria-label="When it ends">
            {lasts.ms !== null && (
              <Way icon="play" on={!added.stay && added.ms === undefined} set={() => void put({ stay: null, ms: null })}>
                Once played
              </Way>
            )}
            <Way icon="wait" on={!added.stay && added.ms !== undefined} set={() => void put({ stay: null, ms: long })}>
              After a time
            </Way>
            <Way icon="pause" on={!!added.stay} set={() => void put({ stay: true, ms: (added.to && added.ms) || null })}>
              Stays to the end
            </Way>
          </div>
          {added.ms !== undefined && (
            <NumLater name={added.stay ? "Gets there after" : "After"} unit="ms" step={50} min={1} value={added.ms} set={(ms) => put({ ms })} />
          )}
        </Part>
        {sound ? (
          <Volume where="this scene" asset={asset.id} type={asset.type} value={added.volume ?? 1} set={(volume) => void put({ volume })} />
        ) : (
          <>
            <Part title="Place">
              <div className="ways-of" role="group" aria-label="Where it is">
                <Way icon="spot" on={!added.follows && !added.to} set={() => void put({ follows: null, to: null, ease: null, at })}>
                  Stays there
                </Way>
                <Way
                  icon="later"
                  on={!!added.to}
                  set={() =>
                    void put({ follows: null, at, to: [at[0] + (at[0] > w / 2 ? -60 : 60), at[1]], ...(lasts.ms === null && !added.ms ? { ms: long } : {}) })
                  }
                >
                  Moves
                </Way>
                {along.map(({ to, name }) => (
                  <Way key={to} icon="turn" on={added.follows === to} set={() => void put({ follows: to, at: null, to: null, ease: null, scroll: null })}>
                    Goes with {name}
                  </Way>
                ))}
              </div>
              {!added.follows && <Spots name={added.to ? "From" : "At"} at={at} put={(at) => put({ at })} />}
              {added.to && <Spots name="To" at={added.to} put={(to) => put({ to })} />}
              {added.to && <EaseWays ease={added.ease} put={(ease) => void put({ ease })} />}
              {!added.follows && <span className="soft">Or drag it in the picture.</span>}
            </Part>
            <Part title="Look">
              <div className="ways-of">
                <button type="button" className="do" aria-pressed={!!added.flip} onClick={() => void put({ flip: added.flip ? null : true })}>
                  <Line name="mirror" size={17} />
                  Mirrored
                </button>
                <Turned turn={added.turn} put={(turn) => put({ turn })} />
              </div>
              <div className="ways-of" role="group" aria-label="In front of what">
                <Way icon="state" on={!added.behind} set={() => void put({ behind: null })}>
                  In front
                </Way>
                {seen.map((o) => (
                  <Way key={o.key} icon="behind" on={added.behind === o.key} set={() => void put({ behind: o.key })}>
                    Behind {called(o.key)}
                  </Way>
                ))}
              </div>
            </Part>
            {!added.follows && <Scrolls scroll={added.scroll} put={(scroll) => put({ scroll })} />}
          </>
        )}
        <div className="acts">
          <Remove onClick={() => void removeAct(scene.ref, step, spot)} step={step} />
        </div>
      </div>
    </>
  );
}
