/* What there is to say of all of a state, of an asset by itself, and of the object. */
import { canLead, wrongName } from "./changing.ts";
import { editScene } from "./editor.ts";
import { deleteState, describeState, duplicate, moveState, renameState, sayOf, sayWhatItIs, swapPiece } from "./edits.ts";
import { Text } from "./Fields.tsx";
import { aboutOf, Icon, Line, oneOf } from "./kinds.tsx";
import type { Columns } from "./lanes.ts";
import { Part, Swap, Top } from "./Panel.tsx";
import { nameOf, typeOf } from "./PiecePanel.tsx";
import { exactly } from "./player.ts";
import { set, useCanvas } from "./store.ts";
import type { Asset, GameObject, Piece, State } from "./types.ts";

/* How long it lasts, which is up to what leads it. */
function Lasts({ lead, columns }: { lead: Piece; columns: Columns }) {
  const name = nameOf(lead);
  if (!columns.frames && lead.ms === null)
    return (
      <Part title="Doesn’t end by itself">
        <span>{name} is a still picture, so the state lasts until something else is shown.</span>
      </Part>
    );
  if (lead.loop)
    return (
      <Part title="Goes on and on">
        <span>
          {name} starts over every {exactly(columns.ends)}, and everything else with it.
        </span>
      </Part>
    );
  return (
    <Part title={`Ends at ${exactly(columns.ends)}`}>
      <span>Once {name} has played. Everything else goes along with it.</span>
    </Part>
  );
}

export function StatePanel({ state, lead, columns }: { state: State; lead?: Piece; columns?: Columns }) {
  const game = useCanvas((s) => s.game!);
  const object = game.objects.find((o) => o.id === state.object)!;
  const [first] = game.states.filter((s) => s.object === state.object);
  return (
    <>
      <Top kind={<Icon of="state" size={20} />} name={state.short}>
        Pick anything in it to change that instead.
      </Top>
      <div className="parts">
        <Text name="Name" value={state.short} set={(name) => renameState(state, name)} wrong={(name) => wrongName(game, object, name, state.id)} />
        <Text name="What it shows" long value={state.description} set={(text) => describeState(state, text)} />
        {lead && (
          <Part title="Led by">
            <Swap
              kind={typeOf(lead)}
              name={nameOf(lead)}
              object={state.object}
              now={lead.asset}
              fits={canLead}
              pick={(a) => void swapPiece(state.ref, lead.key, a)}
            />
          </Part>
        )}
        {lead && columns && <Lasts lead={lead} columns={columns} />}
        <div className="acts">
          {first && first.ref !== state.ref && (
            <button type="button" className="do" data-tip="It's how the object looks when nothing else is said" onClick={() => void moveState(state, first)}>
              <Line name="earlier" size={18} />
              Make it the first
            </button>
          )}
          <button type="button" className="do" onClick={() => void duplicate(state)}>
            <Line name="copy" size={18} />
            Duplicate
          </button>
          <button type="button" className="do harms" data-tip="Its animations, effects and sounds stay" onClick={() => void deleteState(state)}>
            <Line name="trash" size={18} />
            Delete state
          </button>
        </div>
      </div>
    </>
  );
}

export function AssetPanel({ asset, object }: { asset: Asset; object: GameObject }) {
  const about = aboutOf(asset);
  return (
    <>
      <Top kind={<Icon of={asset.type} size={20} />} name={asset.name}>
        {oneOf(asset.type)}
        {about && `, ${about}`}
      </Top>
      <div className="parts">
        {object.doc && asset.object === object.id && (
          <Text
            name="What it is"
            long
            value={asset.description}
            set={(text) => sayWhatItIs(asset, text)}
            wrong={(text) => (text ? "" : "It needs a few words, for whoever makes it.")}
          />
        )}
        <div className="acts">
          {object.doc && canLead(asset) && (
            <button type="button" className="do" onClick={() => set({ asking: { what: "new-state", object, lead: asset } })}>
              <Line name="plus" size={18} />
              Add state with it
            </button>
          )}
          <button type="button" className="do harms" onClick={() => set({ asking: { what: "delete", asset, item: null } })}>
            <Line name="trash" size={18} />
            Delete asset
          </button>
        </div>
      </div>
    </>
  );
}

export function ObjectPanel({ object }: { object: GameObject }) {
  const { collections, scenes } = useCanvas((s) => s.game!);
  const seen = scenes.filter((s) => s.uses.includes(object.id));
  const turn = (id: string) => {
    const next = object.collections.includes(id) ? object.collections.filter((c) => c !== id) : [...object.collections, id];
    void sayOf(object, { collections: next.length ? next.map((c) => `collection:${c}`) : null });
  };
  return (
    <>
      <Top kind={<Icon of="object" size={20} />} name="The object">
        {object.doc
          ? "Pick a state, or anything in one, to change that instead."
          : "It has no doc yet. Say what it is to give it one, and then it can have states."}
      </Top>
      <div className="parts">
        {object.doc && (
          <Text
            name="Name"
            value={object.name}
            set={(name) => sayOf(object, { name })}
            wrong={(name) => (name ? "" : "It needs a name.")}
            note={`Its ID stays ${object.id}`}
          />
        )}
        <Text
          name="What it is"
          long
          value={object.description}
          set={(description) => sayOf(object, { description })}
          wrong={(text) => (text ? "" : "It needs a few words, for whoever makes its art and sounds.")}
          note="Your agent goes by this when it makes its art and sounds."
        />
        {object.doc && collections.length > 0 && (
          <Part title="Collections">
            <div className="ways-of">
              {collections.map((c) => (
                <button key={c.id} type="button" className="do" aria-pressed={object.collections.includes(c.id)} onClick={() => turn(c.id)}>
                  <Line name="collection" size={16} />
                  {c.name}
                  {object.collections.includes(c.id) && <Line name="check" size={15} />}
                </button>
              ))}
            </div>
          </Part>
        )}
        {seen.length > 0 && (
          <Part title="Scenes it’s in">
            <div className="ways-of">
              {seen.map((s) => (
                <button key={s.ref} type="button" className="do raised" onClick={() => editScene(s.ref)}>
                  <Icon of="scene" size={16} />
                  {s.name}
                </button>
              ))}
            </div>
          </Part>
        )}
      </div>
    </>
  );
}
