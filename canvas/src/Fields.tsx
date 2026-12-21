/* What a number is changed with in the editor. What's typed is shown at once, since assetcraft takes a moment to work out what comes of it. */
import { useEffect, useRef, useState, type ChangeEvent, type KeyboardEvent, type ReactNode } from "react";

type NumProps = { name: string; value: number; set: (value: number) => void; unit?: string; min?: number; step?: number };

export function Num({ name, value, set, unit, min, step }: NumProps) {
  const [typed, setTyped] = useState<string | null>(null);
  return (
    <label className="num">
      {name}
      <input
        type="number"
        value={typed ?? value}
        min={min}
        step={step}
        onChange={(e) => {
          setTyped(e.target.value);
          if (/^-?\d+$/.test(e.target.value) && Number(e.target.value) >= (min ?? -Infinity)) set(Number(e.target.value));
        }}
        onBlur={() => setTyped(null)}
      />
      {unit}
    </label>
  );
}

type TextProps = {
  name: string;
  value: string;
  set: (value: string) => Promise<unknown> | void;
  long?: boolean;
  wrong?: (value: string) => string;
  note?: string;
};

/* A name, or what something is. It's written once it's left, or with Enter, and Escape leaves it as it was. */
export function Text({ name, value, set, long, wrong, note }: TextProps) {
  const [typed, setTyped] = useState<string | null>(null);
  const shown = typed ?? value;
  const odd = typed === null ? "" : (wrong?.(shown.trim()) ?? "");
  const sent = useRef<string | null>(null); // so that Enter, and then leaving it, is only one change
  const leave = () => {
    if (odd) return; // it stays, with what's wrong with it
    const said = shown.trim();
    if (typed === null || said === value) return setTyped(null);
    if (sent.current === said) return;
    sent.current = said;
    void Promise.resolve(set(said)).finally(() => {
      sent.current = null;
      setTyped((now) => (now === typed ? null : now));
    });
  };
  const all = {
    value: shown,
    "aria-invalid": !!odd,
    onChange: (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setTyped(e.target.value),
    onBlur: leave,
    onKeyDown: (e: KeyboardEvent<HTMLElement>) => {
      e.stopPropagation();
      if (e.key === "Escape" && typed !== null) {
        e.preventDefault(); // or the editor closes too
        setTyped(null);
      } else if (e.key === "Enter" && !(long && e.shiftKey)) {
        e.preventDefault();
        leave();
      }
    },
  };
  return (
    <Field name={name} wrong={odd} note={note}>
      {long ? <textarea rows={3} {...all} /> : <input type="text" {...all} />}
    </Field>
  );
}

/* A field with its name over it, and under it what's wrong with what's in it, or what it's for. */
export function Field({ name, wrong, note, children }: { name: string; wrong?: string; note?: string; children: ReactNode }) {
  return (
    <label className="field">
      <span>{name}</span>
      {children}
      {wrong ? <small role="alert">{wrong}</small> : note && <small className="soft">{note}</small>}
    </label>
  );
}

/* From nothing to all of it. It's only tried once it's let go of for a moment. */
export function Share({ name, value, set }: { name: string; value: number; set: (value: number) => void }) {
  const [slid, setSlid] = useState<number | null>(null);
  const [was, setWas] = useState(value);
  const timer = useRef(0);
  useEffect(() => () => clearTimeout(timer.current), []);
  if (value !== was) {
    setWas(value);
    setSlid(null);
  }
  const shown = slid ?? value;
  return (
    <label className="num">
      {name}
      <input
        type="range"
        min={0}
        max={1}
        step={0.05}
        value={shown}
        onChange={(e) => {
          const to = Number(e.target.value);
          setSlid(to);
          clearTimeout(timer.current);
          timer.current = window.setTimeout(() => set(to), 250);
        }}
      />
      <span className="zoom">{Math.round(shown * 100)}%</span>
    </label>
  );
}
