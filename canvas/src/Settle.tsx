import { useEffect, useRef, useState, type ReactNode, type SyntheticEvent } from "react";
import * as api from "./api.ts";
import { set, useCanvas, type Asking } from "./store.ts";
import type { Asset, Entry } from "./types.ts";

/* Publishing deletes the other versions, and the others here only delete, so each says exactly what goes before anything does. */
export function Settle() {
  const asking = useCanvas((s) => s.asking);
  if (!asking) return null;
  if (asking.what === "publish") return <Publish key={asking.entry.id} entry={asking.entry} />;
  if (asking.what === "throw-away") return <ThrowAway key={asking.entry.id} {...asking} />;
  if (asking.what === "publish-ready") return <PublishReady key={asking.id} {...asking} />;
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
    if (r.ok) set({ asking: null });
    else setWrong(r.said);
    setWorking(false);
  };
  return (
    <dialog ref={dialog} aria-labelledby="asking" onClose={() => set({ asking: null })}>
      <form onSubmit={(e) => void submit(e)}>
        <h2 id="asking">{title}</h2>
        {children}
        {wrong && <pre role="alert">{wrong}</pre>}
        <div className="answers">
          <button type="button" className="do" onClick={() => dialog.current?.close()}>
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

function Publish({ entry: { item, asset } }: { entry: Entry }) {
  const others = draftsOf(asset)
    .filter((i) => i.id !== item.id)
    .map((i) => i.name);
  return (
    <Ask title={`Publish ${item.name}?`} yes="Publish" busy="Publishing…" go={() => api.publish(asset.id, item.id)}>
      <p>
        {asset.to ? (
          <>
            Your project's copy goes to <span className="path">{asset.to}</span>.
          </>
        ) : (
          <>
            It's only kept in <span className="path">.assetcraft/published/</span>, since no <span className="path">export</span> in{" "}
            <span className="path">project.md</span> says where your project loads it from.
          </>
        )}
      </p>
      <p>
        {asset.status === "published" ? "It takes the place of the one that's published. " : ""}
        {others.length ? gone(others) : "There are no other versions to delete."} Commit and push it afterwards to share it.
      </p>
    </Ask>
  );
}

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

function PublishReady({ id, name }: Extract<Asking, { what: "publish-ready" }>) {
  const found = useAnswer(() => api.ready(id));
  const go = found?.ok && found.ready.length ? () => api.publishReady(id) : null;
  return (
    <Ask title={`Publish what's ready of ${name}?`} yes="Publish" busy="Publishing…" go={go}>
      {!found && <p>Looking…</p>}
      {found && !found.ok && <pre role="alert">{found.said}</pre>}
      {found?.ok && (
        <>
          <p>
            {found.ready.length
              ? `${list(found.ready)} will be published, in place of what's published of ${found.ready.length > 1 ? "them" : "it"} now. Commit and push afterwards to share.`
              : "There's nothing to publish without choosing first."}
          </p>
          {found.choose.length > 0 && (
            <p>
              Pick a version of {list(found.choose)} yourself: there's more than one draft of {found.choose.length > 1 ? "each" : "it"}.
            </p>
          )}
          {found.left.length > 0 && <p>{list(found.left)} isn't in its file, so that's left as it is.</p>}
        </>
      )}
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

const Lines = ({ lines }: { lines: string[] }) => (
  <ul>
    {lines.map((line) => (
      <li key={line}>{line}</li>
    ))}
  </ul>
);

const list = (names: string[]) =>
  names.length > 4 ? `${names.slice(0, 3).join(", ")} and ${names.length - 3} more` : names.join(", ").replace(/, ([^,]*)$/, " and $1");
