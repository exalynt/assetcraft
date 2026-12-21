import { Thumb } from "./Frames.tsx";
import { KINDS, Line } from "./kinds.tsx";
import { idAt, isEntry, isState, isWhole, nameOf } from "./layout.ts";
import { ObjectDetails } from "./ObjectDetails.tsx";
import { useChosen } from "./scene.ts";
import { SceneDetails } from "./SceneDetails.tsx";
import { StateDetails } from "./StateDetails.tsx";
import { goTo, set, useCanvas } from "./store.ts";
import type { Entry, Thing } from "./types.ts";

const time = (s: number) => (s >= 10 ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}` : `${s} s`);

function sizeOf({ item }: Entry) {
  if (item.sound) return time(item.sound.seconds);
  const p = item.picture!;
  return `${p.w}×${p.h}${p.steps.length ? `, ${p.steps.length} frames` : ""}`;
}

/* What's selected: one thing in full, what a scene is made of, or the colors that a few of them have. */
export function Details() {
  const selected = useCanvas((s) => s.selected);
  const all = useCanvas((s) => s.things);
  const scene = useChosen();
  const ids = new Set(selected.map(idAt));
  const picked = all.filter((e) => ids.has(e.id));
  const [one] = picked;
  if (!picked.length) return null;
  return (
    <section aria-label="Selected" className={`details${scene || isWhole(one) ? " inside" : ""}`}>
      <button type="button" className="tool round shut" aria-label="Clear the selection" onClick={() => set({ selected: [] })}>
        <Line name="close" size={18} />
      </button>
      {picked.length > 1 ? (
        <Few picked={picked} />
      ) : isEntry(one) ? (
        <One entry={one} />
      ) : isWhole(one) ? (
        <ObjectDetails whole={one} />
      ) : isState(one.scene) ? (
        <StateDetails key={one.id} state={one.scene} />
      ) : (
        <SceneDetails key={one.id} scene={one.scene} />
      )}
    </section>
  );
}

function One({ entry }: { entry: Entry }) {
  const { item, asset, object } = entry;
  const entries = useCanvas((s) => s.entries);
  const versions = entries.filter((e) => e.asset === asset);
  const n = item.colors.length;
  const fits = n - item.off.length;
  return (
    <>
      <h2>{item.name}</h2>
      <p className="facts">
        {KINDS[asset.type].one} of {object.name}
        <br />
        {sizeOf(entry)}, {item.draft ? "draft" : "published"}
      </p>
      {asset.description && <p>{asset.description}</p>}
      {versions.length > 1 && (
        <div role="group" aria-label="Versions" className="versions">
          {versions.map((e) => (
            <button key={e.id} type="button" aria-pressed={e === entry} title={e.item.draft ? e.item.name : "The published one"} onClick={() => goTo([e.id])}>
              <Thumb entry={e} />
              {!e.item.draft && <Line name="check" size={13} />}
            </button>
          ))}
        </div>
      )}
      <Colors entry={entry} />
      {n > 0 && object.palette.length > 0 && (
        <p className={item.off.length ? "warn" : "good"}>
          {item.off.length ? `${fits || "None"} of its ${n} colors ${fits === 1 ? "is" : "are"} in the palette.` : "All of its colors are in the palette."}
        </p>
      )}
      {asset.hasDrafts && (
        <div className="settle">
          {item.draft && (
            <button type="button" className="do yes" onClick={() => set({ asking: { what: "publish", entry } })}>
              <Line name="check" size={17} />
              Publish
            </button>
          )}
          <button type="button" className="do" onClick={() => set({ asking: { what: "throw-away", entry } })}>
            Throw {versions.filter((e) => e.item.draft).length > 1 ? "drafts" : "draft"} away
          </button>
        </div>
      )}
    </>
  );
}

function Few({ picked }: { picked: Thing[] }) {
  const drawn = picked.filter(isEntry).filter((e) => e.item.colors.length);
  const shared = drawn.length > 1 ? drawn[0].item.colors.filter((c) => drawn.every((e) => e.item.colors.includes(c))).length : 0;
  return (
    <>
      <h2>{picked.length} selected</h2>
      <p className="facts">{[...new Set(picked.map((e) => (isEntry(e) ? e.object.name : nameOf(e))))].join(", ")}</p>
      {drawn.length <= 6 && drawn.map((e) => <Colors key={e.id} entry={e} name={e.item.name} />)}
      {drawn.length > 1 && <p>{shared ? `They share ${shared} color${shared > 1 ? "s" : ""}.` : "They share no colors."}</p>}
    </>
  );
}

function Colors({ entry, name }: { entry: Entry; name?: string }) {
  const { colors, off } = entry.item;
  if (!colors.length) return null;
  return (
    <div className="colors">
      {name && <div>{name}</div>}
      {colors.map((c) => (
        <span key={c} title={off.includes(c) ? `${c}, outside the palette` : c} className={off.includes(c) ? "off" : ""} style={{ background: c }} />
      ))}
    </div>
  );
}
