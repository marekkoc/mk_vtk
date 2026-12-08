"""
Example 11: vessel centrelines from a TOF angiogram (vessels 58 and 66).

Each ``.mat`` file holds a matrix ``xList`` with one row per centreline point:
columns 0-2 are the skeleton voxel indices, columns 3-5 the sub-voxel centre
of the vessel and columns 6-8 the unit tangent vector (the other columns are
not used here). The example draws, for both vessels:

- the skeleton voxels as semi-transparent cubes (vessel 58 green, 66 blue);
- the centreline through the sub-voxel centres as a white line;
- the tangent vectors as yellow arrows at every ``--arrow-step``-th point
  (switch off with ``--no-arrows``);
- the vessel surface (``tof_2_22_34_37_58_66-COM.stl``, same coordinates)
  as a transparent grey mesh;
- with ``--output-dir`` each centreline is saved as ``tof_NN_centreline.vtp``
  (polyline with the tangents as point vectors), e.g. for ParaView or vtk.js.

Needs the files ``tof/tof_58.mat``, ``tof/tof_66.mat`` and
``tof/tof_2_22_34_37_58_66-COM.stl`` (not in the repository). They are looked
for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA`` environment
variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/11_tof_centerlines.py                    # interactive window
    uv run python examples/11_tof_centerlines.py --screenshot a.png # offscreen image
    uv run python examples/11_tof_centerlines.py --no-arrows --output-dir out

Based on: examples/legacy/test_szkielet_viewer.py,
examples/legacy/test_TangentVersors-frame.py

Created: 2018.06.20
Updated: 2026.12.08
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk

from mk_vtk import io_numpy, mesh_io, render, sources

DATA = {
    "58": Path("tof") / "tof_58.mat",
    "66": Path("tof") / "tof_66.mat",
    "surface": Path("tof") / "tof_2_22_34_37_58_66-COM.stl",
}
COLORS = {"58": (0.1, 0.9, 0.1), "66": (0.1, 0.1, 0.9)}


def find_data(data_dir):
    """Return the folder that holds all DATA files or exit with a message saying where it was looked for."""
    if data_dir:  # an explicit folder is the only place looked at
        candidates = [data_dir]
    else:
        candidates = [os.environ.get("MK_VTK_DATA"),
                      Path(__file__).resolve().parents[1] / "data_local"]
    for d in candidates:
        if d and all((Path(d) / f).is_file() for f in DATA.values()):
            return Path(d)
    tried = [str(Path(d) / f) for d in candidates if d for f in DATA.values()]
    sys.exit("Data file not found. Tried:\n  " + "\n  ".join(tried)
             + "\nGive the data folder with --data-dir or MK_VTK_DATA.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--data-dir", type=Path, help="folder that contains tof/")
    parser.add_argument("--no-arrows", action="store_true", help="do not draw the tangent vectors")
    parser.add_argument("--arrow-scale", type=float, default=5.0,
                        help="arrow length in voxels (default: 5)")
    parser.add_argument("--arrow-step", type=int, default=3,
                        help="draw an arrow at every n-th point (default: 3)")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the centrelines here (.vtp)")
    args = parser.parse_args()

    folder = find_data(args.data_dir)
    r = render.Renderer(offscreen=args.screenshot is not None, title="11 TOF centrelines")
    all_centres = []
    for name, color in COLORS.items():
        x = io_numpy.load(folder / DATA[name], key="xList")
        voxels, centres, tangents = x[:, 0:3], x[:, 3:6], x[:, 6:9]
        length = np.linalg.norm(np.diff(centres, axis=0), axis=1).sum()
        print(f"vessel {name}: {len(x)} points, centreline length {length:.1f} voxels, "
              f"|tangent| {np.linalg.norm(tangents, axis=1).mean():.3f}")
        line = sources.polyline(centres)
        r.add(render.actor(sources.cubes_at_points(voxels), color=color, opacity=0.3),
              render.actor(line, color=(1.0, 1.0, 1.0), line_width=2))
        if args.output_dir:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            vectors = numpy_to_vtk(np.ascontiguousarray(tangents), deep=True)
            vectors.SetName("tangent")
            line.GetPointData().SetVectors(vectors)
            out = args.output_dir / f"tof_{name}_centreline.vtp"
            mesh_io.write_vtp(line, out)
            print("saved", out)
        if not args.no_arrows:
            r.add(render.arrows(centres[::args.arrow_step], tangents[::args.arrow_step],
                                scale=args.arrow_scale))
        all_centres.append(centres)

    surface = mesh_io.read_stl(folder / DATA["surface"])
    print(f"surface: {surface.GetNumberOfPoints()} points, bounds {np.round(surface.GetBounds(), 1)}")
    r.add(render.actor(surface, color=(0.9, 0.9, 0.9), opacity=0.15))

    pts = np.concatenate(all_centres)
    centre = (pts.min(axis=0) + pts.max(axis=0)) / 2
    size = np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))  # fit both centrelines in view
    direction = np.array([1.0, -1.0, 0.3]) / np.linalg.norm([1.0, -1.0, 0.3])
    r.set_camera(position=centre + 2.2 * size * direction, focal_point=centre, view_up=(0, 0, 1))
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
