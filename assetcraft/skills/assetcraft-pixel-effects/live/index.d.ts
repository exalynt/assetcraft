export interface EffectModule {
  meta: { size: [number, number]; origin: [number, number] };
}

/** Besides these, whatever the effect has in its own `meta.options`. */
export interface EffectOptions {
  palette?: string[];
  seed?: number;
  flip?: boolean;
  angle?: number;
  light?: number;
  [option: string]: unknown;
}

export interface Frame {
  w: number;
  h: number;
}

export function createFrame(w: number, h: number): Frame;
export function clearFrame(frame: Frame): Frame;
export function composite(frame: Frame, out: Uint8ClampedArray, background: null): Uint8ClampedArray;
export function createFx(
  effect: EffectModule,
  options?: EffectOptions & { x?: number; y?: number },
): {
  update(seconds: number): void;
  draw(frame: Frame, layer?: "back" | "front"): void;
  stop(): void;
  done(): boolean;
};
