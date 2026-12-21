/* The grid over the picture in the editor: where its lines are and what they're called. It's in screen pixels, and knows nothing of React or the page. */

const NEAR = 48; // screen pixels between two lines with a number, at least
const PARTS = 4; // that there are between those

/* How many of the art's pixels are between two lines with a number: 8, 16, 32 and so on, as sprites are measured. */
export function stepFor(zoom: number): number {
  let step = 8;
  while (step * zoom < NEAR) step *= 2;
  return step;
}

export type Tick = { value: number; at: number; named: boolean };

/* The lines along one side that's so long, with 0 at `zero`. Each is on a whole pixel of the screen, so that they all look the same between whole steps. */
export function ticksOf(zero: number, zoom: number, long: number): Tick[] {
  const step = stepFor(zoom);
  const each = step / PARTS;
  const ticks: Tick[] = [];
  for (let n = Math.ceil(-zero / zoom / each); zero + n * each * zoom <= long; n++)
    ticks.push({ value: n * each || 0, at: Math.round(zero + n * each * zoom), named: n % PARTS === 0 });
  return ticks;
}
