import { useEffect, useState } from "react";
import { ReactFlowProvider } from "@xyflow/react";
import { watch } from "./api.ts";
import { askAgain } from "./pictures.ts";
import { followLinks } from "./links.ts";
import { keepUp } from "./scene.ts";
import { Editor } from "./Editor.tsx";
import { Settle } from "./Settle.tsx";
import { Sidebar } from "./Sidebar.tsx";
import { Reading } from "./Sign.tsx";
import { Stage } from "./Stage.tsx";
import { fit, keepSaving, load, refresh, set, useCanvas } from "./store.ts";
import { Tips } from "./Tips.tsx";

export function App() {
  const [wrong, setWrong] = useState("");
  const [later, setLater] = useState<() => void>(() => () => {});
  const flow = useCanvas((s) => !!s.flow);
  const gone = useCanvas((s) => s.gone);
  const missing = useCanvas((s) => s.missing);
  const name = useCanvas((s) => s.game?.name);
  const unread = useCanvas((s) => s.game?.wrong ?? 0);

  // Once React Flow is there, since the view is its to set.
  useEffect(() => {
    if (!flow) return;
    let stop = () => {};
    let left = false;
    load()
      .then((saved) => {
        if (left) return;
        const scenes = keepUp();
        const links = followLinks();
        if (!links.linked) {
          if (saved.view) void useCanvas.getState().flow!.setViewport(saved.view);
          else requestAnimationFrame(() => fit(2));
        }
        const saving = keepSaving();
        setLater(() => saving.later);
        const unwatch = watch(
          (stamp) => void refresh(stamp).catch(() => {}), // it's asked for again at the next change
          (is) => {
            if (is) askAgain();
            set({ gone: !is });
          },
        );
        stop = () => (saving.stop(), unwatch(), links.stop(), scenes());
      })
      .catch((e: Error) => setWrong(e.message));
    return () => {
      left = true;
      stop();
    };
  }, [flow]);
  useEffect(() => {
    if (name) document.title = `${name} canvas`;
  }, [name]);

  return (
    <ReactFlowProvider>
      <div className={`app${wrong ? " unread" : ""}`}>
        <Sidebar />
        <Stage onMoved={later} />
      </div>
      {!name && !wrong && <Reading />}
      <Editor />
      <Settle />
      <Tips />
      {(wrong || gone || missing || unread > 0) && (
        <div role="status" className="note">
          {wrong
            ? `The project couldn't be read: ${wrong}`
            : gone
              ? "assetcraft has stopped, so nothing new is shown. This page goes on by itself once it's back: with `assetcraft canvas`, or when something is next shown to you here."
              : missing
                ? `There's no ${missing} to show here. It can have been renamed or deleted since, or the link is to another project.`
                : `${unread} of the project's docs can't be read. Run \`assetcraft validate\` to see why.`}
        </div>
      )}
    </ReactFlowProvider>
  );
}
