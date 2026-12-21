/* What helps with the picture in the editor, and can be shown or not. The browser remembers it, since it's about how somebody works and not about the project. */
import { create } from "zustand";

export type Guides = { grid: boolean; layers: boolean };
const KEPT = "assetcraft-guides";

function kept(): Partial<Guides> {
  try {
    return JSON.parse(localStorage.getItem(KEPT) ?? "{}") as Partial<Guides>;
  } catch {
    return {};
  }
}

export const useGuides = create<Guides>(() => ({ grid: false, layers: true, ...kept() }));

export function turn(guide: keyof Guides) {
  useGuides.setState((s) => ({ [guide]: !s[guide] }));
  try {
    localStorage.setItem(KEPT, JSON.stringify(useGuides.getState()));
  } catch {
    // It's only for as long as the page is open then.
  }
}
