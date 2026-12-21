/* The editor, over all of the canvas, for a scene or for an object. What's changed in it is only tried until it's saved, and Undo is the same as on the canvas. */
import { useEffect, useRef, type KeyboardEvent, type SyntheticEvent } from "react";
import { close, editScene, unsaved } from "./editor.ts";
import { Icon, Line } from "./kinds.tsx";
import { isState } from "./layout.ts";
import { ObjectEditor } from "./ObjectEditor.tsx";
import { Modes } from "./Player.tsx";
import { forget, overOf, pause, pick, placesOf, play, savePieces, savePlaces, useScene } from "./scene.ts";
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
            {whole ? <SaveObject object={whole.id} /> : <SaveScene id={id!} />}
            <Modes />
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

const PutBack = ({ ids }: { ids: string[] }) => (
  <button type="button" className="do" data-tip="Everything as its file says" onClick={() => forget(...ids)}>
    Put back
  </button>
);

function SaveObject({ object }: { object: string }) {
  const scenes = useCanvas((s) => s.scenes);
  const over = useCanvas((s) => s.over);
  const ids = unsaved({ scenes, over }, object);
  if (!ids.length) return null;
  const save = async () => {
    for (const id of ids) await savePieces(id);
  };
  return (
    <>
      <span className="yet">Not saved yet</span>
      <PutBack ids={ids} />
      <button type="button" className="do yes" data-tip="Write it in the object's file, for every scene that uses it" onClick={() => void save()}>
        <Line name="check" size={17} />
        Save{ids.length > 1 ? ` ${ids.length} states` : ""}
      </button>
    </>
  );
}

function SaveScene({ id }: { id: string }) {
  const over = useCanvas((s) => overOf(s, id));
  if (!Object.keys(over).length) return null;
  const moved = Object.keys(placesOf(over)).length > 0;
  return (
    <>
      <span className="yet">{moved ? "Not saved yet" : "Only tried"}</span>
      <PutBack ids={[id]} />
      {moved && (
        <button type="button" className="do yes" data-tip="Write where they stand in the scene's file" onClick={() => void savePlaces(id)}>
          <Line name="check" size={17} />
          Save
        </button>
      )}
    </>
  );
}
