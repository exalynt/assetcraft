/* A dialog that asks for something before it's done, and stays until it is. */
import { useEffect, useRef, useState, type ReactNode, type SyntheticEvent } from "react";
import { flushSync } from "react-dom";
import * as api from "./api.ts";
import { refreshed, set } from "./store.ts";

/* `ready` is whether what it asks for is filled in, and `unready` has the fields say what's missing, once it's asked for without that. `busy` is what the button says while it's done. Without `go`, there's nothing to say yes to. */
type AskProps = {
  title: ReactNode;
  yes: string;
  busy: string;
  harm?: boolean;
  ready?: boolean;
  unready?: () => void;
  wide?: boolean;
  go: (() => Promise<api.Said>) | null;
  children: ReactNode;
};

/* To the first field that says something's wrong with it. */
export function toMissing(within: HTMLElement | null) {
  const field = within?.querySelector('.field > small[role="alert"]')?.parentElement;
  field?.querySelector<HTMLElement>("input, textarea, button")?.focus();
}

export function Ask({ title, yes, busy, harm, ready = true, unready, wide, go, children }: AskProps) {
  const [working, setWorking] = useState(false);
  const [wrong, setWrong] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);
  const submit = async (e: SyntheticEvent) => {
    e.preventDefault();
    if (!go) return;
    if (!ready) {
      flushSync(() => unready?.());
      return toMissing(dialog.current);
    }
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
    <dialog ref={dialog} className={wide ? "wide" : undefined} aria-labelledby="asking" onCancel={(e) => working && e.preventDefault()} onClose={closed}>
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

/* What assetcraft says to this, or null until it does. */
export function useAnswer<T>(ask: () => Promise<T | api.Refused>): T | api.Refused | null {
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

export const Lines = ({ lines }: { lines: string[] }) => (
  <ul>
    {lines.map((line) => (
      <li key={line}>{line}</li>
    ))}
  </ul>
);
