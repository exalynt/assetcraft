/* What a thing on the canvas is called: under an asset, and in the box of anything that opens. */
import type { ReactNode } from "react";
import { Icon } from "./kinds.tsx";
import { kindOf, nameOf } from "./layout.ts";
import type { Thing } from "./types.ts";

export function Name({ thing, strong, children }: { thing: Thing; strong: boolean; children?: ReactNode }) {
  return (
    <div className={`label${strong ? " strong" : ""}`}>
      <Icon of={kindOf(thing)} size={15} />
      {nameOf(thing)}
      {children}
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
      {children}
    </div>
  );
}
