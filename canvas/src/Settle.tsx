import { useState } from "react";
import * as api from "./api.ts";
import { Ask, Lines, useAnswer } from "./Ask.tsx";
import { waysToDelete, type Way } from "./deleting.ts";
import { Making } from "./Making.tsx";
import { useCanvas } from "./store.ts";
import type { Asset, Item } from "./types.ts";

/* What's asked before anything is deleted, and what's made here. What deletes says exactly what goes. */
export function Settle() {
  const asking = useCanvas((s) => s.asking);
  if (!asking) return null;
  if (asking.what === "delete") return <Delete key={asking.item?.id ?? asking.asset.id} {...asking} />;
  return <Making asking={asking} />;
}

/* Some names, as they're said: a, b and c. */
const list = (names: string[]) =>
  names.length > 4 ? `${names.slice(0, 3).join(", ")} and ${names.length - 3} more` : names.join(", ").replace(/, ([^,]*)$/, " and $1");

const gone = (names: string[]) => `${list(names)} will be deleted, and there's no way back to ${names.length > 1 ? "them" : "it"}.`;

type DeleteProps = { asset: Asset; item: Item | null };

/* A draft that was picked is only that, unless they say that they mean more. */
function Delete({ asset, item }: DeleteProps) {
  const ways = waysToDelete(asset, item);
  const [way, setWay] = useState<Way>(ways[0]);
  const found = useAnswer(() => api.wouldDelete(asset.id));
  const free = found?.ok && !found.uses.length;
  const go = {
    version: () => api.throwAway(asset.id, item!.id),
    drafts: () => api.throwAway(asset.id),
    all: free ? () => api.deleteAsset(asset.id) : null,
  }[way];
  const drafts = asset.items.filter((i) => i.draft).map((i) => i.name);
  const names: Record<Way, string> = {
    version: `Only ${item?.label ?? item?.name}`,
    drafts: drafts.length > 1 ? `All ${drafts.length} drafts of ${asset.name}` : `Only the draft of ${asset.name}`,
    all: `All of ${asset.name}, for good`,
  };
  return (
    <Ask title={`Delete ${item?.draft ? `${asset.name} · ${item.label ?? item.name}` : asset.name}?`} yes="Delete" busy="Deleting…" harm go={go}>
      {ways.length > 1 && (
        <div role="radiogroup" aria-label="What to delete" className="choices">
          {ways.map((one) => (
            <label key={one}>
              <input type="radio" name="way" checked={one === way} onChange={() => setWay(one)} />
              {names[one]}
            </label>
          ))}
        </div>
      )}
      {way === "all" ? <Everything found={found} /> : <Drafts {...{ asset, drafts }} only={way === "version" ? item!.name : null} />}
    </Ask>
  );
}

function Drafts({ asset, drafts, only }: { asset: Asset; drafts: string[]; only: string | null }) {
  const left = only ? drafts.filter((name) => name !== only) : [];
  const stays = asset.status === "published" ? "The published one stays as it is." : "Nothing of it was published. What its doc says of it stays.";
  return (
    <p>
      {gone(only ? [only] : drafts)} {left.length ? `${list(left)} ${left.length > 1 ? "stay" : "stays"}.` : stays}
    </p>
  );
}

/* What would go with an asset, or what still uses it. */
function Everything({ found }: { found: api.Goes | api.Refused | null }) {
  if (!found) return <p>Looking…</p>;
  if (!found.ok) return <pre role="alert">{found.said}</pre>;
  if (found.uses.length)
    return (
      <>
        <p>It can't be deleted while something uses it. Take it out of these first, or ask your agent to:</p>
        <Lines lines={found.uses} />
      </>
    );
  return (
    <>
      <p>This deletes:</p>
      <Lines lines={found.goes} />
      <p>Look for it in your project's code too: assetcraft can't tell whether that still loads it.</p>
    </>
  );
}
