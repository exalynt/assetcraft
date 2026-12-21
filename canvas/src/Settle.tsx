import * as api from "./api.ts";
import { Ask, Lines, useAnswer } from "./Ask.tsx";
import { Making } from "./Making.tsx";
import { list } from "./review.ts";
import { Review } from "./Review.tsx";
import { useCanvas, type Asking } from "./store.ts";
import type { Asset } from "./types.ts";

/* What's asked before anything is published or deleted. What deletes says exactly what goes. */
export function Settle() {
  const asking = useCanvas((s) => s.asking);
  if (!asking) return null;
  if (asking.what === "review") return <Review key={asking.of} of={asking.of} />;
  if (asking.what === "throw-away") return <ThrowAway key={asking.entry.id} {...asking} />;
  if (asking.what === "delete") return <Delete key={asking.asset.id} asset={asking.asset} />;
  return <Making asking={asking} />;
}

const draftsOf = (asset: Asset) => asset.items.filter((i) => i.draft);
const gone = (names: string[]) => `${list(names)} will be deleted, and there's no way back to ${names.length > 1 ? "them" : "it"}.`;

function ThrowAway({ entry: { item, asset }, all }: Extract<Asking, { what: "throw-away" }>) {
  const drafts = draftsOf(asset);
  const names = all ? drafts.map((i) => i.name) : [item.name];
  const left = all ? [] : drafts.filter((i) => i.id !== item.id).map((i) => i.name);
  const title = all ? `${drafts.length > 1 ? `all ${drafts.length} drafts` : "the draft"} of ${asset.name}` : item.name;
  const go = () => api.throwAway(asset.id, all ? undefined : item.id);
  return (
    <Ask title={`Throw away ${title}?`} yes="Throw away" busy="Throwing away…" harm go={go}>
      <p>
        {gone(names)}{" "}
        {left.length
          ? `${list(left)} ${left.length > 1 ? "stay" : "stays"}.`
          : asset.status === "published"
            ? "The published one stays as it is."
            : "Nothing of it was published."}
      </p>
    </Ask>
  );
}

function Delete({ asset }: { asset: Asset }) {
  const found = useAnswer(() => api.wouldDelete(asset.id));
  const free = found?.ok && !found.uses.length;
  return (
    <Ask title={`Delete ${asset.name} from the project?`} yes="Delete" busy="Deleting…" harm go={free ? () => api.deleteAsset(asset.id) : null}>
      {!found && <p>Looking…</p>}
      {found && !found.ok && <pre role="alert">{found.said}</pre>}
      {found?.ok && found.uses.length > 0 && (
        <>
          <p>It can't be deleted while something uses it. Take it out of these first, or ask your agent to:</p>
          <Lines lines={found.uses} />
        </>
      )}
      {free && (
        <>
          <p>This deletes:</p>
          <Lines lines={found.goes} />
          <p>Look for it in your project's code too: assetcraft can't tell whether that still loads it.</p>
        </>
      )}
    </Ask>
  );
}
