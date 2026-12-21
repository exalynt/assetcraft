import { useEffect, useRef, useState, type SyntheticEvent } from "react";
import * as api from "./api.ts";
import { set, useCanvas, type Asking } from "./store.ts";

/* Publishing deletes the other versions, and throwing away deletes them all, so both say exactly what goes before anything does. */
export function Settle() {
  const asking = useCanvas((s) => s.asking);
  return asking && <Ask key={`${asking.what} ${asking.entry.id}`} asking={asking} />;
}

function Ask({ asking }: { asking: Asking }) {
  const { item, asset } = asking.entry;
  const [to, setTo] = useState(asset.to ?? "");
  const [busy, setBusy] = useState(false);
  const [wrong, setWrong] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);

  const publishing = asking.what === "publish";
  const drafts = asset.items.filter((i) => i.draft);
  const others = drafts.filter((i) => i.id !== item.id).map((i) => i.name);
  const go = async (e: SyntheticEvent) => {
    e.preventDefault();
    setBusy(true);
    setWrong("");
    const r = await (publishing ? api.publish(asset.id, item.id, to.trim()) : api.throwAway(asset.id)).catch(() => ({
      ok: false,
      said: "assetcraft doesn't answer.",
    }));
    if (r.ok) set({ asking: null });
    else setWrong(r.said);
    setBusy(false);
  };
  return (
    <dialog ref={dialog} aria-labelledby="asking" onClose={() => set({ asking: null })}>
      <form onSubmit={go}>
        <h2 id="asking">
          {publishing ? `Publish ${item.name}?` : `Throw away ${drafts.length > 1 ? `all ${drafts.length} drafts` : "the draft"} of ${asset.name}?`}
        </h2>
        {publishing ? (
          <>
            <label>
              The file the project loads
              <input value={to} onChange={(e) => setTo(e.target.value)} readOnly={asset.inGame} required spellCheck={false} />
            </label>
            <p>
              {asset.inGame ? "It takes the place of the one that's there. " : ""}
              {others.length
                ? `${list(others)} will be deleted, and there's no way back to ${others.length > 1 ? "them" : "it"}.`
                : "There are no other versions to delete."}{" "}
              Commit and push it afterwards to share it.
            </p>
          </>
        ) : (
          <p>
            {list(drafts.map((i) => i.name))} will be deleted, and there's no way back to {drafts.length > 1 ? "them" : "it"}.{" "}
            {asset.inGame ? "The published one stays as it is." : "Nothing of it was published."}
          </p>
        )}
        {wrong && <pre role="alert">{wrong}</pre>}
        <div className="answers">
          <button type="button" className="do" onClick={() => dialog.current?.close()}>
            Cancel
          </button>
          <button type="submit" className={`do ${publishing ? "yes" : "no"}`} disabled={busy}>
            {publishing ? (busy ? "Publishing…" : "Publish") : busy ? "Throwing away…" : "Throw away"}
          </button>
        </div>
      </form>
    </dialog>
  );
}

const list = (names: string[]) =>
  names.length > 4 ? `${names.slice(0, 3).join(", ")} and ${names.length - 3} more` : names.join(", ").replace(/, ([^,]*)$/, " and $1");
