/* What helps with the picture in the editor and can be shown or not, how much of the editor is for the lines under it, and whether the canvas shows the details of what's selected. The browser remembers it, since it's about how somebody works and not about the project. */
import { create } from "zustand";

/* `lines` is how much of the height the lines have, in percent, the same for a scene and an object. Without `details`, only the name of what's selected is over the canvas. */
export type Guides = { grid: boolean; layers: boolean; details: boolean; lines: number };
const KEPT = "assetcraft-guides";
export const LINES = 40;
const LEAST = { picture: 120, lines: 84 }; // screen pixels. The picture's is in style.css too

function kept(): Partial<Guides> {
  try {
    const { lines, ...is } = JSON.parse(localStorage.getItem(KEPT) ?? "{}") as Partial<Guides>;
    return typeof lines === "number" && lines > 0 && lines < 100 ? { ...is, lines } : is;
  } catch {
    return {};
  }
}

export const useGuides = create<Guides>(() => ({ grid: false, layers: true, details: true, lines: LINES, ...kept() }));

export function keepGuides(what: Partial<Guides> = {}) {
  useGuides.setState(what);
  try {
    localStorage.setItem(KEPT, JSON.stringify(useGuides.getState()));
  } catch {
    // It's only for as long as the page is open then.
  }
}

export const turn = (guide: "grid" | "layers" | "details") => keepGuides({ [guide]: !useGuides.getState()[guide] });

/* How much the lines have, in percent of `all`, once they're `by` higher. Both they and the picture always keep some room. All of it is in screen pixels. */
export function shared(lines: number, picture: number, by: number, all: number): number {
  const most = Math.max(LEAST.lines, lines + picture - LEAST.picture);
  return (Math.min(most, Math.max(LEAST.lines, lines + by)) / all) * 100;
}
