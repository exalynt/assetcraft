/* All of the page's styles go for all of the page, so the same name in two files is one thing that changes how another looks. */
import { readdirSync, readFileSync } from "node:fs";
import { expect, test } from "vitest";

/* The names that a file says something of by themselves, and not only inside of something else. */
const namesIn = (css: string) => new Set([...css.matchAll(/^\.([\w-]+)(?:,| \{)$/gm)].map((m) => m[1]));

test("no name is styled by two files", () => {
  const files = readdirSync(import.meta.dirname).filter((f) => f.endsWith(".css"));
  const names = files.flatMap((f) => [...namesIn(readFileSync(`${import.meta.dirname}/${f}`, "utf8"))]);
  expect(names.length).toBeGreaterThan(100);
  expect(names.filter((name, i) => names.indexOf(name) !== i)).toEqual([]);
});
