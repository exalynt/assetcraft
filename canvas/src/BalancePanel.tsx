/* At the right of the editor: how loud all the sounds of the object or the scene are beside each other. It goes for each of them wherever it's played. */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { useShown } from "./AssetList.tsx";
import { setLoud, settleLoud } from "./balance.ts";
import { Share } from "./Fields.tsx";
import { HearIt } from "./HearIt.tsx";
import { KINDS, Line } from "./kinds.tsx";
import { isAll, movedTo, percent, pickedWith, type Group } from "./loud.ts";
import { Part, Top } from "./Panel.tsx";
import { useScene } from "./scene.ts";
import { loudOf, useCanvas } from "./store.ts";
import type { Asset, AssetType } from "./types.ts";

const open = () => useScene.setState({ picked: null, act: null, panel: "balance" });

/* Beside the one that mutes them. */
export function BalanceButton() {
  const on = useScene((s) => s.panel === "balance");
  return (
    <button
      type="button"
      className="tool"
      aria-pressed={on}
      data-tip="How loud its sounds are beside each other"
      onClick={() => (on ? useScene.setState({ panel: null }) : open())}
    >
      <Line name="balance" size={19} />
      Balance
    </button>
  );
}

const TYPES: AssetType[] = ["music", "voice", "sfx"];

/* `of` is the object or the scene that's open, whose Undo has what's changed here. */
export function BalancePanel({ groups, of }: { groups: Group[]; of: string }) {
  const [picked, setPicked] = useState<string[]>([]);
  const all = groups.flatMap((g) => g.sounds);
  const types = TYPES.filter((type) => all.some((a) => a.type === type));
  /* How loud they were when the one that's dragged was taken hold of. */
  const from = useRef<Record<string, number> | null>(null);
  useEffect(() => () => void settleLoud(), []);
  const volumes = () => Object.fromEntries(all.map((a) => [a.id, loudOf(a.id)]));
  const grab = () => {
    from.current = volumes();
    // It can be let go of anywhere.
    const letGo = () => {
      removeEventListener("pointerup", letGo);
      removeEventListener("pointercancel", letGo);
      from.current = null;
      void settleLoud();
    };
    addEventListener("pointerup", letGo);
    addEventListener("pointercancel", letGo);
  };
  const slide = (id: string, to: number) => setLoud(movedTo(from.current ?? volumes(), picked, id, to), of, !from.current);
  const kinds = [{ name: "All", ids: all.map((a) => a.id) }].concat(
    types.length > 1 ? types.map((type) => ({ name: KINDS[type].name, ids: all.filter((a) => a.type === type).map((a) => a.id) })) : [],
  );
  return (
    <>
      <Top kind={<Line name="balance" />} name="Sound balance">
        {picked.length > 1
          ? `${picked.length} picked. Move one, and all of them move.`
          : picked.length
            ? "Shift-click others to move them together."
            : "Click a name or a heading to pick it."}
      </Top>
      <div role="group" aria-label="Pick" className="switch picks">
        {kinds.map(({ name, ids }) => (
          <button key={name} type="button" className="tool" aria-pressed={isAll(picked, ids)} onClick={() => setPicked(pickedWith(picked, ids))}>
            {name}
          </button>
        ))}
      </div>
      <div className="balance">
        {groups.map((g) => {
          const ids = g.sounds.map((a) => a.id);
          return (
            <section key={g.id}>
              <button
                type="button"
                className="level-head"
                aria-pressed={ids.every((id) => picked.includes(id))}
                aria-label={`Pick all of ${g.name}`}
                onClick={(e) => setPicked(pickedWith(picked, ids, e.shiftKey || e.ctrlKey || e.metaKey))}
              >
                {g.name}
              </button>
              {g.sounds.map((a) => (
                <Level
                  key={a.id}
                  {...{ asset: a, whose: g.name, grab }}
                  on={picked.includes(a.id)}
                  pick={(more) => setPicked(pickedWith(picked, [a.id], more))}
                  slide={(to) => slide(a.id, to)}
                />
              ))}
            </section>
          );
        })}
      </div>
    </>
  );
}

type LevelProps = { asset: Asset; whose: string; on: boolean; pick: (more: boolean) => void; grab: () => void; slide: (to: number) => void };

function Level({ asset, whose, on, pick, grab, slide }: LevelProps) {
  const volume = useCanvas(() => loudOf(asset.id));
  const shown = useShown();
  return (
    <div className={`level${on ? " on" : ""}`} style={{ "--color": KINDS[asset.type].color, "--loud": volume } as CSSProperties}>
      <button type="button" className="name" aria-pressed={on} data-tip={asset.name} onClick={(e) => pick(e.shiftKey || e.ctrlKey || e.metaKey)}>
        {asset.name}
      </button>
      <input
        type="range"
        aria-label={`Volume of ${whose}, ${asset.name}`}
        aria-valuetext={percent(volume)}
        min={0}
        max={1}
        step={0.01}
        value={volume}
        onPointerDown={(e) => e.button === 0 && grab()}
        onChange={(e) => slide(Number(e.target.value))}
      />
      <b>{percent(volume)}</b>
      <HearIt entry={shown(asset)} name={asset.name} />
    </div>
  );
}

type VolumeProps = { where: ReactNode; asset: string; type: AssetType; value: number; set: (volume: number) => void };

/* How loud a sound is only here, and what comes of that and the balance. */
export function Volume({ where, asset, type, value, set }: VolumeProps) {
  const balance = useCanvas(() => loudOf(asset));
  return (
    <Part title={<>Volume in {where}</>}>
      <Share name="" label="Volume" color={KINDS[type].color} {...{ value, set }} />
      <span className="soft">
        Of its {percent(balance)} in the sound balance, so it plays at <b>{percent(value * balance)}</b>.
      </span>
      <button type="button" className="do link" onClick={open}>
        <Line name="balance" size={18} />
        Open the sound balance
      </button>
    </Part>
  );
}
