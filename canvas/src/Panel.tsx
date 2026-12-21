/* What's at the right of the editor: all that can be changed of what's picked. Each kind of thing has the same parts, in the same order. */
import { useState, type ReactNode } from "react";
import { AssetList, useShown } from "./AssetList.tsx";
import { isSound } from "./changing.ts";
import { Listen } from "./HearIt.tsx";
import { Icon, Line } from "./kinds.tsx";
import type { Kind } from "./layout.ts";
import { quiet, useCanvas } from "./store.ts";
import type { Asset } from "./types.ts";

export function Top({ kind, name, children }: { kind: ReactNode; name: string; children?: ReactNode }) {
  return (
    <header>
      <h2>
        {kind}
        {name}
      </h2>
      {children && <p className="soft">{children}</p>}
    </header>
  );
}

export const Part = ({ title, children }: { title: ReactNode; children: ReactNode }) => (
  <section>
    <h3>{title}</h3>
    {children}
  </section>
);

/* One of a few ways, of which one is on. */
export function Way({ on, icon, set, children }: { on: boolean; icon: Parameters<typeof Line>[0]["name"]; set: () => void; children: ReactNode }) {
  return (
    <button type="button" className="do" aria-pressed={on} onClick={() => !on && set()}>
      <Line name={icon} size={17} />
      {children}
    </button>
  );
}

type SwapProps = { kind: Kind; name: string; object: string; now: string; fits: (asset: Asset) => boolean; pick: (asset: Asset) => void };

/* Which asset it is, which opens to those that can be in its place. */
export function Swap({ kind, name, object, now, fits, pick }: SwapProps) {
  const [open, turn] = useState(false);
  const asset = useCanvas((s) => s.game!.assets.find((a) => a.id === now));
  const shown = useShown();
  const heard = asset && isSound(asset) ? shown(asset) : undefined;
  const setOpen = (open: boolean) => {
    quiet();
    turn(open);
  };
  return (
    <>
      <div className="swap-of">
        <button type="button" className="swap" aria-expanded={open} data-tip="Put another one in its place" onClick={() => setOpen(!open)}>
          <Icon of={kind} size={18} />
          <span className="name">{name}</span>
          <Line name="down" size={17} />
        </button>
      </div>
      {heard?.item.sound && <Listen entry={heard} name={name} />}
      {open && (
        <AssetList
          {...{ object, now, fits }}
          pick={(asset) => {
            setOpen(false);
            if (asset.id !== now) pick(asset);
          }}
        />
      )}
    </>
  );
}
