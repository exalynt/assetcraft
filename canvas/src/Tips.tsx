import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { spot } from "./spot.ts";

const WAIT = 450; // milliseconds before the first one
const SOON = 60; // and before the next, when one was just there

/* It says only what can't be read already: a name that's cut off, but not one that's all there. */
const saysOf = (of: Element) => {
  const says = of.getAttribute("data-tip");
  return of.textContent === says && of.scrollWidth <= of.clientWidth ? null : says;
};

/* The one tip there is, for whatever has a `data-tip`. The browser's own, from a `title`, can't be made to look like the rest. */
export function Tips() {
  const [tip, setTip] = useState<{ of: Element; says: string } | null>(null);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let at: Element | null = null;
    let timer = 0;
    let shown = false;
    let shut = -Infinity;
    const hide = () => {
      clearTimeout(timer);
      if (shown) shut = performance.now();
      shown = false;
      setTip(null);
    };
    const show = (of: Element) => {
      const says = of.isConnected && saysOf(of);
      if (!says) return;
      shown = true;
      setTip({ of, says });
    };
    const over = (e: PointerEvent) => {
      const of = e.pointerType === "touch" || e.buttons ? null : (e.target as Element).closest("[data-tip]");
      if (of === at) return;
      hide();
      at = of;
      if (of) timer = window.setTimeout(() => show(of), performance.now() - shut < 300 ? SOON : WAIT);
    };
    const leave = () => {
      hide();
      at = null;
    };
    const focus = (e: FocusEvent) => {
      const of = e.target as Element;
      if (!of.matches("[data-tip]:focus-visible")) return;
      hide();
      show(of);
    };
    // What was clicked says nothing more until the pointer comes back to it.
    const all = new AbortController();
    const { signal } = all;
    document.addEventListener("pointerover", over, { signal });
    document.documentElement.addEventListener("pointerleave", leave, { signal });
    document.addEventListener("focusin", focus, { signal });
    document.addEventListener("focusout", hide, { signal });
    for (const what of ["pointerdown", "keydown", "wheel", "scroll"]) document.addEventListener(what, hide, { signal, capture: true, passive: true });
    return () => {
      clearTimeout(timer);
      all.abort();
    };
  }, []);

  useLayoutEffect(() => {
    const it = box.current;
    if (!tip || !it) return;
    const { of, says } = tip;
    it.showPopover();
    const list = of.closest(".side .list, .rail") && of.closest(".side, .rail");
    const size = { w: it.offsetWidth, h: it.offsetHeight };
    const { x, y } = spot(of.getBoundingClientRect(), size, { w: innerWidth, h: innerHeight }, list?.getBoundingClientRect().right);
    it.style.left = `${x}px`;
    it.style.top = `${y}px`;
    const adds = says !== of.getAttribute("aria-label");
    if (adds) of.setAttribute("aria-describedby", "tooltip");
    return () => {
      it.hidePopover();
      if (adds) of.removeAttribute("aria-describedby");
    };
  }, [tip]);

  return (
    <div ref={box} id="tooltip" role="tooltip" popover="manual" className="tooltip">
      {tip?.says}
    </div>
  );
}
