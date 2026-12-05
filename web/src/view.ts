// What goes on the 2D canvas: the flow picture of the processor back end, and the markings that
// lie on top of the flow whichever back end computes it.
import type { CpuTunnel } from "./tunnel/cpu.ts";
import type { Point, TunnelConfig } from "./tunnel/types.ts";

// The same colours as --paper and --you in style.css.
const PAPER = "#f3f0e8", ACCENT = "#b4380b";

export interface Projection {
  /** Canvas pixels per cargo diameter. */
  readonly scale: number;
  toCanvas(point: Point): Point;
  toTunnel(x: number, y: number): Point;
}

export function makeProjection(canvas: HTMLCanvasElement, config: TunnelConfig): Projection {
  const scale = canvas.width / config.length;
  return {
    scale,
    toCanvas: ([x, y]) => [(x + config.centre) * scale, canvas.height - (y + config.height / 2) * scale],
    toTunnel: (x, y) => [x / scale - config.centre, (canvas.height - y) / scale - config.height / 2],
  };
}

export function context2d(canvas: HTMLCanvasElement): CanvasRenderingContext2D {
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("This canvas has no 2D drawing context.");
  return ctx;
}

/**
 * Returns a function that paints the flow of the processor back end: one pixel per cell on a
 * small canvas, which is then stretched smoothly over the visible one.
 */
export function makeCpuFlowPainter(
  tunnel: CpuTunnel,
  ctx: CanvasRenderingContext2D,
  config: TunnelConfig,
): (showSpeed: boolean) => void {
  const { nx, ny } = tunnel;
  const U = config.u, n = config.n;
  const small = document.createElement("canvas");
  small.width = nx;
  small.height = ny;
  const smallCtx = context2d(small);
  const image = smallCtx.createImageData(nx, ny);
  const ux = new Float64Array(nx * ny), uy = new Float64Array(nx * ny);

  return showSpeed => {
    tunnel.velocity(ux, uy);
    const pixels = image.data;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const k = i * ny + j, p = 4 * ((ny - 1 - j) * nx + i);   // image rows run downwards, the tunnel's y runs up
      let r: number, g: number, b: number;
      if (tunnel.solid[k]) {
        r = 23; g = 24; b = 26;
      } else if (showSpeed) {
        const s = Math.min(1.6, Math.hypot(ux[k], uy[k]) / U) / 1.6;   // 0 still, 1 fast
        r = 250 - 215 * s; g = 248 - 170 * s; b = 240 - 85 * s;
      } else {
        // Spin of the fluid from the neighbours' velocities: one-sided at the inlet and outlet, wrapped at top and bottom.
        const ip = i < nx - 1 ? k + ny : k, im = i > 0 ? k - ny : k;
        const jp = j < ny - 1 ? k + 1 : k - j, jm = j > 0 ? k - 1 : k + ny - 1 - j;
        let w = ((uy[ip] - uy[im]) / ((ip - im) / ny || 1) - (ux[jp] - ux[jm]) / 2) * n / U / 3;
        if (i < 2 || i > nx - 3) w = 0;   // the inlet and outlet columns are boundary values, not flow
        w = Math.max(-1, Math.min(1, w));
        const a = Math.pow(Math.max(0, (Math.abs(w) - 0.06) / 0.94), 0.7);   // below 0.06 it is start-up ripple, left blank
        if (w > 0) {
          r = 250 - 70 * a; g = 248 - 192 * a; b = 240 - 229 * a;   // warm: turning one way
        } else {
          r = 250 - 219 * a; g = 248 - 170 * a; b = 240 - 84 * a;   // cold: the other way
        }
      }
      pixels[p] = r; pixels[p + 1] = g; pixels[p + 2] = b; pixels[p + 3] = 255;
    }
    smallCtx.putImageData(image, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(small, 0, 0, ctx.canvas.width, ctx.canvas.height);
  };
}

/** The markings on top of the flow: build box, cargo, wind direction and the stroke being drawn. */
export function paintOverlay(
  ctx: CanvasRenderingContext2D,
  projection: Projection,
  config: TunnelConfig,
  stroke: readonly Point[] | null,
): void {
  const [left, top] = projection.toCanvas([config.xMin, config.yMax]);
  const [right, bottom] = projection.toCanvas([config.xMax, -config.yMax]);
  ctx.setLineDash([5, 6]);
  ctx.lineWidth = 1;
  ctx.strokeStyle = "rgba(23,24,26,0.45)";
  ctx.strokeRect(left, top, right - left, bottom - top);
  ctx.setLineDash([]);

  const [cx, cy] = projection.toCanvas([0, 0]);
  ctx.beginPath();
  ctx.arc(cx, cy, projection.scale / 2 - 2, 0, 2 * Math.PI);
  ctx.lineWidth = 2;
  ctx.strokeStyle = PAPER;
  ctx.stroke();
  ctx.fillStyle = PAPER;
  ctx.font = "600 13px ui-sans-serif, Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText("cargo", cx, cy);

  ctx.fillStyle = "rgba(23,24,26,0.6)";
  ctx.textAlign = "left";
  ctx.fillText("wind →", 12, 18);

  if (stroke && stroke.length > 1) {
    ctx.beginPath();
    stroke.forEach((point, index) => {
      const [x, y] = projection.toCanvas(point);
      if (index) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
    });
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = ACCENT;
    ctx.stroke();
  }
}
