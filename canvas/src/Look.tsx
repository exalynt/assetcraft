/* How anything that's on a card or in a list of the editor looks: it stands still, or moves while it's `live`. */
import { useMemo, type CSSProperties } from "react";
import { Moving } from "./Crop.tsx";
import { Wave } from "./Frames.tsx";
import { Head } from "./HearIt.tsx";
import { KINDS } from "./kinds.tsx";
import { isEntry, isState, isWhole } from "./layout.ts";
import { telling, trackOf } from "./player.ts";
import { useCanvas } from "./store.ts";
import type { Entry, Mode, Stood, Thing } from "./types.ts";

type Size = { size: number; live: boolean };

export function Look({ thing, ...size }: { thing: Thing } & Size) {
  const mode = useCanvas((s) => s.layout.mode);
  if (isEntry(thing)) return <Asset entry={thing} {...size} />;
  if (isWhole(thing)) {
    const [lead] = [thing.lead[mode]].flat();
    return lead ? <Look thing={lead} {...size} /> : null;
  }
  return <Played stood={thing} mode={mode} {...size} />;
}

function Asset({ entry, size, live }: { entry: Entry } & Size) {
  const { picture } = entry.item;
  const tracks = useMemo(() => (entry.item.picture ? [trackOf(entry)] : []), [entry]);
  if (!picture)
    return (
      <span className="heard" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
        <Wave entry={entry} />
        <Head entry={entry} />
      </span>
    );
  // An effect starts from nothing, so it stands still some way in.
  const into = entry.asset.type === "effect" ? picture.steps.slice(0, Math.floor(picture.steps.length / 3)).reduce((sum, [, ms]) => sum + ms, 0) : 0;
  return <Moving tracks={tracks} t={into} of={entry.asset.id} whole={[picture.w, picture.h]} size={size} live={live} />;
}

function Played({ stood: { scene }, mode, size, live }: { stood: Stood; mode: Mode } & Size) {
  const { size: whole, still, script, objects } = scene[mode];
  if (!whole || !still?.some((t) => t.file)) return null;
  const state = isState(scene) && script;
  return <Moving tracks={still} t={state ? telling(state) : 0} of={state ? objects?.[0]?.shows : null} whole={whole} size={size} live={live} />;
}
