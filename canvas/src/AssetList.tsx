/* The project's assets to pick one from, by their objects: what to add to a state, what to put in another's place, or what leads a new one. */
import { useRef, useState } from "react";
import { byObject } from "./changing.ts";
import { aboutOf, Icon, Line } from "./kinds.tsx";
import { versionFor } from "./layout.ts";
import { Look } from "./Look.tsx";
import { exactly } from "./player.ts";
import { useCanvas } from "./store.ts";
import type { Asset, Entry } from "./types.ts";

/* The version of an asset that a state shows now, if there's any here. */
export function useShown(): (asset: Asset) => Entry | undefined {
  const entries = useCanvas((s) => s.entries);
  const mode = useCanvas((s) => s.layout.mode);
  return (asset) =>
    versionFor(
      entries.filter((e) => e.asset === asset),
      mode,
    );
}

const REST = 600; // ms that one that plays once stands still before it does again. As in assetcraft/canvas/shown.py

/* How long it is, or why there's nothing of it to see. */
export function longOf(asset: Asset, entry: Entry | undefined): string {
  if (!entry) return asset.points ? "only a spot" : aboutOf(asset) || "not published";
  const { sound, picture } = entry.item;
  if (sound) return exactly(sound.seconds * 1000);
  if (!picture?.steps.length) return "still";
  return exactly(picture.steps.reduce((sum, [, ms]) => sum + ms, picture.loop ? 0 : -REST));
}

type ListProps = { object: string; fits: (asset: Asset) => boolean; pick: (asset: Asset) => void; now?: string; adds?: boolean };

export function AssetList({ object, fits, pick, now, adds }: ListProps) {
  const [query, setQuery] = useState("");
  const list = useRef<HTMLDivElement>(null);
  const game = useCanvas((s) => s.game!);
  const shown = useShown();
  const groups = byObject(game, object, fits, query);
  return (
    <div className="assets">
      <input
        type="search"
        aria-label="Find an asset"
        placeholder="Find an asset"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          list.current?.scrollTo(0, 0);
        }}
        onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
      />
      <div className="found" ref={list}>
        {groups.map(({ object: whose, assets }) => (
          <div key={whose.id} role="group" aria-label={whose.name}>
            <h3>
              <Icon of="object" size={16} />
              {whose.name}
            </h3>
            {assets.map((a) => {
              const entry = shown(a);
              return (
                <button
                  key={a.id}
                  type="button"
                  className="row on"
                  aria-pressed={now === undefined ? undefined : a.id === now}
                  data-tip={a.description || undefined}
                  onClick={() => pick(a)}
                >
                  <span className="pic">{entry && <Look thing={entry} size={38} live={false} />}</span>
                  <span className="name">
                    <span className="kind">
                      <Icon of={a.type} size={16} />
                      {a.name}
                    </span>
                    <small>{longOf(a, entry)}</small>
                  </span>
                  {adds && <Line name="plus" size={18} />}
                </button>
              );
            })}
          </div>
        ))}
        {!groups.length && <p className="soft">{query ? `Nothing here matches “${query}”.` : "There's nothing for this yet."}</p>}
      </div>
    </div>
  );
}
