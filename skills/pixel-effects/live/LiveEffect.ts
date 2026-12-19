import type Phaser from "phaser";
import { clearFrame, composite, createFrame, createFx } from "./pixelfx/core/index.js";
import type { EffectModule, EffectOptions } from "./pixelfx/core/index.js";

let made = 0;

/** A pixelfx effect that runs as it's drawn, for one too big for a sheet, or that changes as it plays. */
export class LiveEffect {
  readonly image: Phaser.GameObjects.Image;
  private readonly effect: ReturnType<typeof createFx>;
  private readonly frame: ReturnType<typeof createFrame>;
  private readonly texture: Phaser.Textures.CanvasTexture;
  private readonly pixels: ImageData;

  /** The effect's origin, such as the feet of what it's on, goes at x, y. */
  constructor(scene: Phaser.Scene, effect: EffectModule, x: number, y: number, options?: EffectOptions) {
    const [w, h] = effect.meta.size;
    const [originX, originY] = effect.meta.origin;
    this.effect = createFx(effect, { ...options, x: originX, y: originY });
    this.frame = createFrame(w, h);
    this.texture = scene.textures.createCanvas(`live-effect-${made++}`, w, h)!;
    this.pixels = this.texture.context.createImageData(w, h);
    this.image = scene.add.image(x, y, this.texture).setOrigin(originX / w, originY / h);
    this.draw();
  }

  /** Call this each step. Returns whether it's still going: once it isn't, destroy it. */
  update(delta: number) {
    this.effect.update(Math.min(delta, 100) / 1000);
    if (this.effect.done()) return false;
    this.draw();
    return true;
  }

  /** Let a loop fade out. */
  stop() {
    this.effect.stop();
  }

  destroy() {
    this.image.destroy();
    this.texture.destroy();
  }

  private draw() {
    clearFrame(this.frame);
    this.effect.draw(this.frame);
    composite(this.frame, this.pixels.data, null);
    this.texture.context.putImageData(this.pixels, 0, 0);
    this.texture.refresh();
  }
}
