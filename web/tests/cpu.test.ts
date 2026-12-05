import { describe, expect, it } from "vitest";
import { TUNNEL } from "../src/tunnel/config.ts";
import { makeCpuTunnel } from "../src/tunnel/cpu.ts";

describe("processor tunnel", () => {
  it("keeps its mass over 200 steps around the bare cargo", () => {
    const tunnel = makeCpuTunnel(TUNNEL);
    const before = tunnel.mass();
    for (let s = 0; s < 200; s++) expect(tunnel.step()).toBe(true);
    // The tunnel is open at both ends, so the mass is not constant to the last digit: while the
    // flow gets going, the wind piles up slightly in front of the cargo (0.014 % after 200 steps).
    // A leak at a wall or in the collision would be far larger.
    expect(Math.abs(tunnel.mass() / before - 1)).toBeLessThan(5e-4);
  });

  it("turns the cells inside a square outline solid, and the cargo with them", () => {
    const tunnel = makeCpuTunnel(TUNNEL);
    const { nx, ny } = tunnel;
    // One diameter wide and high, starting one diameter behind the cargo centre. With 12 cells per
    // diameter and the cargo centre on the grid corner (60, 60), that is columns 72 to 83, rows 54 to 65.
    tunnel.setShape([[1, -0.5], [2, -0.5], [2, 0.5], [1, 0.5]]);

    let solidCells = 0, wrongCells = 0;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const inSquare = i >= 72 && i <= 83 && j >= 54 && j <= 65;
      // Cell centre less than 6 cells from the corner (60, 60), counted in half cells.
      const inCargo = (2 * i + 1 - 120) ** 2 + (2 * j + 1 - 120) ** 2 < 144;
      const solid = tunnel.solid[i * ny + j] === 1;
      if (solid) solidCells++;
      if (solid !== (inSquare || inCargo)) wrongCells++;
    }
    expect(wrongCells).toBe(0);
    expect(solidCells).toBe(144 + 112);   // the square and the cargo
  });
});
