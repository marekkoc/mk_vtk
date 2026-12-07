"""
Example 01: simple shapes, colours, edges, labels and saving surfaces.

- a box is triangulated, two triangles are removed and every remaining
  triangle gets a random colour;
- the box edges are drawn as lines, with small spheres at the corners and
  the corner point ids as labels;
- a triangle gets one colour per corner (colours are blended across it);
- the coloured box is saved as .vtk, .stl and .vtp.

Run:
    uv run python examples/01_shapes_and_colors.py                    # interactive window
    uv run python examples/01_shapes_and_colors.py --screenshot a.png # offscreen image

Based on: examples/legacy/test_mklib_polydata_cube_triangle.py

Created: 2018.01.16
Updated: 2026.12.07
"""

import argparse
import tempfile
from pathlib import Path

import numpy as np

from mk_vtk import mesh_io, polydata, render, sources


def build_scene(output_dir):
    rng = np.random.default_rng(0)

    # Box: triangulate, remove two triangles, colour every triangle.
    box = sources.cube(center=(4, 0, 1), size=(1, 2, 1))
    tri = polydata.triangulate(box)
    polydata.delete_cell(tri, 0)
    polydata.delete_cell(tri, 2)
    polydata.set_colors(tri, rng.integers(0, 256, size=(tri.GetNumberOfCells(), 3)), on="cells")
    polydata.print_info(tri, name="Box with two triangles removed")

    # Box frame: merge duplicated corners first (vtkCubeSource has 24 points).
    frame = polydata.edges(polydata.clean(box))

    # Triangle with one colour per corner.
    triangle = sources.triangle((1, 0, 1), (0, 0, 1), (0, 1, 1))
    polydata.set_colors(triangle, [(0, 0, 255), (0, 255, 0), (255, 0, 0)], on="points")

    # Save the coloured box in three formats.
    output_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("vtk", "stl", "vtp"):
        path = output_dir / f"box.{ext}"
        getattr(mesh_io, f"write_{ext}")(tri, path)
        print("saved", path)

    return [
        render.axes(),
        render.actor(tri, scalars=True, backface_culling=True),
        render.actor(frame, color=(0, 0, 1), line_width=2),
        render.spheres(frame, radius=0.1, color=(0, 1, 0)),
        render.labels(frame),
        render.actor(triangle, scalars=True),
        render.labels(triangle),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(tempfile.gettempdir()) / "mk_vtk_examples",
                        help="where to save the surfaces (default: system temp dir)")
    args = parser.parse_args()

    r = render.Renderer(offscreen=args.screenshot is not None, title="01 shapes and colours")
    r.add(*build_scene(args.output_dir))
    r.set_camera(position=(2, -6, 12), focal_point=(2, 0, 1), view_up=(0, 1, 0))
    r.reset_camera()
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
