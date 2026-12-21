/* What a number is changed with in the editor. What's typed is shown at once, since assetcraft takes a moment to work out what comes of it. */
import { useEffect, useRef, useState } from "react";

export function Num({ name, value, set }: { name: string; value: number; set: (value: number) => void }) {
  const [typed, setTyped] = useState<string | null>(null);
  return (
    <label className="num">
      {name}
      <input
        type="number"
        value={typed ?? value}
        onChange={(e) => {
          setTyped(e.target.value);
          if (/^-?\d+$/.test(e.target.value)) set(Number(e.target.value));
        }}
        onBlur={() => setTyped(null)}
      />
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
