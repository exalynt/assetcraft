import { useEffect, useRef, useState, type ReactNode, type SyntheticEvent } from "react";
import * as api from "./api.ts";
import { list } from "./review.ts";
import { Review } from "./Review.tsx";
import { refreshed, set, useCanvas, type Asking } from "./store.ts";
import type { Asset } from "./types.ts";

/* What's asked before anything is published or deleted. What deletes says exactly what goes. */
export function Settle() {
  const asking = useCanvas((s) => s.asking);
  if (!asking) return null;
  if (asking.what === "review") return <Review key={asking.of} of={asking.of} />;
  if (asking.what === "throw-away") return <ThrowAway key={asking.entry.id} {...asking} />;
  return <Delete key={asking.asset.id} asset={asking.asset} />;
}

/* `busy` is what the button says while it's done. Without `go`, there's nothing to say yes to. */
type AskProps = { title: string; yes: string; busy: string; harm?: boolean; go: (() => Promise<api.Said>) | null; children: ReactNode };

function Ask({ title, yes, busy, harm, go, children }: AskProps) {
  const [working, setWorking] = useState(false);
  const [wrong, setWrong] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);
  const submit = async (e: SyntheticEvent) => {
    e.preventDefault();
    if (!go) return;
    setWorking(true);
    setWrong("");
    const r = await go().catch(() => ({ ok: false, said: "assetcraft doesn't answer." }));
    if (r.ok) {
      await refreshed().catch(() => {}); // so that it's gone from the canvas once this closes
      return set({ asking: null });
    }
    setWrong(r.said);
    setWorking(false);
  };
  /* There's no way to stop it once it's begun, so this stays until it's over, to say so when it goes wrong. */
  const closed = () => (working ? dialog.current?.showModal() : set({ asking: null }));
  return (
    <dialog ref={dialog} aria-labelledby="asking" onCancel={(e) => working && e.preventDefault()} onClose={closed}>
      <form onSubmit={(e) => void submit(e)}>
        <h2 id="asking">{title}</h2>
        {children}
        {wrong && <pre role="alert">{wrong}</pre>}
        <div className="answers">
          <button type="button" className="do" disabled={working} onClick={() => dialog.current?.close()}>
            {go ? "Cancel" : "Close"}
          </button>
          {go && (
            <button type="submit" className={`do ${harm ? "no" : "yes"}`} disabled={working}>
              {working ? busy : yes}
            </button>
          )}
        </div>
      </form>
    </dialog>
  );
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

/* What assetcraft says to this, or null until it does. */
function useAnswer<T>(ask: () => Promise<T | api.Refused>): T | api.Refused | null {
  const [answer, setAnswer] = useState<T | api.Refused | null>(null);
  const first = useRef(ask);
  useEffect(() => {
    let mine = true;
    first
      .current()
      .catch((): api.Refused => ({ ok: false, said: "assetcraft doesn't answer." }))
      .then((found) => mine && setAnswer(found));
    return () => void (mine = false);
  }, []);
  return answer;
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

const Lines = ({ lines }: { lines: string[] }) => (
  <ul>
    {lines.map((line) => (
      <li key={line}>{line}</li>
    ))}
  </ul>
);
