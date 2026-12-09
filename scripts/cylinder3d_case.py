"""Run one 3D cylinder case and write results/cylinder3d_<case>_n<cells>.json.

The grid is set by how many cells cross the diameter. A run is a passed benchmark
only when drag, lift and, at Re 100, the Strouhal number sit inside the published
interval. Issue 42 stays open until both 3D-1Z and 3D-2Z do.
"""

import json
import sys
from pathlib import Path

import warp as wp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tunnel_taught.cylinder3d import run_channel  # noqa: E402

wp.config.log_level = wp.LOG_WARNING


def main() -> None:
    reynolds = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
    cells = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    flow_throughs = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    umax = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    result = run_channel(
        reynolds=reynolds,
        cells_across_diameter=cells,
        umax_lattice=umax,
        flow_throughs=flow_throughs,
        damping_diameters=3.0,
        device="cpu",
        progress=True,
        monitor_stride=5,
    )
    case = str(result.get("case_request", "3d")).lower()
    path = ROOT / "results" / f"cylinder3d_{case}_n{cells}.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "wrote": path.name,
                "stable": result.get("stable"),
                "drag_mean": result.get("drag_mean"),
                "drag_max": result.get("drag_max"),
                "lift_mean": result.get("lift_mean"),
                "lift_max": result.get("lift_max"),
                "strouhal": result.get("strouhal"),
                "benchmark_passed": result.get("benchmark_passed"),
                "comparison": result.get("comparison"),
            }
        ),
        flush=True,
    )
    if not result.get("stable"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
