"""
Example 12: a numerical vessel tree model from a ``.ves`` file, drawn as tubes.

A ``.ves`` file has one header line and then one vessel segment per line:
``x1 y1 z1 x2 y2 z2 r`` (start, end and radius, in metres). ``normal01_4000_036.ves``
is a full tree (7999 segments, 4000 end points); ``vtree_tra.ves`` holds its
49 segments with radius >= 2 voxels (the thick part of the tree).

The coordinates are converted to voxels of the 256^3 image that was simulated from
the tree (as in the MRISimulator program, 2008): the scene is a cube of side
``2 * (max |coordinate| + 2 * max radius)`` of the full tree, centred at the origin.
In these voxel units the tree lies on the vessels of the RAW volume of example 05.

Every segment is a tube of its radius, with spheres at the joints
(``sources.tubes``), coloured by radius (``--colors radius``, default) or with
a random colour per segment (``--colors random``). With ``--output-dir`` the tubes
are saved as ``.vtp`` (with the "radius" array) and ``.stl``.

Needs the files ``normal01/normal01_4000_036.ves`` (always, it sets the scale)
and ``normal01/vtree_tra.ves`` (for ``--file vtree_tra``), not in the repository.
They are looked for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA``
environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/12_ves_vessel_tree.py                     # interactive window
    uv run python examples/12_ves_vessel_tree.py --screenshot a.png  # offscreen image
    uv run python examples/12_ves_vessel_tree.py --file vtree_tra --colors random
    uv run python examples/12_ves_vessel_tree.py --output-dir out

Based on: examples/legacy/test_mklib_vesselView.py,
examples/legacy/test_mklib_vesselView_with_colors.py,
examples/legacy/test_mklib_vesselView_with_spheres.py

Created: 2019.01.19
Updated: 2026.12.08
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np

from mk_vtk import io_numpy, mesh_io, render, sources

DATA = {
    "normal01_4000_036": Path("normal01") / "normal01_4000_036.ves",
    "vtree_tra": Path("normal01") / "vtree_tra.ves",
}
IMAGE_SIZE = 256  # voxels per side of the simulated image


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


def scene_voxel(full_tree):
    """Return (shift, voxel size) that map tree coordinates (m) to voxels: (xyz + shift) / voxel."""
    scene = 2 * (np.abs(full_tree[:, :6]).max() + 2 * full_tree[:, 6].max())
    return scene / 2, scene / IMAGE_SIZE


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--data-dir", type=Path, help="folder that contains normal01/")
    parser.add_argument("--file", choices=list(DATA), default="normal01_4000_036",
                        help="tree to show: normal01_4000_036 (default, the full tree) "
                             "or vtree_tra (its segments with radius >= 2 voxels)")
    parser.add_argument("--colors", choices=["radius", "random"], default="radius",
                        help="colour by radius or a random colour per segment (default: radius)")
    parser.add_argument("--sides", type=int, default=8, help="sides of every tube (default: 8)")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the tubes here (.vtp and .stl)")
    args = parser.parse_args()

    folder = find_data(args.data_dir)
    shift, voxel = scene_voxel(io_numpy.load(folder / DATA["normal01_4000_036"]))
    ves = io_numpy.load(folder / DATA[args.file])  # (N, 7): x1 y1 z1 x2 y2 z2 r
    starts, ends = (ves[:, 0:3] + shift) / voxel, (ves[:, 3:6] + shift) / voxel
    radii = ves[:, 6] / voxel
    print(f"{args.file}: {len(ves)} segments, voxel {voxel * 1000:.4f} mm, "
          f"radius {radii.min():.2f}-{radii.max():.2f} voxels")

    values = None
    if args.colors == "random":
        values = np.random.default_rng(0).permutation(len(ves))
    tree = sources.tubes(starts, ends, radii, sides=args.sides, values=values)
    print("triangles:", tree.GetNumberOfPolys())

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for ext, write in ((".vtp", mesh_io.write_vtp), (".stl", mesh_io.write_stl)):
            out = args.output_dir / f"{args.file}_tubes{ext}"
            write(tree, out)
            print("saved", out)

    r = render.Renderer(offscreen=args.screenshot is not None, title="12 vessel tree (.ves)")
    r.add(render.actor(tree, scalars=True))
    pts = np.vstack((starts, ends))
    centre = (pts.min(axis=0) + pts.max(axis=0)) / 2
    r.set_camera(position=centre + (-150, -200, 250), focal_point=centre, view_up=(0, 0, 1))
    r.reset_camera()
    r.camera.Zoom(1.6)
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
