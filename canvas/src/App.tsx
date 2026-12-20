import { useEffect, useState } from "react";
import { ReactFlowProvider } from "@xyflow/react";
import { watch } from "./api.ts";
import { followHash, keepUp, useScene } from "./scene.ts";
import { SceneView } from "./SceneView.tsx";
import { Settle } from "./Settle.tsx";
import { Sidebar } from "./Sidebar.tsx";
import { Stage } from "./Stage.tsx";
import { fit, keepSaving, load, refresh, set, useCanvas } from "./store.ts";

export function App() {
  const [wrong, setWrong] = useState("");
  const [later, setLater] = useState<() => void>(() => () => {});
  const flow = useCanvas((s) => !!s.flow);
  const gone = useCanvas((s) => s.gone);
  const name = useCanvas((s) => s.game?.name);
  const scene = useScene((s) => s.id);
  const unread = useCanvas((s) => s.game?.wrong ?? 0);

  // Once React Flow is there, since the view is its to set.
  useEffect(() => {
    if (!flow) return;
    let stop = () => {};
    let left = false;
    load()
      .then((saved) => {
        if (left) return;
        if (saved.view) void useCanvas.getState().flow!.setViewport(saved.view);
        else requestAnimationFrame(() => fit(true));
        const saving = keepSaving();
        setLater(() => saving.later);
        const unwatch = watch(
          (stamp) => void refresh(stamp).catch(() => {}), // it's asked for again at the next change
          (is) => set({ gone: !is }),
        );
        const followed = [followHash(), keepUp()];
        stop = () => (saving.stop(), unwatch(), followed.forEach((end) => end()));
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
      <div className="app">
        <Sidebar />
        {/* React Flow stays there behind a scene, so that it's all as it was afterwards. */}
        <div className="main">
          <Stage onMoved={later} away={!!scene} />
          {scene && <SceneView key={scene} />}
        </div>
      </div>
      <Settle />
      {(wrong || gone || unread > 0) && (
        <div role="status" className="note">
          {wrong
            ? `The game couldn't be read: ${wrong}`
            : gone
              ? "assetcraft has stopped, so nothing new is shown. Run `assetcraft canvas` again."
              : `${unread} of the game's docs can't be read. Run \`assetcraft validate\` to see why.`}
        </div>
      )}
    </ReactFlowProvider>
  );
}
