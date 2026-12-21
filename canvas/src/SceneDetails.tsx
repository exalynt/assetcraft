/* What's in the scene that's selected, and everything that the object that's picked in it is made of. */
import { ELSEWHERE, KindIcon, Line } from "./kinds.tsx";
import { TYPES } from "./layout.ts";
import { versionsOf } from "./player.ts";
import { overOf, pick, tryOut, usePlayed, useScene } from "./scene.ts";
import { Thumb } from "./Sidebar.tsx";
import { goToScene, play, set, showOnBoard, useCanvas } from "./store.ts";
import { SceneThumb } from "./SceneThumb.tsx";
import type { Asset, Placed, Played, Scene, State } from "./types.ts";

export function SceneDetails({ scene }: { scene: Scene }) {
  const picked = useScene((s) => s.picked);
  const played = usePlayed(scene.ref);
  if (!played) return null;
  const placed = picked?.key ? played.objects?.find((o) => o.key === picked.key) : undefined;
  return picked ? (
    <MadeOf key={`${picked.key} ${picked.object}`} id={scene.ref} object={picked.object} clicked={picked.asset} placed={placed} />
  ) : (
    <Everyone scene={scene} played={played} />
  );
}

const nameOf = (assets: Asset[], id: string) => assets.find((a) => a.id === id)?.name ?? id.split("/")[1];

function Everyone({ scene, played }: { scene: Scene; played: Played }) {
  const assets = useCanvas((s) => s.game!.assets);
  const objects = useCanvas((s) => s.game!.objects);
  const name = (object: string) => objects.find((o) => o.id === object)?.name ?? object;
  const mine = new Set(played.objects?.map((o) => o.shows));
  const comes = [...new Map(played.script?.tracks.filter((t) => t.owner === null && !mine.has(t.asset)).map((t) => [t.asset, t])).values()];
  return (
    <>
      <h2>{scene.name}</h2>
      {/* What an agent and the commands call it. */}
      <p className="facts called">{scene.ref}</p>
      {scene.description && <p>{scene.description}</p>}
      {played.wrong.length > 0 && (
        <div role="alert" className="cannot">
          Its file needs a change before all of it can be shown:
          <ul>
            {played.wrong.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="rows">
        {/* The front one first, as in any list of layers. */}
        {played.objects?.toReversed().map((o) => (
          <button key={o.key} type="button" className="row on" onClick={() => pick(o)}>
            <Pic asset={assets.find((a) => a.id === o.shows)} />
            <span className="name">
              {name(o.object)}
              <small>
                {[...new Set([o.key === o.object ? "" : o.key, o.state?.replaceAll("-", " ") ?? nameOf(assets, o.shows)])].filter(Boolean).join(", ")}
              </small>
            </span>
            <Line name="turn" size={16} />
          </button>
        ))}
      </div>
      {comes.length > 0 && (
        <>
          <h3>Comes on in the script</h3>
          <div className="rows">
            {comes.map((t) => (
              <button key={t.asset} type="button" className="row on" onClick={() => pick(t)}>
                <Pic asset={assets.find((a) => a.id === t.asset)} />
                <span className="name">
                  {nameOf(assets, t.asset)}
                  <small>{name(t.object)}</small>
                </span>
                <Line name="turn" size={16} />
              </button>
            ))}
          </div>
        </>
      )}
      {played.notes.length > 0 && (
        <>
          {/* There's one for each asset that isn't made yet, so a new game has a lot of them. */}
          <details>
            <summary>
              {played.notes.length === 1 ? "1 thing isn't" : `${played.notes.length} things aren't`} shown as {played.notes.length === 1 ? "it" : "they"} will
              be
            </summary>
            <ul className="notes">
              {played.notes.map((n) => (
                <li key={n}>{n}</li>
              ))}
            </ul>
          </details>
        </>
      )}
    </>
  );
}

function MadeOf({ id, object, clicked, placed }: { id: string; object: string; clicked: string; placed?: Placed }) {
  const game = useCanvas((s) => s.game!);
  const tried = useCanvas((s) => (placed ? overOf(s, id)[placed.key] : undefined));
  const all = game.assets.filter((a) => a.object === object && (a.items.length > 0 || a.listed)).sort((a, b) => TYPES.indexOf(a.type) - TYPES.indexOf(b.type));
  const [known, more] = [all.filter((a) => a.listed), all.filter((a) => !a.listed)];
  const also = game.scenes.filter((s) => s.ref !== id && s.uses.includes(object));
  const states = game.states.filter((s) => s.object === object);
  const rows = (assets: Asset[]) => assets.map((a) => <Part key={a.id} id={id} asset={a} clicked={a.id === clicked} placed={placed} tried={tried?.shows} />);
  return (
    <>
      <button type="button" className="tool round shut" aria-label="All that's in the scene" title="All that's in the scene" onClick={() => pick(null)}>
        <Line name="back" size={18} />
      </button>
      <h2>{game.objects.find((o) => o.id === object)?.name ?? object}</h2>
      {placed && !placed.sound ? (
        <div className="stands">
          Starts at {placed.at.join(", ")}
          <button
            type="button"
            className="do"
            aria-pressed={placed.flip}
            title="Try it the other way around"
            onClick={() => void tryOut(id, placed.key, { flip: tried?.flip === undefined ? !placed.flip : undefined })}
          >
            <Line name="mirror" size={17} />
            Mirrored
          </button>
        </div>
      ) : (
        <p className="facts">{placed ? "A sound that's there all the time" : "It only comes on in the script"}</p>
      )}
      {placed && !placed.sound && <p className="tip">Click one to see it there instead. It's only tried: the scene's file stays as it is.</p>}
      {states.length > 0 && (
        <>
          <h3>States</h3>
          <div className="rows">
            {states.map((s) => (
              <StateRow key={s.ref} id={id} state={s} placed={placed} tried={tried?.shows} />
            ))}
          </div>
          <h3>Assets</h3>
        </>
      )}
      <div className="rows">{rows(known)}</div>
      {more.length > 0 && (
        <details open={!known.length}>
          <summary>{more.length} more that aren't in its doc</summary>
          <div className="rows">{rows(more)}</div>
        </details>
      )}
      {also.length > 0 && (
        <>
          <h3>Also in</h3>
          <div className="also">
            {also.map((s) => (
              <button key={s.id} type="button" className="do" onClick={() => goToScene(s.ref)}>
                <Line name="scene" size={17} />
                {s.name}
              </button>
            ))}
          </div>
        </>
      )}
    </>
  );
}

/* One of its states, to see in the scene, or to go to. */
function StateRow({ id, state, placed, tried }: { id: string; state: State; placed?: Placed; tried?: string }) {
  const here = placed?.state === state.id;
  const go = () => {
    if (placed) void tryOut(id, placed.key, { shows: tried === state.id ? undefined : state.id });
    else goToScene(state.ref);
  };
  return (
    <div className="part">
      <button
        type="button"
        className="row on"
        aria-pressed={placed ? here : undefined}
        title={!placed ? "Go to it on the canvas" : tried === state.id ? "Put back what was there" : "See it there"}
        onClick={go}
      >
        <SceneThumb scene={state} />
        <span className="name">{state.short}</span>
        {here && <span className="here">here</span>}
      </button>
      <button type="button" className="tool round" aria-label={`Go to ${state.name}`} title="Go to it on the canvas" onClick={() => goToScene(state.ref)}>
        <Line name="goto" size={18} />
      </button>
    </div>
  );
}

/* One of its assets, to see in the scene, to hear, or to go to. */
function Part({ id, asset, clicked, placed, tried }: { id: string; asset: Asset; clicked: boolean; placed?: Placed; tried?: string }) {
  const entry = useCanvas((s) => s.entries.filter((e) => e.asset.id === asset.id).sort((a, b) => Number(b.item.draft) - Number(a.item.draft))[0]);
  const playing = useCanvas((s) => !!entry && s.playing === entry.id);
  const worn = asset.kind === "overlay" && !asset.points && !!placed;
  const sound = !!entry?.item.sound;
  const here = !placed?.state && placed?.shows === asset.id;
  // An effect in place of a character says nothing, so it's shown where it can be compared.
  const tries = !!placed && !placed.sound && !sound && asset.kind !== "overlay" && (asset.type !== "effect" || placed.shows.endsWith("/effect"));
  const short = (name: string) => (name.startsWith(`${asset.object}/`) ? name.split("/")[1] : name);
  const near = [
    asset.with.length ? `with ${asset.with.map(short).join(", ")}` : "",
    asset.from.length
      ? `from ${[...new Set(asset.from)].slice(0, 3).map(short).join(", ")}${new Set(asset.from).size > 3 ? ` and ${new Set(asset.from).size - 3} more` : ""}`
      : "",
  ].filter(Boolean);
  const what = sound ? (playing ? "Stop" : "Hear it") : tries ? (tried === asset.name ? "Put back what was there" : "See it there") : "Show it on the canvas";
  const go = () => {
    if (sound) play(entry);
    else if (tries) void tryOut(id, placed.key, { shows: tried === asset.name ? undefined : asset.name });
    else showOnBoard(asset);
  };
  return (
    <div className={`part${clicked ? " clicked" : ""}`} onPointerEnter={() => entry && set({ hover: entry.id })} onPointerLeave={() => set({ hover: null })}>
      <button
        type="button"
        className="row on"
        disabled={!entry || worn}
        aria-pressed={tries ? here : undefined}
        title={entry && !worn ? what : asset.elsewhere ? ELSEWHERE : asset.description}
        onClick={go}
      >
        <Pic asset={asset} />
        <span className="name">
          {asset.name}
          {near.length > 0 && <small>{near.join(", ")}</small>}
        </span>
        {here && <span className="here">here</span>}
        {asset.status !== "accepted" && (
          <span className={asset.status === "draft" && !asset.elsewhere ? "draft" : "todo"}>{asset.elsewhere ? "draft elsewhere" : asset.status}</span>
        )}
        {sound && <Line name={playing ? "pause" : "play"} size={17} />}
        <KindIcon type={asset.type} size={17} />
      </button>
      {entry && (
        <button
          type="button"
          className="tool round"
          aria-label={`Show ${asset.name} on the canvas`}
          title="Show it on the canvas"
          onClick={() => showOnBoard(asset)}
        >
          <Line name="goto" size={18} />
        </button>
      )}
      {worn && <Versions id={id} asset={asset} placed={placed} />}
    </div>
  );
}

/* An overlay goes on the object, one version at a time. */
function Versions({ id, asset, placed }: { id: string; asset: Asset; placed: Placed }) {
  const on = placed.wears[asset.name] ?? 0;
  const put = (n: number) => void tryOut(id, placed.key, { wears: { ...placed.wears, [asset.name]: n } });
  return (
    <div role="group" aria-label={`${asset.name} that it wears`} className="wears">
      {Array.from({ length: versionsOf(asset) + 1 }, (_, n) => (
        <button key={n} type="button" className="do" aria-pressed={on === n} onClick={() => put(n)}>
          {n || "None"}
        </button>
      ))}
    </div>
  );
}

export function Pic({ asset }: { asset?: Asset }) {
  const entry = useCanvas((s) => s.entries.filter((e) => e.asset.id === asset?.id).sort((a, b) => Number(b.item.draft) - Number(a.item.draft))[0]);
  return <span className="thumb">{entry ? <Thumb entry={entry} /> : asset && <KindIcon type={asset.type} size={20} />}</span>;
}
