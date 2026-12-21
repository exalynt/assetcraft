/* The editor, over all of the canvas, for a scene or for an object. What's changed in it is written by itself, and Undo writes what was there before. */
import { useEffect, useRef, type KeyboardEvent, type SyntheticEvent } from "react";
import { close, editScene } from "./editor.ts";
import { Icon, Line } from "./kinds.tsx";
import { isState } from "./layout.ts";
import { ObjectEditor } from "./ObjectEditor.tsx";
import { ReviewButton } from "./ReviewButton.tsx";
import { pause, pick, play, useScene } from "./scene.ts";
import { SceneEditor } from "./SceneEditor.tsx";
import { useCanvas, type Editing } from "./store.ts";

export function Editor() {
  const editing = useCanvas((s) => s.editing);
  return editing ? <Open {...editing} /> : null;
}

function Open({ scene: id, object, shows, from }: Editing) {
  const dialog = useRef<HTMLDialogElement>(null);
  const scene = useCanvas((s) => s.scenes.find((one) => one.id === id)?.scene);
  const whole = useCanvas((s) => s.game!.objects.find((o) => o.id === object));
  const wrong = useScene((s) => s.wrong);
  useEffect(() => dialog.current?.showModal(), []);
  // It was deleted since, or it has another ID now.
  const gone = object ? !whole : !scene;
  useEffect(() => {
    if (gone) close();
  }, [gone]);
  if (gone) return null;

  const key = (e: KeyboardEvent) => {
    if (e.defaultPrevented || (e.target as HTMLElement).closest("button, input, select")) return;
    if (e.key !== " ") return;
    e.preventDefault();
    if (useScene.getState().playing) pause();
    else void play();
  };
  /* Escape lets go of what's picked first. */
  const cancel = (e: SyntheticEvent) => {
    if (!useScene.getState().picked) return;
    e.preventDefault();
    pick(null);
  };
  return (
    <dialog ref={dialog} className="editor" aria-labelledby="editing" onClose={close} onCancel={cancel} onKeyDown={key}>
      <section>
        <header>
          {scene && whole && (
            <>
              <button type="button" className="tool" data-tip={`Back to ${scene.name}`} onClick={() => editScene(scene.ref as `scene:${string}`, from)}>
                <Icon of="scene" size={19} />
                {scene.name}
              </button>
              <Line name="turn" size={16} />
            </>
          )}
          <h2 id="editing">
            <Icon of={whole ? "object" : "scene"} size={21} />
            {whole?.name ?? scene!.name}
          </h2>
          <span className="end">
            <ReviewButton object={object} scene={object ? null : id} />
            <button type="button" className="tool square" aria-label="Back to the canvas" data-tip="Back to the canvas" onClick={close}>
              <Line name="close" />
            </button>
          </span>
        </header>
        {wrong && (
          <p role="alert" className="cannot">
            {wrong}
          </p>
        )}
        {whole && shows ? <ObjectEditor object={whole.id} shows={shows} /> : scene && !isState(scene) && <SceneEditor scene={scene} />}
      </section>
    </dialog>
  );
}
