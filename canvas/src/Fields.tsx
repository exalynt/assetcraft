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

/* A number that takes assetcraft a moment to write, so it's only written once nothing more is typed, and what was typed stays until then. */
export function NumLater({
  name,
  value,
  set,
  unit,
  min = -Infinity,
  step,
  label,
  decimals,
}: Omit<NumProps, "set"> & { set: (value: number) => Promise<unknown>; label?: string; decimals?: boolean }) {
  const [typed, setTyped] = useState<string | null>(null);
  const waits = useRef<{ timer: number; said: string | null }>({ timer: 0, said: null });
  const fine = (said: string) => (decimals ? /^-?\d*\.?\d+$/ : /^-?\d+$/).test(said) && Number(said) >= min;
  const write = () => {
    const { said, timer } = waits.current;
    clearTimeout(timer);
    waits.current.said = null;
    if (said === null) return;
    void (Number(said) === value ? Promise.resolve() : set(Number(said))).finally(() => setTyped((now) => (now === said ? null : now)));
  };
  const last = useRef(write);
  useEffect(() => {
    last.current = write;
  });
  useEffect(() => () => last.current(), []);
  return (
    <label className="num">
      {name}
      <input
        type="number"
        aria-label={label}
        value={typed ?? value}
        min={Number.isFinite(min) ? min : undefined}
        step={step}
        onChange={(e) => {
          const said = e.target.value;
          setTyped(said);
          clearTimeout(waits.current.timer);
          waits.current = { said: fine(said) ? said : null, timer: window.setTimeout(() => last.current(), 700) };
        }}
        onKeyDown={(e) => e.key === "Enter" && write()}
        onBlur={() => (waits.current.said === null ? setTyped((now) => (now !== null && fine(now) ? now : null)) : write())}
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
type ShareProps = { name: string; value: number; set: (value: number) => void; label?: string; color?: string };

export function Share({ name, value, set, label, color }: ShareProps) {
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
        aria-label={label}
        style={{ accentColor: color }}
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
