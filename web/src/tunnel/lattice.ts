import type { Outline, TunnelConfig } from "./types.ts";

/** What both back ends derive from the settings before the first step. */
export function latticeOf(config: TunnelConfig) {
  const { n, u } = config;
  const viscosity = u * n / config.re;
  const tauEven = 3 * viscosity + 0.5;
  // The product (tauEven - 0.5)(tauOdd - 0.5) = 3/16 puts a bounce-back wall exactly halfway
  // between two cells, whatever the viscosity.
  const tauOdd = 0.5 + (3 / 16) / (tauEven - 0.5);
  return {
    nx: config.length * n,
    ny: config.height * n,
    omegaEven: 1 / tauEven,
    omegaOdd: 1 / tauOdd,
    /** Turns a force per step into a coefficient on the cargo diameter. */
    forceToCoefficient: 2 / (u * u * n),
  };
}

/**
 * Marks the cells whose centre lies in the cargo or inside the outline. The cargo is always solid.
 * The back ends store their grids in different orders, so each passes its own `cellIndex`.
 */
export function rasterise(
  config: TunnelConfig,
  outline: Outline | null,
  solid: Uint8Array | Uint32Array,
  cellIndex: (i: number, j: number) => number,
): void {
  const { n } = config;
  const nx = config.length * n, ny = config.height * n;
  const vertices = outline !== null && outline.length >= 3 ? outline : null;
  for (let i = 0; i < nx; i++) {
    const x = (i + 0.5) / n - config.centre;
    for (let j = 0; j < ny; j++) {
      const y = (j + 0.5) / n - 0.5 * config.height;
      const inCargo = x * x + y * y < 0.25;
      solid[cellIndex(i, j)] = inCargo || (vertices !== null && isInside(vertices, x, y)) ? 1 : 0;
    }
  }
}

/** Even-odd rule: inside when a ray to the right crosses the outline an odd number of times. */
function isInside(outline: Outline, px: number, py: number): boolean {
  let inside = false;
  for (let a = 0; a < outline.length; a++) {
    const [x1, y1] = outline[a];
    const [x2, y2] = outline[(a + 1) % outline.length];
    if ((y1 > py) !== (y2 > py) && px < x1 + (py - y1) * (x2 - x1) / (y2 - y1)) inside = !inside;
  }
  return inside;
}
