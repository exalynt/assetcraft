/* What an object can show in a scene: its states, and its assets by themselves. */
import { useState } from "react";
import { longOf, PickRow, useShown } from "./AssetList.tsx";
import { canShow, isSound, refOf } from "./changing.ts";
import { Listen } from "./HearIt.tsx";
import { Icon, Line } from "./kinds.tsx";
import { isEntry, type Kind } from "./layout.ts";
import { Look } from "./Look.tsx";
import { exactly } from "./player.ts";
import { lastsOf } from "./scripting.ts";
import { quiet, useCanvas } from "./store.ts";
import type { Asset, Thing } from "./types.ts";

export type Option = { ref: string; object: string; id: string; name: string; says: string; words: string; kind: Kind; thing?: Thing; asset?: Asset };

export function useOptions() {
  const game = useCanvas((s) => s.game!);
  const things = useCanvas((s) => s.things);
  const mode = useCanvas((s) => s.layout.mode);
  const shown = useShown();
  const stateSays = (ref: string) => {
    const { ms } = lastsOf(game, mode, ref);
    if (ms !== null) return exactly(ms);
    return game.states.find((s) => s.ref === ref)?.[mode].pieces?.[0].starts?.length ? "goes on and on" : "still";
  };
  const assetSays = (asset: Asset) => {
    const entry = shown(asset);
    return entry?.item.picture?.loop ? "goes on and on" : longOf(asset, entry);
  };
  return {
    /* Its states first. */
    of: (object: string, fits: (asset: Asset) => boolean, states = true): Option[] => [
      ...(states ? game.states.filter((s) => s.object === object) : []).map((s) => ({
        ...{ ref: s.ref, object, id: s.id, name: s.short, kind: "state" as const },
        ...{ says: stateSays(s.ref), words: s.description, thing: things.find((t) => t.id === s.ref) },
      })),
      ...game.assets
        .filter((a) => a.object === object && canShow(a) && fits(a))
        .map((a) => ({
          ...{ ref: refOf(a), object, id: a.name, name: a.name, kind: a.type, asset: a },
          ...{ says: assetSays(a), words: `${a.type} ${a.description}`, thing: shown(a) },
        })),
    ],
    lasts: (ref: string) => lastsOf(game, mode, ref),
  };
}

export function OptionRow({ option, on, adds, pick }: { option: Option; on?: boolean; adds?: boolean; pick: () => void }) {
  return (
    <PickRow name={option.name} sound={soundOf(option)} entry={entryOf(option)} {...{ adds, pick }}>
      <button type="button" className="row on" aria-pressed={on} onClick={pick}>
        <span className="pic">{option.thing && <Look thing={option.thing} size={38} live={false} />}</span>
        <span className="name">
          <span className="kind">
            <Icon of={option.kind} size={16} />
            {option.name}
          </span>
          <small>{option.says}</small>
        </span>
      </button>
    </PickRow>
  );
}
const soundOf = ({ asset }: Option) => !!asset && isSound(asset);
const entryOf = ({ thing }: Option) => (thing && isEntry(thing) ? thing : undefined);

type SwapProps = { options: Option[]; now: string | null; none?: string; pick: (option: Option | null) => void };

/* What it shows, which opens to all that it can show. `none` is what it's called when it shows nothing of its own, where that can be. */
export function SwapShown({ options, now, none, pick }: SwapProps) {
  const [open, turn] = useState(false);
  const setOpen = (open: boolean) => {
    quiet();
    turn(open);
  };
  const one = options.find((o) => o.ref === now);
  const heard = one && soundOf(one) ? entryOf(one) : undefined;
  const choose = (option: Option | null) => {
    setOpen(false);
    if ((option?.ref ?? null) !== now) pick(option);
  };
  return (
    <>
      <div className="swap-of">
        <button type="button" className="swap" aria-expanded={open} data-tip="Have it show something else" onClick={() => setOpen(!open)}>
          {one && <Icon of={one.kind} size={18} />}
          <span className="name">{one?.name ?? (now ? now.split("#")[1] : none)}</span>
          <Line name="down" size={17} />
        </button>
      </div>
      {heard?.item.sound && <Listen entry={heard} name={one!.name} />}
      {open && (
        <div className="assets">
          <div className="found">
            {none && (
              <button type="button" className="row on" aria-pressed={!now} onClick={() => choose(null)}>
                <span className="pic" />
                <span className="name">{none}</span>
              </button>
            )}
            {options.map((o) => (
              <OptionRow key={o.ref} option={o} on={o.ref === now} pick={() => choose(o)} />
            ))}
          </div>
        </div>
      )}
    </>
  );
}
