/* Asking for pictures only once they're seen, and knowing when they're here. */
import { useEffect, useReducer, useState, type RefObject } from "react";
import { allThere, hereOf, type Here, type Sheet } from "./pictures.ts";
import { useCanvas } from "./store.ts";

const NEAR = "300px"; // it's asked for this much before it's scrolled into sight
const found = new WeakMap<Element, () => void>();
let watch: IntersectionObserver | null = null;

/* One for all of them, since a list has many. */
const watching = () =>
  (watch ??= new IntersectionObserver(
    (all) => {
      for (const one of all) if (one.isIntersecting) found.get(one.target)?.();
    },
    { rootMargin: NEAR, scrollMargin: NEAR },
  ));

/* Whether this was ever in sight, or about to be. */
export function useSeen(ref: RefObject<Element | null>): boolean {
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    if (seen) return;
    const el = ref.current!;
    found.set(el, () => setSeen(true));
    watching().observe(el);
    return () => {
      found.delete(el);
      watching().unobserve(el);
    };
  }, [ref, seen]);
  return seen;
}

/* How it is with these, which it asks for, and again when assetcraft is back. They have to be the same list until they change. */
export function useHere(sheets: Sheet[]): Here {
  const gone = useCanvas((s) => s.gone);
  const [, look] = useReducer((n: number) => n + 1, 0);
  useEffect(() => {
    let left = false;
    void allThere(sheets).then(() => !left && look());
    return () => void (left = true);
  }, [sheets, gone]);
  return hereOf(sheets);
}
