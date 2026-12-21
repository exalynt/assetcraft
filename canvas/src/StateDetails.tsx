/* What a state of an object is put together from, and the scenes that the object is in. */
import { GoOrAdd } from "./Buttons.tsx";
import { Icon, Line, NOTHING } from "./kinds.tsx";
import { pickAsset, usePlayed, useScene } from "./scene.ts";
import { Pic } from "./SceneDetails.tsx";
import { PublishReady } from "./PublishReady.tsx";
import { SeenIn } from "./SeenIn.tsx";
import { play, useCanvas } from "./store.ts";
import type { State } from "./types.ts";

/* When a piece comes on and where it goes, as its doc says. */
function whenOf(piece: State["pieces"][number]): string {
  const { after, follows, volume } = piece;
  return [
    after !== undefined && `at ${typeof after === "number" ? `${after} ms` : String(after)}`,
    follows !== undefined && `on ${String(follows)}`,
    volume !== undefined && `volume ${String(volume)}`,
  ]
    .filter(Boolean)
    .join(", ");
}

export function StateDetails({ state }: { state: State }) {
  const game = useCanvas((s) => s.game!);
  const entries = useCanvas((s) => s.entries);
  const playing = useCanvas((s) => s.playing);
  const picked = useScene((s) => s.picked);
  const played = usePlayed(state.ref);
  const object = game.objects.find((o) => o.id === state.object)!;
  const seen = game.scenes.filter((s) => s.uses.includes(state.object));
  return (
    <>
      <h2>{state.name}</h2>
      <p className="facts called">{state.ref}</p>
      {state.description && <p>{state.description}</p>}
      {played && played.wrong.length > 0 && (
        <div role="alert" className="cannot">
          Its object's file needs a change before all of it can be shown:
          <ul>
            {played.wrong.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      )}
      <h3>Put together from</h3>
      <div className="rows">
        {state.pieces.map((piece, n) => {
          const [whose, name] = piece.shows.slice("object:".length).split("#");
          const asset = game.assets.find((a) => a.object === whose && a.name === name);
          const entry = entries.find((e) => e.asset === asset && e.item.draft) ?? entries.find((e) => e.asset === asset);
          const sound = entry?.item.sound;
          const other = whose === state.object ? "" : `of ${game.objects.find((o) => o.id === whose)?.name ?? whose}`;
          const more = [other, whenOf(piece)].filter(Boolean).join(", ");
          return (
            <div key={n} className={`part${asset && picked?.asset === asset.id ? " clicked" : ""}`}>
              <button
                type="button"
                className="row on"
                disabled={!asset || !entry}
                data-tip={!entry ? NOTHING : sound ? (playing === entry.id ? "Stop" : "Hear it") : "Show which one it is"}
                onClick={() => (sound ? play(entry!) : pickAsset(state.object, asset!.id))}
              >
                {asset && <Icon of={asset.type} size={18} />}
                <Pic asset={asset} />
                <span className="name">
                  {name}
                  {more && <small>{more}</small>}
                </span>
                {sound && <Line name={playing === entry.id ? "pause" : "play"} size={17} />}
              </button>
              {asset && <GoOrAdd base={asset.id} name={name} />}
            </div>
          );
        })}
      </div>
      <PublishReady id={state.ref} name={state.name} />
      <SeenIn title={`Scenes with ${object.name}`} scenes={seen} />
      {played && played.notes.length > 0 && (
        <ul className="notes">
          {played.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      )}
    </>
  );
}
