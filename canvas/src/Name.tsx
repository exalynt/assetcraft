/* What a thing on the canvas is called: under an asset, and in the box of anything that opens. */
import type { ReactNode } from "react";
import { Icon } from "./kinds.tsx";
import { changesOf, kindOf, nameOf } from "./layout.ts";
import type { Asset, Thing } from "./types.ts";

/* After the name of whatever has drafts, or has anything in it that does. */
export function Changed({ of }: { of?: Thing | Asset | null }) {
  if (!of) return null;
  const { hasDrafts, published } = changesOf(of);
  if (!hasDrafts) return null;
  const says = published ? "Changed since it was published" : "Not published yet";
  return <i className="changed" role="img" aria-label={says} data-tip={says} />;
}

export function Name({ thing, strong }: { thing: Thing; strong: boolean }) {
  return (
    <div className={`label${strong ? " strong" : ""}`}>
      <Icon of={kindOf(thing)} size={15} />
      {nameOf(thing)}
      <Changed of={thing} />
    </div>
  );
}

export function Title({ thing, children }: { thing: Thing; children?: ReactNode }) {
  return (
    <div className="title">
      <Icon of={kindOf(thing)} size={16} />
      <span className="name" data-tip={nameOf(thing)}>
        {nameOf(thing)}
      </span>
      <Changed of={thing} />
      {children}
    </div>
  );
}
