import type { Score } from "./types.ts";

/**
 * Mean drag over the second half of the run, over whole shedding periods where there are any.
 * `recorded` of `total` samples have been written so far.
 */
export function scoreRun(drag: Float64Array, lift: Float64Array, recorded: number, total: number): Score | null {
  let from = Math.floor(0.5 * total), to = recorded;
  if (to - from < 2) return null;

  let mean = 0;
  for (let i = from; i < to; i++) mean += lift[i];
  mean /= to - from;

  // Each upward zero crossing of the lift starts a new shedding period.
  let low = Infinity, high = -Infinity;
  const crossings: number[] = [];
  for (let i = from; i < to; i++) {
    const c = lift[i] - mean;
    if (c < low) low = c;
    if (c > high) high = c;
    if (i + 1 < to && c < 0 && lift[i + 1] - mean >= 0) crossings.push(i);
  }
  const swing = (high - low) / 2;
  // Cutting at whole periods keeps a half-finished one from tilting the mean.
  // A swing below 0.01 is ripple, not shedding, and has no periods to cut at.
  if (crossings.length > 3 && swing > 0.01) {
    from = crossings[0];
    to = crossings[crossings.length - 1];
  }

  let dragSum = 0, liftSum = 0;
  for (let i = from; i < to; i++) {
    dragSum += drag[i];
    liftSum += lift[i];
  }
  return { drag: dragSum / (to - from), liftMean: liftSum / (to - from), liftSwing: swing, done: recorded >= total };
}
