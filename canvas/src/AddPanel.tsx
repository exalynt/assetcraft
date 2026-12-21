/* What can be put in the state that's open: any sound, effect or picture of the project. It comes on at the moment that's shown. */
import { AssetList, useShown } from "./AssetList.tsx";
import { canShow, comesAt } from "./changing.ts";
import { addPiece } from "./edits.ts";
import { Icon, Line } from "./kinds.tsx";
import { columnOf, frameAt, inRound, type Columns } from "./lanes.ts";
import { exactly } from "./player.ts";
import { useScene } from "./scene.ts";
import { set, useCanvas } from "./store.ts";
import type { Asset, Piece, State } from "./types.ts";

type AddProps = { state: State; lead: Piece; columns: Columns };

const whenNow = (lead: Piece, columns: Columns, t: number | null) => comesAt(lead, columnOf(columns, inRound(columns, lead, t ?? 0)));

export function AddPanel({ state, lead, columns }: AddProps) {
  const object = useCanvas((s) => s.game!.objects.find((o) => o.id === state.object)!);
  const leads = useCanvas((s) => s.game!.assets.find((a) => a.id === lead.asset));
  const shown = useShown();
  const says = useScene((s) => {
    const after = whenNow(lead, columns, s.t);
    if (after === undefined) return "Comes on with the state";
    if (typeof after === "string") return `Comes on with ${after.split(".")[1]}, which is shown now`;
    return columns.frames && after < columns.ends
      ? `Comes on at frame ${frameAt(columns, after) + 1}, which is shown now`
      : `Comes on at ${exactly(after)}, which is shown now`;
  });
  const add = (asset: Asset) => {
    const picture = leads && shown(leads)?.item.picture;
    return addPiece(state.ref, asset, whenNow(lead, columns, useScene.getState().t), picture ? [Math.round(picture.w / 2), Math.round(picture.h / 2)] : null);
  };
  return (
    <>
      <header>
        <h2>Add to</h2>
        <button type="button" className="tool round" aria-label="Close" data-tip="Close" onClick={() => useScene.setState({ panel: null })}>
          <Line name="close" size={18} />
        </button>
        <div className="where">
          <Icon of="state" size={20} />
          <span>
            <b>{state.short}</b>
            <br />
            <small className="soft">{says}</small>
          </span>
        </div>
      </header>
      <AssetList object={state.object} fits={canShow} pick={(a) => void add(a)} adds />
      <footer>
        <span className="soft">Not in the list? Add it with a few words, and your agent can make it.</span>
        <button type="button" className="do raised" onClick={() => set({ asking: { what: "new-asset", object, then: add } })}>
          <Line name="pen" size={16} />
          Add asset
        </button>
      </footer>
    </>
  );
}
