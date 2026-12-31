/* The dialogs that start a state, an asset, an object or a scene, and those before a state or an object is deleted. */
import { useState } from "react";
import * as api from "./api.ts";
import { Ask, Lines, useAnswer } from "./Ask.tsx";
import { AssetList, useShown } from "./AssetList.tsx";
import { canLead, idFrom, refOf, wrongId, wrongName } from "./changing.ts";
import { editObject, editScene, toStart } from "./editor.ts";
import { deleteScene, describeAsset, newObject, newScene, newState } from "./edits.ts";
import { Field, Num } from "./Fields.tsx";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { Look } from "./Look.tsx";
import { inTurn, useScene } from "./scene.ts";
import { add, forget, set, useCanvas, type Asking } from "./store.ts";
import type { Asset, AssetType } from "./types.ts";

type Of<What extends Asking["what"]> = Extract<Asking, { what: What }>;

export function Making({ asking }: { asking: Of<"new-state" | "new-asset" | "new-object" | "new-scene" | "delete-object" | "delete-scene" | "used"> }) {
  if (asking.what === "new-state") return <NewState {...asking} />;
  if (asking.what === "new-asset") return <NewAsset {...asking} />;
  if (asking.what === "new-object") return <NewObject />;
  if (asking.what === "new-scene") return <NewScene />;
  if (asking.what === "used") return <Used {...asking} />;
  if (asking.what === "delete-scene") return <DeleteScene {...asking} />;
  return <DeleteObject {...asking} />;
}

const NAMELESS = "It needs a name.";
const WORDLESS = "It needs a few words, for whoever makes it.";

/* What's wrong is said in the dialog, so not at the top of the editor too. */
async function here<T extends api.Said>(doing: Promise<T>): Promise<T> {
  const said = await doing;
  if (!said.ok) useScene.setState({ wrong: "" });
  return said;
}

function NewState({ object, lead: first }: Of<"new-state">) {
  const game = useCanvas((s) => s.game!);
  const shown = useShown();
  const own = game.assets.filter((a) => a.object === object.id && canLead(a));
  const [lead, setLead] = useState<Asset | null>(first ?? null);
  const [name, setName] = useState("");
  const [all, setAll] = useState(!own.length);
  const [asked, setAsked] = useState(false);
  const wrong = name.trim() ? wrongName(game, object, name) : asked ? NAMELESS : "";
  return (
    <Ask
      title={
        <>
          <Icon of="state" size={20} />
          Add state to {object.name}
        </>
      }
      yes="Add state"
      busy="Adding…"
      wide
      ready={!!lead && !!name.trim() && !wrong}
      unready={() => setAsked(true)}
      go={() => here(newState(object, name, lead!))}
    >
      <Field name="Name" wrong={wrong}>
        <input type="text" autoFocus aria-invalid={!!wrong} value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <div className="field">
        <span>What leads it</span>
        {asked && !lead ? (
          <small role="alert">Pick what leads it.</small>
        ) : (
          <small className="soft">Anything that's seen. The state lasts as long as this does, and more effects and sounds can go on top.</small>
        )}
        {all ? (
          <AssetList object={object.id} fits={canLead} now={lead?.id ?? ""} pick={setLead} />
        ) : (
          <div className="leads">
            {own.map((a) => {
              const entry = shown(a);
              return (
                <button key={a.id} type="button" aria-pressed={lead?.id === a.id} data-tip={a.description || undefined} onClick={() => setLead(a)}>
                  <span className="pic">{entry && <Look thing={entry} size={72} live={lead?.id === a.id} />}</span>
                  <span className="kind">
                    <Icon of={a.type} size={15} />
                    <span className="name">{a.name}</span>
                  </span>
                </button>
              );
            })}
          </div>
        )}
        {!all && (
          <button type="button" className="do link" onClick={() => setAll(true)}>
            Show those of other objects too
          </button>
        )}
      </div>
    </Ask>
  );
}

function NewAsset({ object, then }: Of<"new-asset">) {
  const game = useCanvas((s) => s.game!);
  const [name, setName] = useState("");
  const [type, setType] = useState<AssetType | null>(null);
  const [what, setWhat] = useState("");
  const [asked, setAsked] = useState(false);
  const wrong = name.trim() ? wrongId(game, object, name) : asked ? NAMELESS : "";
  const wordless = asked && !what.trim() ? WORDLESS : "";
  const make = async () => {
    const id = idFrom(name);
    const said = await here(describeAsset(object, id, type!, what));
    const asset = useCanvas.getState().game!.assets.find((a) => refOf(a) === `object:${object.id}#${id}`);
    if (said.ok && asset) await then?.(asset);
    return said;
  };
  return (
    <Ask
      title={`Add asset to ${object.name}`}
      yes="Add asset"
      busy="Adding…"
      wide
      ready={!!type && !!what.trim() && !!name.trim() && !wrong}
      unready={() => setAsked(true)}
      go={make}
    >
      <Field name="Name" wrong={wrong}>
        <input type="text" autoFocus aria-invalid={!!wrong} value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <div className="field">
        <span>What kind it is</span>
        <div className="ways-of">
          {Object.entries(KINDS).map(([id, { one }]) => (
            <button key={id} type="button" className="do" aria-pressed={type === id} onClick={() => setType(id as AssetType)}>
              <Icon of={id as AssetType} size={17} />
              {one}
            </button>
          ))}
        </div>
        {asked && !type && <small role="alert">Pick what kind it is.</small>}
      </div>
      <Field name="What it is" wrong={wordless} note="Your agent goes by this when it makes it. Ask it to, once you're done here.">
        <textarea rows={3} aria-invalid={!!wordless} value={what} onChange={(e) => setWhat(e.target.value)} />
      </Field>
    </Ask>
  );
}

function NewObject() {
  const collections = useCanvas((s) => s.game!.collections);
  const [name, setName] = useState("");
  const [what, setWhat] = useState("");
  const [within, setWithin] = useState<string[]>([]);
  const [asked, setAsked] = useState(false);
  const wrong = name.trim() ? (idFrom(name) ? "" : "It needs a name, with letters or numbers in it.") : asked ? NAMELESS : "";
  const wordless = asked && !what.trim() ? WORDLESS : "";
  const make = async () => {
    const said = await here(
      newObject(
        name,
        what,
        within.map((id) => `collection:${id}`),
      ),
    );
    if (said.ok) {
      add([`object:${said.id}`]);
      editObject(said.id);
    }
    return said;
  };
  return (
    <Ask
      title={
        <>
          <Icon of="object" size={20} />
          Add object
        </>
      }
      yes="Add object"
      busy="Adding…"
      wide
      ready={!!name.trim() && !!what.trim() && !wrong}
      unready={() => setAsked(true)}
      go={make}
    >
      <Field name="Name" wrong={wrong}>
        <input type="text" autoFocus aria-invalid={!!wrong} value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field name="What it is" wrong={wordless} note="Your agent goes by this when it makes its art and sounds.">
        <textarea rows={3} aria-invalid={!!wordless} value={what} onChange={(e) => setWhat(e.target.value)} />
      </Field>
      {collections.length > 0 && (
        <div className="field">
          <span>Collections</span>
          <div className="ways-of">
            {collections.map(({ id, name: called }) => (
              <button
                key={id}
                type="button"
                className="do"
                aria-pressed={within.includes(id)}
                onClick={() => setWithin(within.includes(id) ? within.filter((c) => c !== id) : [...within, id])}
              >
                <Line name="collection" size={16} />
                {called}
                {within.includes(id) && <Line name="check" size={15} />}
              </button>
            ))}
          </div>
        </div>
      )}
    </Ask>
  );
}

/* With nothing in it yet, which the editor is for. */
function NewScene() {
  const [like] = useState(() => useCanvas.getState().game!.scenes.find((s) => s.doc)?.doc?.size ?? [480, 270]);
  const [name, setName] = useState("");
  const [what, setWhat] = useState("");
  const [[w, h], setSize] = useState(like);
  const [asked, setAsked] = useState(false);
  const wrong = name.trim() ? (idFrom(name) ? "" : "It needs a name, with letters or numbers in it.") : asked ? NAMELESS : "";
  const wordless = asked && !what.trim() ? "It needs a few words." : "";
  const make = async () => {
    const said = await here(newScene(name, { description: what.trim(), size: [w, h], objects: [] }));
    if (said.ok) {
      add([said.ref]);
      editScene(said.ref);
      toStart({ panel: "add" });
    }
    return said;
  };
  return (
    <Ask
      title={
        <>
          <Icon of="scene" size={20} />
          Add scene
        </>
      }
      yes="Add scene"
      busy="Adding…"
      wide
      ready={!!name.trim() && !!what.trim() && !wrong}
      unready={() => setAsked(true)}
      go={make}
    >
      <Field name="Name" wrong={wrong}>
        <input type="text" autoFocus aria-invalid={!!wrong} value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field name="What it shows" wrong={wordless} note="Such as who is in it, and what happens.">
        <textarea rows={3} aria-invalid={!!wordless} value={what} onChange={(e) => setWhat(e.target.value)} />
      </Field>
      <div className="field">
        <span>Size, in pixels</span>
        <span className="inline">
          <Num name="Width" min={1} value={w} set={(w) => setSize([w, h])} />
          <Num name="Height" min={1} value={h} set={(h) => setSize([w, h])} />
        </span>
        <small className="soft">As large as your project shows it, before it's scaled up.</small>
      </div>
    </Ask>
  );
}

/* A state that a scene shows can't go, so this says where that is. */
function Used({ state, scenes }: Of<"used">) {
  const all = useCanvas((s) => s.game!.scenes);
  return (
    <Ask title={`${state.name} is still used`} yes="" busy="" go={null}>
      <p>Take it out of {scenes.length > 1 ? "these scenes" : "this scene"} first, or have another state played there instead.</p>
      {scenes.map(({ scene, name, start, steps }) => {
        const at = steps.length ? (all.find((s) => s.ref === scene)?.newest.script?.steps[steps[0] - 1] ?? null) : null;
        return (
          <div key={scene} className="use">
            <Icon of="scene" size={18} />
            <span>
              <b>{name}</b>
              <br />
              <small className="soft">
                {[start && "It starts with it", steps.length > 0 && `${start ? "it's" : "It's"} in step ${steps.join(", ")}`].filter(Boolean).join(", and ")}
              </small>
            </span>
            <button
              type="button"
              className="do raised"
              onClick={() => {
                set({ asking: null });
                editScene(scene as `scene:${string}`, steps.length ? null : at, steps.length ? steps[0] - 1 : null);
              }}
            >
              Go to it
            </button>
          </div>
        );
      })}
      <p className="soft">Deleting a state never deletes its animations, effects or sounds.</p>
    </Ask>
  );
}

function DeleteScene({ scene }: Of<"delete-scene">) {
  return (
    <Ask title={`Delete ${scene.name} from the project?`} yes={`Delete ${scene.name}`} busy="Deleting…" harm go={() => here(deleteScene(scene))}>
      <p>This deletes its file, with where everything stands in it and all its steps. What it shows stays in the project.</p>
      <p>Undo can bring it back until the canvas starts again.</p>
    </Ask>
  );
}

function DeleteObject({ object }: Of<"delete-object">) {
  const ref = `object:${object.id}`;
  const found = useAnswer(() => api.wouldDeleteWhole(ref));
  const uses = found?.ok ? [...found.scenes.map((s) => s.name), ...found.uses] : [];
  const go = async () => {
    const said = await inTurn(() => api.deleteWhole(ref));
    if (said.ok) forget(ref);
    return said;
  };
  return (
    <Ask title={`Delete ${object.name} from the project?`} yes={`Delete ${object.name}`} busy="Deleting…" harm go={found?.ok && !uses.length ? go : null}>
      {!found && <p>Looking…</p>}
      {found && !found.ok && <pre role="alert">{found.said}</pre>}
      {uses.length > 0 && (
        <>
          <p>It can't be deleted while something uses it. Take it out of these first, or ask your agent to:</p>
          <Lines lines={uses} />
        </>
      )}
      {found?.ok && !uses.length && (
        <>
          <p>This deletes:</p>
          <Lines lines={found.goes.filter((line) => !line.startsWith("GIT"))} />
          <p>
            Undo can't bring it back
            {found.lost?.length
              ? ", and git doesn't have all of it as it is now. Commit it first to keep a way back."
              : ", but git has all of it as it is now."}
          </p>
          <p>Look for it in your project's code too: assetcraft can't tell whether that still loads it.</p>
        </>
      )}
    </Ask>
  );
}
