/* The scenes that something is in, to go to. */
import { GoOrAdd } from "./Buttons.tsx";
import { Icon } from "./kinds.tsx";
import { SceneThumb } from "./SceneThumb.tsx";
import { goToScene } from "./store.ts";
import type { Scene } from "./types.ts";

export function SeenIn({ title, scenes }: { title: string; scenes: Scene[] }) {
  if (!scenes.length) return null;
  return (
    <>
      <h3>{title}</h3>
      <div className="rows">
        {scenes.map((s) => (
          <div key={s.ref} className="part">
            <button type="button" className="row on" data-tip="Go to it on the canvas" onClick={() => goToScene(s.ref)}>
              <Icon of="scene" size={18} />
              <SceneThumb scene={s} />
              <span className="name">{s.name}</span>
            </button>
            <GoOrAdd base={s.ref} name={s.name} />
          </div>
        ))}
      </div>
    </>
  );
}
