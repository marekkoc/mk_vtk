"""
Example 09: unit tangent vectors along a 3D curve (a synthetic vessel centreline).

The curve is a helix. At every point the tangent T is drawn as a yellow arrow
and its components Tx, Ty, Tz along the x, y, z axes as red, green and blue
arrows. A semi-transparent ribbon (a triangle strip) follows the curve and
turns with it; its width points along the curve's normal (towards the axis).

No data files are needed.

Run:
    uv run python examples/09_tangent_vectors.py                      # interactive window
    uv run python examples/09_tangent_vectors.py --screenshot a.png   # offscreen image
    uv run python examples/09_tangent_vectors.py --output-dir out     # also save the curve (.vtp)
    uv run python examples/09_tangent_vectors.py --points 40 --turns 3

Based on: examples/legacy/test_TangentVersors-frame.py (there on vessel centrelines
from tof_58.mat / tof_66.mat), examples/legacy/test_triangle_strip_vtk.py

Created: 2019.07.31
Updated: 2026.12.07
"""

import argparse
from pathlib import Path

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk

from mk_vtk import curves, mesh_io, render, sources, synthetic

RADIUS = 10.0       # helix radius (mm)
PITCH = 12.0        # rise per turn (mm)
ARROW_LENGTH = 4.0  # length of a unit vector on screen (mm)
RIBBON_WIDTH = 4.0  # mm


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--points", type=int, default=20, help="number of points on the curve")
    parser.add_argument("--turns", type=float, default=1.5, help="number of helix turns")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the curve with its tangents here (.vtp)")
    args = parser.parse_args()
    if args.points < 3:
        parser.error("--points must be at least 3")
    if args.turns <= 0:
        parser.error("--turns must be positive")

    pts = synthetic.helix(n=args.points, radius=RADIUS, pitch=PITCH, turns=args.turns)
    t = curves.tangents(pts)
    print(f"helix: {len(pts)} points, radius {RADIUS:g} mm, pitch {PITCH:g} mm, {args.turns:g} turns")
    for k in (0, len(pts) // 2, len(pts) - 1):
        print(f"  point {k:3d}: P = {np.round(pts[k], 2)}, T = {np.round(t[k], 3)}")

    # curve normal: direction in which the tangent turns (for a helix: towards the axis)
    n = np.gradient(t, axis=0)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    ribbon_vertices = np.empty((2 * len(pts), 3))
    ribbon_vertices[0::2] = pts - RIBBON_WIDTH / 2 * n
    ribbon_vertices[1::2] = pts + RIBBON_WIDTH / 2 * n
    ribbon = sources.triangle_strip(ribbon_vertices)

    line = sources.polyline(pts)
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        vectors = numpy_to_vtk(t, deep=True)
        vectors.SetName("tangents")
        line.GetPointData().SetVectors(vectors)
        out = args.output_dir / "helix_tangents.vtp"
        mesh_io.write_vtp(line, out)
        print("saved", out)

    zero = np.zeros(len(t))
    components = {  # vector, colour (as in the legacy script)
        "Tx": (np.column_stack((t[:, 0], zero, zero)), (1.0, 0.0, 0.0)),
        "Ty": (np.column_stack((zero, t[:, 1], zero)), (0.0, 1.0, 0.0)),
        "Tz": (np.column_stack((zero, zero, t[:, 2])), (0.0, 0.0, 1.0)),
    }

    r = render.Renderer(offscreen=args.screenshot is not None, title="09 tangent vectors")
    r.add(render.actor(line, color=(1, 1, 1), line_width=2),
          render.actor(ribbon, color=(0.6, 0.8, 1.0), opacity=0.5),
          render.spheres(pts, radius=0.4, color=(1.0, 1.0, 0.1)),
          render.arrows(pts, t, scale=ARROW_LENGTH, color=(1.0, 1.0, 0.1)))
    for vec, color in components.values():
        r.add(render.arrows(pts, vec, scale=ARROW_LENGTH, color=color))
    middle = pts.mean(axis=0)
    r.set_camera(position=middle + (70, -60, 10), focal_point=middle, view_up=(0, 0, 1))
    r.reset_camera()
    r.camera.Zoom(1.3)
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
