/* What's shown in place of something that isn't here yet. It's only seen after a moment, by loading.css, since most of it is here before that. */
import type { Here } from "./pictures.ts";
import "./loading.css";

/* In the middle of a picture. Nothing once that's there. */
export function Sign({ here }: { here: Here }) {
  if (here === "there") return null;
  if (here === "waiting") return <span role="status" aria-label="Loading" className="sign spin" />;
  return <span role="img" aria-label="A picture couldn't be loaded" data-tip="A picture couldn't be loaded" className="sign lost" />;
}

/* Over an empty canvas, while assetcraft goes through the project's files. */
export const Reading = () => (
  <p role="status" className="reading">
    <span className="spin" />
    Reading the project…
  </p>
);

/* In the sidebar's list until then: rows with nothing in them yet. */
export const Blanks = () => (
  <div aria-hidden="true" className="blanks">
    {[62, 44, 71, 53, 38, 66].map((wide) => (
      <div key={wide}>
        <i />
        <i style={{ width: `${wide}%` }} />
      </div>
    ))}
  </div>
);
