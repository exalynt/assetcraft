/*
 * The editor, over all of the board that it's of, for a scene or for an object. The tabs stay over it, so another board can be opened, and this one's is
 * there again on the way back. What's changed in it is written by itself, and Undo writes what was there before.
 */
import { useEffect, useRef, type KeyboardEvent } from "react";
import { close, editScene, toStart } from "./editor.ts";
import { deleteIt } from "./edits.ts";
import { Icon, Line } from "./kinds.tsx";
import { isState } from "./layout.ts";
import { ObjectEditor } from "./ObjectEditor.tsx";
import { ReviewButton } from "./ReviewButton.tsx";
import { UndoButton } from "./Player.tsx";
import { pause, pick, play, useScene } from "./scene.ts";
import { SceneEditor } from "./SceneEditor.tsx";
import { quiet, useCanvas, type Editing } from "./store.ts";

/* What there is to say of all of the object or the scene, in place of what's picked in it. */
const toWhole = () => useScene.setState((s) => ({ picked: null, act: null, panel: s.panel === "whole" ? null : "whole" }));

export function Editor() {
  const editing = useCanvas((s) => s.editing);
  return editing ? <Open {...editing} /> : null;
}

function Open({ scene: id, object, shows, from, step }: Editing) {
  const dialog = useRef<HTMLDialogElement>(null);
  const scene = useCanvas((s) => s.scenes.find((one) => one.id === id)?.scene);
  const whole = useCanvas((s) => s.game!.objects.find((o) => o.id === object));
  const thing = useCanvas((s) => s.things.find((one) => one.id === (object ? `object:${object}` : id)));
  const wrong = useScene((s) => s.wrong);
  const panel = useScene((s) => s.panel);
  const busy = useScene((s) => s.busy);
  const picked = useScene((s) => s.picked);
  useEffect(() => dialog.current?.show(), []);
  // A sound that's heard by itself is over once something else is looked at.
  useEffect(() => quiet, [id, shows, panel, picked]);
  // It was deleted since, or it has another ID now.
  const gone = object ? !whole : !scene;
  useEffect(() => {
    if (gone) close();
  }, [gone]);
  if (gone) return null;

  const key = (e: KeyboardEvent) => {
    if (e.key === "Escape" && !e.defaultPrevented) {
      e.preventDefault();
      if (!letGo()) close();
      return;
    }
    if (e.defaultPrevented || (e.target as HTMLElement).closest("button, input, select, textarea")) return;
    if (e.key !== " ") return;
    e.preventDefault();
    if (useScene.getState().playing) pause();
    else void play();
  };
  /* Escape lets go of what's picked first, or of what the panel is for, and then of the step that's open. Returns whether there was any. */
  const letGo = () => {
    const { picked, panel, act, step } = useScene.getState();
    if (!picked && !panel && !act && step === null) return false;
    if (picked || panel || act) pick(null);
    else toStart();
    return true;
  };
  return (
    <div className="dim">
      <dialog ref={dialog} className="editor" aria-labelledby="editing" onKeyDown={key}>
        <section>
          <header>
            {scene && whole && (
              <>
                <button type="button" className="tool" data-tip={`Back to ${scene.name}`} onClick={() => editScene(scene.ref, from, step ?? null)}>
                  <Icon of="scene" size={19} />
                  {scene.name}
                </button>
                <Line name="turn" size={16} />
              </>
            )}
            <h2 id="editing">
              <button type="button" className="tool" aria-pressed={panel === "whole"} data-tip="Its name, what it is, and more" onClick={toWhole}>
                <Icon of={whole ? "object" : "scene"} size={21} />
                {whole ? whole.name : scene!.name}
              </button>
            </h2>
            <span className="end">
              {thing && (
                <button
                  type="button"
                  className="do harms"
                  data-tip={`Delete ${whole ? whole.name : scene!.name} from the project`}
                  onClick={() => deleteIt(thing)}
                >
                  <Line name="trash" size={17} />
                  Delete {whole ? "object" : "scene"}
                </button>
              )}
              <UndoButton />
              <span className="soft">{busy ? "Saving…" : "Saved"}</span>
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
          {whole ? <ObjectEditor object={whole} shows={shows} /> : scene && !isState(scene) && <SceneEditor scene={scene} />}
        </section>
      </dialog>
    </div>
  );
}
